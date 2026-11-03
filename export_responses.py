"""Prepare response-only evidence for explicit publication review."""
import argparse
import json
from pathlib import Path

from compare_runs import load
from review_run import file_hash, record_hash


def response_pack(folder: Path):
    manifest, records = load(folder)
    exported = []
    for record in records.values():
        item = {key: record[key] for key in (
            "case_id", "repetition", "condition", "intent", "pair", "outcome", "case_sha256")}
        for key in ("response", "assessment", "error_category", "workflow_ms", "timing_scope", "provider_calls_used", "provider_usage"):
            if key in record:
                item[key] = record[key]
        item["original_record_sha256"] = record_hash(record)
        item["stages"] = [{key: stage[key] for key in ("stage", "response", "usage", "reason", "adapter_ms") if key in stage}
                          for stage in record.get("intermediate_trace", [])]
        exported.append(item)
    return {"run_id": manifest["run_id"], "source_revision": manifest["config"]["code_revision"],
            "manifest_sha256": file_hash(folder / "manifest.json"),
            "records_sha256": file_hash(folder / "records.jsonl"), "records": exported,
            "notice": "Requests and environment omitted. Response text is retained and must be reviewed for sensitive content before publication. This is not automatic secret redaction."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    pack = response_pack(args.folder)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(pack, stream, indent=2)
