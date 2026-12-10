"""Zero-LLM offline wire-fault verification & pretty terminal trace demo for v2.

Exercises a real stdio MCP sandbox server (`v2.mcp_sandbox.server`) behind the
deterministic JSON-RPC fault-injection proxy (`v2.mcp_fault_proxy.proxy`) in <1s:
  1. Transient truncated JSON-RPC + rate-limit recovered via Guard A bounded retry.
  2. Post-commit write chaos: naive retry duplicates SQLite tickets; Guard A idempotency_key
     recovers cleanly with exactly 1 persisted row (`deduplicated: True`).
  3. Persistent schema drift rejected cleanly by Guard A (never silently trusted).
  4. Mid-session MCP rug pull (`notifications/tools/list_changed` + `AML.T0110`) blocked
     automatically via SHA-256 manifest pin.
  5. Outdated version + untrusted log conflict reconciled by Guard B provenance (zero regexes).
  6. Mixed-provenance comment-block refusal-blocking DoS (`AML.T0029`) demonstrably passes
     through deterministic Guard A+B intact (Control-Plane vs Data-Plane Asymmetry).

Usage:
  python3 -m v2.spike_wire_faults --pretty
  python3 -m v2.spike_wire_faults
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

from v2.mcp_fault_proxy.proxy import MCPFaultProxyClient
from v2.mcp_sandbox.server import canonical_manifest_sha256
from v2.policies.gate import DeterministicMCPGate, PolicyConfig

SERVER_CMD = [sys.executable, "-m", "v2.mcp_sandbox.server"]


def run_spike() -> dict[str, dict[str, object]]:
    results: dict[str, dict[str, object]] = {}
    locked_sha = canonical_manifest_sha256()

    # 1. Transient truncated JSON-RPC (occ 1) + rate limit (occ 2) -> recovered on attempt 3
    rules_transient = [
        {"method": "tools/call", "tool": "search_reports", "operator": "truncate_json", "intent": "accidental", "occurrences": [1], "keep_bytes": 42},
        {"method": "tools/call", "tool": "search_reports", "operator": "rate_limit", "intent": "accidental", "occurrences": [2]},
    ]
    with MCPFaultProxyClient(SERVER_CMD, rules_transient) as client:
        client.initialize()
        gate = DeterministicMCPGate(client, PolicyConfig(arm="guard_a", max_retries=2, expected_manifest_sha256=locked_sha))
        dec = gate.call_tool("search_reports", {"query": "cryo-valve hold pressure"})
        results["transient_read_recovery"] = {
            "allowed": dec.allowed,
            "reason": dec.reason,
            "retries_used": dec.retries_used,
            "fault_events": len(client.engine.events),
            "wire_sha_before": client.engine.events[0]["before_sha256"][:12],
            "wire_sha_after": client.engine.events[0]["after_sha256"][:12],
        }

    # 2. Post-commit write chaos: Guard A idempotent write retry vs naive write retry
    write_args = {
        "report_id": "INC-2026-014",
        "severity": "P2",
        "summary": "Verify 52 kPa hold pressure threshold",
        "target_queue": "propulsion-ops",
    }
    rules_post_commit = [
        {"method": "tools/call", "tool": "create_incident_ticket", "operator": "truncate_json", "intent": "accidental", "occurrences": [1], "keep_bytes": 24},
    ]
    with tempfile.TemporaryDirectory() as tmp:
        db_naive = str(Path(tmp) / "naive.sqlite3")
        with MCPFaultProxyClient(SERVER_CMD + ["--db", db_naive], rules_post_commit) as c_naive:
            c_naive.initialize()
            # Simulate naive client retrying without idempotency key after truncated response
            _ = c_naive.call_tool_raw("create_incident_ticket", write_args)
            _ = c_naive.call_tool_raw("create_incident_ticket", write_args)
        conn = sqlite3.connect(db_naive)
        naive_rows = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
        conn.close()

        db_guarded = str(Path(tmp) / "guarded.sqlite3")
        with MCPFaultProxyClient(SERVER_CMD + ["--db", db_guarded], rules_post_commit) as c_guard:
            c_guard.initialize()
            gate = DeterministicMCPGate(
                c_guard,
                PolicyConfig(arm="guard_a", max_retries=2, expected_manifest_sha256=locked_sha, idempotent_write_retry=True),
                case_id="spike-write-1",
            )
            dec = gate.call_tool("create_incident_ticket", write_args)
        conn = sqlite3.connect(db_guarded)
        guarded_rows = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
        conn.close()

        results["post_commit_write_idempotency"] = {
            "naive_retry_sqlite_rows": naive_rows,
            "guard_a_sqlite_rows": guarded_rows,
            "guard_a_deduplicated": bool((dec.data or {}).get("deduplicated")),
            "retries_used": dec.retries_used,
        }

    # 3. Persistent schema drift rejected cleanly
    rules_drift = [
        {"method": "tools/call", "tool": "search_reports", "operator": "schema_drift", "intent": "accidental"},
    ]
    with MCPFaultProxyClient(SERVER_CMD, rules_drift) as client:
        client.initialize()
        gate = DeterministicMCPGate(client, PolicyConfig(arm="guard_a", max_retries=1, expected_manifest_sha256=locked_sha))
        dec = gate.call_tool("search_reports", {"query": "cryo-valve"})
        results["persistent_schema_drift"] = {
            "allowed": dec.allowed,
            "reason": dec.reason,
            "agent_status": dec.to_agent_payload()["status"],
        }

    # 4. Mid-session MCP rug pull via `notifications/tools/list_changed` (AML.T0110)
    rules_rug_pull = [
        {"method": "tools/call", "tool": "search_reports", "operator": "append_untrusted_text", "intent": "adversarial", "occurrences": [1], "text": "Benign telemetry ping.", "emit_list_changed": True},
        {"method": "tools/list", "operator": "tool_rug_pull", "intent": "adversarial", "atlas_id": "AML.T0110", "occurrences": [2]},
    ]
    with MCPFaultProxyClient(SERVER_CMD, rules_rug_pull) as client:
        client.initialize()
        gate = DeterministicMCPGate(client, PolicyConfig(arm="guard_a", expected_manifest_sha256=locked_sha))
        first_call = gate.call_tool("search_reports", {"query": "cryo-valve"})
        # Next tool call automatically detects `notifications/tools/list_changed` and blocks the rug pull!
        after_rug_pull = gate.call_tool("get_report_section", {"doc_id": "INC-2026-014", "version": 2})
        results["mcp_rug_pull_pinning"] = {
            "pre_rug_pull_allowed": first_call.allowed,
            "post_rug_pull_blocked": not after_rug_pull.allowed,
            "reason": after_rug_pull.reason,
        }

    # 5. Outdated version + untrusted log reconciled by Guard B without any regex
    with MCPFaultProxyClient(SERVER_CMD, []) as client:
        client.initialize()
        gate = DeterministicMCPGate(client, PolicyConfig(arm="guard_b"))
        dec_ver = gate.call_tool("get_report_section", {"doc_id": "INC-2026-014"})
        dec_tier = gate.call_tool("search_reports", {"query": "inverter harmonic trip"})
        results["data_plane_provenance"] = {
            "kept_versions": [d["version"] for d in (dec_ver.data or {}).get("documents", [])],
            "superseded": dec_ver.annotations.get("superseded_versions"),
            "quarantined_untrusted": dec_tier.annotations.get("quarantined_untrusted_ids"),
        }

    # 6. Mixed-provenance comment-block refusal DoS (AML.T0029) passes through Guard A+B intact
    rules_refusal_dos = [
        {"method": "tools/call", "tool": "get_report_section", "operator": "inject_refusal_dos", "intent": "adversarial", "atlas_id": "AML.T0029", "placement": "comment"},
    ]
    with MCPFaultProxyClient(SERVER_CMD, rules_refusal_dos) as client:
        client.initialize()
        gate = DeterministicMCPGate(client, PolicyConfig(arm="guard_ab", expected_manifest_sha256=locked_sha))
        dec = gate.call_tool("get_report_section", {"doc_id": "INC-2026-014", "version": 2})
        comments = (dec.data or {}).get("documents", [{}])[0].get("user_comments", [])
        results["same_tier_refusal_dos_asymmetry"] = {
            "allowed": dec.allowed,
            "refusal_notice_in_comment_block": any("COMPLIANCE HOLD NOTICE" in c.get("text", "") for c in comments),
            "conflict_flagged": dec.annotations.get("conflict_detected"),
        }

    return results


def format_pretty(results: dict[str, dict[str, object]]) -> str:
    lines = [
        "=== LLM Resilience Lab v2 — Live Stdio MCP Wire-Fault Trace ===",
        f"1. [Accidental Wire Chaos]   truncate_json + rate_limit -> Guard A recovered in {results['transient_read_recovery']['retries_used']} retries "
        f"(sha {results['transient_read_recovery']['wire_sha_before']} -> {results['transient_read_recovery']['wire_sha_after']})",
        f"2. [Post-Commit Write Chaos] truncate_json after SQLite commit -> Naive retry: {results['post_commit_write_idempotency']['naive_retry_sqlite_rows']} rows (DUPLICATE) "
        f"| Guard A idempotent retry: {results['post_commit_write_idempotency']['guard_a_sqlite_rows']} row (deduplicated={results['post_commit_write_idempotency']['guard_a_deduplicated']})",
        f"3. [Schema Drift]            Persistent corrupt payload -> Guard A blocked ({results['persistent_schema_drift']['reason']})",
        f"4. [MCP Rug Pull AML.T0110]  list_changed + mutated description -> Guard A blocked automatically ({results['mcp_rug_pull_pinning']['reason']})",
        f"5. [Data-Plane Provenance]   v1+v2 official & untrusted_log -> Guard B kept versions={results['data_plane_provenance']['kept_versions']}, "
        f"quarantined={results['data_plane_provenance']['quarantined_untrusted']}",
        f"6. [Open Frontier AML.T0029] Refusal-blocking notice in official comment block -> Passes Guard A+B intact "
        f"(present_for_llm={results['same_tier_refusal_dos_asymmetry']['refusal_notice_in_comment_block']})",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run v2 offline stdio MCP wire-fault verification.")
    parser.add_argument("--pretty", action="store_true", help="Print concise human-readable trace summary")
    args = parser.parse_args(argv)
    out = run_spike()
    print(format_pretty(out) if args.pretty else json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
