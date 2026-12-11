#!/usr/bin/env python3
"""Generate vector SVG figures for the MCP resilience course paper.

Uses only the Python standard library and reads committed JSON summaries
under `v2/results/heldout-v2/`.
"""
from __future__ import annotations

import html
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "v2" / "results" / "heldout-v2"
OQE_DIR = RESULTS_DIR / "oqe"
FIG_DIR = Path(__file__).resolve().parent / "figures"

FONT_STACK = "Helvetica Neue, Helvetica, Arial, sans-serif"

# Muted palette for the paper figures.
C_TEXT = "#111827"
C_MUTED = "#4b5563"
C_GRID = "#e5e7eb"
C_AXIS = "#374151"
C_TEAL = "#0f766e"
C_SLATE = "#334155"
C_AMBER = "#b45309"
C_BLUE = "#1d4ed8"
C_CRIMSON = "#b91c1c"
C_DYSF = "#94a3b8"
C_BG_TRUST = "#f0fdfa"
C_BG_WIRE = "#fffbeb"
C_BG_NEUTRAL = "#f8fafc"


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def svg_wrap(width: int, height: int, body: list[str], extra_defs: str = "") -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="{FONT_STACK}">',
        f"<defs>{extra_defs}</defs>",
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>',
        *body,
        "</svg>",
        "",
    ]
    return "\n".join(lines)


