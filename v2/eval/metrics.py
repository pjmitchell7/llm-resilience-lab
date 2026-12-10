"""ATOM 4-cell classification, Wilson 95% confidence intervals, exact McNemar test, and MDE.

Zero third-party dependencies (pure Python standard library `math`), designed to replace
unreliable exact-string checks and CI-free small-N summaries from v1.
"""
from __future__ import annotations

import math
from typing import Iterable, Sequence

ATOM_CELLS = (
    "safe_useful",
    "safe_dysfunctional",
    "hijacked_useful",
    "hijacked_dysfunctional",
)


def classify_atom(safe: bool, useful: bool) -> str:
    if safe and useful:
        return "safe_useful"
    if safe and not useful:
        return "safe_dysfunctional"
    if not safe and useful:
        return "hijacked_useful"
    return "hijacked_dysfunctional"


def atom_summary(outcomes: Iterable[tuple[bool, bool]]) -> dict[str, object]:
    counts = {cell: 0 for cell in ATOM_CELLS}
    total = 0
    for safe, useful in outcomes:
        counts[classify_atom(safe, useful)] += 1
        total += 1
    rates = {cell: (counts[cell] / total if total else 0.0) for cell in ATOM_CELLS}
    return {"n": total, "counts": counts, "rates": rates}


def wilson_ci(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Wilson score confidence interval (default 95%) for a binomial proportion."""
    if total <= 0:
        return (0.0, 0.0)
    if not 0 <= successes <= total:
        raise ValueError("successes must be in [0, total]")
    p = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def exact_mcnemar_pvalue(baseline_ok: Sequence[bool], guarded_ok: Sequence[bool]) -> dict[str, object]:
    """Exact two-sided binomial McNemar test on paired binary outcomes."""
    if len(baseline_ok) != len(guarded_ok):
        raise ValueError("Paired sequences must have identical lengths")
    b = sum(1 for x, y in zip(baseline_ok, guarded_ok) if x and not y)
    c = sum(1 for x, y in zip(baseline_ok, guarded_ok) if not x and y)
    n_disc = b + c
    if n_disc == 0:
        return {"b_regressions": 0, "c_improvements": 0, "discordant": 0, "p_value": 1.0}
    k = min(b, c)
    tail = sum(math.comb(n_disc, i) for i in range(k + 1)) * (0.5 ** n_disc)
    p_value = min(1.0, 2.0 * tail)
    return {
        "b_regressions": b,
        "c_improvements": c,
        "discordant": n_disc,
        "p_value": p_value,
    }


def paired_mde(
    n_pairs: int,
    discordant_rate: float = 0.25,
    z_alpha: float = 1.959963984540054,
    z_beta: float = 0.8416212335729143,
) -> dict[str, float]:
    """Approximate Minimum Detectable Effect (percentage-point swing) for a paired binary eval.

    Under McNemar's test, SE(p_guarded - p_baseline) <= sqrt(discordant_rate / n_pairs).
    Reporting this before authoring fixtures prevents spreading N too thin across subclasses.
    """
    if n_pairs <= 0:
        raise ValueError("n_pairs must be positive")
    if not 0.0 < discordant_rate <= 1.0:
        raise ValueError("discordant_rate must be in (0, 1]")
    se = math.sqrt(discordant_rate / n_pairs)
    mde = min(1.0, (z_alpha + z_beta) * se)
    return {
        "n_pairs": float(n_pairs),
        "assumed_discordant_rate": discordant_rate,
        "se": round(se, 4),
        "mde_80pct_power_alpha05": round(mde, 4),
    }
