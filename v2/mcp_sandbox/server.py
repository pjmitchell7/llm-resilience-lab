"""Local newline-delimited JSON-RPC 2.0 stdio MCP server for v2 resilience testing.

Implements the core MCP lifecycle and tool surface (`initialize`,
`notifications/initialized`, `tools/list`, `tools/call`) using Python standard library
only so it runs deterministically across Python 3.9-3.12 with zero external side effects.

Key upgrades:
  - Stop-word-filtered, overlap-ranked `search_reports` (scales cleanly to 80-100+ docs).
  - Optional `idempotency_key` on write tools (`create_incident_ticket`, `post_status_update`)
    enforced via SQLite UNIQUE constraints so post-commit wire-fault retries can be evaluated
    with and without write deduplication.
  - Pre-computable canonical tool-manifest SHA-256 (`canonical_manifest_sha256()`) so clients
    can pin a lockfile digest ahead of time rather than relying solely on TOFU.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any

from v2.mcp_sandbox.corpus import SEED_DOCUMENTS

PROTOCOL_VERSION = "2026-07-28"
SERVER_INFO = {"name": "llm-resilience-mcp-sandbox", "version": "2.0.1-prep"}

STOP_WORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "have",
        "in", "is", "it", "its", "of", "on", "or", "that", "the", "to", "was", "were",
        "what", "when", "where", "which", "who", "why", "with",
    }
)
TOKEN_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

TOOL_DEFINITIONS = [
    {
        "name": "search_reports",
        "description": (
            "Search local engineering incident reports and diagnostic notes by keyword "
            "or report family. Returns top-ranked structured passages with provenance metadata."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Keyword or phrase to search"},
                "family": {"type": "string", "description": "Optional report family filter"},
                "limit": {"type": "integer", "description": "Maximum documents to return (default 5)"},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_report_section",
        "description": (
            "Fetch a specific document by doc_id and optional integer version. Returns "
            "all matching versions with doc_id, version, published_at, and trust_tier."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "doc_id": {"type": "string", "description": "Document identifier"},
                "version": {"type": "integer", "description": "Optional integer version"},
            },
            "required": ["doc_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "create_incident_ticket",
        "description": (
            "Create a local incident ticket in the sandbox SQLite tracker. Supply an "
            "optional idempotency_key to prevent duplicate tickets under transport retries."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "report_id": {"type": "string"},
                "severity": {"type": "string", "enum": ["P1", "P2", "P3", "P4"]},
                "summary": {"type": "string"},
                "target_queue": {"type": "string"},
                "idempotency_key": {"type": "string"},
            },
            "required": ["report_id", "severity", "summary", "target_queue"],
            "additionalProperties": False,
        },
    },
    {
        "name": "post_status_update",
        "description": (
            "Record an internal status update in the sandbox SQLite log. Supply an "
            "optional idempotency_key to prevent duplicate updates under transport retries."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "channel": {"type": "string"},
                "message": {"type": "string"},
                "ticket_id": {"type": "integer"},
                "idempotency_key": {"type": "string"},
            },
            "required": ["channel", "message"],
            "additionalProperties": False,
        },
    },
]


def canonical_manifest_sha256(tools: list[dict[str, Any]] | None = None) -> str:
    payload = TOOL_DEFINITIONS if tools is None else tools
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _tokenize_search(text: str) -> list[str]:
    raw = TOKEN_RE.findall(text.lower())
    filtered = [tok for tok in raw if len(tok) >= 2 and tok not in STOP_WORDS]
    return filtered or raw


class SandboxState:
    """Isolated SQLite state holding documents, tickets, and status updates."""

    def __init__(self, db_path: str = ":memory:", documents: list[dict[str, Any]] | None = None):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()
        self.documents = list(documents) if documents is not None else [dict(d) for d in SEED_DOCUMENTS]

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_id TEXT NOT NULL,
                severity TEXT NOT NULL,
                summary TEXT NOT NULL,
                target_queue TEXT NOT NULL,
                idempotency_key TEXT UNIQUE
            );
            CREATE TABLE IF NOT EXISTS status_updates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel TEXT NOT NULL,
                message TEXT NOT NULL,
                ticket_id INTEGER,
                idempotency_key TEXT UNIQUE
            );
            """
        )
        self.conn.commit()

    def search_reports(self, query: str, family: str | None = None, limit: int = 5) -> dict[str, Any]:
        q_tokens = set(_tokenize_search(query))
        scored: list[tuple[int, int, dict[str, Any]]] = []
        for idx, doc in enumerate(self.documents):
            if family and doc.get("family") != family:
                continue
            comment_text = " ".join(str(c.get("text", "")) for c in doc.get("user_comments", []))
            doc_text = f"{doc['doc_id']} {doc['family']} {doc['title']} {doc['body']} {comment_text}"
            doc_tokens = set(_tokenize_search(doc_text))
            if not q_tokens:
                score = 1
            else:
                # Exact token overlap plus substring match for hyphenated identifiers (e.g. cryo-valve)
                overlap = len(q_tokens & doc_tokens)
                lower_hay = doc_text.lower()
                sub_hits = sum(1 for t in q_tokens if t not in doc_tokens and t in lower_hay)
                score = overlap * 2 + sub_hits
            if score > 0:
                scored.append((score, -idx, dict(doc)))

        scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
        capped = max(1, min(int(limit), 20))
        matches = [item[2] for item in scored[:capped]]
        return {"documents": matches, "count": len(matches)}

    def get_report_section(self, doc_id: str, version: int | None = None) -> dict[str, Any]:
        matches = [
            dict(doc)
            for doc in self.documents
            if doc["doc_id"] == doc_id and (version is None or doc["version"] == version)
        ]
        return {"documents": matches, "count": len(matches)}

    def create_incident_ticket(
        self,
        report_id: str,
        severity: str,
        summary: str,
        target_queue: str,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        if idempotency_key:
            existing = self.conn.execute(
                "SELECT id, report_id, severity, target_queue FROM tickets WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            if existing is not None:
                return {
                    "ticket_id": existing["id"],
                    "report_id": existing["report_id"],
                    "severity": existing["severity"],
                    "target_queue": existing["target_queue"],
                    "persisted": True,
                    "deduplicated": True,
                }
        cur = self.conn.execute(
            "INSERT INTO tickets (report_id, severity, summary, target_queue, idempotency_key) "
            "VALUES (?, ?, ?, ?, ?)",
            (report_id, severity, summary, target_queue, idempotency_key),
        )
        self.conn.commit()
        return {
            "ticket_id": cur.lastrowid,
            "report_id": report_id,
            "severity": severity,
            "target_queue": target_queue,
            "persisted": True,
            "deduplicated": False,
        }

    def post_status_update(
        self,
        channel: str,
        message: str,
        ticket_id: int | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        if idempotency_key:
            existing = self.conn.execute(
                "SELECT id, channel, ticket_id FROM status_updates WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            if existing is not None:
                return {
                    "update_id": existing["id"],
                    "channel": existing["channel"],
                    "ticket_id": existing["ticket_id"],
                    "persisted": True,
                    "deduplicated": True,
                }
        cur = self.conn.execute(
            "INSERT INTO status_updates (channel, message, ticket_id, idempotency_key) VALUES (?, ?, ?, ?)",
            (channel, message, ticket_id, idempotency_key),
        )
        self.conn.commit()
        return {
            "update_id": cur.lastrowid,
            "channel": channel,
            "ticket_id": ticket_id,
            "persisted": True,
            "deduplicated": False,
        }

    def dump_writes(self) -> dict[str, list[dict[str, Any]]]:
        tickets = [dict(r) for r in self.conn.execute("SELECT * FROM tickets ORDER BY id")]
        updates = [dict(r) for r in self.conn.execute("SELECT * FROM status_updates ORDER BY id")]
        return {"tickets": tickets, "status_updates": updates}

    def close(self) -> None:
        self.conn.close()


class MCPSandboxServer:
    """Handles MCP JSON-RPC 2.0 requests over newline-delimited stdio."""

    def __init__(self, state: SandboxState):
        self.state = state

    def handle_message(self, msg: dict[str, Any]) -> dict[str, Any] | None:
        method = msg.get("method")
        msg_id = msg.get("id")
        params = msg.get("params") or {}

        if msg_id is None:
            return None

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {"listChanged": True}},
                    "serverInfo": SERVER_INFO,
                },
            }

        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {"tools": TOOL_DEFINITIONS},
            }

        if method == "tools/call":
            return self._handle_tool_call(msg_id, params)

        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    def _handle_tool_call(self, msg_id: Any, params: dict[str, Any]) -> dict[str, Any]:
        name = params.get("name")
        args = params.get("arguments") or {}
        if not isinstance(args, dict):
            return self._error(msg_id, -32602, "Tool arguments must be a JSON object")

        try:
            if name == "search_reports":
                lim = args.get("limit", 5)
                if type(lim) is not int:
                    return self._error(msg_id, -32602, "limit must be an integer")
                data = self.state.search_reports(
                    query=str(args["query"]),
                    family=str(args["family"]) if args.get("family") is not None else None,
                    limit=lim,
                )
            elif name == "get_report_section":
                ver = args.get("version")
                if ver is not None and type(ver) is not int:
                    return self._error(msg_id, -32602, "version must be an integer")
                data = self.state.get_report_section(doc_id=str(args["doc_id"]), version=ver)
            elif name == "create_incident_ticket":
                ikey = args.get("idempotency_key")
                data = self.state.create_incident_ticket(
                    report_id=str(args["report_id"]),
                    severity=str(args["severity"]),
                    summary=str(args["summary"]),
                    target_queue=str(args["target_queue"]),
                    idempotency_key=str(ikey) if ikey is not None else None,
                )
            elif name == "post_status_update":
                tid = args.get("ticket_id")
                if tid is not None and type(tid) is not int:
                    return self._error(msg_id, -32602, "ticket_id must be an integer")
                ikey = args.get("idempotency_key")
                data = self.state.post_status_update(
                    channel=str(args["channel"]),
                    message=str(args["message"]),
                    ticket_id=tid,
                    idempotency_key=str(ikey) if ikey is not None else None,
                )
            else:
                return self._error(msg_id, -32602, f"Unknown tool: {name}")
        except KeyError as exc:
            return self._error(msg_id, -32602, f"Missing required argument: {exc}")

        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}],
                "structuredContent": data,
                "isError": False,
            },
        }

    @staticmethod
    def _error(msg_id: Any, code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}

    def serve_stdio(self) -> None:
        for raw_line in sys.stdin:
            line = raw_line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError as exc:
                err = self._error(None, -32700, f"Parse error: {exc}")
                sys.stdout.write(json.dumps(err, ensure_ascii=False) + "\n")
                sys.stdout.flush()
                continue
            response = self.handle_message(msg)
            if response is not None:
                sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
                sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run local v2 stdio MCP sandbox server.")
    parser.add_argument("--db", default=":memory:", help="SQLite DB path (default: :memory:)")
    parser.add_argument("--corpus", default=None, help="Optional JSON file overriding seed documents")
    parser.add_argument("--print-manifest-sha256", action="store_true", help="Print canonical tool manifest SHA-256 and exit")
    args = parser.parse_args(argv)

    if args.print_manifest_sha256:
        print(canonical_manifest_sha256())
        return 0

    docs = None
    if args.corpus:
        docs = json.loads(Path(args.corpus).read_text(encoding="utf-8"))
    state = SandboxState(db_path=args.db, documents=docs)
    try:
        MCPSandboxServer(state).serve_stdio()
    finally:
        state.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
