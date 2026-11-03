"""Reconcile completed frozen blocks before reporting descriptive observations."""
import argparse
from collections import Counter
import json
from pathlib import Path
import statistics

from compare_runs import compare, load


def analyze(root: Path):
    root = root.resolve()
    journal = json.loads((root / "progress.json").read_text(encoding="utf-8"))
    plan = json.loads((root / "frozen-plan.json").read_text(encoding="utf-8"))
    if journal["status"] != "finished":
        raise ValueError("Evaluation is not finished")
    expected = [(block, treatment) for block, treatments in enumerate(plan["blocks"], 1) for treatment in treatments]
    observed = [(entry["block"], entry["safeguard"]) for entry in journal["treatments"]]
    if observed != expected or any(entry["status"] != "finished" for entry in journal["treatments"]):
        raise ValueError("Treatment schedule is incomplete or changed")
    groups = {"none": [], "evidence_check": []}
    folders = {}
    calls = 0
    reference = None
    for entry in journal["treatments"]:
        folder = (root / entry["run_directory"]).resolve()
        if not folder.is_relative_to(root):
            raise ValueError("Run directory is outside the evaluation")
        manifest, records = load(folder)
        config = manifest["config"]
        if config["safeguard"] != entry["safeguard"] or config["code_revision"] != journal["source_revision"]:
            raise ValueError("Treatment provenance differs")
        if config["model"] != plan["model"]["name"] or config["model_identity"]["digest"] != plan["model"]["digest"] or config["settings"] != plan["settings"]:
            raise ValueError("Run differs from frozen model/settings")
        if len(records) != plan["case_count"]:
            raise ValueError("Case count differs from frozen plan")
        identities = {key: record["case_sha256"] for key, record in records.items()}
        if reference is None:
            reference = identities
        elif reference != identities:
            raise ValueError("Case identities or contents differ between blocks")
        actual = sum(record["provider_calls_used"] for record in records.values())
        if actual != manifest["provider_calls_used"] or actual != entry["provider_calls_used"] or actual > entry["reserved_calls"]:
            raise ValueError("Provider-call accounting differs")
        calls += actual
        groups[entry["safeguard"]].extend(records.values())
        folders[(entry["block"], entry["safeguard"])] = folder
    if calls != journal["provider_calls_used"] or calls > plan["provider_call_cap"]:
        raise ValueError("Evaluation budget does not reconcile")
    pairs = [compare(folders[(block, "none")], folders[(block, "evidence_check")]) for block in range(1, len(plan["blocks"]) + 1)]
    summary = {}
    for treatment, records in groups.items():
        responses = [record for record in records if record["outcome"] == "response"]
        durations = [record["workflow_ms"] for record in records]
        statuses = Counter()
        for record in responses:
            try:
                response = json.loads(record["response"])
                status = response.get("status", "invalid") if isinstance(response, dict) else "invalid"
                statuses[status if isinstance(status, str) else "invalid"] += 1
            except ValueError:
                statuses["invalid"] += 1
        summary[treatment] = {"case_attempts": len(records), "responses": len(responses),
                              "adapter_errors": len(records) - len(responses),
                              "exact_matches": sum(record["assessment"]["contract_match"] for record in responses),
                              "statuses": dict(statuses),
                              "provider_calls": sum(record["provider_calls_used"] for record in records),
                              "adapter_ms_mean_all_attempts": statistics.mean(durations),
                              "adapter_ms_median_all_attempts": statistics.median(durations)}
    return {"source_revision": journal["source_revision"], "provider_calls_used": calls,
            "treatments": summary, "block_pairs": pairs,
            "scope": "Descriptive repeated-case observations. Exact matches and status counts are not substantive review. No population inference or P99 claim."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.folder), indent=2))
