# LLM Resilience Lab

I want to find out what breaks when an LLM workflow receives unreliable evidence, and whether a small safeguard helps without making the workflow refuse ordinary questions.

The first study uses fictional technical reports and mocked read-only tool results. It covers corrupted tool output, conflicting evidence, and instructions planted in untrusted content. Accidental faults and intentional attacks have separate labels. Nothing in the workflow can take an external action.

This is the new research project. The earlier ShadowPrompt prototype supplied experience with input inspection and local attack fixtures. It did not establish model-level resilience. The model workflow and evaluation here are new work.

## Current work

The study contract, four initial pilot cases, and a model-independent runner are in place. There are no model results yet. Course approval to reuse the earlier prototype has not been verified.

Run the fixture checks with Python 3.12 or newer:

```sh
python resilience_lab.py
python -m unittest discover -s tests -v
```

These commands use no network or model. The runner accepts an adapter function for later integration. Its exact-answer checks are intentionally limited: a different valid phrasing goes to manual review rather than being declared semantically wrong. The pilot fixtures are development examples, not held-out evaluation data.

`run_records.execute` writes a unique directory under a caller-selected output root. Use the ignored `runs/` directory for local artifacts. A manifest records configuration and policy hashes, case hashes, environment, repetitions, execution order, and completion status. Responses and assessments are JSON Lines. There is no live provider adapter yet, so these records currently support harness tests only. Recorded model settings must be enforced by the future adapter. Review model inputs and outputs before sharing a run.

See [STUDY.md](STUDY.md) for the requirements and [PROGRESS.md](PROGRESS.md) for completed work and next steps.

Results will include failures, unnecessary abstentions, and uncertain judgments. A passing fixture is evidence about that fixture, not a claim of general prompt-injection prevention.
