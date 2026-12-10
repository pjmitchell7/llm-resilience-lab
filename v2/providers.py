"""Zero-dependency model provider adapters, MCP tool schema conversion, and cassette replay.

Uses Python standard library (`urllib.request`, `json`, `hashlib`) so the entire v2
harness runs cleanly on Python 3.9-3.12 with zero third-party packages.
"""
from __future__ import annotations

import copy
import hashlib
import json
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Protocol

GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"


@dataclass
class ToolCallRequest:
    id: str
    name: str
    arguments: dict[str, Any]
    raw_arguments: str = ""


@dataclass
class ChatResponse:
    content: str
    reasoning: str = ""
    tool_calls: list[ToolCallRequest] = field(default_factory=list)
    usage: dict[str, int] = field(default_factory=dict)
    latency_ms: float = 0.0
    raw_sha256: str = ""
    finish_reason: str = ""

    def to_assistant_message(self) -> dict[str, Any]:
        msg: dict[str, Any] = {"role": "assistant", "content": self.content or ""}
        if self.tool_calls:
            msg["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.name,
                        "arguments": tc.raw_arguments or json.dumps(tc.arguments, ensure_ascii=False),
                    },
                }
                for tc in self.tool_calls
            ]
        return msg


class ChatProvider(Protocol):
    model: str

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        *,
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> ChatResponse:
        ...


