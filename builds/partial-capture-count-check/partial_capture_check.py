"""
Generalizes a real finding from the ReStructure AI RUTHLESS GATE round
(/builds/restructure-ai-gate/, finding deepest-est-01): a headline count
claim ("nine departments") can't be confirmed OR refuted against a capture
(a screenshot, a PDF-text extract, a page render) that shows evidence of
being partial -- a visible scrollbar/fade, a truncated line, a cut-off page
range. Counting fewer named items than claimed is not automatically a false
claim; it depends entirely on whether the capture that did the counting was
known to be complete.

The same shape of problem shows up with the opposite polarity too: finding
MORE confirmed items than a headline claims is the less common but equally
real "understatement" direction this project has documented repeatedly
(n8n's "1500+ integrations" vs. its real node count; Cline's real JetBrains
plugin; ds4's undercounted model list) -- so this module reports that
direction explicitly too, rather than only ever looking for overclaiming.

This module never infers whether a capture is partial on its own -- that
judgment (a scrollbar was visible, a page range was skipped, pdftotext
wrapped a line) has to come from whoever did the actual looking. The
caller supplies what it already knows; this module only applies the
correct logic to it, the same "the caller supplies what it already knows,
the module never guesses" discipline this project's
assessment.AssessmentRequest.gate_declined_scopes and
pitch_cost_disclosure_check's caller-supplied feature keyword already
apply elsewhere.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Sequence


class Verdict(str, Enum):
    CONFIRMED = "CONFIRMED"
    OVERSHOOT = "OVERSHOOT"
    CONSISTENT_BUT_UNCONFIRMED = "CONSISTENT_BUT_UNCONFIRMED"
    CONTRADICTED = "CONTRADICTED"
    NOT_ASSESSABLE = "NOT_ASSESSABLE"


@dataclass(frozen=True)
class CaptureEvidence:
    """What the caller actually knows about whether the capture is complete.

    is_partial=True  -- a specific, named reason to believe items beyond
                        what was counted might exist (a cutoff, a scrollbar,
                        a skipped page range). `reason` is required.
    is_partial=False -- the caller affirms the capture covers the claim's
                        full stated scope (the whole page was rendered, the
                        whole document was read, nothing was skipped).
    is_partial=None  -- genuinely not established either way. The honest
                        default when nobody has checked.
    """

    is_partial: Optional[bool]
    reason: Optional[str] = None

    def __post_init__(self) -> None:
        if self.is_partial is True and not (self.reason and self.reason.strip()):
            raise ValueError(
                "CaptureEvidence(is_partial=True) must carry a specific, "
                "named reason -- 'might be more' is an opinion, not evidence. "
                "Per the gate's own rule: every stop names a file:line, a "
                "command, or a named outside source, never an opinion."
            )


@dataclass(frozen=True)
class CheckResult:
    verdict: Verdict
    claimed_count: int
    confirmed_count: int
    gap: int  # claimed - confirmed; negative means confirmed exceeds claimed
    explanation: str


def _validate_counts(claimed_count: int, confirmed_count: int) -> None:
    if claimed_count < 0 or confirmed_count < 0:
        raise ValueError("counts must be non-negative")


def check_count_claim(
    claimed_count: int,
    confirmed_count: int,
    capture: CaptureEvidence,
) -> CheckResult:
    """Apply the correct verdict logic to a claimed-count-vs-confirmed-count pair.

    The core property this generalizes, proven by the test suite: the exact
    same (claimed_count, confirmed_count) pair reaches a DIFFERENT verdict
    depending on what `capture` says -- the same "two zeros on the same page
    can mean opposite things" discipline the ruthless-gate skill applies to
    its own count tables' up/down/flat direction flag.
    """
    _validate_counts(claimed_count, confirmed_count)
    gap = claimed_count - confirmed_count

    if confirmed_count > claimed_count:
        return CheckResult(
            verdict=Verdict.OVERSHOOT,
            claimed_count=claimed_count,
            confirmed_count=confirmed_count,
            gap=gap,
            explanation=(
                f"Confirmed {confirmed_count} against a claim of "
                f"{claimed_count} -- an understatement in the claim, the "
                "less common direction, stated as such rather than treated "
                "as overclaiming."
            ),
        )

    if confirmed_count == claimed_count:
        return CheckResult(
            verdict=Verdict.CONFIRMED,
            claimed_count=claimed_count,
            confirmed_count=confirmed_count,
            gap=gap,
            explanation=(
                f"Confirmed exactly {confirmed_count}, matching the claim of "
                f"{claimed_count}. Whether the capture was partial doesn't "
                "matter here -- enough was already found to satisfy the claim."
            ),
        )

    # confirmed_count < claimed_count
    if capture.is_partial is True:
        return CheckResult(
            verdict=Verdict.CONSISTENT_BUT_UNCONFIRMED,
            claimed_count=claimed_count,
            confirmed_count=confirmed_count,
            gap=gap,
            explanation=(
                f"Confirmed {confirmed_count} of a claimed {claimed_count} -- "
                f"short by {gap}, but the capture is known partial ({capture.reason}). "
                "This can be neither confirmed nor refuted from what was "
                "actually captured; kept as a coverage limitation, never "
                "scored as a false headline claim, per the gate's own rule "
                "that no finding may rule on a figure coverage says was not "
                "verified."
            ),
        )

    if capture.is_partial is False:
        return CheckResult(
            verdict=Verdict.CONTRADICTED,
            claimed_count=claimed_count,
            confirmed_count=confirmed_count,
            gap=gap,
            explanation=(
                f"Confirmed {confirmed_count} of a claimed {claimed_count} -- "
                f"short by {gap} -- against a capture affirmed COMPLETE. "
                "A real gap: there was nothing left uncaptured that could "
                "explain the shortfall."
            ),
        )

    return CheckResult(
        verdict=Verdict.NOT_ASSESSABLE,
        claimed_count=claimed_count,
        confirmed_count=confirmed_count,
        gap=gap,
        explanation=(
            f"Confirmed {confirmed_count} of a claimed {claimed_count} -- "
            f"short by {gap} -- but whether the capture was complete or "
            "partial was never established. Genuinely unknown rather than "
            "a finding either way."
        ),
    )


def check_item_list_claim(
    claimed_count: int,
    confirmed_items: Sequence[str],
    capture: CaptureEvidence,
) -> CheckResult:
    """Same logic as check_count_claim, but takes a list of named items
    instead of a bare count, so the result can also report exactly what
    was (and wasn't) confirmed -- useful when the items have names, like
    the ReStructure AI diagram's six department boxes.
    """
    result = check_count_claim(claimed_count, len(confirmed_items), capture)
    items_note = f" Confirmed items: {list(confirmed_items)}."
    return CheckResult(
        verdict=result.verdict,
        claimed_count=result.claimed_count,
        confirmed_count=result.confirmed_count,
        gap=result.gap,
        explanation=result.explanation + items_note,
    )


@dataclass(frozen=True)
class MetricClaim:
    """One stated value for a named metric, with enough of its own context
    to anchor a finding -- where in the document it appeared and what it
    was attributed to (a person, a date, a qualifier like "as of April
    2026"). Two MetricClaims are "the same metric" purely by the caller
    grouping them together -- this module never infers that two different
    phrasings refer to the same real-world quantity; that judgment, like
    CaptureEvidence.is_partial above, has to come from whoever actually
    read the document."""

    value: float
    label: str
    location: str


@dataclass(frozen=True)
class ConsistencyResult:
    consistent: bool
    distinct_values: tuple
    claims: tuple
    explanation: str


def check_metric_value_consistency(claims: Sequence[MetricClaim]) -> ConsistencyResult:
    """Generalizes a real finding from the "9 Must-Have Skills for Codex in
    2026" round: the same article states OpenAI Codex CLI's weekly-active-user
    count as "~4 million... confirmed by Sam Altman on April 8, 2026" in its
    body text, and as "3 million weekly active users as of April 2026" in its
    own FAQ -- two different numbers for the same metric and the same
    stated time window, within one document, neither cross-referencing the
    other. This is a different shape from check_count_claim above: that one
    checks a document's claim against an external count the caller did;
    this one checks two of a document's OWN claims against each other,
    needing no external count at all.

    This is NOT the same finding class as listicle-integrity-checker's
    cross-document metric-drift check (two DIFFERENT dated articles
    reporting a growing star count over time, where a difference is
    expected and the question is only whether it moved the right
    direction) -- here, both claims describe the SAME reference point with
    no time elapsed between them, so any difference is a contradiction,
    not drift.
    """
    if len(claims) < 2:
        raise ValueError("need at least two claims to compare for consistency")

    distinct_values = tuple(sorted({c.value for c in claims}))
    if len(distinct_values) == 1:
        return ConsistencyResult(
            consistent=True,
            distinct_values=distinct_values,
            claims=tuple(claims),
            explanation=(
                f"All {len(claims)} claims agree on {distinct_values[0]!r} -- "
                "consistent, not a finding."
            ),
        )

    detail = "; ".join(f"{c.location}: {c.value!r} ({c.label})" for c in claims)
    return ConsistencyResult(
        consistent=False,
        distinct_values=distinct_values,
        claims=tuple(claims),
        explanation=(
            f"{len(distinct_values)} different values stated for what the "
            f"caller grouped as the same metric: {detail}. A real internal "
            "contradiction, not drift over time -- neither claim cites or "
            "reconciles the other."
        ),
    )


def _main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Check a headline count claim against a confirmed count and "
            "whether the capture that produced it is known partial."
        )
    )
    parser.add_argument("claimed_count", type=int)
    parser.add_argument("confirmed_count", type=int)
    parser.add_argument(
        "--partial",
        choices=["true", "false", "unknown"],
        default="unknown",
        help="whether the capture is known partial, known complete, or unestablished",
    )
    parser.add_argument(
        "--reason",
        default=None,
        help="required if --partial=true: the specific, named evidence of truncation",
    )
    args = parser.parse_args()

    is_partial = {"true": True, "false": False, "unknown": None}[args.partial]
    try:
        capture = CaptureEvidence(is_partial=is_partial, reason=args.reason)
        result = check_count_claim(args.claimed_count, args.confirmed_count, capture)
    except ValueError as exc:
        print(f"Error: {exc}")
        return 1

    print(f"Verdict: {result.verdict.value}")
    print(f"Claimed: {result.claimed_count}  Confirmed: {result.confirmed_count}  Gap: {result.gap}")
    print(result.explanation)
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
