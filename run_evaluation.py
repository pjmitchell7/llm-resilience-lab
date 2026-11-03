"""Execute frozen treatment blocks once, preserving partial work on interruption."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from urllib.request import build_opener, ProxyHandler

from adapters import OllamaAdapter
from freeze_eval import verify_plan
from resilience_lab import load_cases
from run_records import execute
from safeguards import EvidenceCheckAdapter


def installed_models():
    with build_opener(ProxyHandler({})).open("http://127.0.0.1:11434/api/tags", timeout=5) as response:
        return json.load(response)["models"]


def run_blocks(root, plan, output, revision, *, inventory=installed_models,
               adapter_factory=OllamaAdapter, run_function=execute):
    verify_plan(root, plan)
    cases = load_cases(root / "fixtures/heldout-v1.json")
    if len(cases) != plan["case_count"]:
        raise ValueError("Frozen case count differs")
    output.mkdir(parents=True, exist_ok=False)
    (output / "frozen-plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    journal = {"status": "running", "source_revision": revision,
               "orchestrator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "provider_call_cap": plan["provider_call_cap"], "provider_calls_used": 0,
               "treatments": []}
    def save():
        temporary = output / "progress.tmp"
        temporary.write_text(json.dumps(journal, indent=2), encoding="utf-8")
        temporary.replace(output / "progress.json")
    save()
    try:
        for block, treatments in enumerate(plan["blocks"], start=1):
            for safeguard in treatments:
                verify_plan(root, plan)
                model = next((item for item in inventory() if item["name"] == plan["model"]["name"]), None)
                if model is None or model["digest"] != plan["model"]["digest"]:
                    raise ValueError("Installed model differs from frozen identity")
                cap = len(cases) * (2 if safeguard == "evidence_check" else 1)
                if journal["provider_calls_used"] + cap > plan["provider_call_cap"]:
                    raise ValueError("Evaluation call budget exhausted")
                adapter = adapter_factory(model["name"], max_calls=cap,
                                          max_output_tokens=plan["settings"]["max_output_tokens"],
                                          temperature=plan["settings"]["temperature"])
                if safeguard == "evidence_check":
                    adapter = EvidenceCheckAdapter(adapter)
                treatment_root = output / f"block-{block}-{safeguard}"
                entry = {"block": block, "safeguard": safeguard, "status": "running",
                         "reserved_calls": cap, "directory": treatment_root.name}
                journal["treatments"].append(entry)
                save()
                folder = run_function(cases, adapter, model=model["name"], repetitions=1,
                                      output_root=treatment_root, code_revision=revision,
                                      settings=plan["settings"], provider="ollama", max_calls=cap,
                                      model_identity={key: model[key] for key in ("name", "digest", "details")},
                                      safeguard=safeguard)
                entry.update(status="finished", run_directory=str(folder.relative_to(output)),
                             provider_calls_used=adapter.calls)
                journal["provider_calls_used"] += adapter.calls
                save()
        journal["status"] = "finished"
    except BaseException:
        journal["status"] = "interrupted"
        raise
    finally:
        save()
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("runs/heldout-v1"))
    args = parser.parse_args()
    root = Path(__file__).parent
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=root, text=True).strip():
        parser.error("Commit all changes before evaluation")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    plan = json.loads((root / "evaluation/frozen-v1.json").read_text(encoding="utf-8"))
    print(run_blocks(root, plan, args.output, revision))