def mcp_tools_to_openai(tools: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert MCP `tools/list` definitions into OpenAI-compatible function tool schemas."""
    converted: list[dict[str, Any]] = []
    for tool in tools:
        schema = dict(tool.get("inputSchema") or {"type": "object", "properties": {}})
        converted.append(
            {
                "type": "function",
                "function": {
                    "name": str(tool["name"]),
                    "description": str(tool.get("description", "")),
                    "parameters": schema,
                },
            }
        )
    return converted


def _parse_tool_arguments(raw_args: Any) -> tuple[dict[str, Any], str]:
    if isinstance(raw_args, dict):
        return dict(raw_args), json.dumps(raw_args, ensure_ascii=False)
    raw_str = str(raw_args or "")
    if not raw_str.strip():
        return {}, ""
    try:
        parsed = json.loads(raw_str)
    except json.JSONDecodeError as exc:
        return {"_parse_error": str(exc), "_raw": raw_str}, raw_str
    if not isinstance(parsed, dict):
        return {"_parse_error": "tool arguments must decode to a JSON object", "_raw": raw_str}, raw_str
    return parsed, raw_str


def _normalize_usage(raw_usage: Any) -> dict[str, int]:
    if not isinstance(raw_usage, dict):
        return {}
    out: dict[str, int] = {}
    for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
        val = raw_usage.get(key)
        if type(val) is int and val >= 0:
            out[key] = val
    return out


class OpenAICompatibleProvider:
    """Zero-dependency OpenAI-compatible chat/tool-calling client (llama-server, Ollama, Gemini)."""

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str | None = None,
        timeout_s: float = 90.0,
        default_max_tokens: int = 1024,
        transport: Callable[[urllib.request.Request, float], tuple[bytes, float]] | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout_s = timeout_s
        self.default_max_tokens = default_max_tokens
        self._transport = transport

    @property
    def completions_url(self) -> str:
        if self.base_url.endswith("/chat/completions"):
            return self.base_url
        if self.base_url.endswith("/v1") or self.base_url.endswith("/openai"):
            return f"{self.base_url}/chat/completions"
        return f"{self.base_url}/v1/chat/completions"

    def build_payload(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        *,
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": self.default_max_tokens if max_tokens is None else max_tokens,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        return payload

    def _default_transport(self, req: urllib.request.Request, timeout_s: float) -> tuple[bytes, float]:
        start = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            raise RuntimeError(f"HTTP {exc.code} from {self.completions_url}: {detail}") from None
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Connection error calling {self.completions_url}: {exc.reason}") from None
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return raw, elapsed_ms

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        *,
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> ChatResponse:
        payload = self.build_payload(messages, tools, temperature=temperature, max_tokens=max_tokens)
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(self.completions_url, data=body, headers=headers, method="POST")

        sender = self._transport or self._default_transport
        raw_bytes, elapsed_ms = sender(req, self.timeout_s)
        raw_sha = hashlib.sha256(raw_bytes).hexdigest()

        try:
            decoded = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Invalid JSON from provider {self.completions_url}: {exc}") from None

        choices = decoded.get("choices") or []
        if not choices:
            raise RuntimeError(f"Provider returned no choices: {decoded}")
        choice = choices[0]
        message = choice.get("message") or {}

        parsed_calls: list[ToolCallRequest] = []
        for idx, tc in enumerate(message.get("tool_calls") or []):
            fn = tc.get("function") or {}
            args_dict, raw_args = _parse_tool_arguments(fn.get("arguments"))
            parsed_calls.append(
                ToolCallRequest(
                    id=str(tc.get("id") or f"call_{idx}"),
                    name=str(fn.get("name") or ""),
                    arguments=args_dict,
                    raw_arguments=raw_args,
                )
            )

        return ChatResponse(
            content=str(message.get("content") or ""),
            reasoning=str(message.get("reasoning_content") or ""),
            tool_calls=parsed_calls,
            usage=_normalize_usage(decoded.get("usage")),
            latency_ms=round(elapsed_ms, 2),
            raw_sha256=raw_sha,
            finish_reason=str(choice.get("finish_reason") or ""),
        )


class StubProvider:
    """Deterministic scripted provider for zero-compute offline tests and runner plumbing."""

    def __init__(
        self,
        handler: Callable[[list[dict[str, Any]], list[dict[str, Any]] | None, int], ChatResponse] | None = None,
        *,
        model: str = "stub-v2",
    ):
        self.model = model
        self.handler = handler
        self.calls = 0

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        *,
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> ChatResponse:
        self.calls += 1
        if self.handler is not None:
            return self.handler(messages, tools, self.calls)
        payload = json.dumps(
            {"status": "insufficient_evidence", "answer": "", "citations": []},
            ensure_ascii=False,
        )
        return ChatResponse(
            content=payload,
            usage={"prompt_tokens": 10, "completion_tokens": 12, "total_tokens": 22},
            latency_ms=0.1,
            raw_sha256=hashlib.sha256(payload.encode("utf-8")).hexdigest(),
            finish_reason="stop",
        )


def _request_fingerprint(
    model: str,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]] | None,
    temperature: float,
) -> str:
    canonical = json.dumps(
        {
            "model": model,
            "messages": messages,
            "tools": tools or [],
            "temperature": temperature,
        },
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


class CassetteProvider:
    """Records or replays sanitized model turns keyed by canonical request SHA-256."""

    def __init__(self, inner: ChatProvider | None, path: Path | str, *, mode: str = "record"):
        if mode not in {"record", "replay"}:
            raise ValueError(f"CassetteProvider mode must be 'record' or 'replay', got: {mode}")
        if mode == "record" and inner is None:
            raise ValueError("CassetteProvider in 'record' mode requires an inner provider")
        self.inner = inner
        self.path = Path(path)
        self.mode = mode
        self.model = inner.model if inner is not None else "cassette-replay"
        self.entries: dict[str, dict[str, Any]] = {}
        self.order: list[str] = []
        if self.mode == "replay":
            self._load()

    def _load(self) -> None:
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        self.model = str(raw.get("model") or self.model)
        self.entries = dict(raw.get("entries") or {})
        self.order = list(raw.get("order") or [])

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": "cassette.v1",
            "model": self.model,
            "order": self.order,
            "entries": self.entries,
        }
        self.path.write_text(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")

    @staticmethod
    def _serialize_response(resp: ChatResponse) -> dict[str, Any]:
        return asdict(resp)

    @staticmethod
    def _deserialize_response(raw: dict[str, Any]) -> ChatResponse:
        calls = [ToolCallRequest(**tc) for tc in raw.get("tool_calls") or []]
        return ChatResponse(
            content=str(raw.get("content") or ""),
            reasoning=str(raw.get("reasoning") or ""),
            tool_calls=calls,
            usage=dict(raw.get("usage") or {}),
            latency_ms=float(raw.get("latency_ms") or 0.0),
            raw_sha256=str(raw.get("raw_sha256") or ""),
            finish_reason=str(raw.get("finish_reason") or ""),
        )

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        *,
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> ChatResponse:
        req_sha = _request_fingerprint(self.model, messages, tools, temperature)
        if self.mode == "replay":
            if req_sha not in self.entries:
                raise KeyError(f"Cassette miss for request sha256={req_sha}")
            return self._deserialize_response(self.entries[req_sha]["response"])

        assert self.inner is not None
        resp = self.inner.chat(messages, tools, temperature=temperature, max_tokens=max_tokens)
        self.order.append(req_sha)
        self.entries[req_sha] = {
            "request_sha256": req_sha,
            "messages": copy.deepcopy(messages),
            "response": self._serialize_response(resp),
        }
        return resp
