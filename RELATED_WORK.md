# Where this study fits

Source check: 2026-11-03. These notes are based on the linked primary abstract/publication pages, not a full reproduction or full-paper methodological review. The project does not claim to invent fault injection, prompt-injection evaluation, or a separate evidence-check prompt.

## Attacks through tool data

Debenedetti et al., [AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents](https://arxiv.org/abs/2406.13352v3), 2024, evaluates agents operating over untrusted tool data. Its extensible environment includes ordinary tasks, security cases, defenses, and adaptive attacks. The authors also report that agents can fail legitimate tasks without attacks.

That supports measuring task utility separately from attack success here. Our workflow is much narrower: fictional report questions and mocked read-only tool results, with no action-taking agent. We do not run AgentDojo or compare our local scores against its benchmark results. The relationship is methodological, not an imported dataset or reproduced defense.

## Fault tolerance and repeatability

Aayush Gupta, [ReliabilityBench: Evaluating LLM Agent Reliability Under Production-Like Stress Conditions](https://arxiv.org/abs/2601.06112v1), 2026 preprint, separates repeated-execution consistency, robustness to task perturbations, and tolerance of controlled tool/API faults. Its abstract describes partial responses and schema drift among fault conditions.

Our matched clean/altered cases and repeated blocks follow an existing reliability-testing direction. This project does not implement the paper's reliability surface, task domains, architectures, or production-readiness claims. Our small authored corpus and one local model support a limited case study only. We have not independently verified the paper's reported experiments.

## Conflicting sources

Cattan et al., [(D)RAGged Into a Conflict: Detecting and Addressing Conflicting Sources in Retrieval-Augmented LLMs](https://research.google/pubs/dragged-into-a-conflict-detecting-and-addressing-conflicting-sources-in-retrieval-augmented-llms/), 2025, distinguishes types of source conflict and defines desired behavior for them. The publication abstract describes expert annotation and experiments with explicit conflict information.

This matters because abstention is a requirement chosen for our unresolved, equally scoped contradictions, not a universal answer to every disagreement. A newer authoritative revision or a difference in units might require reconciliation instead. Our fixtures intentionally omit a trusted precedence rule. The current safeguard uses a separate check prompt; it is not a reproduction of this paper's benchmark or method.

## Contribution and limits

The intended contribution is a reproducible, inspectable experiment on one bounded workflow: which injected input failures violate specified requirements, whether one selected safeguard changes the outcome, and what it costs in unnecessary abstention and overhead. The pilot already exposed both an evaluator mismatch and a safeguard availability regression. Those negative observations belong in the result.

The current related-work coverage is selective. A final course submission should distinguish this abstract-level orientation from a full literature review. No novelty or general security certification follows from these references. None of this research reading changes the frozen evaluation prompts, cases, or treatment order.
