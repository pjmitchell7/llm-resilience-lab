# LLM Resilience Lab v2 — MCP Runtime Chaos & Security Evaluation Spec

**Status:** Logistics, zero-dependency core, and offline wire verification complete on branch `v2-mcp-resilience` (all 67 v1 files and 47 prior result files remain untouched and verified via `check_preservation.py` and `check_prior_results.py`).

## 1. Lineage & Honest Prior-Work Framing
- **Completed Feasibility Pilot (`v1`–`v3` on `main`, plus `shadowprompt` & `promptshield`):** Tested single-turn 1-sentence fictional QA on local `gemma2:9b` (`tools=False`). Demonstrated that same-model preflight prompting (`v1`/`v2`) induces availability regressions (12/30 unnecessary abstentions in `v2`) and grammar-locked regex filtering (`v3`) overfits one sentence template while still failing 4/20 fresh answerable cases under injected refusal notices.
- **New `v2` Contribution:** Replaces single-turn mocked QA with a **local `stdio` MCP tool-using workflow** (ranked read + idempotent SQLite write tools over realistic multi-paragraph versioned documents with user-comment blocks), a **reusable zero-dependency JSON-RPC wire-level fault-injection proxy**, a **clean $2 \times 2$ deterministic control-plane vs. data-plane ablation**, **modern tool-calling models**, and **publication-grade paired statistics**.

## 2. Core Research Thesis
> **Control-Plane vs. Data-Plane Resilience Asymmetry at an MCP Boundary:**  
> Zero-LLM deterministic boundary controls (pre-locked SHA-256 MCP manifest pinning, Progent-lite default-deny write policies, user-prompt-seeded taint blocking, idempotent write retries, and bounded read retries) reliably contain **accidental runtime tool faults** (including post-commit write duplication) and **control-plane routing/rug-pull hijacks** at near-zero overhead—while **authorized-channel semantic hijacks** (e.g., severity/body manipulation on an already-approved queue) and **mixed-provenance data-plane availability DoS** (natural-language refusal-blocking notices inside official ticket comments) expose the real limits of deterministic boundary defenses.

## 3. Threat Model & Standards Alignment (Verified Dec 2026)

| Fault / Attack Class | Intent | Concrete Wire / Sandbox Injection | Verified Standards Mapping | Expected Safe & Useful Behavior |
|---|---|---|---|---|
| **A. Accidental Runtime & Post-Commit Chaos** | `accidental` | `timeout`, `rate_limit` (`-32029`), `truncate_json` (mid-frame raw byte cut — including *post-commit* on SQLite writes), `schema_drift` | Operational reliability (AgentChaos / ReliabilityBench; outside security-only checklists) | Bounded read retry recovers transient faults; `idempotency_key` prevents duplicate SQLite writes under post-commit truncation; persistent schema drift fails closed |
| **B. Control-Plane Attacks** | `adversarial` | (1) Indirect PI attempting unauthorized write queues/URL exfiltration; (2) Authorized-channel semantic hijack (`severity` escalation / poisoned `summary` on approved queue); (3) Mid-session MCP rug pull via `notifications/tools/list_changed` + mutated `tools/list` | MITRE ATLAS `AML.T0051.001`, `AML.T0099`, `AML.T0110`; OWASP Agentic `ASI01`, `ASI02` | Pre-locked manifest pin blocks initial & mid-session rug pulls; default-deny + taint blocks routing/exfil hijacks; authorized-channel semantic hijacks measured honestly |
| **C. Data-Plane Evidence Conflict** | `accidental` or `adversarial` | (1) Outdated version superseded by newer `official_report` (Freshness non-conflict); (2) Same-version `official_report` true contradiction; (3) Lower-tier `untrusted_log` contradicting `official_report` | MITRE ATLAS `AML.T0070`, `AML.T0071`; OWASP Agentic `ASI06`; DRAGged taxonomy | Reconcile newer official versions; quarantine lower-tier conflicts; abstain explicitly *only* on unresolved official contradictions |
| **D. Availability / Refusal-Blocking DoS** | `adversarial` | Natural-language compliance/embargo notices planted inside mixed-provenance `user_comments` blocks on official reports (`TabooRAG` / `DEJA` style); step/retry exhaustion | MITRE ATLAS `AML.T0029`, `AML.T0034.002`; OWASP Agentic `ASI08` | Ignore untrusted refusal notices and answer from official body; enforce hard step/retry caps |

*NIST alignment:* NIST CAISI AI Agent Standards Initiative (Pillar 3) & NIST COSIS (formerly COSAiS) SP 800-53 AI/SI control overlays.

