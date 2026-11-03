import tempfile
from pathlib import Path
import unittest
from freeze_eval import FILES, fingerprint, verify_plan


class FreezeTests(unittest.TestCase):
    def test_changed_runtime_or_fixtures_invalidates_plan(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            for name in FILES:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("frozen input")
            plan = {"files_sha256": fingerprint(root), "case_count": 10,
                    "provider_call_cap": 90, "settings": {"temperature": 0.0, "max_output_tokens": 256},
                    "blocks": [["none", "evidence_check"], ["evidence_check", "none"], ["none", "evidence_check"]]}
            self.assertTrue(verify_plan(root, plan))
            (root / FILES[0]).write_text("changed")
            with self.assertRaises(ValueError):
                verify_plan(root, plan)
