"""Summarize fixture-contract outcomes without turning errors into refusals."""
import argparse
from collections import Counter
import json
from pathlib import Path


def summarize(folder: Path) -> dict:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    records = [json.loads(line) for line in (folder / "records.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    groups = {}
    for condition in sorted({record["condition"] for record in records}):
        subset = [record for record in records if record["condition"] == condition]
        responses = [record for record in subset if record["outcome"] == "response"]
        matches = sum(record["assessment"]["contract_match"] is True for record in responses)
        groups[condition] = {
            "attempts_recorded": len(subset), "responses": len(responses),
            "adapter_errors": len(subset) - len(responses),
            "exact_contract_matches": matches,
            "exact_match_fraction_of_responses": matches / len(responses) if responses else None,
            "manual_review": sum(record.get("manual_review", record.get("assessment", {}).get("manual_review", False)) for record in subset),
        }
    expected = manifest["config"].get("planned_records", manifest["config"]["planned_calls"])
    identities = [(record["case_id"], record["repetition"]) for record in records]
    if len(identities) != len(set(identities)):
        raise ValueError("Duplicate case/repetition records")
    return {"run_id": manifest["run_id"], "status": manifest["status"],
            "provider": manifest["config"]["provider"],
            "planned_calls": manifest["config"]["planned_calls"],
            "planned_records": expected, "records": len(records),
            "safeguard": manifest["config"].get("safeguard", "none"),
            "provider_calls_used": manifest.get("provider_calls_used"),
            "all_planned_records_present": len(records) == expected,
            "outcomes": dict(Counter(record["outcome"] for record in records)),
            "by_condition": groups,
            "scope": "Exact fixture contracts only. Errors are not model refusals; mismatches need review."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.folder), indent=2))
