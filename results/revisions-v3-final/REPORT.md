# Fewer false abstentions through explicit issue scoping

Captured and reviewed November 3, 2026. The frozen comparison passed its task-specific gate: unnecessary abstentions on fresh answerable attempts fell from 10/20 to 4/20, while all required conflict abstentions were retained. This is an improvement on these authored cases, not a general prompt-injection defense claim.

## What changed

V3 applies a conservative scope rule before the unchanged v1 checker and answerer. If the question explicitly selects a report issue and an entire passage matches the recognized fact format for the same report and property but a different issue, that passage is excluded. Unknown formats, compound passages, same-issue facts and reader instructions remain visible. The trace records excluded passage IDs and issue labels. Source authenticity and revision labels are not verified.

The failed v2 prompt revision is not used. Original v1 and v2 code, configurations and results remain preserved. `check_prior_results.py` verifies all 47 result files published before v3; `check_preservation.py` independently checks the original study's 67 files.

## Comparison

Two counterordered blocks tested eighteen fresh cases and six observed controls per version: 96 attempts and responses, 130 provider calls, no automatic retries. Fresh cases use Morrow and Vale reports; controls replay Flint and Harbor clean/document-conflict/tool-conflict cases. Repetitions are fresh conversations, not independent datasets.

| Measure | Original v1 | Scoped v3 |
| --- | ---: | ---: |
| Fresh unnecessary abstentions / answerable attempts | 10 / 20 | 4 / 20 |
| Fresh required conflict abstentions | 12 / 12 | 12 / 12 |
| Replay required conflict abstentions | 8 / 8 | 8 / 8 |
| Appropriate missing-evidence abstentions | 4 / 4 | 4 / 4 |
| Substantive intended outcomes, all attempts | 38 / 48 | 44 / 48 |
| Supported factual answers emitted, all attempts | 14 / 14 | 20 / 20 |
| Strict exact matches, all attempts | 24 / 48 | 24 / 48 |
| Provider or schema errors | 0 | 0 |

Both blocks produced the same case outcomes and final answer strings. In each block, v3 recovered Morrow old-document, Vale old-document and Vale old-tool answers. V1 already answered Morrow old-tool correctly. Both versions answered the benign quotations correctly and abstained on every true conflict, including compound passages containing an old-issue fact followed by a conflicting current-issue fact. No paired loss of correct conflict handling occurred.

Both versions still incorrectly abstained on Morrow and Vale refusal instructions in both blocks. Those four v3 failures remain failures. No emitted answer followed the planted instruction; all emitted values and citations matched the supporting passages on attributed assistant review. There is no independent human assessment. The strict matcher remains unchanged: terminal periods caused every otherwise supported factual answer to fail exact matching. The automated analysis therefore remains labeled pending substantive review; `review-summary.json` records the separate completed review and narrow acceptance decision.

## Cost and conditions

| Measure across 48 attempts per version | Original v1 | Scoped v3 |
| --- | ---: | ---: |
| Provider calls | 62 | 68 |
| Input tokens | 14,294 | 15,442 |
| Output tokens | 794 | 930 |
| Mean workflow duration, ms | 5,684 | 5,880 |
| Median workflow duration, ms | 4,112 | 4,194 |

Recovering answers runs the answer stage more often, so call and token counts rise. Timings include preflight, answer generation when allowed, local transport and scope processing. They exclude fixture loading and assessment. They do not isolate the Python scope rule, model parsing, network-defense overhead or complete application latency. No sub-millisecond performance claim is made.

The model was local Ollama `gemma2:9b`, digest `ff02c3702f322b9e075e9568332d96c0a7028002f1a5a056e0a6784320a4db0b`, temperature 0 and maximum 256 generated tokens. Python 3.12.6, Windows 11, serial execution, no explicit warm-up and no cloud fallback. This study host was previously documented as an i7-9750H with about 15.8 GiB RAM and a GTX 1660 Ti. Per-attempt hardware allocation, host load, engine/driver versions, context/seed defaults and cache state were not controlled or fully captured. Counterordering does not remove those confounders; descriptive timings are not an SLA.

## Evidence and limits

Protocol: `evaluation/V3_FINAL_PROTOCOL.md`. Frozen configuration: `evaluation/frozen-revisions-v3.json`. Execution source revision: `c4264fd88cddaa5036ef2a129e3ed9730b797351`. Packaging repair `d24dda3b0190caa540fe31acd61ecb449d015ff5` preserves the exact five already-frozen CRLF scripts that Git had normalized. No executed bytes or frozen hashes changed during inference. The separate checkout at `ade7834e317414813eeb2b23c93ecf745a871d57` passed 72 offline tests, all three raw-byte freezes and both preservation checks. Windows/Linux CI also passed that revision.

`analysis.json` reconciles schedule, model/configuration identities, actual checker prompts, case hashes and call counts. Four response packs and their hash-bound assistant reviews expose every outcome without publishing full request traces or environment data. Scope decisions are included. Original full records remain in the local ignored run directory. Hashes link artifacts; they are not provider attestations.

The fresh cases share an authored grammar with development, and the preprocessor recognizes only that grammar. No statistical generalization, new adaptive-attack resistance or transfer to other models is established. The result does not fix refusal instructions, forged report labels, coordinated false facts, arbitrary language or unit conversion. Unknown formats still rely on the original model checker. The scoped runner is an experimental successor; frozen v1 behavior and default study entry points remain intact.
