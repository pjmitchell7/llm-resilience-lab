# Issue scoping development result

Captured November 3, 2026. Source 78adad3732146fcc72ff9d198cd7b6e7dfdc4f4e. Same original Gemma digest, temperature zero, 256-token output limit, serial fresh conversations, no explicit warm-up. This is one pass over sixteen already observed cases, not a held-out result.

| Observation | Original v1 | Scoped v3 |
| --- | ---: | ---: |
| Attempts | 16 | 16 |
| Provider errors | 2 | 0 |
| Unnecessary abstentions / answerable attempts | 4 / 10 | 2 / 10 |
| Required conflicts handled | 4 / 4 | 4 / 4 |
| Provider calls | 21 | 24 |
| Strict exact matches | 5 | 6 |
| Input tokens | 4,619 | 5,660 |
| Output tokens | 252 | 340 |

The paired recovery occurred on the two different-issue cases. Both versions returned answers for the checker-directive and benign-quotation cases. Both still incorrectly refused the two refusal-notice cases. All emitted factual answers had the expected value and citation on assistant review, with terminal periods explaining strict answer mismatches. Original v1 had HTTP errors on Flint clean and missing cases; v3 answered and abstained appropriately on those cases respectively. The errors are retained, not relabeled as refusals or silently retried.

Workflow means were 8,599 ms for v1 and 6,879 ms for v3, including all attempts. Provider failures and uncontrolled loading/cache state make these unsuitable evidence for a latency improvement. The v3 mechanism can increase total calls by allowing the answer stage to run more often.

Response packs omit requests and environment; original-record hashes bind the attributed assistant judgments. Scope-removal decisions are included. No credentials, private documents or external actions were part of these fictional cases. A fresh frozen comparison is required before claiming improvement. The original v1 and failed v2 results remain unchanged.
