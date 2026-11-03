# Study delivery audit

Audit date: 2026-11-03. Completion concerns the experiment and its evidence, not a claim that the tested system always meets its requirements.

| Proposal requirement | Evidence | Status |
| --- | --- | --- |
| Requirements before implementation | Initial STUDY.md commit 815b115 | Implemented |
| Fictional reports, expected answers and supporting passages | Three fixture files and annotation tests | Implemented for bounded corpus |
| One model-backed sandbox, no external actions | Local adapter, fixed endpoint, model digest, response packs | Implemented; host/runtime trusted |
| Corruption, contradiction and adversarial instructions | Pilot and held-out cases with separate intent labels | Evaluated on authored cases |
| Document/tool injection and ordered edits | Boundary-restricted injector and adaptive provenance | Implemented; no general multi-turn agent claim |
| Matched baseline pilot | Reports pilot-001 through pilot-003 | Completed |
| Safeguard chosen from pilot evidence | Conflict observation, evidence preflight, pilot-004 | Completed; availability regression preserved |
| Freeze, repeated testing and state reset | Frozen hashes, three-block journal, sixty records, fresh-message tests | Completed with documented line-ending packaging repair |
| Held-out variants and benign near-matches | Ten new cases across two families, three repetitions | Completed; narrow and same-author corpus |
| Bounded adaptive follow-up | Closed three-candidate ledger, three actual calls | Completed separately from held-out scores |
| Correctness, instruction following, abstention, false alarms and overhead | Per-condition report, responses, decisions, usage and timings | Reported with limited denominators |
| Outcome review | Hash-bound judgments, response packs and reasons; owner delegated final decisions on 2026-11-03 | Completed as delegated review; no independent human assessment claimed |
| Failures become regressions | Observed-failure tests | Reporting regressions implemented; no model repair claimed |
| Reproduction package | Source, configs, fixtures, evidence, fresh-clone checks and CI; separately labeled fixed-candidate replay | Main experiment verified; replay tested offline without original ledger |
| Related work without novelty claim | RELATED_WORK.md | Selective primary-abstract orientation; not full literature review |
| Preserve earlier work and update GitHub | Separate repository and incremental commits | Observed |

Final automated verification is recorded in VERIFICATION.md: latest code revision tested from GitHub, Windows/Linux CI passed, and key uploaded artifacts matched committed bytes. The owner explicitly delegated final review decisions on 2026-11-03. The separate human-review gate was withdrawn and its request page removed. Existing reviewer identities and judgments remain accurate; no independent human assessment is claimed.

Course approval, independent benchmark validation, broad attack coverage, hosted-service controls, and a complete literature review are not established and are not implied by fixture results.
