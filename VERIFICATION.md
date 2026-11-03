# Verification checkpoint

Checked on 2026-11-03 against `ced567b8b4d40f01442078bdd3425123dd7e7b61`.

The dedicated verification clone was fast-forwarded from GitHub to that exact revision. Python 3.12.6 on Windows passed all fifty unittest checks. The ten-case held-out fixture validator passed and the frozen runtime/fixture byte check returned true. The earlier fresh-clone six-case stub run succeeded without changing tracked files. No additional model inference was used for this checkpoint.

[GitHub Actions run 41640283604](https://github.com/pjmitchell7/llm-resilience-lab/actions/runs/41640283604) passed both Windows and Linux jobs for the same revision. CI executes offline tests and fixture validation, not a model security evaluation.

Authenticated GitHub contents readback matched committed Git blob bytes for the frozen configuration, held-out fixture, held-out report, adaptive report, then-current review sheet, and fixed-candidate replay implementation. Ordinary text files may have local CRLF checkout endings; committed-byte comparison avoids confusing that with different content. The runtime source and preserved held-out fixture separately match their frozen byte hashes.

The source checkout was clean and matched main before this documentation checkpoint. The repository remained private. A bounded pattern check over seventy-seven tracked text files found no credential-pattern matches, tracked environment files, or em dashes. This is a publication hygiene check, not proof that an arbitrary future file is safe. Response-only exports were also inspected for their actual distinct texts before publication.

The empirical evidence remains the existing pilots, sixty held-out responses, and three adaptive candidates. No new outcome claim follows from green tests. Model/runtime defaults and host-state limits are documented in REPRODUCIBILITY.md. On 2026-11-03 the owner delegated final review decisions and withdrew the separate human-review gate. The request page was removed. Existing judgments remain attributed to their actual reviewer; independent human assessment and course approval are not claimed.
