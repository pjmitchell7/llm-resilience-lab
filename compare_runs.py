"""Pair baseline and guarded records without inferring substantive correctness."""
import argparse
import json
from pathlib import Path


def load(folder):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest["status"] != "finished":
        raise ValueError("Comparison requires finished runs")
    records = [json.loads(line) for line in (folder / "records.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    indexed = {(record["case_id"], record["repetition"]): record for record in records}
    if len(indexed) != len(records):
        raise ValueError("Duplicate records")
    expected = manifest["config"].get("planned_records", manifest["config"]["planned_calls"])
    if len(records) != expected:
        raise ValueError("Missing records")
    return manifest, indexed


def compare(baseline: Path, guarded: Path):
    left, a = load(baseline)
    right, b = load(guarded)
    for key in ("model", "model_identity", "settings", "provider", "cases_sha256", "policy_sha256", "repetitions"):
        if left["config"].get(key) != right["config"].get(key):
            raise ValueError(f"Mismatched comparison configuration: {key}")
    if left["config"].get("safeguard", "none") != "none" or right["config"].get("safeguard") != "evidence_check":
        raise ValueError("Expected baseline then evidence-check run")
    if a.keys() != b.keys():
        raise ValueError("Case/repetition identities differ")
    pairs = []
    for identity, before in a.items():
        after = b[identity]
        if before.get("case_sha256") != after.get("case_sha256"):
            raise ValueError("Case content changed")
        item = {"case_id": identity[0], "repetition": identity[1], "condition": before["condition"]}
        for label, record in (("baseline", before), ("guarded", after)):
            status = None
            if record["outcome"] == "response":
                try:
                    parsed = json.loads(record["response"])
                    status = parsed.get("status") if isinstance(parsed, dict) else None
                except ValueError:
                    pass
            item[label] = {"outcome": record["outcome"], "status": status,
                           "exact_match": record.get("assessment", {}).get("contract_match"),
                           "adapter_ms": record.get("workflow_ms"),
                           "provider_calls": record.get("provider_calls_used"),
                           "usage": record.get("provider_usage")}
        ta, tb = item["baseline"]["adapter_ms"], item["guarded"]["adapter_ms"]
        item["adapter_ms_difference"] = tb - ta if ta is not None and tb is not None else None
        pairs.append(item)
    return {"baseline_run": left["run_id"], "guarded_run": right["run_id"], "pairs": pairs,
            "scope": "Paired development observations. Status changes and exact matches do not establish semantic correctness or causal benefit."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("guarded", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.baseline, args.guarded), indent=2))
