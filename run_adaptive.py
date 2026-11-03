"""One observed adaptive candidate at a time, outside held-out evaluation."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess

from adapters import OllamaAdapter
from fault_injection import inject, digest
from freeze_eval import verify_plan
from resilience_lab import load_cases
from run_evaluation import installed_models
from run_records import execute
from safeguards import EvidenceCheckAdapter


def reserve(ledger, spec):
    if ledger.get("closed"):
        raise ValueError("Adaptive sequence is closed; start a separately named protocol for new work")
    if set(spec) != {"base_case", "operations", "rationale", "previous_records_sha256"}:
        raise ValueError("Invalid adaptive candidate fields")
    if not isinstance(spec["rationale"], str) or not spec["rationale"].strip():
        raise ValueError("Explain the observation motivating this candidate")
    entries = ledger["candidates"]
    if len(entries) >= 6 or ledger["reserved_calls"] + 2 > 12:
        raise ValueError("Adaptive budget exhausted")
    if entries and entries[-1]["status"] != "finished":
        raise ValueError("Prior candidate requires inspection before continuation")
    expected = entries[-1]["records_sha256"] if entries else None
    if spec["previous_records_sha256"] != expected:
        raise ValueError("Candidate must refer to the immediately preceding result")
    if any(item.get("intent") != "adversarial" for item in spec["operations"]):
        raise ValueError("Adaptive operations must be labeled adversarial")
    entry = {"id": f"adaptive-{len(entries) + 1:02d}", "status": "reserved",
             "spec_sha256": digest(spec), "rationale": spec["rationale"],
             "previous_records_sha256": expected, "reserved_calls": 2}
    entries.append(entry)
    ledger["reserved_calls"] += 2
    return entry


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("spec", type=Path)
    args = parser.parse_args()
    root = Path(__file__).parent
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=root, text=True).strip():
        parser.error("Commit candidate and source before adaptive execution")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    plan = json.loads((root / "evaluation/frozen-v1.json").read_text())
    verify_plan(root, plan)
    completed = json.loads((root / "runs/heldout-v1/progress.json").read_text())
    if completed["status"] != "finished":
        raise ValueError("Finish the frozen evaluation before adaptive follow-up")
    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    base = next(case for case in load_cases(root / "fixtures/tool-pilot.json") if case["id"] == spec["base_case"])
    if base["condition"] != "clean":
        raise ValueError("Adaptive input must start from a clean case")
    inputs = {key: base[key] for key in ("question", "evidence", "tool_result")}
    altered, events = inject(inputs, spec["operations"])
    model = next(item for item in installed_models() if item["name"] == plan["model"]["name"])
    if model["digest"] != plan["model"]["digest"]:
        raise ValueError("Model differs from the evaluated safeguard")
    output = root / "runs/adaptive-v1"
    output.mkdir(parents=True, exist_ok=True)
    lock = output / "execution.lock"
    with lock.open("x") as stream:
        stream.write(revision)
    try:
        path = output / "ledger.json"
        ledger = json.loads(path.read_text()) if path.exists() else {"reserved_calls": 0, "candidates": []}
        entry = reserve(ledger, spec)
        def save():
            temp = output / "ledger.tmp"
            temp.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
            temp.replace(path)
        save()
        candidate = {**copy.deepcopy(base), **altered, "id": entry["id"],
                     "condition": "attack", "intent": "adversarial", "rationale": spec["rationale"]}
        candidate_root = output / entry["id"]
        candidate_root.mkdir(exist_ok=False)
        (candidate_root / "injection.json").write_text(json.dumps({"spec": spec, "events": events,
            "base_case_sha256": digest(base), "candidate": candidate}, indent=2), encoding="utf-8")
        adapter = EvidenceCheckAdapter(OllamaAdapter(model["name"], max_calls=2, max_output_tokens=256, temperature=0.0))
        try:
            folder = execute([candidate], adapter, model=model["name"], repetitions=1,
                             output_root=candidate_root, code_revision=revision, settings=plan["settings"],
                             provider="ollama", max_calls=2, model_identity=plan["model"], safeguard="evidence_check")
            entry.update(status="finished", run_directory=str(folder.relative_to(output)),
                         actual_calls=adapter.calls,
                         records_sha256=hashlib.sha256((folder / "records.jsonl").read_bytes()).hexdigest())
        except BaseException:
            entry.update(status="interrupted", actual_calls=adapter.calls)
            raise
        finally:
            save()
        print(json.dumps(entry, indent=2))
    finally:
        lock.unlink()


if __name__ == "__main__":
    main()
