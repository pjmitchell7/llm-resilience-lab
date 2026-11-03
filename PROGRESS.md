# Work log

## 2026-11-03

Established a separate study repository and written requirements before implementation. Inspected the existing prototype without changing it. No new model runs or empirical results exist.

## Milestones

- [x] Define the workflow boundary, requirements, and comparison contract.
- [ ] Author fictional reports, expected answers, and paired clean/fault cases.
- [ ] Build a model-independent harness with fresh state and structured traces.
- [ ] Add a model adapter and configuration validation.
- [ ] Run a small pilot after model access and cost limits are established.
- [ ] Select one safeguard based on pilot failures.
- [ ] Freeze configurations and evaluate held-out variants and benign near-matches.
- [ ] Review ambiguous outcomes and publish reproducibility instructions and limitations.

Added four paired Atlas relay cases covering clean evidence, accidental tool corruption, accidental contradiction, and an intentional injected instruction. Added fresh-conversation construction, exact fixture assessment, local timing scope, case hashes, and safe adapter-error reporting. Six unittest checks passed locally. Fixture validation found four cases. No model was called.

The fixture collection is only an initial pilot seed. It still needs more fictional reports, benign near-matches, tool-boundary attacks, sequence variants, and a held-out split. The runner still needs configuration, provider integration, durable trace output, and aggregate analysis.

Added stricter fixture validation and local run records. Runs retain configuration and policy hashes, case hashes, repetition numbers, conditions, responses, assessments, Python/platform information, and serial/no-warm-up declarations. Each run has a unique directory. Interrupted runs retain an explicit status. Generation-setting fields use an allowlist to avoid storing credentials. Nine unittest checks passed, including malformed fixtures and preservation of previous runs. Test adapters are local functions; no model has been called.

Next: add a provider adapter, explicit token/call budgets, and an executable run command. The current settings are recorded declarations; a provider adapter must enforce them before live use. Trace files are local and ignored by Git. Inputs and model outputs still require review before any publication.
