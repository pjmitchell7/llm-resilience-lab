"""Write local run records without replacing earlier runs."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import platform
from pathlib import Path
import uuid

from resilience_lab import POLICY, run
from safeguards import CHECK_POLICY


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def execute(cases: list[dict], adapter, *, model: str, repetitions: int,
            output_root: Path, code_revision: str, settings: dict,
            provider: str = "test-double", max_calls: int | None = None,
            model_identity: dict | None = None, safeguard: str = "none") -> Path:
    if type(repetitions) is not int or not 1 <= repetitions <= 100:
        raise ValueError("Repetitions must be an integer from 1 to 100")
    if not model.strip() or not code_revision.strip():
        raise ValueError("Model and code revision are required")
    if safeguard not in {"none", "evidence_check"}:
        raise ValueError("Unknown safeguard")
    planned_records = len(cases) * repetitions
    planned_calls = planned_records * (2 if safeguard == "evidence_check" else 1)
    if max_calls is None:
        max_calls = planned_calls
    if type(max_calls) is not int or max_calls < planned_calls:
        raise ValueError("Planned calls exceed the budget")
    if provider not in {"test-double", "stub", "ollama"}:
        raise ValueError("Unknown provider")
    # Explicit allowlist prevents accidental recording of credentials or endpoints.
    if set(settings) - {"temperature", "max_output_tokens", "seed"}:
        raise ValueError("Unsupported generation setting")
    config = {"model": model, "repetitions": repetitions, "settings": settings,
              "model_identity": model_identity,
              "provider": provider, "max_calls": max_calls, "planned_calls": planned_calls,
              "planned_records": planned_records, "safeguard": safeguard,
              "check_policy_sha256": digest(CHECK_POLICY) if safeguard == "evidence_check" else None,
              "code_revision": code_revision, "policy_sha256": digest(POLICY),
              "cases_sha256": digest(cases)}
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:12]
    folder = output_root / run_id
    folder.mkdir(parents=True, exist_ok=False)
    manifest = {"run_id": run_id, "config": config, "config_sha256": digest(config),
                "python": platform.python_version(), "platform": platform.platform(),
                "execution": "serial", "warmup_calls": 0,
                "assessment_scope": "Exact fixture contracts; mismatches require review",
                "status": "running"}
    def save_manifest():
        temporary = folder / "manifest.tmp"
        temporary.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        temporary.replace(folder / "manifest.json")
    save_manifest()
    try:
        with (folder / "records.jsonl").open("x", encoding="utf-8") as stream:
            for repetition in range(repetitions):
                for case in cases:
                    record = run(case, adapter)
                    record.update(repetition=repetition, condition=case["condition"], intent=case["intent"], pair=case["pair"])
                    stream.write(json.dumps(record, ensure_ascii=False) + "\n")
                    stream.flush()
        manifest["status"] = "finished"
    except BaseException:
        manifest["status"] = "interrupted"
        raise
    finally:
        manifest["provider_calls_used"] = getattr(adapter, "calls", None)
        save_manifest()
    return folder