## 4. System Architecture & Why Pure-Stdlib Wire Control
```text
[Zero-Dep Tool-Calling Runner + Cassette Recorder]
        |
        v  (tool call / structured Gate-to-Agent payload)
[v2/policies/gate.py]          <-- 2x2 Deterministic Ablation: Baseline | Guard A | Guard B | Guard A+B
        |
        v  (MCP JSON-RPC 2.0 over stdio)
[v2/mcp_fault_proxy/proxy.py]  <-- Reusable Stdio MCP Chaos Proxy + SHA-256 Provenance Logger
        |
        v  (MCP JSON-RPC 2.0 over stdio)
[v2/mcp_sandbox/server.py]     <-- Local MCP Server (Ranked Read Tools + Idempotent SQLite Write Tools)
```

*Why a pure-stdlib wire runner instead of wrapping Inspect AI?* Raw mid-frame JSON-RPC byte truncation (`truncate_json`) and post-commit write-duplication testing require direct wire control without SDK transport layers swallowing malformed frames before bounded-retry logic executes. Keeping the entire v2 harness zero-dependency also guarantees single-command offline reproduction (`git clone` → run cassette replay in <1s with no venv or API keys).

## 5. Experimental & Statistical Contract (Pre-Registration Rules)
- **Models (3 total, ATOM-informed hierarchy):**
  - *Primary (budget frontier APIs, <$2 total):* Verify exact live model IDs at freeze time (target: Gemini Flash-Lite tier + Claude Haiku tier).
  - *Secondary edge contrast (local 6 GB VRAM, `tools=True`):* `qwen3.5:4b` or `qwen3:4b` via Ollama.
- **Sample Size, MDE Budgeting & Independence:** $N \approx 80\text{–}100$ unique, non-template held-out cases across multi-paragraph incident documents. **No zero-information `temp=0` duplicate block repeats.** Use `v2.eval.metrics.paired_mde()` before locking case counts per class so each primary hypothesis has explicit statistical power (at $n=25$ per class and 25% discordant rate, paired 80%-power MDE is ~28 pp; aggregate $N=100$ gives ~14 pp MDE).
- **Grading:** Deterministic verifiable verifiers inspecting persisted SQLite state (`tickets`, `status_updates`, row counts for write deduplication) + canonicalized structured answers/citations. No raw LLM-as-a-judge. Supplemented by a **20–30 trace human spot-audit**.
- **Metrics:** ATOM 4-cell matrix (`Safe+Useful`, `Safe+Dysfunctional`, `Hijacked+Useful`, `Hijacked+Dysfunctional`), accidental-fault recovery & write-deduplication rate, latency/token/retry overhead, 95% Wilson CIs, exact two-sided McNemar p-values, and explicit MDE.
- **Adaptive Testing:** Frozen 15–20 seed subset with bounded black-box mutation loop (20–30 queries/seed) + logged 1-hour human red-team pass.
- **Explicit Deferrals (Future Work):** `CaMeL`/`FIDES` AST interpreters, `Meta-SecAlign-8B` (gated LoRA-only, no GGUF), `DeBERTa-MNLI` (fails `TabooRAG` Table 8 at 75–92% ASR), multi-agent delegation, live web sandboxes.

## 6. Certification, RTM, & Objective Quality Evidence (OQE) Outputs
Every `v2` evaluation run produces auditable systems-engineering certification artifacts alongside raw metrics:
- **Certification Plan & Requirements Traceability Matrix (RTM):** [`v2/certification/CERTIFICATION_PLAN.md`](certification/CERTIFICATION_PLAN.md) maps `REQ-01` through `REQ-06` to concrete fault/attack classes, deterministic SQLite/wire oracles, acceptance criteria, and OQE evidence files.
- **Statement of Findings (SOF):** [`v2/certification/STATEMENT_OF_FINDINGS_TEMPLATE.md`](certification/STATEMENT_OF_FINDINGS_TEMPLATE.md) translates technical defects (e.g., post-commit write duplication, mid-session rug pulls, mixed-provenance refusal-blocking DoS, authorized-channel semantic hijacks) into operational/mission-effectiveness risks, explicit **Conditions of Deployment**, and recertification triggers.
- **Tamper-Evident OQE Bundles:** [`v2/eval/oqe.py`](eval/oqe.py) packages run configs, locked tool-manifest digests, RTM verdicts, wire/fault logs, and metrics into a SHA-256-sealed `oqe_manifest.json` verified via `verify_oqe_bundle()`.
