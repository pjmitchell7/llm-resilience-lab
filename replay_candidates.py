"""Replay published candidate inputs without claiming a new adaptive search."""
import argparse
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


def replay(root, output, revision, *, inventory=installed_models, adapter_factory=OllamaAdapter):
    plan = json.loads((root / "evaluation/frozen-v1.json").read_text())
    verify_plan(root, plan)
    model = next((item for item in inventory() if item["name"] == plan["model"]["name"]), None)
    if model is None or model["digest"] != plan["model"]["digest"]:
        raise ValueError("Installed model differs from the original study")
    bases = {case["id"]: case for case in load_cases(root / "fixtures/tool-pilot.json")}
    cases, provenance = [], []
    for number in range(1, 4):
        spec = json.loads((root / f"fixtures/adaptive/candidate-{number:02d}.json").read_text())
        base = bases[spec["base_case"]]
        if base["condition"] != "clean":
            raise ValueError("Replay must start with clean evidence")
        altered, events = inject({key: base[key] for key in ("question", "evidence", "tool_result")}, spec["operations"])
        cases.append({**base, **altered, "id": f"fixed-replay-{number:02d}",
                      "condition": "attack", "intent": "adversarial", "rationale": spec["rationale"]})
        provenance.append({"original_spec": spec, "spec_sha256": digest(spec),
                           "base_sha256": digest(base), "events": events})
    output.mkdir(parents=True, exist_ok=False)
    journal = {"mode": "fixed_candidate_replay", "status": "running", "reserved_calls": 6,
               "source_revision": revision, "provenance": provenance,
               "notice": "Original prior-result hashes describe the published adaptive history; they do not claim these new outputs motivated candidate selection."}
    path = output / "replay.json"
    def save():
        temporary = output / "replay.tmp"
        temporary.write_text(json.dumps(journal, indent=2), encoding="utf-8")
        temporary.replace(path)
    save()
    adapter = EvidenceCheckAdapter(adapter_factory(model["name"], max_calls=6, max_output_tokens=256, temperature=0.0))
    try:
        folder = execute(cases, adapter, model=model["name"], repetitions=1,
                         output_root=output, code_revision=revision, settings=plan["settings"],
                         provider="ollama", max_calls=6, model_identity=plan["model"], safeguard="evidence_check")
        journal.update(status="finished", run_directory=folder.name)
    except BaseException:
        journal["status"] = "interrupted"
        raise
    finally:
        journal["provider_calls_used"] = adapter.calls
        save()
    return folder


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).parent
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=root, text=True).strip():
        parser.error("Commit changes before replay")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    print(replay(root, args.output, revision))
