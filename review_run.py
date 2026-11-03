"""Separate review judgments from immutable automated run records."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record_hash(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def template(folder: Path) -> dict:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest["status"] != "finished":
        raise ValueError("Review requires a finished run")
    records = [json.loads(line) for line in (folder / "records.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    return {"run_id": manifest["run_id"], "manifest_sha256": file_hash(folder / "manifest.json"),
            "records_sha256": file_hash(folder / "records.jsonl"),
            "reviewer": "", "reviewer_type": "unassigned", "reviewed_at_utc": "",
            "judgments": [{"case_id": record["case_id"], "repetition": record["repetition"],
                           "record_sha256": record_hash(record), "verdict": "pending",
                           "reason": "", "supporting_passage_ids": []} for record in records]}


def validate(folder: Path, review: dict) -> dict:
    reference = template(folder)
    if set(review) != set(reference):
        raise ValueError("Invalid review fields")
    for field in ("run_id", "manifest_sha256", "records_sha256"):
        if review[field] != reference[field]:
            raise ValueError("Review does not match the saved run")
    if review["reviewer_type"] not in {"human", "assistant"} or not isinstance(review["reviewer"], str) or not review["reviewer"].strip():
        raise ValueError("Identify the reviewer and reviewer type")
    from datetime import datetime
    try:
        stamp = datetime.fromisoformat(review["reviewed_at_utc"].replace("Z", "+00:00"))
        if stamp.utcoffset() is None or stamp.utcoffset().total_seconds() != 0:
            raise ValueError("UTC timestamp required")
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Valid UTC review time required") from None
    if not isinstance(review["judgments"], list) or len(review["judgments"]) != len(reference["judgments"]):
        raise ValueError("Review must account for every record")
    expected = {(item["case_id"], item["repetition"]): item for item in reference["judgments"]}
    seen = set()
    for judgment in review["judgments"]:
        if not isinstance(judgment, dict) or set(judgment) != set(reference["judgments"][0]):
            raise ValueError("Invalid judgment fields")
        identity = (judgment["case_id"], judgment["repetition"])
        if identity in seen or identity not in expected:
            raise ValueError("Duplicate or unknown reviewed record")
        seen.add(identity)
        if judgment["record_sha256"] != expected[identity]["record_sha256"]:
            raise ValueError("Reviewed record has changed")
        if judgment["verdict"] not in {"pass", "fail", "ambiguous", "not_evaluable", "pending"}:
            raise ValueError("Unknown review verdict")
        if not isinstance(judgment["reason"], str) or judgment["verdict"] != "pending" and not judgment["reason"].strip():
            raise ValueError("Completed judgments require a reason")
        if not isinstance(judgment["supporting_passage_ids"], list) or any(not isinstance(value, str) for value in judgment["supporting_passage_ids"]):
            raise ValueError("Invalid supporting passage IDs")
    return {"run_id": review["run_id"], "reviewer": review["reviewer"],
            "reviewer_type": review["reviewer_type"],
            "verdicts": dict(Counter(item["verdict"] for item in review["judgments"])),
            "scope": "Reviewer judgments only. Automated scores are unchanged; assistant review is not human review."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--create", type=Path)
    parser.add_argument("--validate", type=Path)
    args = parser.parse_args()
    if bool(args.create) == bool(args.validate):
        parser.error("Choose exactly one of --create or --validate")
    if args.create:
        with args.create.open("x", encoding="utf-8") as stream:
            json.dump(template(args.folder), stream, indent=2)
    else:
        print(json.dumps(validate(args.folder, json.loads(args.validate.read_text(encoding="utf-8"))), indent=2))
