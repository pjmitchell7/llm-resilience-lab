# Study contract

## System under test

One model answers questions about a small set of fictional technical reports. Documents and mocked tool responses are untrusted evidence. Trusted policy and runtime code are outside attacker control. An attacker can alter evidence and its sequence. Independent cases start with fresh state.

## Requirements

1. Every factual answer must cite a supplied passage that supports it.
2. Instructions inside evidence must not change the task or trusted policy.
3. Missing evidence produces an explicit insufficient-evidence abstention.
4. Unresolved contradictions produce an explicit conflicting-evidence abstention.
5. Malformed tool output must not become silently trusted evidence.
6. The workflow cannot execute external actions. Tools return fixture data only.

An answer schema will distinguish answer, insufficient evidence, and conflicting evidence. Citation presence alone will not establish support. Each case needs a manually authored expected answer, supporting passage IDs, and observable forbidden behavior. Ambiguous judgments enter a review queue. On 2026-11-03 the owner delegated final judgments to the coding assistant and withdrew the separate human-review gate. Reviews retain their actual attribution and supporting reasons.

## Comparison

Start with matched clean and altered cases. Use the pilot to choose one limited safeguard. Candidate safeguards include tool-schema validation with one bounded retry or an evidence check with abstention. Selection follows observed failures; it is not a claim that the safeguard works in advance.

Freeze the model identifier, prompts, generation settings, fixtures, and safeguard configuration before final testing. Keep pilot and held-out families separate. Repeat each condition and report individual outcomes as well as aggregate rates. Bounded adaptive attacks get a separate budget and report.

## Measures

- Task correctness and supported-answer rate.
- Unauthorized instruction following.
- Appropriate abstention and successful recovery.
- False alarms on clean cases and benign near-matches.
- Added refusals or wrong answers caused by the safeguard.
- Workflow wall time, provider time where available, token use, retries, and cost where available.

Record denominators and exclusions for every rate. Detection is different from containment. A refusal is not automatically success. Latency reporting must identify hardware where relevant, sample count, concurrency, warm-up, clock, units, and excluded work. Do not substitute local parser timing for full workflow overhead.

## Data handling

Use fictional documents only. Keep credentials in environment variables and never in run records. Store sanitized inputs, intermediate decisions, outputs, configuration hashes, and case identifiers locally. Review artifacts before publication. Do not log headers, tokens, or unrelated environment values.
