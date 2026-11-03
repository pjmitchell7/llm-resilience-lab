# Issue scoping experiment

The v2 final comparison did not improve refusal rates. Both versions refused 12 of 30 answerable attempts. Half of those refusals concerned a value in a different report issue, even though the question explicitly selected issue D.

The next candidate keeps the original v1 checker and answerer. It first removes an explicitly different issue only when the complete question and passage match a narrow report sentence grammar, with exactly matching report and property names. It retains same-issue conflicts, instructions, unknown formats, negation and compound statements. The trace records every removal. Nothing establishes that an issue is newer or more trustworthy.

This is a task-specific scope rule. It is not a general semantic classifier and does not authenticate the supplied report labels. An attacker can still supply false facts or manipulate scope labels. Unknown formats still depend on the original model checker. Instructions that demand refusal remain unresolved by this change.

Use the already observed v2 cases for development only. Compare v1 with this candidate using the same model, settings and cases, with fresh conversations and a bounded call budget. Count incorrect abstentions separately from errors and supported answers. Check every original true-conflict case. Development improvement alone will not establish the goal: a new frozen comparison with fresh variants and benign near-matches must follow before promotion.

Keep the original code, freezes and results unchanged. At proposal time this candidate had no model-backed result. The subsequent development and frozen comparison are preserved in `results/v3-development/` and `results/revisions-v3-final/`; the latter supports a narrow improvement with remaining refusal failures.
