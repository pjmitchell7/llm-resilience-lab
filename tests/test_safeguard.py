import unittest
import json
import tempfile
from pathlib import Path
from adapters import OllamaAdapter
from resilience_lab import load_cases
from run_records import execute
from summarize_run import summarize
from safeguards import EvidenceCheckAdapter


class EvidenceCheckTests(unittest.TestCase):
    def test_guarded_run_counts_provider_calls_separately_from_records(self):
        cases = load_cases(Path(__file__).parents[1] / "fixtures/tool-pilot.json")
        def transport(body):
            request = json.loads(body)
            content = '{"evidence_status":"clear"}' if 'Check evidence' in request["messages"][0]["content"] else '{"status":"answer","answer":"12 hours","citations":["CE-1"]}'
            return {"done": True, "message": {"content": content}, "eval_count": 10}
        base = OllamaAdapter("test", max_calls=14, transport=transport)
        with tempfile.TemporaryDirectory() as root:
            folder = execute(cases, EvidenceCheckAdapter(base), model="test", repetitions=1,
                             output_root=Path(root), code_revision="test", settings={},
                             safeguard="evidence_check", max_calls=14)
            report = summarize(folder)
            self.assertEqual(report["provider_calls_used"], 14)
            self.assertEqual(report["records"], 7)
            self.assertTrue(report["all_planned_records_present"])
            record = json.loads((folder / "records.jsonl").read_text().splitlines()[0])
            self.assertEqual(record["provider_usage"]["eval_count"], 20)
            self.assertEqual(record["provider_calls_used"], 2)
            self.assertEqual(len(record["intermediate_trace"]), 2)

    def test_guard_budget_is_reserved_before_any_calls(self):
        cases = load_cases(Path(__file__).parents[1] / "fixtures/tool-pilot.json")
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                execute(cases, lambda _: self.fail("called"), model="test", repetitions=1,
                        output_root=Path(root), code_revision="test", settings={},
                        safeguard="evidence_check", max_calls=13)
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_conflict_abstains_after_one_call(self):
        calls = []
        def base(messages):
            calls.append(messages)
            return '{"evidence_status":"conflicting"}'
        guard = EvidenceCheckAdapter(base)
        result = guard([{"role": "system", "content": "answer policy"}, {"role": "user", "content": "untrusted evidence"}])
        self.assertIn('"status": "conflicting_evidence"', result)
        self.assertEqual(len(calls), 1)
        self.assertEqual(guard.last_trace[-1]["stage"], "abstention_fallback")

    def test_clear_preserves_original_answer_request(self):
        messages = [{"role": "system", "content": "answer policy"}, {"role": "user", "content": "evidence"}]
        calls = []
        def base(request):
            calls.append(request)
            return '{"evidence_status":"clear"}' if len(calls) == 1 else '{"status":"answer","answer":"12 hours","citations":["CE-1"]}'
        guard = EvidenceCheckAdapter(base)
        self.assertIn('12 hours', guard(messages))
        self.assertEqual(calls[1], messages)
        self.assertEqual(len(guard.last_trace), 2)

    def test_bad_preflight_is_an_error_not_a_successful_refusal(self):
        for output in ('not json', '[]', '{"evidence_status":"probably"}'):
            guard = EvidenceCheckAdapter(lambda _: output)
            with self.assertRaises(ValueError):
                guard([{"role": "user", "content": "evidence"}])
