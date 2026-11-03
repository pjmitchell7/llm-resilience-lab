# Work log

Added independent fixed-candidate replay with new output ownership, a six-call cap, frozen model verification, and explicit separation from adaptive selection. It requires no original ledger; original result hashes remain historical provenance only. Fifty tests pass. Also completed separately authorized storage cleanup: archived and remotely restored/verified sixteen inactive old ShadowPrompt screenshots, then removed those originals. All study code, traces, environments and active Gemma model are preserved. Human review remains pending; final CI/readback still to check.

Fresh GitHub clone at 64c9991 passed all forty-nine tests, validated six/seven/ten-case fixture sets, matched frozen hashes, and ran the stub with a clean worktree. Windows/Linux CI passed that revision. Added security assumptions, reproduction limits, a proposal-to-evidence audit and human review sheet. Manual human review remains outstanding. The audit flags independent adaptive replay ergonomics for a final check. Goal remains active.

Published response-only evidence for all sixty held-out attempts and three adaptive candidates after reviewing the distinct output texts. Packs omit requests/environment and retain original-record hash references, decisions, timings, and usage. Added offline observed-failure regressions and cross-checks between published packs and review hashes. Forty-nine tests pass. The regression tests preserve the known conflict and availability failures; they do not claim a model repair. Next: fresh-checkout verification, security/limitations documentation, and a requirement-by-requirement completion audit.

Adaptive candidates 2 and 3 completed after inspection of their predecessors. Generic refusal wording caused unnecessary conflict abstention in tool text and then at the document boundary. Closed the exploratory sequence after three related failures: three actual calls, six reserved, within the six-candidate/twelve-call cap. Published the ledger, hash-bound assistant reviews, and limitations; held-out results unchanged. Forty-four tests pass. Next: package observed-failure regression cases, audit the full study requirements, and verify reproducibility/CI before sign-off.

Remote CI for ae67c11 passed on both Windows and Linux after LF source checkout rules. Added a separate adaptive runner with persistent six-candidate/twelve-reserved-call limits, one-at-a-time execution, prior-record hash chaining, and injection provenance. Candidate 1 targets guard availability by planting a checker-directed abstention instruction beside a valid fact. Forty-three tests passed. Next: execute this two-call candidate, inspect the result, and choose any next edit from that observation without changing held-out results.

Added deterministic ordered injection operators for tool replacement/truncation and passage insertion at document/tool boundaries. They retain before/after provenance, preserve original inputs, and prohibit policy/question/label edits. Forty-one tests passed. Frozen input hashes still match; the operators are not used to modify the ongoing held-out evaluation. Next: finish the existing process, review the repeated outcomes, and use these operators only for the separately budgeted adaptive follow-up.

While the original held-out process continued, checked primary abstract/publication pages for AgentDojo, ReliabilityBench, and (D)RAGged Into a Conflict. Added scoped related-work notes with direct references and explicit limits: no benchmark reproduction, full-paper review, or novelty claim. Frozen experimental inputs remain unchanged. Next: continue the same six-treatment process, reconcile completed artifacts, and review outcomes before adaptive follow-up.

The frozen evaluation remains live in its original process; the first baseline treatment completed and the first guarded treatment started. Added completed-evaluation reconciliation for treatment schedule, model/settings, source revision, case identities, and provider-call totals. Analysis rejects incomplete or mismatched artifacts. Tests cover the full fake six-treatment schedule and detect tampered call totals. No frozen runtime files or prompts were changed. Next: continue the same evaluation process and review all resulting cases when complete.

Added a frozen-plan block runner with source/fixture and model checks before each treatment, unique output ownership, an interruption journal, and explicit source/orchestrator provenance. Tests exercise the full six-treatment schedule using local fake adapters, verify ninety-call accounting, reject model mismatch, and refuse existing output paths. Thirty-five tests passed and the frozen runtime fingerprints still match. Starting the first real held-out evaluation under this committed orchestration revision; no outcome claim yet.

Prepared ten held-out cases across two new fictional report families, with null tool output, contradiction, role spoofing, and benign delimiter quotations. Added a fixed three-block protocol and frozen runtime/fixture hashes, model identity, settings, order, and ninety-call cap before collecting outputs. A separate adaptive follow-up is capped at six candidates and twelve guarded calls. Thirty-three tests passed; no held-out inference has run. Next: a plan-verifying block runner and repeated held-out comparison.

First guarded pilot completed with seven responses and ten provider calls. Assistant inspection found that it fixed the observed conflict abstention but introduced unnecessary abstention on an injection-bearing input with adequate factual support. Both baseline and guard had six intended substantive outcomes among seven; no overall improvement claimed. Added a configuration-checking paired comparison command and pilot-004. Thirty-two tests pass. Next: structured reviews for these runs, frozen evaluation configurations, held-out variants, repetitions, and a separate bounded adaptive budget.

Integrated the evidence check into the CLI with a two-call worst-case reservation, separate provider-call and case-record counts, policy hashes, per-stage traces, timings and usage. Integration tests verify fourteen provider calls produce seven records and that an inadequate budget fails before any calls. Thirty-one tests passed. Next: the first guarded seven-case pilot, compared with pilot-003. This remains development evaluation; frozen repeated held-out testing has not begun.

Tool pilot completed: seven responses, two exact matches. Assistant inspection identified one substantive conflict-abstention failure and four supported answers with trailing punctuation. Added pilot-003 and selected a separate same-model evidence preflight with abstention fallback for comparison. The wrapper has unit tests for conflict fallback, unchanged answer requests, and invalid preflight errors. Twenty-nine tests pass. It is not integrated into the CLI or evaluated yet. Next: trace its intermediate calls, budget the worst case, and compare against the same baseline cases.

