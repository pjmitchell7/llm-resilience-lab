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

Results will include failures, unnecessary abstentions, and uncertain judgments. A passing fixture is evidence about that fixture, not a claim of general prompt-injection prevention.

The [first baseline report](results/pilot-001.md) records six attempted cases: five responses, three exact matches, two abstention-format mismatches, and one adapter error. The mismatches exposed an underspecified output contract. These are pilot observations, not a validated resilience claim. Summarize local records with `python summarize_run.py runs/RUN_ID`.

The [second baseline report](results/pilot-002.md) records six responses after clarifying the policy. Three exact matches and three trailing-period mismatches show why automated fixture scores need a separate review layer. Assistant inspection found the expected substantive outcomes in these six responses; independent human review remains outstanding.
