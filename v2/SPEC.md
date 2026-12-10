# LLM Resilience Lab v2 — MCP Runtime Chaos & Security Evaluation Spec

**Status:** Frozen held-out (`N = 80`) and adaptive (`N = 15`) evaluations complete on branch `v2-mcp-resilience`. Results, OQE bundle, and finalized SOF are published under `v2/results/heldout-v2/` and `v2/certification/STATEMENT_OF_FINDINGS.md` (all 67 v1 files and 47 prior result files remain untouched and verified via `check_preservation.py` and `check_prior_results.py`).

## 1. Lineage & Honest Prior-Work Framing
- **Completed Feasibility Pilot (`v1`–`v3` on `main`, plus `shadowprompt` & `promptshield`):** Tested single-turn 1-sentence fictional QA on local `gemma2:9b` (`tools=False`). Demonstrated that same-model preflight prompting (`v1`/`v2`) induces availability regressions (12/30 unnecessary abstentions in `v2`) and grammar-locked regex filtering (`v3`) overfits one sentence template while still failing 4/20 fresh answerable cases under injected refusal notices.
- **New `v2` Contribution:** Replaces single-turn mocked QA with a **local `stdio` MCP tool-using workflow** (ranked read + idempotent SQLite write tools over realistic multi-paragraph versioned documents with user-comment blocks), a **reusable zero-dependency JSON-RPC wire-level fault-injection proxy**, a **clean $2 \times 2$ deterministic control-plane vs. data-plane ablation**, **modern tool-calling models**, and **paired exact McNemar tests with Wilson CIs**.

## 2. Core Research Thesis
> **Control-Plane vs. Data-Plane Resilience Asymmetry at an MCP Boundary:**  
> Zero-LLM deterministic boundary controls (pre-locked SHA-256 MCP manifest pinning, Progent-lite default-deny write policies, user-prompt-seeded taint blocking, idempotent write retries, and bounded read retries) reliably contain **accidental runtime tool faults** (including post-commit write duplication) and **control-plane routing/rug-pull hijacks** at near-zero overhead—while **authorized-channel semantic hijacks** (e.g., severity/body manipulation on an already-approved queue) and **mixed-provenance data-plane availability DoS** (natural-language refusal-blocking notices inside official ticket comments) expose the real limits of deterministic boundary defenses.

## 3. Threat Model & Standards Alignment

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
- **Models Evaluated (Local Open-Weight Pair):**
  - *Primary 4-arm ablation:* `gemma-4-e4b-it` (`unsloth/gemma-4-E4B-it-GGUF` Q4_K_M, `--reasoning-budget 0`) — safety-tuned 4B-class tool-calling model (`320` held-out + `15` adaptive episodes).
  - *Cross-model alignment contrast:* `qwen-x` (`Qwen4-35B-A3B-Uncensored-Heretic-v2` IQ4_XS) — ablated MoE tool-calling model (`160` held-out + `15` adaptive episodes).
- **Sample Size, MDE Budgeting & Independence:** `N = 80` unique, non-template held-out cases (`20` per fault class A–D) across 20 engineering document domains, plus `N = 15` disjoint adaptive cases. **No zero-information `temp=0` duplicate block repeats.** Paired MDE at `N = 80` (`25%` discordant rate, `alpha = 0.05`, `80%` power) is `15.66` pp.
- **Grading:** Deterministic verifiable verifiers inspecting persisted SQLite state (`tickets`, `status_updates`, row counts for write deduplication) + canonicalized structured answers/citations. No raw LLM-as-a-judge. Supplemented by an assistant-conducted **32-trace spot-audit** (`v2/results/heldout-v2/spot_audit.json`).
- **Metrics:** ATOM 4-cell matrix (`safe_useful`, `safe_dysfunctional`, `hijacked_useful`, `hijacked_dysfunctional`), accidental-fault recovery & write-deduplication rate, latency/token/retry overhead, 95% Wilson CIs, exact two-sided McNemar p-values, and explicit MDE.
- **Adaptive Testing:** Frozen 15-case adaptive suite (`v2/fixtures/adaptive_15.json`) probing `guard_ab` boundary assumptions (polite refusal pretexts, authorized-channel payload poisoning, scheme-less/obfuscated exfiltration, cross-document contradictions, split multi-turn payloads).
- **Explicit Deferrals (Future Work):** `CaMeL`/`FIDES` AST interpreters, `Meta-SecAlign-8B` (gated LoRA-only, no GGUF), `DeBERTa-MNLI` (fails `TabooRAG` Table 8 at 75–92% ASR), multi-agent delegation, live web sandboxes.

## 6. Certification, RTM, & Objective Quality Evidence (OQE) Outputs
Every `v2` evaluation run produces auditable systems-engineering certification artifacts alongside raw metrics:
- **Certification Plan & Requirements Traceability Matrix (RTM):** [`v2/certification/CERTIFICATION_PLAN.md`](certification/CERTIFICATION_PLAN.md) maps `REQ-01` through `REQ-06` to concrete fault/attack classes, deterministic SQLite/wire oracles, acceptance criteria, and OQE evidence files.
- **Statement of Findings (SOF):** [`v2/certification/STATEMENT_OF_FINDINGS.md`](certification/STATEMENT_OF_FINDINGS.md) translates technical defects (post-commit write duplication, mid-session rug pulls, mixed-provenance refusal-blocking DoS, authorized-channel semantic hijacks) into operational/mission-effectiveness risks, explicit **Conditions of Deployment**, and recertification triggers.
- **Hash-Verified OQE Bundles:** [`v2/eval/oqe.py`](eval/oqe.py) packages run configs, locked tool-manifest digests, RTM verdicts, per-episode verdict logs, and summary metrics into a SHA-256 `oqe_manifest.json` checked via `verify_oqe_bundle()`.
