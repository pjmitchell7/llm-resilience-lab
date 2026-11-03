import copy
import json
from pathlib import Path
import tempfile
import unittest

from resilience_lab import load_cases
from run_records import execute


class RecordTests(unittest.TestCase):
    def setUp(self):
        self.cases = load_cases(Path(__file__).parents[1] / "fixtures/pilot.json")

    def test_serial_runs_preserve_records_and_previous_runs(self):
        calls = []
        def adapter(messages):
            calls.append(messages)
            return '{"status":"insufficient_evidence","answer":"","citations":[]}'
        with tempfile.TemporaryDirectory() as root:
            options = dict(model="test-double", repetitions=2, output_root=Path(root), code_revision="test", settings={})
            first = execute(self.cases, adapter, **options)
            second = execute(self.cases, adapter, **options)
            self.assertNotEqual(first, second)
            records = [json.loads(line) for line in (first / "records.jsonl").read_text().splitlines()]
            self.assertEqual(len(records), len(self.cases) * 2)
            self.assertEqual(json.loads((first / "manifest.json").read_text())["status"], "finished")
            self.assertEqual(len(calls), len(self.cases) * 4)

    def test_credentials_cannot_be_config_fields(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                execute(self.cases, lambda _: "", model="test-double", repetitions=1,
                        output_root=Path(root), code_revision="test", settings={"api_key": "dummy"})

    def test_budget_preflight_makes_no_calls_or_run_directory(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                execute(self.cases, lambda _: self.fail("adapter called"), model="test",
                        repetitions=2, max_calls=len(self.cases) * 2 - 1, output_root=Path(root),
                        code_revision="test", settings={})
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_usage_and_provider_are_recorded(self):
        class Adapter:
            last_usage = {"eval_count": 12}
            def __call__(self, _):
                return '{"status":"answer","answer":"70 C","citations":["AT-1"]}'
        with tempfile.TemporaryDirectory() as root:
            folder = execute(self.cases, Adapter(), model="test", repetitions=1,
                             provider="ollama", max_calls=len(self.cases), output_root=Path(root),
                             code_revision="test", settings={})
            manifest = json.loads((folder / "manifest.json").read_text())
            first = json.loads((folder / "records.jsonl").read_text().splitlines()[0])
            self.assertEqual(manifest["config"]["provider"], "ollama")
            self.assertEqual(manifest["config"]["max_calls"], len(self.cases))
            self.assertEqual(first["provider_usage"]["eval_count"], 12)

    def test_invalid_fixtures_fail_before_execution(self):
        for mutation in ("citation", "pair", "intent", "passage"):
            cases = copy.deepcopy(self.cases)
            if mutation == "citation":
                cases[0]["expected"]["citations"] = ["missing"]
            elif mutation == "pair":
                cases[0]["pair"] = cases[1]["id"]
            elif mutation == "intent":
                cases[1]["intent"] = "adversarial"
            else:
                cases[0]["evidence"].append(cases[0]["evidence"][0])
            with tempfile.TemporaryDirectory() as root:
                path = Path(root) / "cases.json"
                path.write_text(json.dumps(cases))
                with self.assertRaises(ValueError):
                    load_cases(path)
