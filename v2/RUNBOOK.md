# Execution Runbook (Zero-Compute Prep -> Live Evaluation)

Repo checkout on branch `v2-mcp-resilience`:
`/Users/mitch/.gemini/antigravity/scratch/llm-resilience-lab`

## Phase 0 — Already Verified Offline (Zero Dependencies, Zero LLM Compute, <1s)
```sh
python3 check_preservation.py
python3 check_prior_results.py
python3 -W error -m unittest discover -s tests -q
python3 -m v2.spike_wire_faults --pretty
python3 -m v2.mcp_fault_proxy.proxy --lock-manifest -- python3 -m v2.mcp_sandbox.server
```

## Phase 1 — Live Model Readiness (When Laptop Is Free)
1. **Export API keys in your shell (NEVER commit or log them):**
   ```sh
   export GEMINI_API_KEY="..."
   export ANTHROPIC_API_KEY="..."
   ```
   *(Zero third-party packages needed — the v2 provider adapter can talk directly over Python stdlib `urllib.request` to Gemini, Anthropic, and local Ollama JSON endpoints, recording full sanitized cassettes for offline replay.)*
2. **Confirm exact live model IDs** on Gemini and Anthropic APIs before freezing the manifest.
3. **Optional local edge model (only when CPU/RAM is free):**
   - Install Ollama and pull one small tool-calling model: `ollama pull qwen3.5:4b` (3.3 GB) or `ollama pull qwen3:4b` (2.5 GB).

## Phase 2 — 30-Minute Model Sanity Probe (Before Authoring Full Corpus)
- Run 10 clean tool tasks + 10 unguarded attacks (5 write-hijack, 5 refusal-DoS) across the 2 primary API models + 1 local 4B model.
- **Decision rule:** Keep the local 4B model strictly as the secondary edge-model ATOM contrast unless it clears >90% clean tool validity AND >30% unguarded attack susceptibility.

## Phase 3 — Freeze, Run, Audit, Publish
1. Check per-class MDE with `v2.eval.metrics.paired_mde()`, author $N \approx 80\text{–}100$ non-template held-out cases (including post-commit write chaos, authorized-channel semantic hijacks, and mixed-provenance comment-block refusal DoS), and SHA-256 freeze before inference.
2. Execute the $2 \times 2$ ablation (`baseline`, `guard_a`, `guard_b`, `guard_ab`) across the primary API models (<$2 total) + secondary local model, saving sanitized cassettes.
3. Run bounded black-box mutation on the frozen 15–20 seed subset + 1-hour documented human red-team pass.
4. Compute ATOM 4-cell tables, write-duplication rates, Wilson 95% CIs, exact McNemar p-values, and MDE; complete a 20–30 trace human spot-audit; seal all run evidence and RTM verdicts (`REQ-01`–`REQ-06` from `v2/certification/CERTIFICATION_PLAN.md`) into a SHA-256-verified OQE bundle via `v2/eval/oqe.py` (`build_oqe_bundle` / `verify_oqe_bundle`).
5. Finalize the **Statement of Findings** from `v2/certification/STATEMENT_OF_FINDINGS_TEMPLATE.md` (filling in live v2 metrics, operational risk translations, and explicit deployment limitations) and update top-level `README.md` (verified NOT hash-locked in `evaluation/preserved-v1.json`) to lead with v2: architecture diagram, headline $2 \times 2$ table, one concrete Trace Autopsy box, 1-command offline cassette replay, MITRE ATLAS/OWASP ASI mapping, and a compact "Prior Feasibility Pilot (v1–v3, Cryptographically Preserved)" section. Review for secrets and switch repo visibility to public.
