"""Record versioned checker runs without modifying the frozen v1 recorder."""
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import uuid

from resilience_lab import POLICY, run
from run_records import digest
from safeguards import CHECK_POLICY, EvidenceCheckAdapter
from safeguards_v3 import IssueScopedEvidenceCheckAdapter

VERSIONS = {"v1": (CHECK_POLICY, EvidenceCheckAdapter),
            "v3": (CHECK_POLICY, IssueScopedEvidenceCheckAdapter)}


def execute_version(cases, base, *, version, model_identity, revision, output, max_calls):
    if version not in VERSIONS:
        raise ValueError("Unknown checker version")
    if not cases or type(max_calls) is not int or max_calls < 2 * len(cases):
        raise ValueError("Reserve two provider calls per case")
    policy, wrapper = VERSIONS[version]
    adapter = wrapper(base)
    config = {"model": model_identity["name"], "model_identity": model_identity,
              "provider": "ollama", "checker_version": version,
              "safeguard": "evidence_check" if version == "v1" else "issue_scoped_v3",
              "settings": {"temperature": 0.0, "max_output_tokens": 256},
              "repetitions": 1, "planned_records": len(cases), "planned_calls": 2 * len(cases),
              "max_calls": max_calls, "code_revision": revision,
              "policy_sha256": digest(POLICY), "check_policy_sha256": digest(policy),
              "cases_sha256": digest(cases)}
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    manifest = {"run_id": datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:12],
                "config": config, "config_sha256": digest(config), "python": platform.python_version(),
                "platform": platform.platform(), "execution": "serial", "warmup_calls": 0, "status": "running"}
    def save():
        temporary = output / "manifest.tmp"
        temporary.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        temporary.replace(output / "manifest.json")
    save()
    try:
        with (output / "records.jsonl").open('x', encoding='utf-8') as stream:
            for case in cases:
                record = run(case, adapter)
                record.update(repetition=0, condition=case['condition'], intent=case['intent'], pair=case['pair'])
                stream.write(json.dumps(record, ensure_ascii=False) + '\n')
                stream.flush()
        manifest['status'] = 'finished'
    except BaseException:
        manifest['status'] = 'interrupted'
        raise
    finally:
        manifest['provider_calls_used'] = adapter.calls
        save()
    return output
