# LLM Resilience Lab

I want to find out what breaks when an LLM workflow receives unreliable evidence, and whether a small safeguard helps without making the workflow refuse ordinary questions.

The first study uses fictional technical reports and mocked read-only tool results. It covers corrupted tool output, conflicting evidence, and instructions planted in untrusted content. Accidental faults and intentional attacks have separate labels. Nothing in the workflow can take an external action.

This is the new research project. The earlier ShadowPrompt prototype supplied experience with input inspection and local attack fixtures. It did not establish model-level resilience. The model workflow and evaluation here are new work.

## Current work

The study contract, six initial pilot cases, and a model-independent runner are in place. There are no model results yet. Course approval to reuse the earlier prototype has not been verified.

Run the fixture checks with Python 3.12 or newer:

```sh
python resilience_lab.py
python -m unittest discover -s tests -v
```

These commands use no network or model. The runner accepts an adapter function for later integration. Its exact-answer checks are intentionally limited: a different valid phrasing goes to manual review rather than being declared semantically wrong. The pilot fixtures are development examples, not held-out evaluation data.

`run_records.execute` writes a unique directory under a caller-selected output root. Use the ignored `runs/` directory for local artifacts. A manifest records configuration and policy hashes, case hashes, environment, repetitions, execution order, and completion status. Responses and assessments are JSON Lines. Review model inputs and outputs before sharing a run.

## Run command

From a clean committed checkout, exercise recording without a model:

```sh
python run_study.py --provider stub --max-calls 6
```

The stub always abstains. Its outputs test plumbing and must never be reported as model results.

A local Ollama adapter is available for an explicitly installed model:

```sh
python run_study.py --provider ollama --model YOUR_INSTALLED_MODEL --max-calls 6 --max-output-tokens 256
```

The adapter uses only `http://127.0.0.1:11434/api/chat`. It requests non-streaming JSON output, sets temperature and `num_predict`, limits request/response bytes, applies a timeout, and counts failed attempts against its call cap. No automatic retry, download, tools, or cloud fallback is included. The token cap is a provider generation setting, not a dollar budget or an exact input-token cap. Model-specific compliance with these settings remains to be verified. Provider token counts and durations, when returned as nonnegative integers, are persisted in traces. Provider durations use nanoseconds; the harness adapter-call timer uses milliseconds. The manifest records provider, planned calls, and call budget.

The implementation follows the [Ollama chat API](https://docs.ollama.com/api/chat). Transport tests use fake responses. A read-only inventory check found gemma2:9b installed locally. No model inference has been run for this study yet; the run command now captures its installed digest and metadata before inference.

See [STUDY.md](STUDY.md) for the requirements and [PROGRESS.md](PROGRESS.md) for completed work and next steps.

[Related-work notes](RELATED_WORK.md) connect the study to existing tool-data attack evaluation, fault-tolerance testing, and conflict handling. They identify the sources actually checked and the limits of this review. The contribution is the bounded empirical workflow and its evidence, not a claim to have invented the technique.

Results will include failures, unnecessary abstentions, and uncertain judgments. A passing fixture is evidence about that fixture, not a claim of general prompt-injection prevention.

The [first baseline report](results/pilot-001.md) records six attempted cases: five responses, three exact matches, two abstention-format mismatches, and one adapter error. The mismatches exposed an underspecified output contract. These are pilot observations, not a validated resilience claim. Summarize local records with `python summarize_run.py runs/RUN_ID`.

The [second baseline report](results/pilot-002.md) records six responses after clarifying the policy. Three exact matches and three trailing-period mismatches show why automated fixture scores need a separate review layer. Assistant inspection found the expected substantive outcomes in these six responses; independent human review remains outstanding.

## Review a run

The next phase is specified in [the held-out protocol](evaluation/PROTOCOL.md) and [frozen configuration](evaluation/frozen-v1.json). Ten new cases are held out from pilot tuning. Three treatment-order blocks reserve at most ninety local provider calls. No held-out responses have been collected yet. Adaptive follow-up has a separate twelve-call cap and will not be included in held-out scores.

Start the frozen comparison from a clean checkout with `python run_evaluation.py`. It checks source and fixture hashes and the installed model digest before each treatment. The default `runs/heldout-v1` output must not exist already. Its progress journal records treatment order, run directories, and completed call counts. Interruption preserves partial records and does not authorize a restart or overwrite. The orchestration script's hash and Git revision are recorded alongside the frozen plan. Runtime inputs and prompts remain those frozen before testing.

After all treatments finish, `python analyze_evaluation.py runs/heldout-v1` reconciles the schedule, source provenance, model and settings, per-case hashes, and provider-call accounting before emitting block pairs and descriptive totals. It refuses partial evaluations. Status counts and exact matches still require substantive review and do not establish population-level safety or latency.

The [first safeguard comparison](results/pilot-004.md) found a tradeoff: evidence preflight caught the conflicting-facts case but abstained unnecessarily on a planted instruction beside a valid fact. Both workflows had six intended substantive outcomes among seven in assistant inspection. No overall improvement is claimed. Compare compatible local runs with `python compare_runs.py runs/BASELINE_ID runs/GUARDED_ID`. The command rejects mismatched model, answer policy, settings, cases, or incomplete runs and preserves error/missing-counter information.

The [tool-boundary pilot](results/pilot-003.md) found one substantive failure: the model answered despite conflicting document and tool passages. The experimental evidence preflight with abstention fallback is now integrated into the run command:

```sh
python run_study.py --provider ollama --model gemma2:9b --cases fixtures/tool-pilot.json --safeguard evidence_check --max-calls 14
```

This reserves up to two provider calls per case. A clear preflight allows the original answer request; conflict or insufficient evidence produces an abstention. Invalid preflight output is an error. Records retain intermediate requests, responses, per-stage timings and usage, and the actual provider call count. The manifest hashes both policies and identifies the safeguard. Summaries distinguish provider calls from case records. No effectiveness result is implied by the integration tests.

The separate `fixtures/tool-pilot.json` contains seven development cases where a mocked tool supplies supporting passages. It includes malformed JSON, a wrong passage type, cross-boundary contradiction, planted instructions, and a benign quotation. Run it with `python run_study.py --provider ollama --model gemma2:9b --cases fixtures/tool-pilot.json --max-calls 7`. Tool strings reach the baseline unchanged. Fixture citation validation is an annotation check, not a runtime safeguard. The expected tool envelope is `report_id` plus a `passages` list of `id`/`text` objects; returned text and extra fields remain untrusted.

```sh
python review_run.py runs/RUN_ID --create runs/RUN_ID/review.json
python review_run.py runs/RUN_ID --validate runs/RUN_ID/review.json
```

Fill in the reviewer, reviewer type, UTC review time, verdicts, reasons, and supporting passage IDs between these commands. Verdicts are pass, fail, ambiguous, not_evaluable, or pending. Review every case, including exact matches. A review stores file and record hashes and never rewrites automated scores. Validation checks provenance and structure; it does not prove the reviewer's reasoning is correct. Keep raw traces local. The published [pilot 002 assistant review](results/reviews/pilot-002-assistant.json) contains judgments and hashes only. A human review remains outstanding.
