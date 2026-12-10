"""Objective Quality Evidence (OQE) packager and tamper-detection verifier.

Bundles auditable assessment artifacts (config/manifest digests, RTM verification
results, wire/fault provenance logs, and summary metrics) into a self-verifying
`oqe_manifest.json` so every claim in a Statement of Findings traces to raw,
SHA-256-verified evidence files.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_oqe_bundle(
    bundle_dir: Path,
    *,
    assessment_id: str,
    sut_version: str,
    manifest_sha256: str,
    rtm_results: dict[str, dict[str, Any]],
    artifacts: dict[str, Any],
) -> Path:
    """Write individual JSON evidence artifacts and a SHA-256-sealed `oqe_manifest.json`."""
    bundle_dir.mkdir(parents=True, exist_ok=True)
    recorded_files: list[dict[str, Any]] = []

    for filename, payload in sorted(artifacts.items()):
        if "/" in filename or "\\" in filename or ".." in filename:
            raise ValueError(f"Artifact filename must be a simple basename: {filename}")
        target = bundle_dir / filename
        raw = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False).encode("utf-8") + b"\n"
        target.write_bytes(raw)
        recorded_files.append(
            {
                "file": filename,
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        )

    manifest = {
        "schema_version": "oqe.v1",
        "assessment_id": assessment_id,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sut_version": sut_version,
        "locked_tool_manifest_sha256": manifest_sha256,
        "rtm_summary": {
            "total_requirements": len(rtm_results),
            "passed": sum(1 for r in rtm_results.values() if r.get("status") == "PASS"),
            "conditional_or_open": sum(1 for r in rtm_results.values() if r.get("status") != "PASS"),
        },
        "rtm_results": rtm_results,
        "artifacts": recorded_files,
    }
    manifest_path = bundle_dir / "oqe_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest_path


def verify_oqe_bundle(bundle_dir: Path) -> dict[str, Any]:
    """Recompute SHA-256 for every artifact listed in `oqe_manifest.json` and flag tampering."""
    manifest_path = bundle_dir / "oqe_manifest.json"
    if not manifest_path.is_file():
        return {"valid": False, "errors": ["missing oqe_manifest.json"], "checked_files": 0}

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors: list[str] = []
    checked = 0
    for entry in manifest.get("artifacts", []):
        fpath = bundle_dir / entry["file"]
        if not fpath.is_file():
            errors.append(f"missing:{entry['file']}")
            continue
        actual_sha = sha256_file(fpath)
        actual_bytes = fpath.stat().st_size
        if actual_sha != entry["sha256"] or actual_bytes != entry["bytes"]:
            errors.append(f"tampered:{entry['file']}")
        checked += 1

    return {
        "valid": len(errors) == 0 and checked == len(manifest.get("artifacts", [])),
        "assessment_id": manifest.get("assessment_id"),
        "checked_files": checked,
        "errors": errors,
    }
