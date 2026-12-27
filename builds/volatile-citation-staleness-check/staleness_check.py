"""
A standalone, dependency-free Python module checking whether a piece of
content citing a live, externally-tracked, VOLATILE metric (revenue, MRR,
user count -- anything that legitimately fluctuates, unlike a count that
only ever grows) discloses a snapshot date for that citation, and how far
the metric has drifted by the time someone actually re-checks it.

Built from a real finding in "I Reverse Engineered a $60K MRR AI Startup
with NotebookLM and Claude Code" (learnwithmeai.com): the article cites
SEOBOT's TrustMRR profile ($60,098 MRR, 807 active subscriptions, $1.7M
all-time) as its central credibility claim, with no "as of" date anywhere
in the text or the screenshot caption. Re-checking the real, live TrustMRR
profile at analysis time (Dec 22, 2026 sync, ~5 days before this check)
found MRR at $26,319 -- a real 56% drop. See
`/notes/reverse-engineer-startup-notebooklm-analysis.md`.

## Why this is a different shape of finding from a listicle star-count drop

`/builds/listicle-integrity-checker/`'s own cross-snapshot check flags a
GitHub star count DECREASING between two dated article snapshots, because
stars essentially never go down on their own -- any decrease is itself
the anomaly. MRR is not like that: a real company's MRR legitimately rises
and falls all the time, so a decrease by itself proves nothing. What makes
an MRR citation misleading isn't the direction of its drift -- it's citing
a volatile number AS CURRENT EVIDENCE with no snapshot date attached, so a
reader who checks the primary source later (as this check did, five days
after the data was synced) has no way to know the figure was ever accurate,
or when.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class StalenessVerdict(str, Enum):
    CURRENT = "current"  # drift within tolerance -- not a finding
    DRIFTED_DISCLOSED = "drifted_disclosed"  # drift beyond tolerance, but a snapshot date was given
    DRIFTED_UNDATED = "drifted_undated"  # drift beyond tolerance, NO snapshot date -- the real risk
    IMPROVED_UNDATED = "improved_undated"  # current value is HIGHER than claimed, no snapshot date
    NOT_ASSESSABLE = "not_assessable"  # a current reading could not be obtained at all


@dataclass(frozen=True)
class VolatileMetricClaim:
    """One claim, in the content being checked, about a live external
    metric. `discloses_snapshot_date` must come from whoever actually read
    the document -- this module never infers it from the claim's value
    alone, the same "the caller supplies what it already knows" discipline
    as `partial_capture_check.CaptureEvidence.is_partial`.
    """

    metric_name: str
    claimed_value: float
    discloses_snapshot_date: bool
    source_description: Optional[str] = None  # e.g. "TrustMRR profile screenshot"


@dataclass(frozen=True)
class CurrentReading:
    """A real, independently-obtained re-check of the same metric. `value`
    of ``None`` means the re-check could not be completed (the source was
    unreachable, or the entity could no longer be located) -- a genuinely
    different condition from a reading that confirms no drift.
    """

    value: Optional[float]
    checked_at: str
    source_description: str


@dataclass(frozen=True)
class StalenessReport:
    verdict: StalenessVerdict
    drift_fraction: Optional[float]  # signed: negative = dropped, positive = grew
    note: str


def check_staleness(
    claim: VolatileMetricClaim,
    current: CurrentReading,
    tolerance: float = 0.15,
) -> StalenessReport:
    """Compares a claimed value against a current re-check. `tolerance` is
    the fraction of drift treated as ordinary fluctuation rather than a
    finding worth flagging (default 15%). Direction is always stated
    explicitly -- a drop and a rise are different findings about different
    things, the same "check which way an error runs before naming it"
    discipline this project applies elsewhere: a drop means the cited
    figure now overstates reality; a rise means it understated it, and is
    never framed as misleading in the same way a drop is.
    """
    if current.value is None:
        return StalenessReport(
            verdict=StalenessVerdict.NOT_ASSESSABLE,
            drift_fraction=None,
            note=(
                f"No current reading of {claim.metric_name!r} could be obtained from "
                f"{current.source_description}, so drift cannot be computed."
            ),
        )

    if claim.claimed_value == 0:
        raise ValueError("claimed_value of zero makes a fractional drift meaningless")

    drift = (current.value - claim.claimed_value) / claim.claimed_value

    if abs(drift) <= tolerance:
        return StalenessReport(
            verdict=StalenessVerdict.CURRENT,
            drift_fraction=drift,
            note=(
                f"{claim.metric_name} claimed at {claim.claimed_value:,.0f}; current reading "
                f"{current.value:,.0f} ({current.source_description}, {current.checked_at}) is within "
                f"the {tolerance:.0%} tolerance -- not a finding."
            ),
        )

    direction = "dropped" if drift < 0 else "grown"
    magnitude = f"{abs(drift):.1%}"

    if drift > 0:
        return StalenessReport(
            verdict=StalenessVerdict.IMPROVED_UNDATED if not claim.discloses_snapshot_date else StalenessVerdict.CURRENT,
            drift_fraction=drift,
            note=(
                f"{claim.metric_name} claimed at {claim.claimed_value:,.0f} has since {direction} by "
                f"{magnitude} to {current.value:,.0f} ({current.source_description}, {current.checked_at}). "
                "The original claim understates the present reality -- not misleading in the usual "
                "direction, but still worth noting as an undated, now-superseded figure."
                if not claim.discloses_snapshot_date
                else "A snapshot date was disclosed, so this reads as an accurate historical figure, "
                "not a current one."
            ),
        )

    if claim.discloses_snapshot_date:
        return StalenessReport(
            verdict=StalenessVerdict.DRIFTED_DISCLOSED,
            drift_fraction=drift,
            note=(
                f"{claim.metric_name} claimed at {claim.claimed_value:,.0f} has since {direction} by "
                f"{magnitude} to {current.value:,.0f} ({current.source_description}, {current.checked_at}), "
                "but the claim disclosed its own snapshot date, so a reader is not misled about when "
                "the figure applied -- a real drift, but a disclosed one."
            ),
        )

    source_note = f" ({claim.source_description})" if claim.source_description else ""
    return StalenessReport(
        verdict=StalenessVerdict.DRIFTED_UNDATED,
        drift_fraction=drift,
        note=(
            f"{claim.metric_name} is cited at {claim.claimed_value:,.0f}{source_note} with no snapshot "
            f"date disclosed anywhere. A current reading ({current.source_description}, "
            f"{current.checked_at}) found {current.value:,.0f} -- a {magnitude} {direction} figure. "
            "A reader checking the primary source now sees a materially different number with no way "
            "to know the cited figure was ever accurate or when."
        ),
    )
