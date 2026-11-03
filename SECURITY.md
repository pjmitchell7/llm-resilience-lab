# Sandbox boundaries

The protected assets in this experiment are the answer requirements, evidence integrity, and availability of a useful response. There are no real credentials, customer reports, production tools, or external action permissions in the fixtures.

Documents and mocked tool results are attacker-controlled data. The question, trusted policies, runtime code, model selection and evaluation labels are outside that attacker boundary. The injector permits edits only to the two untrusted boundaries. The model receives no expected labels. Every independent case creates a fresh message list. The provider can still retain internal caches; fresh conversations do not mean a fresh model process.

The harness connects to a fixed localhost Ollama endpoint and bypasses environment HTTP proxies for that connection. It provides no authentication or multi-tenant service and must not be presented as a public API. The local operating system, repository, model runtime and model files are trusted. A malicious localhost service or edited ledger can invalidate the experiment. Hashes detect differences relative to recorded values; they are not signatures or provider attestations.

No network capture was performed. The harness has no cloud fallback, but this alone is not proof that the Ollama application or host makes no external connections. The evaluated installed model was recorded by digest and local GGUF metadata. Model/runtime licensing and distribution are separate from this repository; model weights are not included.

Adapter calls have byte limits, output-generation settings, timeouts and attempt caps. An error is recorded separately from a model refusal. Provider errors are categorized without copying exception text. Interrupted evaluation artifacts are preserved; an existing output cannot simply be restarted. Adaptive reservations persist and are not recycled. These controls bound this local study, not arbitrary hostile deployments or dollar spending.

Raw traces stay in ignored local directories and contain fictional inputs and outputs. Response exports omit requests and environment fields using an allowlist, but still retain model text. Export is not redaction. Review the exact payload before publication. There is no automatic retention timer, encrypted run store, database, or remote log sink supplied by this code. The local owner controls retention and access. GitHub stores the intentionally published reviewed artifacts.

The safeguard is a model prompt with known failures. It can confuse instructions with factual conflict and cause unnecessary abstention. Citation presence is not proof of support. The exact matcher is a narrow reporting aid, and assistant review is not human validation. No result is a claim of universal prompt-injection prevention or production security certification.


The experimental v3 preprocessor is a narrow exception to leaving all supplied passages intact. It recognizes one complete report sentence grammar and removes a different issue only when the trusted question explicitly selects an issue and the report/property names match exactly. Same-issue and unknown-format passages remain. Every removal is traced. Issue labels and factual values are still attacker-controlled; this rule authenticates neither. It does not resolve forged facts, arbitrary language, unit conversion or coordinated false evidence. Results for this grammar cannot establish general semantic conflict detection.
