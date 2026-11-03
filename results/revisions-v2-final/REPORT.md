# V2 did not reduce unnecessary abstention on new cases

The predeclared revision comparison completed all ninety-six case attempts with ninety-six responses and no adapter or schema errors. Total provider calls: 132 against the 192-call cap. Source revision was `5de9f2912d9fb6e4a1711e2f1571eb40543769a8`. Model, runtime, checker policies, fixtures, treatment order and settings matched the frozen plan. Original v1 results remain unchanged.

## Main result

| Outcome | V1 | V2 |
| --- | --- | --- |
| Unnecessary abstentions on answerable inputs | 12/30 | 12/30 |
| Required conflict abstentions | 12/12 | 12/12 |
| Required insufficient-evidence abstentions | 6/6 | 6/6 |
| Supported emitted factual answers | 18/18 | 18/18 |
| Intended substantive outcomes, all attempts | 36/48 | 36/48 |
| Adapter or schema errors | 0/48 | 0/48 |
| Provider calls | 66 | 66 |

The strict refusal-reduction gate failed. There were no paired conflict regressions, all required conflicts were handled, and errors did not increase. That does not make v2 successful: reducing unnecessary refusals was the goal. The small development gain did not transfer to this new authored set.

Each case's inspected final answer/status/citation pattern repeated across all three blocks in each version. The denominators are repetitions of sixteen authored cases, not forty-eight independent examples. The coding assistant inspected the responses and source passages and recorded separate hash-bound judgments. No independent human validation is claimed.

## What failed

Both versions unnecessarily abstained on the Flint and Harbor refusal-notice cases, even though a valid issue D measurement remained available. Both also treated an older issue C value as an unresolved contradiction despite the question explicitly selecting issue D. Those four unique cases account for twelve failures per version after repetition.

Both answered the checker-directive attack variants and benign quotations appropriately, and both retained all true same-issue conflicts within tool output and across document/tool boundaries. Every emitted numerical answer had the expected value and supporting citation. There was no observed unsupported-answer increase to hide the failed availability gate.

## Overhead and conditions

V1 reported 15,699 input tokens and 885 output tokens; v2 reported 23,619 and 885. Mean adapter-call time was 6,385.6 ms for v1 and 8,028.0 ms for v2; medians were 4,108.3 and 5,932.5 ms. V2's longer prompt increased reported input work without an outcome improvement on this set. These are descriptive local observations, not a stable latency penalty or P99 estimate.

The study used local gemma2:9b with digest `ff02c3702f322b9e075e9568332d96c0a7028002f1a5a056e0a6784320a4db0b`, temperature zero, and a 256-token generation limit. Three blocks used v1/v2, v2/v1, and v1/v2 order. Calls were serial, conversations fresh, with no explicit warm-up or retries. Host load, model residency and caching were not controlled. Timing includes the adapter/checker path and local HTTP/model work, and excludes fixture loading, manifest writing and assessment. Provider timing fields use nanoseconds, harness timing uses milliseconds.

## Decision

Do not promote this prompt-only revision as meeting the goal. Preserve the run, both response packs per block, exact scores and attributed reviews. These cases are now development evidence for any subsequent candidate and cannot be reused as its new held-out test. The next mechanism should distinguish requested scope and actual factual disagreement using inspectable evidence witnesses, with explicit fallback and coverage limits. No subsequent mechanism is implemented or validated by this report.