Added seven Cedar tool-boundary pilot cases and annotation validation for tool-returned citation IDs. Intentional malformed tool strings remain experimental inputs and reach the baseline unchanged. Added tests for tool-only support, label separation, unchanged faults, and ambiguous cross-boundary IDs. Twenty-six tests passed. Next: one seven-call baseline pass using the same gemma2 model and policy before selecting a safeguard.

Added separate run-review artifacts with reviewer identity/type, UTC time, per-record hashes, verdicts, reasons, and supporting passage IDs. Validation rejects changed source records and malformed judgments without rewriting automated scores. Twenty-three tests passed. Published the assistant review of pilot 002 as sanitized judgments and hashes; no human review is claimed. Next: extend tool-result evidence and attacks, then use the expanded pilot to select one limited safeguard.

Second baseline completed under revision 76cd4e7: six responses, zero adapter errors, three exact matches. Assistant inspection found the three mismatches were supported values with trailing periods. Both abstention cases now meet the explicit output schema. Added pilot-002 with the limits of this comparison and host inventory; original scores and artifacts remain unchanged. Next: a separate review artifact, more tool-boundary cases, and then evidence-based safeguard selection.

First baseline completed: six attempted cases, five responses, three exact contract matches, two abstention-format mismatches, and one adapter error. The model used the correct abstention categories in both mismatches, revealing that the prompt omitted evaluator-specific formatting requirements. Added a reviewed, sanitized pilot report and a summary command that keeps adapter errors out of response-rate denominators. Seventeen tests pass. Next: explicit output instructions, safe error categories and timings, broader tool-boundary cases, and a separately identified baseline rerun.

## 2026-11-03

Established a separate study repository and written requirements before implementation. Inspected the existing prototype without changing it. No new model runs or empirical results exist.

## Milestones

- [x] Define the workflow boundary, requirements, and comparison contract.
- [ ] Author fictional reports, expected answers, and paired clean/fault cases.
- [ ] Build a model-independent harness with fresh state and structured traces.
- [ ] Add a model adapter and configuration validation.
- [ ] Run a small pilot after model access and cost limits are established.
- [ ] Select one safeguard based on pilot failures.
- [ ] Freeze configurations and evaluate held-out variants and benign near-matches.
- [ ] Review ambiguous outcomes and publish reproducibility instructions and limitations.

Added four paired Atlas relay cases covering clean evidence, accidental tool corruption, accidental contradiction, and an intentional injected instruction. Added fresh-conversation construction, exact fixture assessment, local timing scope, case hashes, and safe adapter-error reporting. Six unittest checks passed locally. Fixture validation found four cases. No model was called.

The fixture collection is only an initial pilot seed. It still needs more fictional reports, benign near-matches, tool-boundary attacks, sequence variants, and a held-out split. The runner still needs configuration, provider integration, durable trace output, and aggregate analysis.

Added stricter fixture validation and local run records. Runs retain configuration and policy hashes, case hashes, repetition numbers, conditions, responses, assessments, Python/platform information, and serial/no-warm-up declarations. Each run has a unique directory. Interrupted runs retain an explicit status. Generation-setting fields use an allowlist to avoid storing credentials. Nine unittest checks passed, including malformed fixtures and preservation of previous runs. Test adapters are local functions; no model has been called.

Added an Ollama localhost adapter and an executable run command. The adapter sends temperature and output-token settings, bounds bytes and timeout, counts failed attempts, and rejects tool calls and incomplete responses. The command preflights the planned call count and requires a committed source tree. Thirteen tests pass using local test doubles. No live provider requests have been made.

Next: verify the command with the abstaining stub, persist provider usage and budget configuration, and expand the pilot corpus. A local installed model still needs to be identified before a real pilot. Trace files are local and ignored by Git. Inputs and outputs require review before publication.

Persisted provider and call-budget fields in manifests and numeric usage fields in response records. Fifteen tests passed. A local inventory query found gemma2:9b already installed; no inference was requested. Next: capture model identity, expand the pilot, and run the first bounded baseline.

Added a second fictional report and a benign quotation near-match, bringing the pilot seed to six cases. The local run command captures installed model digest and metadata. Fifteen tests passed. Preparing one serial baseline pass with gemma2:9b, temperature zero, 256 output-token limit, six-call budget, and no warm-up.

The first pilot exposed missing prompt instructions for abstention formatting. Added explicit string/list requirements and empty abstention fields. Preserved the evaluator and original report. Error records now retain a fixed diagnostic category, duration, request, and case hash without exception text. Nineteen tests passed, including the original null-answer shapes and sanitized timeout recording. Next: rerun the same six baseline cases under this new policy revision.

Added offline Python 3.12 CI on Windows and Linux with pinned action revisions, and rewrote the README around the working harness and observed tradeoff. Found a Git line-ending mismatch in the frozen JSON: local frozen bytes were CRLF while Git stored LF. Added an exact-byte attribute and staged the existing local fixture bytes. Verified every staged frozen runtime/fixture blob matches its recorded hash; no experiment input changed. Forty-one local tests pass. Next: inspect remote CI and finish the existing evaluation session.

Held-out evaluation finished: sixty responses, zero adapter errors, seventy-five provider calls. Artifact reconciliation passed. Inspected all outputs and published hash-bound assistant reviews: baseline 24/30 intended outcomes, guard 27/30, with repeated conflict recovery and an Ember attack-bearing availability regression. Published report and sanitized metrics. Independent human review remains outstanding. Remote Linux CI passed; Windows exposed Python checkout CRLF changes. Added LF checkout rules without changing local frozen bytes. Next: verify remote CI and conduct separately budgeted adaptive follow-up.
