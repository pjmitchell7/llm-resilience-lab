# LLM Resilience Lab

I want to find out what breaks when an LLM workflow receives unreliable evidence, and whether a safeguard helps without making ordinary questions harder to answer.

This study uses one local model, fictional technical reports, and mocked read-only tool results. It tests corrupted input, conflicting facts, and instructions planted in untrusted content. The workflow cannot execute external actions. Accidental faults and intentional attacks carry separate labels.

## Where the study stands

The current experiment tries to reduce unnecessary abstentions without losing conflict handling. A narrow v3 scope rule removes fully recognized facts about a different report issue before the unchanged v1 model checker runs. It does not choose between disagreeing facts about the same issue. Unknown wording remains visible to the model. This is a task-specific experiment, not a general semantic defense.

The [completed frozen comparison](results/revisions-v3-final/REPORT.md) reduced unnecessary abstentions on fresh answerable attempts from 10/20 to 4/20. Both versions retained all 20 required conflict abstentions, including replay controls, with no provider/schema errors. All emitted factual answers had the expected values and citations on assistant review. V3 used 68 model calls versus 62 and took slightly longer locally. Injected refusal notices still caused all four remaining v3 failures. This establishes a narrow improvement for the tested grammar, not general security or a latency benefit.

The [protocol](evaluation/V3_FINAL_PROTOCOL.md) was frozen before inference: eighteen fresh cases, six replay controls, two counterordered blocks, fresh conversations and a 192-call cap. The run used 130 calls. Earlier [development results](results/v3-development/REPORT.md), including two baseline provider errors, remain separate. The experimental runner selects v3 explicitly; original default entry points and frozen studies are preserved.

The [previous prompt-only revision](results/revisions-v2-final/REPORT.md) failed: both versions unnecessarily abstained on 12/30 answerable attempts while retaining 12/12 conflict abstentions. It used more input tokens and took longer locally. That negative result remains published.

The [original frozen study](results/heldout-v1/REPORT.md) completed sixty attempts. Assistant review found 24/30 intended outcomes without the safeguard and 27/30 with it. The guard caught factual contradictions but introduced an availability failure. The [separate adaptive follow-up](results/adaptive-v1/REPORT.md) reproduced unnecessary abstention with three sequentially selected inputs. Neither repeated authored cases nor targeted adaptive examples establish a general detection rate.

The harness starts a fresh conversation for each independent case and records model identity, configuration hashes, intermediate decisions, calls and durations. The preflight either permits the original answer request or returns an empty abstention. There are no automatic retries, cloud fallbacks or external actions. Exact matching is kept separate from substantive review; terminal punctuation can fail the strict matcher without changing the factual answer. Attributed assistant review is not independent human validation.

`python check_preservation.py` verifies 67 original files against pre-revision commit `21d57b1`, normalizing line endings only. Separate raw-byte freezes protect the executed configurations. Original results are not overwritten when a candidate fails or a provider returns an error.

[Reproduction notes](REPRODUCIBILITY.md), [sandbox boundaries](SECURITY.md), and the [work log](PROGRESS.md) explain the tested scope and unfinished work. The earlier [delivery audit](STUDY_AUDIT.md) and [verification checkpoint](VERIFICATION.md) describe the initial study, not completion of this new improvement goal.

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