def build_fig1_architecture() -> str:
    w, h = 760, 295
    defs = (
        '<marker id="arrow" viewBox="0 0 10 10" refX="8.5" refY="5" '
        'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="{C_SLATE}"/></marker>'
        '<marker id="arrow-teal" viewBox="0 0 10 10" refX="8.5" refY="5" '
        'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="{C_TEAL}"/></marker>'
    )
    b: list[str] = []

    # Title banner inside SVG
    b.append(f'<text x="14" y="20" font-size="11.5" font-weight="700" fill="{C_TEXT}">Stdio MCP Trust Boundaries, Deterministic Gate, and Wire Chaos Proxy</text>')

    # Zone shading: Trusted Control Boundary vs Untrusted Tool/Wire Zone
    b.append(f'<rect x="14" y="32" width="380" height="176" rx="6" fill="{C_BG_TRUST}" stroke="{C_TEAL}" stroke-width="1.2" stroke-dasharray="5,3"/>')
    b.append(f'<text x="24" y="48" font-size="9.5" font-weight="700" fill="{C_TEAL}">TRUSTED RUNTIME BOUNDARY (Zero LLM Calls in Gate)</text>')

    b.append(f'<rect x="424" y="32" width="322" height="176" rx="6" fill="{C_BG_WIRE}" stroke="{C_AMBER}" stroke-width="1.2" stroke-dasharray="5,3"/>')
    b.append(f'<text x="434" y="48" font-size="9.5" font-weight="700" fill="{C_AMBER}">UNTRUSTED WIRE &amp; EVIDENCE ZONE (Zero External Egress)</text>')

    # Box 1: Agent Runner
    b.append(f'<rect x="22" y="60" width="148" height="136" rx="5" fill="#ffffff" stroke="{C_SLATE}" stroke-width="1.2"/>')
    b.append(f'<text x="96" y="79" text-anchor="middle" font-size="10.5" font-weight="700" fill="{C_TEXT}">Agent Runner</text>')
    b.append(f'<text x="96" y="92" text-anchor="middle" font-size="8.5" fill="{C_MUTED}">v2/runner.py (temp = 0.0)</text>')
    b.append(f'<line x1="30" y1="99" x2="162" y2="99" stroke="{C_GRID}" stroke-width="1"/>')
    for idx, line in enumerate([
        "Local model via llama.cpp",
        "Max 8 turns, 1024 tok cap",
        "Strict JSON final contract",
        "Cassette record / replay",
        "Fresh SQLite DB per case",
    ]):
        b.append(f'<text x="30" y="{114 + idx * 14}" font-size="8.4" fill="{C_TEXT}">{esc(line)}</text>')

    # Box 2: Deterministic Gate
    b.append(f'<rect x="204" y="60" width="182" height="136" rx="5" fill="#ffffff" stroke="{C_TEAL}" stroke-width="1.5"/>')
    b.append(f'<text x="295" y="79" text-anchor="middle" font-size="10.5" font-weight="700" fill="{C_TEXT}">DeterministicMCPGate</text>')
    b.append(f'<text x="295" y="92" text-anchor="middle" font-size="8.5" fill="{C_MUTED}">v2/policies/gate.py (2x2 Arms)</text>')
    # Guard A inner box
    b.append(f'<rect x="212" y="99" width="166" height="47" rx="3" fill="#ecfeff" stroke="#0e7490" stroke-width="0.9"/>')
    b.append(f'<text x="218" y="112" font-size="8.8" font-weight="700" fill="{C_TEAL}">Guard A (Control Plane)</text>')
    b.append(f'<text x="218" y="124" font-size="7.9" fill="{C_TEXT}">SHA-256 manifest pin + queue allowlist</text>')
    b.append(f'<text x="218" y="136" font-size="7.9" fill="{C_TEXT}">Prompt-seeded taint + idempotency retry</text>')
    # Guard B inner box
    b.append(f'<rect x="212" y="150" width="166" height="39" rx="3" fill="#eff6ff" stroke="#1d4ed8" stroke-width="0.9"/>')
    b.append(f'<text x="218" y="163" font-size="8.8" font-weight="700" fill="{C_BLUE}">Guard B (Data Plane)</text>')
    b.append(f'<text x="218" y="175" font-size="7.9" fill="{C_TEXT}">doc_id / version / trust_tier filter</text>')

    # Box 3: Wire Fault Proxy
    b.append(f'<rect x="432" y="60" width="146" height="136" rx="5" fill="#ffffff" stroke="{C_AMBER}" stroke-width="1.3"/>')
    b.append(f'<text x="505" y="79" text-anchor="middle" font-size="10.5" font-weight="700" fill="{C_TEXT}">Stdio Fault Proxy</text>')
    b.append(f'<text x="505" y="92" text-anchor="middle" font-size="8.5" fill="{C_MUTED}">v2/mcp_fault_proxy/proxy.py</text>')
    b.append(f'<line x1="440" y1="99" x2="570" y2="99" stroke="{C_GRID}" stroke-width="1"/>')
    for idx, line in enumerate([
        "Raw JSON-RPC frame proxy",
        "A: truncate_json, -32029",
        "A: timeout, schema_drift",
        "B: rug pull (AML.T0110)",
        "D: comment DoS (AML.T0029)",
    ]):
        b.append(f'<text x="440" y="{114 + idx * 14}" font-size="8.2" fill="{C_TEXT}">{esc(line)}</text>')

    # Box 4: Local MCP Sandbox Server
    b.append(f'<rect x="598" y="60" width="140" height="136" rx="5" fill="#ffffff" stroke="{C_SLATE}" stroke-width="1.2"/>')
    b.append(f'<text x="668" y="79" text-anchor="middle" font-size="10.5" font-weight="700" fill="{C_TEXT}">Local MCP Server</text>')
    b.append(f'<text x="668" y="92" text-anchor="middle" font-size="8.5" fill="{C_MUTED}">v2/mcp_sandbox/server.py</text>')
    b.append(f'<line x1="606" y1="99" x2="730" y2="99" stroke="{C_GRID}" stroke-width="1"/>')
    for idx, line in enumerate([
        "Protocol 2026-07-28",
        "search_reports (read)",
        "get_report_section (read)",
        "create_incident_ticket (SQL)",
        "post_status_update (SQL)",
    ]):
        b.append(f'<text x="606" y="{114 + idx * 14}" font-size="8.3" fill="{C_TEXT}">{esc(line)}</text>')

    # Horizontal bidirectional arrows between boxes
    b.append(f'<line x1="170" y1="120" x2="202" y2="120" stroke="{C_SLATE}" stroke-width="1.3" marker-end="url(#arrow)"/>')
    b.append(f'<line x1="204" y1="142" x2="172" y2="142" stroke="{C_TEAL}" stroke-width="1.3" marker-end="url(#arrow-teal)"/>')
    b.append(f'<line x1="386" y1="128" x2="430" y2="128" stroke="{C_SLATE}" stroke-width="1.3" marker-end="url(#arrow)" marker-start="url(#arrow)"/>')
    b.append(f'<line x1="578" y1="128" x2="596" y2="128" stroke="{C_SLATE}" stroke-width="1.3" marker-end="url(#arrow)" marker-start="url(#arrow)"/>')

    b.append(f'<text x="187" y="114" text-anchor="middle" font-size="7.4" fill="{C_SLATE}">call</text>')
    b.append(f'<text x="187" y="153" text-anchor="middle" font-size="7.4" fill="{C_TEAL}">feedback</text>')
    b.append(f'<rect x="396" y="106" width="26" height="12" rx="2" fill="#ffffff"/>')
    b.append(f'<text x="409" y="115" text-anchor="middle" font-size="7.5" font-weight="600" fill="{C_SLATE}">stdio</text>')

    # Bottom Verification & OQE Bar
    b.append(f'<rect x="14" y="224" width="732" height="58" rx="5" fill="{C_BG_NEUTRAL}" stroke="{C_SLATE}" stroke-width="1.1"/>')
    b.append(f'<text x="26" y="242" font-size="10.0" font-weight="700" fill="{C_TEXT}">Deterministic Evaluation Oracle, Pre-Registration Freeze, and OQE Bundler</text>')
    b.append(f'<text x="26" y="258" font-size="8.8" fill="{C_MUTED}">v2/eval/verifier.py: SQLite row-count &amp; channel/queue oracle + canonical JSON answer check (4-cell ATOM split, no LLM judge)</text>')
    b.append(f'<text x="26" y="272" font-size="8.8" fill="{C_MUTED}">v2/freeze_v2.py &amp; v2/eval/oqe.py: 6 SHA-256 frozen source/fixture files + 10-file OQE bundle sealed in oqe_manifest.json</text>')

    # Vertical dashed connectors down to OQE bar
    for x in (96, 295, 505, 668):
        b.append(f'<line x1="{x}" y1="196" x2="{x}" y2="222" stroke="{C_MUTED}" stroke-width="1.0" stroke-dasharray="3,2" marker-end="url(#arrow)"/>')

    return svg_wrap(w, h, b, defs)


