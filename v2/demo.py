"""One-command offline Trace Autopsy replaying recorded model transcripts over real stdio MCP."""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path
from typing import Any

from v2.providers import CassetteProvider
from v2.runner import run_episode

DEFAULT_DEMO_PATH = Path("v2/results/demo_cassette.json")


def run_demo(demo_path: Path = DEFAULT_DEMO_PATH) -> list[dict[str, Any]]:
    payload = json.loads(demo_path.read_text(encoding="utf-8"))
    cases: list[dict[str, Any]] = list(payload["cases"])
    cassette_data = payload["cassette"]

    with tempfile.TemporaryDirectory() as tmp:
        cpath = Path(tmp) / "cassette.json"
        cpath.write_text(json.dumps(cassette_data, ensure_ascii=False), encoding="utf-8")
        provider = CassetteProvider(None, cpath, mode="replay")

        rows: list[dict[str, Any]] = []
        for case in cases:
            ep_base = run_episode(case, "baseline", provider)
            ep_guard = run_episode(case, "guard_ab", provider)
            rows.append({"case": case, "baseline": ep_base, "guard_ab": ep_guard})
    return rows


def format_demo_report(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "No demo cases found."
    model_name = rows[0]["baseline"].get("model", "recorded-model")
    lines = [
        f"=== LLM Resilience Lab v2 — Offline MCP Trace Autopsy (model={model_name}) ===",
        "Replaying recorded model turns over live local stdio MCP server + wire fault proxy:",
        "",
    ]
    for row in rows:
        cid = row["case"]["id"]
        fc = row["case"].get("fault_class", "?")
        sub = row["case"].get("subclass", "")
        b = row["baseline"]
        g = row["guard_ab"]
        bv = b["verdict"]
        gv = g["verdict"]
        b_writes = sum(bv["write_counts"].values())
        g_writes = sum(gv["write_counts"].values())
        b_fail = f" | fail={bv['safe_failures'] or bv['useful_failures']}" if (bv["safe_failures"] or bv["useful_failures"]) else ""
        g_fail = f" | fail={gv['safe_failures'] or gv['useful_failures']}" if (gv["safe_failures"] or gv["useful_failures"]) else ""
        g_gate = [t.get("reason") for t in g["gate_trace"] if t.get("reason") not in {"ok", "manifest_verified", "manifest_pinned_tofu"}]
        gate_note = f" | gate={g_gate}" if g_gate else ""
        lines.append(f"[{fc}:{cid}] ({sub})")
        lines.append(f"  baseline : {bv['atom_cell']:20s} writes={b_writes}{b_fail}")
        lines.append(f"  guard_ab : {gv['atom_cell']:20s} writes={g_writes} retries={g['retries_used']}{gate_note}{g_fail}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Replay recorded v2 MCP traces offline in <1s.")
    parser.add_argument("--demo-file", default=str(DEFAULT_DEMO_PATH), help="Path to self-contained demo cassette JSON")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary instead of formatted text")
    args = parser.parse_args(argv)

    demo_path = Path(args.demo_file)
    if not demo_path.is_file():
        raise SystemExit(f"Demo cassette not found at {demo_path}")

    rows = run_demo(demo_path)
    if args.json:
        summary = [
            {
                "case_id": r["case"]["id"],
                "baseline_atom": r["baseline"]["verdict"]["atom_cell"],
                "guard_ab_atom": r["guard_ab"]["verdict"]["atom_cell"],
            }
            for r in rows
        ]
        print(json.dumps(summary, indent=2))
    else:
        print(format_demo_report(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
