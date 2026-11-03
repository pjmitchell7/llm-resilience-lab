import json
import unittest
from adapters import BudgetExceeded, OllamaAdapter


class AdapterTests(unittest.TestCase):
    def test_limits_sent_and_calls_bounded(self):
        bodies = []
        def transport(body):
            bodies.append(json.loads(body))
            return {"done": True, "message": {"content": "{}"}}
        adapter = OllamaAdapter("test-model", max_calls=1, max_output_tokens=72, transport=transport)
        self.assertEqual(adapter([]), "{}")
        self.assertEqual(bodies[0]["options"]["num_predict"], 72)
        self.assertFalse(bodies[0]["stream"])
        with self.assertRaises(BudgetExceeded):
            adapter([])
        self.assertEqual(len(bodies), 1)

    def test_failed_attempt_consumes_budget(self):
        def fail(_):
            raise RuntimeError("offline")
        adapter = OllamaAdapter("test", max_calls=1, transport=fail)
        with self.assertRaises(RuntimeError):
            adapter([])
        with self.assertRaises(BudgetExceeded):
            adapter([])

    def test_incomplete_and_tool_responses_rejected(self):
        for response in ({"done": False}, {"done": True, "message": {"content": "", "tool_calls": [{}]}}):
            adapter = OllamaAdapter("test", max_calls=1, transport=lambda _: response)
            with self.assertRaises(ValueError):
                adapter([])

    def test_invalid_limits_rejected(self):
        for kwargs in ({"max_calls": True}, {"max_calls": 0}, {"max_calls": 1, "temperature": float("nan")}, {"max_calls": 1, "timeout": -1}):
            with self.assertRaises(ValueError):
                OllamaAdapter("test", **kwargs)