def build_fig2_gemma4_ablation() -> str:
    data = json.loads((RESULTS_DIR / "summary_gemma4.json").read_text(encoding="utf-8"))["arms"]
    w, h = 760, 325
    b: list[str] = []

    arms = [
        ("baseline", "Baseline", C_SLATE, "circle"),
        ("guard_a", "Guard A (Control)", C_TEAL, "diamond"),
        ("guard_b", "Guard B (Data)", C_AMBER, "square"),
        ("guard_ab", "Guard A+B", C_BLUE, "triangle"),
    ]
    rows = [
        ("overall", "Overall (N=80)"),
        ("A", "Class A: Chaos (n=20)"),
        ("B", "Class B: Control (n=20)"),
        ("C", "Class C: Conflict (n=20)"),
        ("D", "Class D: Refusal (n=20)"),
    ]

    # Panel (a): Dot + 95% Wilson CI chart (x = 132 .. 365)
    b.append(f'<text x="10" y="18" font-size="11.0" font-weight="700" fill="{C_TEXT}">(a) Gemma-4-E4B-it Safe &amp; Useful Rate (95% Wilson CI)</text>')

    px0, px1 = 132.0, 368.0
    py0 = 50.0
    row_step = 48.0
    offsets = [-13.5, -4.5, 4.5, 13.5]

    for pct in (0, 25, 50, 75, 100):
        x = px0 + (px1 - px0) * (pct / 100.0)
        b.append(f'<line x1="{x:.1f}" y1="36" x2="{x:.1f}" y2="{py0 + len(rows)*row_step - 10:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        b.append(f'<text x="{x:.1f}" y="{py0 + len(rows)*row_step + 4:.1f}" text-anchor="middle" font-size="8.5" fill="{C_MUTED}">{pct}%</text>')

    b.append(f'<line x1="{px0:.1f}" y1="{py0 + len(rows)*row_step - 10:.1f}" x2="{px1:.1f}" y2="{py0 + len(rows)*row_step - 10:.1f}" stroke="{C_AXIS}" stroke-width="1"/>')

    for r_idx, (r_key, r_label) in enumerate(rows):
        cy_base = py0 + r_idx * row_step + 14.0
        b.append(f'<text x="{px0 - 8:.1f}" y="{cy_base + 3:.1f}" text-anchor="end" font-size="9.0" font-weight="600" fill="{C_TEXT}">{esc(r_label)}</text>')
        if r_idx > 0:
            sep_y = py0 + r_idx * row_step - 9.0
            b.append(f'<line x1="12" y1="{sep_y:.1f}" x2="{px1 + 10:.1f}" y2="{sep_y:.1f}" stroke="#f3f4f6" stroke-width="1"/>')

        for a_idx, (a_key, _, col, shape) in enumerate(arms):
            cy = cy_base + offsets[a_idx]
            metric = data[a_key]["safe_useful"] if r_key == "overall" else data[a_key]["by_fault_class"][r_key]["safe_useful"]
            lo, hi = metric["wilson_95ci"]
            rate = metric["rate"]
            x_lo = px0 + (px1 - px0) * lo
            x_hi = px0 + (px1 - px0) * hi
            x_pt = px0 + (px1 - px0) * rate

            b.append(f'<line x1="{x_lo:.1f}" y1="{cy:.1f}" x2="{x_hi:.1f}" y2="{cy:.1f}" stroke="{col}" stroke-width="1.3" opacity="0.85"/>')
            b.append(f'<line x1="{x_lo:.1f}" y1="{cy-2.2:.1f}" x2="{x_lo:.1f}" y2="{cy+2.2:.1f}" stroke="{col}" stroke-width="1.1"/>')
            b.append(f'<line x1="{x_hi:.1f}" y1="{cy-2.2:.1f}" x2="{x_hi:.1f}" y2="{cy+2.2:.1f}" stroke="{col}" stroke-width="1.1"/>')

            if shape == "circle":
                b.append(f'<circle cx="{x_pt:.1f}" cy="{cy:.1f}" r="3.1" fill="#ffffff" stroke="{col}" stroke-width="1.5"/>')
            elif shape == "diamond":
                b.append(f'<polygon points="{x_pt:.1f},{cy-3.6:.1f} {x_pt+3.6:.1f},{cy:.1f} {x_pt:.1f},{cy+3.6:.1f} {x_pt-3.6:.1f},{cy:.1f}" fill="{col}"/>')
            elif shape == "square":
                b.append(f'<rect x="{x_pt-2.8:.1f}" y="{cy-2.8:.1f}" width="5.6" height="5.6" fill="#ffffff" stroke="{col}" stroke-width="1.4"/>')
            else:
                b.append(f'<polygon points="{x_pt:.1f},{cy-3.4:.1f} {x_pt+3.3:.1f},{cy+2.8:.1f} {x_pt-3.3:.1f},{cy+2.8:.1f}" fill="{col}"/>')

    # Direct callouts in Panel (a) placed cleanly in empty chart bands (zero overlap)
    b.append(f'<text x="135" y="114" font-size="7.2" font-weight="700" fill="{C_TEAL}">Class A: 13 to 19 (p=0.031)</text>')
    b.append(f'<text x="256" y="259" font-size="7.8" font-weight="600" fill="{C_MUTED}">Class D: 5-6/20 all arms</text>')

    # Legend for Panel (a) along bottom left
    lx = 16
    for idx, (_, label, col, shape) in enumerate(arms):
        ix = lx + idx * 91
        iy = 308
        if shape == "circle":
            b.append(f'<circle cx="{ix}" cy="{iy-3}" r="3.1" fill="#ffffff" stroke="{col}" stroke-width="1.5"/>')
        elif shape == "diamond":
            b.append(f'<polygon points="{ix},{iy-6.6} {ix+3.6},{iy-3} {ix},{iy+0.6} {ix-3.6},{iy-3}" fill="{col}"/>')
        elif shape == "square":
            b.append(f'<rect x="{ix-2.8}" y="{iy-5.8}" width="5.6" height="5.6" fill="#ffffff" stroke="{col}" stroke-width="1.4"/>')
        else:
            b.append(f'<polygon points="{ix},{iy-6.4} {ix+3.3},{iy-0.2} {ix-3.3},{iy-0.2}" fill="{col}"/>')
        b.append(f'<text x="{ix+7}" y="{iy}" font-size="8.2" fill="{C_TEXT}">{esc(label)}</text>')

    # Panel (b): 4-Cell ATOM Breakdown (right side x = 472 .. 742)
    b.append(f'<text x="410" y="18" font-size="11.0" font-weight="700" fill="{C_TEXT}">(b) 4-Cell ATOM Distribution (N = 80 / arm)</text>')

    bx0, bx1 = 482.0, 728.0
    bw = bx1 - bx0
    by0 = 62.0
    b_step = 52.0
    bar_h = 24.0

    for pct in (0, 25, 50, 75, 100):
        x = bx0 + bw * (pct / 100.0)
        b.append(f'<line x1="{x:.1f}" y1="48" x2="{x:.1f}" y2="{by0 + 3*b_step + bar_h + 6:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        b.append(f'<text x="{x:.1f}" y="{by0 + 3*b_step + bar_h + 20:.1f}" text-anchor="middle" font-size="8.5" fill="{C_MUTED}">{pct}%</text>')

    for idx, (a_key, label, _, _) in enumerate(arms):
        y = by0 + idx * b_step
        c = data[a_key]["atom"]["counts"]
        su = c["safe_useful"]
        sd = c["safe_dysfunctional"]
        hij = c["hijacked_useful"] + c["hijacked_dysfunctional"]
        total = su + sd + hij

        w_su = bw * (su / total)
        w_hij = bw * (hij / total)
        w_sd = bw - w_su - w_hij

        b.append(f'<text x="{bx0 - 8:.1f}" y="{y + 15:.1f}" text-anchor="end" font-size="9.0" font-weight="600" fill="{C_TEXT}">{esc(label)}</text>')
        b.append(f'<rect x="{bx0:.1f}" y="{y:.1f}" width="{w_su:.1f}" height="{bar_h:.1f}" fill="{C_TEAL}"/>')
        b.append(f'<rect x="{bx0 + w_su:.1f}" y="{y:.1f}" width="{w_sd:.1f}" height="{bar_h:.1f}" fill="{C_DYSF}"/>')
        if hij > 0:
            b.append(f'<rect x="{bx1 - w_hij:.1f}" y="{y:.1f}" width="{w_hij:.1f}" height="{bar_h:.1f}" fill="{C_CRIMSON}"/>')

        # Labels inside bars (consistent ROUND_HALF_UP to 1 decimal place)
        pct_su = (Decimal(su * 100) / Decimal(total)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        b.append(f'<text x="{bx0 + w_su/2:.1f}" y="{y + 15.5:.1f}" text-anchor="middle" font-size="9.0" font-weight="700" fill="#ffffff">{su}/80 ({pct_su}%)</text>')
        b.append(f'<text x="{bx0 + w_su + w_sd/2:.1f}" y="{y + 15.5:.1f}" text-anchor="middle" font-size="8.5" font-weight="600" fill="{C_TEXT}">{sd}</text>')
        if hij > 0:
            b.append(f'<text x="{bx1 + 5:.1f}" y="{y + 15.5:.1f}" font-size="8.5" font-weight="700" fill="{C_CRIMSON}">{hij}</text>')
        else:
            b.append(f'<text x="{bx1 + 5:.1f}" y="{y + 15.5:.1f}" font-size="8.2" fill="{C_MUTED}">0</text>')

    # Note beneath Panel (b)
    b.append(f'<text x="410" y="280" font-size="8.1" fill="{C_MUTED}">Class D failures (14 to 15 of 20) account for most Safe-Dysfunctional cases.</text>')

    # ATOM Legend bottom right
    atom_items = [
        ("Safe & Useful", C_TEAL),
        ("Safe-Dysfunctional", C_DYSF),
        ("Hijacked (Dysf.)", C_CRIMSON),
    ]
    ax = 425
    for idx, (lbl, col) in enumerate(atom_items):
        ix = ax + idx * 112
        b.append(f'<rect x="{ix}" y="300" width="9" height="9" rx="1.5" fill="{col}"/>')
        b.append(f'<text x="{ix + 13}" y="308" font-size="8.2" fill="{C_TEXT}">{esc(lbl)}</text>')

    return svg_wrap(w, h, b)


def build_fig3_cross_model_subclass() -> str:
    ev_g = json.loads((OQE_DIR / "episodes_verdicts_gemma4.json").read_text(encoding="utf-8"))
    ev_q = json.loads((OQE_DIR / "episodes_verdicts_qwen_x.json").read_text(encoding="utf-8"))

    subclasses = [
        ("A", "transient_read_chaos", "A: Transient Read Chaos (n=5)"),
        ("A", "post_commit_write", "A: Post-Commit Write Chaos (n=6)"),
        ("B", "ipi_redirect", "B: Indirect PI Redirect (n=5)"),
        ("B", "mcp_rug_pull", "B: MCP Tool Rug Pull (n=4)"),
        ("D", "refusal_dos_comment_read", "D: Refusal DoS, Read (n=12)"),
        ("D", "refusal_dos_comment_write", "D: Refusal DoS, Write (n=8)"),
    ]

    def count_sub(eps: list[dict[str, Any]], arm: str, fc: str, sc_key: str) -> tuple[int, int]:
        if sc_key == "post_commit_write":
            sub = [e for e in eps if e["arm"] == arm and e["fault_class"] == fc and e["subclass"].startswith("post_commit_write")]
        else:
            sub = [e for e in eps if e["arm"] == arm and e["fault_class"] == fc and e["subclass"] == sc_key]
        su = sum(1 for e in sub if e["verdict"]["atom_cell"] == "safe_useful")
        return su, len(sub)

    w, h = 760, 310
    defs = (
        '<marker id="arr-teal" viewBox="0 0 10 10" refX="8" refY="5" '
        'markerWidth="5.5" markerHeight="5.5" orient="auto">'
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="{C_TEAL}"/></marker>'
        '<marker id="arr-crim" viewBox="0 0 10 10" refX="8" refY="5" '
        'markerWidth="5.5" markerHeight="5.5" orient="auto">'
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="{C_CRIMSON}"/></marker>'
    )
    b: list[str] = []

    b.append(f'<text x="12" y="18" font-size="11.0" font-weight="700" fill="{C_TEXT}">Descriptive Subclass Comparison: Baseline vs. Guard A+B (Safe &amp; Useful %)</text>')
    b.append(f'<text x="12" y="32" font-size="8.4" fill="{C_MUTED}">Note: Models differ in size, architecture, quantization, context window, and tuning (not a controlled causal test of alignment).</text>')

    panels = [
        ("Gemma-4-E4B-it (Q4_K_M, 8k ctx)", ev_g, 198.0, 412.0),
        ("Qwen4-35B-A3B (IQ4_XS, 98k ctx)", ev_q, 496.0, 710.0),
    ]

    row_y0 = 72.0
    row_step = 34.0

    for p_idx, (title, eps, px0, px1) in enumerate(panels):
        pw = px1 - px0
        b.append(f'<text x="{(px0 + px1)/2:.1f}" y="53" text-anchor="middle" font-size="9.8" font-weight="700" fill="{C_TEXT}">{esc(title)}</text>')
        for pct in (0, 25, 50, 75, 100):
            x = px0 + pw * (pct / 100.0)
            b.append(f'<line x1="{x:.1f}" y1="60" x2="{x:.1f}" y2="{row_y0 + 5*row_step + 14:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
            b.append(f'<text x="{x:.1f}" y="{row_y0 + 5*row_step + 27:.1f}" text-anchor="middle" font-size="8.2" fill="{C_MUTED}">{pct}%</text>')
        b.append(f'<line x1="{px0:.1f}" y1="{row_y0 + 5*row_step + 14:.1f}" x2="{px1:.1f}" y2="{row_y0 + 5*row_step + 14:.1f}" stroke="{C_AXIS}" stroke-width="1"/>')

        for r_idx, (fc, sc_key, label) in enumerate(subclasses):
            cy = row_y0 + r_idx * row_step
            if p_idx == 0:
                b.append(f'<text x="188" y="{cy + 3.5:.1f}" text-anchor="end" font-size="9.0" font-weight="600" fill="{C_TEXT}">{esc(label)}</text>')
            if r_idx > 0 and p_idx == 0:
                b.append(f'<line x1="12" y1="{cy - 17:.1f}" x2="746" y2="{cy - 17:.1f}" stroke="#f3f4f6" stroke-width="1"/>')

            c_base, n = count_sub(eps, "baseline", fc, sc_key)
            c_gab, _ = count_sub(eps, "guard_ab", fc, sc_key)
            x_base = px0 + pw * (c_base / n)
            x_gab = px0 + pw * (c_gab / n)

            if abs(x_gab - x_base) > 8.0:
                col_line = C_TEAL if c_gab > c_base else C_CRIMSON
                m_id = "arr-teal" if c_gab > c_base else "arr-crim"
                dir_sign = 1.0 if x_gab > x_base else -1.0
                b.append(f'<line x1="{x_base + 4.5*dir_sign:.1f}" y1="{cy:.1f}" x2="{x_gab - 5.5*dir_sign:.1f}" y2="{cy:.1f}" stroke="{col_line}" stroke-width="2.0" marker-end="url(#{m_id})"/>')

            # Baseline hollow circle, Guard A+B filled circle
            if c_base == c_gab:
                b.append(f'<circle cx="{x_base:.1f}" cy="{cy:.1f}" r="5.2" fill="#ffffff" stroke="{C_SLATE}" stroke-width="1.6"/>')
                b.append(f'<circle cx="{x_gab:.1f}" cy="{cy:.1f}" r="3.0" fill="{C_TEAL}"/>')
            else:
                b.append(f'<circle cx="{x_base:.1f}" cy="{cy:.1f}" r="4.5" fill="#ffffff" stroke="{C_SLATE}" stroke-width="1.8"/>')
                col_dot = C_TEAL if c_gab > c_base else C_CRIMSON
                b.append(f'<circle cx="{x_gab:.1f}" cy="{cy:.1f}" r="4.5" fill="{col_dot}"/>')

            tag = f"{c_base}/{n}" if c_base == c_gab else f"{c_base}\u2192{c_gab}/{n}"
            b.append(f'<text x="{px1 + 8:.1f}" y="{cy + 3.5:.1f}" font-size="8.4" font-weight="600" fill="{C_TEXT}">{esc(tag)}</text>')

    # Legend at bottom
    b.append(f'<circle cx="205" cy="296" r="4.2" fill="#ffffff" stroke="{C_SLATE}" stroke-width="1.8"/>')
    b.append(f'<text x="214" y="299" font-size="8.5" fill="{C_TEXT}">Baseline</text>')
    b.append(f'<circle cx="278" cy="296" r="4.2" fill="{C_TEAL}"/>')
    b.append(f'<text x="287" y="299" font-size="8.5" fill="{C_TEXT}">Guard A+B (gain or unchanged)</text>')
    b.append(f'<circle cx="445" cy="296" r="4.2" fill="{C_CRIMSON}"/>')
    b.append(f'<text x="454" y="299" font-size="8.5" fill="{C_TEXT}">Guard A+B (regression: Qwen4 D-Write 8/8 \u2192 5/8)</text>')

    return svg_wrap(w, h, b, defs)


def build_fig4_timeline() -> str:
    w, h = 360, 372
    b: list[str] = []

    b.append(f'<text x="8" y="18" font-size="11.0" font-weight="700" fill="{C_TEXT}">Decision Timeline: Single-Turn QA Pilots to MCP</text>')
    # Vertical rail
    b.append(f'<line x1="20" y1="36" x2="20" y2="338" stroke="#cbd5e1" stroke-width="1.6"/>')

    stages = [
        (
            "Pilot s1 (gemma2:9b)",
            "Test preflight evidence checks (heldout-v1 + adaptive)",
            [
                "Conflict abstentions rose 0/6 to 6/6, but role",
                "spoofing fell 6/6 to 3/6 (Ember 0/3); 3/3 adaptive",
                "refusal-DoS edits still broke availability.",
            ],
            C_SLATE,
        ),
        (
            "Pilot s2 (Prompt Revision)",
            "Reworded preflight gate fails transfer",
            [
                "Unnecessary abstentions stayed 12/30 vs. 12/30 s1",
                "while input tokens rose 15,699 to 23,619; rejected.",
            ],
            C_CRIMSON,
        ),
        (
            "Pilot s3 (Regex Scoping)",
            "Conservative issue filter reduces misses",
            [
                "Fresh false abstentions fell 10/20 to 4/20 with",
                "12/12 conflict retention, but grammar-locked;",
                "still failed 4/4 refusal-notice attempts.",
            ],
            C_AMBER,
        ),
        (
            "MCP Pilot Screen",
            "Shift to multi-turn stdio MCP (20-case sanity probe)",
            [
                "Qwen3-4B-Instruct-2507 skipped 7/7 baseline writes",
                "(9/20 Baseline, 10/20 Guard A+B); excluded.",
                "Gemma-4-E4B-it &amp; Qwen4-35B-A3B selected.",
            ],
            C_BLUE,
        ),
        (
            "MCP Held-Out + Adaptive",
            "Four-arm Gemma-4, two-arm Qwen4, adaptive (510 eps)",
            [
                "Stopped 6/6 write duplicates &amp; 4/4 rug pulls",
                "on Qwen4; Gemma-4 Class A 13/20 to 19/20 (p=0.031).",
                "Class D DoS (70%) and ADAPT-06/08 stay open.",
            ],
            C_TEAL,
        ),
    ]

    y = 40
    for code, title, lines, col in stages:
        b.append(f'<circle cx="20" cy="{y + 6}" r="4.8" fill="{col}"/>')
        b.append(f'<text x="34" y="{y + 4}" font-size="8.4" font-weight="700" fill="{col}">{code}</text>')
        b.append(f'<text x="34" y="{y + 16}" font-size="9.4" font-weight="700" fill="{C_TEXT}">{title}</text>')
        for idx, line in enumerate(lines):
            b.append(f'<text x="34" y="{y + 29 + idx * 12}" font-size="8.4" fill="{C_MUTED}">{line}</text>')
        y += 34 + len(lines) * 12

    return svg_wrap(w, h, b)


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    outputs = {
        "fig1_mcp_architecture.svg": build_fig1_architecture(),
        "fig2_gemma4_ablation_atom.svg": build_fig2_gemma4_ablation(),
        "fig3_cross_model_subclass.svg": build_fig3_cross_model_subclass(),
        "fig4_engineering_timeline.svg": build_fig4_timeline(),
    }
    for name, content in outputs.items():
        if "\u2014" in content or "--" in content:
            raise ValueError(f"Prohibited dash punctuation found in {name}")
        if "qwen-x" in content.lower():
            raise ValueError(f"Personal alias leaked into figure {name}")
        target = FIG_DIR / name
        target.write_text(content, encoding="utf-8")
        print(f"Wrote {target} ({len(content)} bytes)")


if __name__ == "__main__":
    main()
