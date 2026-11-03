# Reproducing the study

Fresh-checkout verification on 2026-11-03 used GitHub commit `64c99915f88dd3705d984efcbaf3aef4500e3d35` in a separate directory, Python 3.12.6 and Windows. All 49 tests passed, all three fixture sets validated, the frozen byte hashes matched, and the six-case abstaining stub wrote a run directory while leaving Git clean. GitHub Actions run 41639117650 passed Windows and Linux offline checks for that revision. These tests do not invoke a model.

```sh
python -m unittest discover -s tests -v
python resilience_lab.py
python resilience_lab.py --cases fixtures/tool-pilot.json
python resilience_lab.py --cases fixtures/heldout-v1.json
python run_study.py --provider stub --max-calls 6
```

For model reproduction, provide the locally installed model named in `evaluation/frozen-v1.json` and verify its digest. Model download and runtime installation are not performed by this project. The runtime implementation and defaults must be recorded for a new study. The original run captured Python/platform and model digest but did not snapshot the Ollama engine build, driver versions, context/seed defaults, exact device allocation, host load, or cache state. Byte-identical outputs on another machine are not guaranteed. Temperature zero is not a promise of universal determinism.

From a clean committed checkout, `python run_evaluation.py --output runs/NEW_NAME` verifies frozen runtime/fixture bytes and model digest and runs the three prescribed blocks, reserving at most ninety calls. Use a new local directory. Do not overwrite earlier output or treat another full execution as a continuation of the published call budget. `python analyze_evaluation.py runs/NEW_NAME` reconciles completed records. Review all answers using the fixture passages, including automated matches. Use the separate review tool to retain a reviewer's identity, reasoning and record hashes.

Published response packs permit inspection of final answers and checker decisions without the local request traces. They contain original-record hash references matching the review artifacts. Those references link the published files but do not let an outsider reconstruct every byte of the private local trace or authenticate provider execution. Re-running the harness is the way to collect independent model observations. The reports distinguish local measurements and attributed judgments. Final decisions were delegated by the owner; no independent human assessment is claimed.

The original fixture freeze used local CRLF bytes while Git initially normalized the JSON to LF. `.gitattributes` now preserves the frozen JSON exactly and checks Python out as LF. All staged frozen source/fixture bytes were checked against the recorded hashes before the preservation commit. No semantic fixture, prompt, generation setting, or local evaluation byte hash was changed by that packaging repair.

Adaptive follow-up is closed at three candidates and three actual calls. Its specs include previous-record hashes from that specific sequence. A separate reproduction should create a separately named protocol and ledger rather than pretend new results have the same hash chain. The current runner intentionally rejects replay into the closed local ledger. Keep adaptive observations out of held-out aggregates.

To reproduce the published inputs without reopening that ledger, run `python replay_candidates.py --output runs/NEW_FIXED_REPLAY`. It runs the three committed specifications with a six-call cap, requires the recorded model digest, and refuses an existing output directory. Its journal labels the work `fixed_candidate_replay`; original prior-result hashes describe historical selection, not the new results. It needs neither original local traces nor the original adaptive ledger. Offline tests exercise this path with a fake adapter. No new real-model replay was run to claim matching outcomes.

## Issue-scoping comparison

The v3 experiment has its own source/fixture freeze and final runner. Use `python run_scope_evaluation.py --output runs/NEW_SCOPE_COMPARISON` and then `python analyze_scope_evaluation.py runs/NEW_SCOPE_COMPARISON`. The runner refuses existing output and reserves 192 calls over two counterordered blocks. Eighteen fresh cases are reported separately from six observed controls. Do not mix development provider errors with final outcomes.

A separate checkout of c4264fd caught five new scripts whose Windows CRLF bytes matched the local freeze but had been normalized to LF in Git. The packaging repair preserves those exact already-frozen bytes with explicit attributes. It changes no runtime semantics, fixture, policy, configuration, freeze hash or running evaluation. The source commit alone at c4264fd needs that packaging repair for byte-exact reproduction; the frozen fingerprints identify the executed bytes. Both original studies and their raw-byte freezes remain unchanged.

The completed v3 run contains 96 responses and 130 provider calls. Its report separates eighteen fresh cases from six replay controls and retains all provider errors from the earlier development run separately. A GitHub checkout at ade7834 passed 72 offline tests, the original 67-file check, the 47-file prior-results check, and all three raw-byte freezes. The frozen runtime and candidate were not adjusted during final inference.
