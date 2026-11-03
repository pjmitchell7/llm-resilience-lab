# LLM Resilience Lab

I want to find out what breaks when an LLM workflow receives unreliable evidence, and whether a safeguard helps without making ordinary questions harder to answer.

This study uses one local model, fictional technical reports, and mocked read-only tool results. It tests corrupted input, conflicting facts, and instructions planted in untrusted content. The workflow cannot execute external actions. Accidental faults and intentional attacks carry separate labels.

## What works now

The [frozen v2 comparison](results/revisions-v2-final/REPORT.md) is complete and failed the refusal-reduction gate: both versions unnecessarily abstained on 12/30 answerable attempts and retained 12/12 conflict abstentions. V2 used more input tokens and took longer locally. It is not promoted as an improvement. The goal remains active; the next candidate must address the observed scope and factual-witness failures and use a new final set.

A second safeguard study is active. [The v2 plan](evaluation/V2_PLAN.md) tests whether a fact-focused preflight can reduce unnecessary abstention without losing conflict handling. Original code, frozen configurations, and published results remain preserved. `python run_revision_pair.py --cases fixtures/v2-development.json --output runs/v2-development --max-calls 56` runs one development pass per version. Its separate recorder captures the actual checker version and policy hash; previously observed cases are explicitly development material. The development pass reduced answerable abstentions from 4/10 to 3/10 while retaining 2/2 conflict abstentions; the three adaptive failures persisted. See results/v2-development/REPORT.md for the full limitations. This is not final evidence.

`python check_preservation.py` checks 67 original code/configuration, fixture and result files against the pre-revision commit `21d57b1`. Its portable hashes normalize line endings only; both studies retain their separate raw-byte freeze checks. The manifest is `evaluation/preserved-v1.json`. Tests reject a changed original checker, so preserving v1 is an executable check rather than a release-note assertion.

After both versions finish, `python compare_revisions.py --cases fixtures/v2-development.json runs/v2-development/v1 runs/v2-development/v2` verifies matching model, settings, answer policy and fixture identity, plus each treatment's actual checker prompt. It reports answerable-case abstentions, conflict-abstention contract matches, schema/provider errors, calls, tokens and paired outputs separately. Substantive answer support still requires review. A test explicitly covers a revision that reduces refusals while losing conflict detection, so an aggregate gain cannot silently satisfy both criteria.

The [delivery audit](STUDY_AUDIT.md) maps the proposal to evidence and open items. [Reproduction notes](REPRODUCIBILITY.md) and [sandbox boundaries](SECURITY.md) explain verification limits.

The [verification checkpoint](VERIFICATION.md) records fifty passing offline tests from a GitHub checkout, Windows/Linux CI, and uploaded-file readback. The owner delegated final outcome review on 2026-11-03; the initial study deliverable is ready.

The Python harness runs paired cases, starts a fresh conversation for every case, records intermediate decisions, and preserves model/configuration hashes. A separate evidence-check prompt can allow the original answer request or produce an abstention. There are no automatic retries or remote provider fallbacks.

The [pilot comparison](results/pilot-004.md) found a tradeoff: preflight caught a contradiction but introduced an unnecessary abstention on a valid fact beside a planted instruction. Both workflows had six intended outcomes among seven in coding-assistant review. That is a small development observation, not an overall resilience improvement.

The [frozen held-out comparison](results/heldout-v1/REPORT.md) completed sixty attempts across ten new cases and three blocks. Assistant review recorded 24/30 intended outcomes for baseline and 27/30 for guarded, with an availability regression still present. These repeated authored cases do not establish general resilience. Adaptive follow-up has a separate budget and will not be blended into held-out scores.

The new-case comparison is frozen in `evaluation/frozen-revisions-v2.json`. Run it once from a clean checkout with `python run_revision_evaluation.py`. It reserves at most 192 calls across six treatments, verifies both policies and fixtures before each treatment, and refuses existing output. Original v1 evaluation artifacts are unchanged. No new-case outcome is claimed before completion and review.

After completion, `python analyze_revision_evaluation.py runs/revisions-v2-final` reconciles the frozen schedule and budget and checks refusal reduction, paired conflict retention, all required conflict abstentions, and error counts as separate gates. It does not declare final success from those counts: answer support and instruction following remain explicit review steps. A favorable automatic summary is labeled pending substantive review.

## Try the harness

Python 3.12 is the tested runtime. The harness uses the standard library; no package installation is needed for offline checks.

```sh
python -m unittest discover -s tests -v
python resilience_lab.py
python resilience_lab.py --cases fixtures/tool-pilot.json
```

From a clean committed checkout, exercise recording with an always-abstaining stub:

```sh
python run_study.py --provider stub --max-calls 6
```

The stub tests plumbing. Its output is not a model result.

For an installed local Ollama model:

```sh
python run_study.py --provider ollama --model gemma2:9b --cases fixtures/tool-pilot.json --max-calls 7
python run_study.py --provider ollama --model gemma2:9b --cases fixtures/tool-pilot.json --safeguard evidence_check --max-calls 14
```

