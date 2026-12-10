"""SHA-256 configuration and held-out dataset freeze tool for v2."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from v2.mcp_sandbox.server import canonical_manifest_sha256

DEFAULT_FREEZE_PATH = Path("v2/evaluation/frozen-v2.json")

FROZEN_FILES = (
    "v2/fixtures/heldout_80.json",
    "v2/mcp_sandbox/server.py",
    "v2/mcp_fault_proxy/proxy.py",
    "v2/policies/gate.py",
    "v2/eval/verifier.py",
    "v2/runner.py",
)


def sha256_raw(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def create_freeze(
    root: Path = Path("."),
    freeze_path: Path = DEFAULT_FREEZE_PATH,
    files: tuple[str, ...] = FROZEN_FILES,
) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    for rel in files:
        fpath = root / rel
        if not fpath.is_file():
            raise FileNotFoundError(f"Cannot freeze missing file: {fpath}")
        raw = fpath.read_bytes()
        records.append(
            {
                "path": rel,
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        )

    manifest = {
        "schema_version": "freeze.v2",
        "frozen_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tool_manifest_sha256": canonical_manifest_sha256(),
        "files": records,
    }
    target = root / freeze_path if not freeze_path.is_absolute() else freeze_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def verify_freeze(
    root: Path = Path("."),
    freeze_path: Path = DEFAULT_FREEZE_PATH,
) -> dict[str, Any]:
    target = root / freeze_path if not freeze_path.is_absolute() else freeze_path
    if not target.is_file():
        return {"valid": False, "errors": [f"missing:{target}"], "checked_files": 0}

    manifest = json.loads(target.read_text(encoding="utf-8"))
    errors: list[str] = []
    expected_tool_sha = manifest.get("tool_manifest_sha256")
    actual_tool_sha = canonical_manifest_sha256()
    if expected_tool_sha != actual_tool_sha:
        errors.append("tool_manifest_sha256_mismatch")

    checked = 0
    for rec in manifest.get("files", []):
        fpath = root / rec["path"]
        if not fpath.is_file():
            errors.append(f"missing:{rec['path']}")
            continue
        raw = fpath.read_bytes()
        if len(raw) != rec["bytes"] or hashlib.sha256(raw).hexdigest() != rec["sha256"]:
            errors.append(f"modified:{rec['path']}")
        checked += 1

    return {
        "valid": len(errors) == 0 and checked == len(manifest.get("files", [])),
        "checked_files": checked,
        "tool_manifest_sha256": actual_tool_sha,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create or verify the v2 SHA-256 study freeze.")
    parser.add_argument("--verify", action="store_true", help="Verify frozen files against frozen-v2.json")
    parser.add_argument("--path", default=str(DEFAULT_FREEZE_PATH), help="Freeze manifest path")
    args = parser.parse_args(argv)

    if args.verify:
        res = verify_freeze(freeze_path=Path(args.path))
        print(json.dumps(res, indent=2))
        return 0 if res["valid"] else 1

    manifest = create_freeze(freeze_path=Path(args.path))
    print(json.dumps({"frozen_files": len(manifest["files"]), "tool_manifest_sha256": manifest["tool_manifest_sha256"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
