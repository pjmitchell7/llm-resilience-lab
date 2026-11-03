"""Freeze the first held-out comparison before any model outputs are seen."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import build_opener, ProxyHandler

FILES = ("resilience_lab.py", "adapters.py", "safeguards.py", "run_records.py",
         "run_study.py", "fixtures/heldout-v1.json")


def fingerprint(root):
    return {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in FILES}


def verify_plan(root, plan):
    if plan["files_sha256"] != fingerprint(root):
        raise ValueError("Frozen runtime or held-out fixtures changed")
    if plan["blocks"] != [["none", "evidence_check"], ["evidence_check", "none"], ["none", "evidence_check"]]:
        raise ValueError("Frozen treatment order changed")
    if plan["settings"] != {"temperature": 0.0, "max_output_tokens": 256}:
        raise ValueError("Frozen settings changed")
    if plan["case_count"] != 10 or plan["provider_call_cap"] != 90:
        raise ValueError("Frozen evaluation budget changed")
    return True


if __name__ == "__main__":
    root = Path(__file__).parent
    with build_opener(ProxyHandler({})).open("http://127.0.0.1:11434/api/tags", timeout=5) as response:
        inventory = json.load(response)
    model = next(item for item in inventory["models"] if item["name"] == "gemma2:9b")
    plan = {"created_at_utc": datetime.now(timezone.utc).isoformat(),
            "model": {key: model[key] for key in ("name", "digest", "details")},
            "files_sha256": fingerprint(root), "case_count": 10,
            "settings": {"temperature": 0.0, "max_output_tokens": 256},
            "blocks": [["none", "evidence_check"], ["evidence_check", "none"], ["none", "evidence_check"]],
            "provider_call_cap": 90, "warmup_calls": 0,
            "scope": "Authored held-out variants excluded from pilot tuning, not an independent benchmark"}
    verify_plan(root, plan)
    output = root / "evaluation/frozen-v1.json"
    output.parent.mkdir(exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(plan, stream, indent=2)
    print(output)