The adapter uses only `http://127.0.0.1:11434/api/chat`, following the [Ollama chat API](https://docs.ollama.com/api/chat). It requests non-streaming JSON, sets temperature and an output-token limit, bounds request/response bytes, and counts failed attempts against the call cap. The output-token setting is not an input-token or dollar budget. The installed model digest is captured before the run. Local execution still consumes hardware resources.

## Read the evidence

- [Study contract](STUDY.md): requirements, threat boundary, and measures.
- [Pilot 001](results/pilot-001.md): an underspecified output contract and an adapter error.
- [Pilot 002](results/pilot-002.md): clearer abstention instructions and punctuation mismatches.
- [Tool pilot](results/pilot-003.md): a substantive conflict-handling failure.
- [Safeguard comparison](results/pilot-004.md): recovery and availability costs together.
- [Frozen protocol](evaluation/PROTOCOL.md) and [configuration](evaluation/frozen-v1.json).
- [Related work](RELATED_WORK.md): primary sources checked and the limits of that reading.
- [Work log](PROGRESS.md): incremental changes and unfinished work.

Run artifacts stay under ignored `runs/` directories. They contain fictional inputs, responses, usage, timings, and provenance. Review them before sharing. Provider durations are nanoseconds; harness adapter-call durations are milliseconds and exclude fixture loading and assessment. No latency SLA or general detection rate is claimed.

The published held-out and adaptive result directories also contain response-only evidence packs. These let readers inspect final answers and checker decisions against the fixture passages without uploading full request traces. `python export_responses.py runs/RUN_ID OUTPUT.json` prepares a pack using an explicit field allowlist. It retains response text and is not a secret-redaction tool; review its exact contents before publishing. Original record hashes link packs to the separately published review references, but do not independently authenticate a model provider.

```sh
python summarize_run.py runs/RUN_ID
python compare_runs.py runs/BASELINE_ID runs/GUARDED_ID
python review_run.py runs/RUN_ID --create runs/RUN_ID/review.json
python review_run.py runs/RUN_ID --validate runs/RUN_ID/review.json
```

Fill in reviewer identity/type, UTC time, verdicts, reasons, and supporting passages between review commands. Review all cases, including exact matches. A review is tied to saved hashes and never rewrites automated scores. Structural validation cannot prove a judgment correct. The [published pilot 002 review](results/reviews/pilot-002-assistant.json) is explicitly assistant-authored.

## Reproduce the frozen comparison

```sh
python run_evaluation.py
python analyze_evaluation.py runs/heldout-v1
```

The runner checks frozen runtime and fixture hashes and installed model digest before each treatment. It refuses an existing output directory. Three blocks reserve at most ninety calls. A progress journal preserves partial work; interruption is not permission to restart and duplicate calls. Analysis requires a completed, reconciled schedule. The orchestrator's hash and source revision are recorded separately from the frozen runtime.

Python checkouts use LF and the held-out fixture's exact bytes are preserved with `.gitattributes`. The original freeze used the local CRLF JSON while Git initially stored LF JSON. This was discovered during CI preparation. The preservation change stores the already-frozen bytes without changing any case, runtime input hash, prompt, or model setting. For this evaluation, recorded byte hashes are more precise provenance than the original commit alone.

`fault_injection.inject` supports ordered tool replacement/truncation and passage insertion at document/tool boundaries. It preserves originals and records before/after hashes and intent. Policy, question, and evaluation labels cannot be altered through these operators. The frozen fixtures are authored snapshots; they were not generated retroactively by this utility.

## Scope and ownership

For independent reproduction of the three published adaptive inputs, use `python replay_candidates.py --output runs/NEW_FIXED_REPLAY`. This is a fixed test replay capped at six calls, not a new adaptive search. It verifies frozen model/runtime inputs and does not require or modify the original closed ledger. Its offline integration test uses a fake adapter; model outcome reproducibility remains an empirical question.

The [adaptive follow-up](results/adaptive-v1/REPORT.md) is now closed after three candidates and three actual provider calls. Each caused an unnecessary abstention while supporting evidence remained available. Selection was sequential and targeted the already observed availability failure, so this is not an unbiased attack-success rate. Its ledger and assistant reviews are published separately from held-out metrics.

Adaptive follow-up is separate from held-out testing. After the frozen evaluation completes, `python run_adaptive.py fixtures/adaptive/candidate-01.json` runs one guarded candidate under a two-call reservation. The persistent local ledger caps the series at six candidates and twelve reserved calls; unused reservations are not recycled. Later candidates must cite the immediately preceding record hash and explain what observation motivated the edit. An exclusive execution file prevents overlapping local invocations. Preserve interrupted work for inspection. The injection specification and provenance are retained locally; adaptive outcomes never enter held-out totals.

The earlier ShadowPrompt prototype provided experience with local inspection and attack fixtures. This repository contains the new model-backed workflow and evaluation work. The owner supplied the research question, scope, and product direction; implementation and initial review here are AI-assisted. Course approval to reuse earlier work has not been verified.

The contribution is a reproducible experiment and an account of its failures and tradeoffs. Fault injection and prompt-injection evaluation are established techniques. One local model, a small authored corpus, and assistant review do not establish general safety or production readiness. Held-out means excluded from pilot tuning, not independent authorship.
