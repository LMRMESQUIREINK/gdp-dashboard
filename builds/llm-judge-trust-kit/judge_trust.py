"""llm-judge-trust-kit.

A standalone, dependency-free Python reimplementation of five mechanisms
from `MarinaWyss/evaluating-ai-systems` (the companion repo for her "AI
Evals Full Course") for deciding whether an LLM judge -- or an LLM-
generated before/after comparison -- can actually be trusted, read
directly from the repo's real `beefcake/judge.py` and `beefcake/evals.py`
rather than guessed at from its README. Full analysis:
`/notes/evaluating-ai-systems-analysis.md`.

    tpr_tnr               how often does the judge agree with human labels?
    rogan_gladen          correct an observed pass rate for an imperfect judge
    corrected_pass_rate   the same, with a bootstrap 95% interval
    mcnemar_exact         did a prompt/model change really fix more than it broke?
    swap_test             does a pairwise judge have a position bias?
    position_bias_rate    summarizes swap_test's rows into one rate

Every formula below is a faithful, independently-reimplemented port -- not
copied line for line, but checked to reproduce the same arithmetic,
including the one subtlety easy to miss on a casual read: the real
`corrected_pass_rate()` feeds `rogan_gladen()` the TPR/TNR that `tpr_tnr()`
already rounded to 3 decimals, on every bootstrap resample, not the raw
unrounded rates -- reproduced here rather than "fixed," since the point
is fidelity to what the real tool actually computes.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional, Sequence

PASS, FAIL = "PASS", "FAIL"


def _clean(labels: Iterable) -> list[str]:
    return [str(x).strip().upper() for x in labels]


# ---------------------------------------------------------------------------
# Can you trust the judge's PASS/FAIL verdicts?
# ---------------------------------------------------------------------------

def tpr_tnr(human: Sequence, judge: Sequence) -> dict:
    """PASS is the positive class.

    TPR: of the traces humans passed, the share the judge also passed.
    TNR: of the traces humans failed, the share the judge also failed.
    A judge verdict that isn't PASS or FAIL counts as wrong either way,
    and is reported separately as "judge_errors" rather than silently
    dropped from the denominator.
    """
    human = _clean(human)
    judge = _clean(judge)
    if len(human) != len(judge):
        raise ValueError(f"human ({len(human)}) and judge ({len(judge)}) must be the same length")
    p_idx = [i for i, h in enumerate(human) if h == PASS]
    n_idx = [i for i, h in enumerate(human) if h == FAIL]
    tpr = (sum(judge[i] == PASS for i in p_idx) / len(p_idx)) if p_idx else float("nan")
    tnr = (sum(judge[i] == FAIL for i in n_idx) / len(n_idx)) if n_idx else float("nan")
    rates = {
        "TPR": round(tpr, 3) if tpr == tpr else float("nan"),
        "TNR": round(tnr, 3) if tnr == tnr else float("nan"),
        "human_pass": len(p_idx),
        "human_fail": len(n_idx),
    }
    errors = sum(1 for i in (p_idx + n_idx) if judge[i] not in (PASS, FAIL))
    if errors:
        rates["judge_errors"] = errors
    return rates


def rogan_gladen(observed_pass_rate: float, tpr: float, tnr: float) -> float:
    """The judge reports `observed_pass_rate`. Estimate the true pass rate,
    correcting for the judge's own known sensitivity (TPR) and specificity
    (TNR). Needs TPR + TNR > 1 -- a judge no better than a coin flip can't
    be corrected for, and this also catches NaN (e.g. a labeled test set
    with no FAIL examples, so TNR was never measurable)."""
    if not (tpr + tnr > 1):
        raise ValueError("TPR + TNR must be above 1 (the judge must be better than chance).")
    return min(1.0, max(0.0, (observed_pass_rate + tnr - 1) / (tpr + tnr - 1)))


@dataclass(frozen=True)
class CorrectedPassRate:
    observed: float
    corrected: Optional[float]
    interval_95: Optional[tuple]


def corrected_pass_rate(
    test_human: Sequence,
    test_judge: Sequence,
    production_judge: Sequence,
    n_boot: int = 2000,
    seed: int = 0,
) -> CorrectedPassRate:
    """Correct the judge's production pass rate for its own known TPR/TNR,
    with a 95% bootstrap interval covering both sources of uncertainty:
    the labeled test set (how well-estimated TPR/TNR really are) and the
    production verdicts (how precisely the observed rate is known).

    Each bootstrap draw re-estimates TPR/TNR from a resample of the test
    set, rounds them the same way `tpr_tnr()` always does, and only then
    calls `rogan_gladen()` -- the real repo's `corrected_pass_rate()` does
    this too, since it calls `tpr_tnr()` internally rather than computing
    TPR/TNR directly; reproduced here rather than smoothed over, since an
    independent reimplementation exists to match what the real tool
    computes, not an idealized version of it.
    """
    rng = random.Random(seed)
    h = _clean(test_human)
    j = _clean(test_judge)
    prod = _clean(production_judge)
    if len(h) != len(j):
        raise ValueError("test_human and test_judge must be the same length")

    def estimate(hs: list[str], js: list[str], ps: list[str]) -> Optional[float]:
        rates = tpr_tnr(hs, js)
        observed = sum(p == PASS for p in ps) / len(ps)
        try:
            return rogan_gladen(observed, rates["TPR"], rates["TNR"])
        except (ValueError, TypeError):
            return None

    point = estimate(h, j, prod)
    boots: list[float] = []
    for _ in range(n_boot):
        idx = [rng.randrange(len(h)) for _ in h]
        pidx = [rng.randrange(len(prod)) for _ in prod]
        e = estimate([h[i] for i in idx], [j[i] for i in idx], [prod[i] for i in pidx])
        if e is not None and e == e:
            boots.append(e)
    boots.sort()
    low = boots[int(0.025 * len(boots))] if boots else None
    high = boots[int(0.975 * len(boots)) - 1] if boots else None
    observed = sum(p == PASS for p in prod) / len(prod)
    return CorrectedPassRate(
        observed=round(observed, 3),
        corrected=round(point, 3) if point is not None else None,
        interval_95=(round(low, 3), round(high, 3)) if boots else None,
    )


# ---------------------------------------------------------------------------
# Did a change really fix more than it broke?
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class McNemarResult:
    fixed: int
    broke: int
    p_value: float


def mcnemar_exact(before: Sequence, after: Sequence) -> McNemarResult:
    """Compares two runs on the SAME questions, counting only the ones that
    flipped. `fixed` = FAIL before, PASS after; `broke` = PASS before, FAIL
    after. Returns the two-sided exact binomial p-value on the flips alone
    -- unchanged cases (PASS->PASS, FAIL->FAIL) carry no information about
    whether the change helped or hurt, so they're correctly excluded from
    both `n` and the test itself, not just from the counts."""
    before = _clean(before)
    after = _clean(after)
    if len(before) != len(after):
        raise ValueError("before and after must be the same length")
    fixed = sum(1 for b, a in zip(before, after) if b == FAIL and a == PASS)
    broke = sum(1 for b, a in zip(before, after) if b == PASS and a == FAIL)
    n = fixed + broke
    if n == 0:
        p = 1.0
    else:
        k = min(fixed, broke)
        tail = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
        p = min(1.0, 2 * tail)
    return McNemarResult(fixed=fixed, broke=broke, p_value=round(p, 4))


# ---------------------------------------------------------------------------
# Does a pairwise judge have a position bias?
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SwapTestRow:
    question: str
    pick_first_order: str   # "A", "B", or "?"
    pick_second_order: str  # "A", "B", or "?"
    consistent: bool


def swap_test(
    pairs: Sequence[dict],
    judge_fn: Callable[[str, str, str], str],
) -> list[SwapTestRow]:
    """Judges each (Question, Answer A, Answer B) pair in both orders. A
    position-bias-free judge picks the same ANSWER both times, regardless
    of which slot ("1" or "2") it was shown in.

    `judge_fn(question, reply_1, reply_2)` must return "1", "2", or any
    other value for "unclear" -- the same contract the real repo's own
    `pairwise_judge()` has, so a live LLM call can be dropped in directly,
    or a deterministic stub for testing (see test_judge_trust.py for both
    a position-biased and a position-bias-free stub)."""
    rows: list[SwapTestRow] = []
    for pair in pairs:
        question, a, b = pair["Question"], pair["Answer A"], pair["Answer B"]
        first = judge_fn(question, a, b)     # A shown first
        second = judge_fn(question, b, a)    # B shown first
        pick_1 = {"1": "A", "2": "B"}.get(first, "?")
        pick_2 = {"1": "B", "2": "A"}.get(second, "?")
        rows.append(SwapTestRow(
            question=question, pick_first_order=pick_1, pick_second_order=pick_2,
            consistent=(pick_1 == pick_2 and pick_1 != "?"),
        ))
    return rows


def position_bias_rate(rows: Sequence[SwapTestRow]) -> dict:
    """The real repo's `swap_test()` returns raw per-pair rows and leaves
    summarizing them to the reader; this is the summary it doesn't give.
    `unclear` counts pairs where at least one order produced "?" -- those
    are neither evidence of bias nor evidence against it, so they're
    reported separately rather than folded into "inconsistent"."""
    if not rows:
        raise ValueError("no rows to summarize")
    unclear = sum(1 for r in rows if r.pick_first_order == "?" or r.pick_second_order == "?")
    decided = [r for r in rows if r.pick_first_order != "?" and r.pick_second_order != "?"]
    inconsistent = sum(1 for r in decided if not r.consistent)
    return {
        "pairs": len(rows),
        "unclear": unclear,
        "decided": len(decided),
        "inconsistent": inconsistent,
        "inconsistency_rate": round(inconsistent / len(decided), 3) if decided else None,
    }
