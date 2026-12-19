"""
Wilson interval and Cohen's kappa, independently reimplemented from
`beefcake/evals.py` in MarinaWyss/evaluating-ai-systems -- for a failure
rate's confidence interval and for whether two human reviewers (or a
code check and a human label) agree on a rubric beyond chance.

Reworked over plain Python lists instead of `pandas.Series` (this
project's dependency-free-module convention), but the formulas and their
edge-case handling are kept faithful to the source rather than "fixed":
`cohens_kappa()` still returns 1.0 rather than dividing by zero when
`expected == 1` (both raters constant and identical -- trivial perfect
agreement, the only way chance-expected agreement can itself be 1.0).
"""

from __future__ import annotations

import math
from typing import List, Tuple


def wilson_interval(fails: int, n: int, z: float = 1.96) -> Tuple[float, float]:
    """95% (by default) Wilson interval for a rate like 8 failures out of 25."""
    if n == 0:
        return (0.0, 0.0)
    p = fails / n
    denom = 1 + z ** 2 / n
    center = (p + z ** 2 / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def failure_rate(labels: List[str], pass_label: str = "PASS", fail_label: str = "FAIL") -> dict:
    """One failure-mode column's count/rate/Wilson-interval summary -- the
    per-column row `beefcake/evals.py`'s `failure_rates()` builds for a
    whole dataframe, generalized here to one column at a time (the caller
    loops over failure modes, same shape as the source's own column list)."""
    cleaned = [str(label).strip().upper() for label in labels]
    n = sum(1 for label in cleaned if label in (pass_label, fail_label))
    fails = sum(1 for label in cleaned if label == fail_label)
    low, high = wilson_interval(fails, n)
    return {
        "fails": fails,
        "out_of": n,
        "rate": fails / n if n else None,
        "interval_95": (low, high) if n else None,
    }


def _clean(labels: List[str]) -> List[str]:
    return [str(label).strip().upper() for label in labels]


def raw_agreement(a: List[str], b: List[str]) -> float:
    """Plain share of positions where two reviewers' labels match."""
    if len(a) != len(b):
        raise ValueError(f"mismatched lengths: len(a)={len(a)}, len(b)={len(b)}")
    a, b = _clean(a), _clean(b)
    if not a:
        return 0.0
    return sum(1 for x, y in zip(a, b) if x == y) / len(a)


def cohens_kappa(a: List[str], b: List[str]) -> float:
    """Agreement corrected for chance. 0.0 = no better than chance, 1.0 =
    perfect. Negative is possible (worse than chance)."""
    if len(a) != len(b):
        raise ValueError(f"mismatched lengths: len(a)={len(a)}, len(b)={len(b)}")
    a, b = _clean(a), _clean(b)
    n = len(a)
    if n == 0:
        raise ValueError("cohens_kappa requires at least one labeled pair")
    observed = sum(1 for x, y in zip(a, b) if x == y) / n
    labels = set(a) | set(b)
    expected = sum(
        (sum(1 for x in a if x == label) / n) * (sum(1 for y in b if y == label) / n)
        for label in labels
    )
    if expected == 1:
        return 1.0
    return (observed - expected) / (1 - expected)
