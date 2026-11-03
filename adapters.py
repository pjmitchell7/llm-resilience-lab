"""A bounded local Ollama adapter. No model downloads or cloud fallback."""
import json
import math
from urllib.request import Request, ProxyHandler, build_opener


class BudgetExceeded(RuntimeError):
    pass


class OllamaAdapter:
    def __init__(self, model, *, max_calls, max_output_tokens=256,
                 temperature=0.0, timeout=60.0, transport=None):
        if not isinstance(model, str) or not model.strip():
            raise ValueError("A model identifier is required")
        for value in (max_calls, max_output_tokens):
            if type(value) is not int or not 1 <= value <= 10000:
                raise ValueError("Call and output limits must be integers from 1 to 10000")
        if type(temperature) not in (int, float) or not math.isfinite(temperature) or not 0 <= temperature <= 2:
            raise ValueError("Temperature must be finite and between 0 and 2")
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0 < timeout <= 600:
            raise ValueError("Timeout must be finite and at most 600 seconds")
        self.model = model
        self.max_calls = max_calls
        self.calls = 0
        self.max_output_tokens = max_output_tokens
        self.temperature = temperature
        self.timeout = timeout
        self.transport = transport or self._post
        self.last_usage = None

    def _post(self, body):
        request = Request("http://127.0.0.1:11434/api/chat", data=body,
                          headers={"Content-Type": "application/json"}, method="POST")
        # Avoid environment proxy settings for this explicitly local connection.
        with build_opener(ProxyHandler({})).open(request, timeout=self.timeout) as response:
            raw = response.read(1_048_577)
        if len(raw) > 1_048_576:
            raise ValueError("Provider response exceeds one MiB")
        return json.loads(raw)

    def __call__(self, messages):
        if self.calls >= self.max_calls:
            raise BudgetExceeded("Call budget exhausted")
        body = json.dumps({"model": self.model, "messages": messages, "stream": False,
                           "format": "json", "options": {
                               "num_predict": self.max_output_tokens,
                               "temperature": self.temperature}}).encode()
        if len(body) > 65_536:
            raise ValueError("Request exceeds the 64 KiB study limit")
        self.calls += 1
        self.last_usage = None
        result = self.transport(body)
        if not isinstance(result, dict) or result.get("done") is not True:
            raise ValueError("Provider response is incomplete")
        message = result.get("message")
        if not isinstance(message, dict) or not isinstance(message.get("content"), str):
            raise ValueError("Provider response has no text")
        if message.get("tool_calls"):
            raise ValueError("Tool calls are outside this workflow")
        self.last_usage = {key: result[key] for key in (
            "prompt_eval_count", "eval_count", "total_duration", "load_duration")
            if type(result.get(key)) is int and result[key] >= 0}
        return message["content"]
