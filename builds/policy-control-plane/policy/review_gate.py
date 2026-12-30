"""The "2-3 week" follow-up on test-integrity-guard's
independent_verification_check.py: wiring the independence/test-
softening mechanisms into a REAL governance gate in this build, not
just a standalone classifier, per
/notes/agentic-software-factories-analysis.md's own article ("Verify
and Quality Engineering" + "Governance and Security Layer" are meant to
compose, not sit side by side unused).

Where this sits relative to write_tiers.py, deliberately, not
redundantly: `guard_write()` answers "how much commit friction does
this write need" (immediate/confirm/step_up), independent of what
produced the payload. `guard_code_change_write()` below answers a
different, earlier question specific to code changes: "did this change
actually get a real, independent review before it's even offered to
`guard_write()` at all" -- a code change whose own review was a same-
session rubber stamp never reaches the tier classifier in the first
place.

Deliberately narrow: this module only decides whether to let a code
change PROCEED to the normal write-tier flow. It does not replace
`guard_write()`/`commit_write()` -- a change that clears this gate still
goes through staging, confirmation, and (for step_up) fresh
re-verification exactly as before.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Optional

from policy.combined_review_risk import CombinedRiskVerdict, assess_combined_risk
from policy.evidence_collector import collect_evidence_from_commands
from policy.independent_verification_check import (
    IndependenceVerdict,
    VerificationRecord,
    check_independent_verification,
)
from policy.test_integrity_guard import compare_test_files
from policy.write_tiers import TierRule, WriteStager, guard_write


class ReviewRiskTooHigh(RuntimeError):
    """Raised when a code change's combined review risk is
    UNMITIGATED_HIGH_RISK: a same-session implementation-change-plus-
    test-softening signal that the review step ALSO failed to catch
    with independent evidence. Never silently downgraded to a lower
    tier or allowed through with a warning -- the whole point of this
    gate is that this specific combination is refused, not merely
    logged."""

    def __init__(self, verdict: CombinedRiskVerdict, reason: str) -> None:
        super().__init__(
            f"code change refused before reaching the write-tier flow: "
            f"combined review risk is {verdict.value} -- {reason}"
        )
        self.verdict = verdict


@dataclass(frozen=True)
class CodeChangeReview:
    """Everything needed to assess one code change's review risk,
    gathered from what a real pipeline would already have on hand: the
    before/after source of the test file the change touches, and the
    real shell-command transcripts the implementer and reviewer each
    actually ran (per evidence_collector.py's own caller-supplies-what-
    it-knows discipline -- this module never infers commands that
    weren't actually run)."""

    before_test_src: str
    after_test_src: str
    implementer_commands: list[str]
    reviewer_commands: list[str]
    implementation_changed: bool = True


def assess_code_change_review(review: CodeChangeReview) -> tuple[CombinedRiskVerdict, str]:
    """Pure assessment, no gating -- lets a caller inspect the verdict
    and reason without necessarily enforcing it (useful for dashboards/
    dry runs), separate from `guard_code_change_write()`'s enforcement."""
    integrity_report = compare_test_files(review.before_test_src, review.after_test_src)
    test_softened = not integrity_report.is_clean

    record = VerificationRecord(
        implementer_evidence=collect_evidence_from_commands(review.implementer_commands, "impl"),
        reviewer_evidence=collect_evidence_from_commands(review.reviewer_commands, "rev"),
    )
    independence_result = check_independent_verification(record)

    verdict = assess_combined_risk(
        implementation_changed=review.implementation_changed,
        test_softened=test_softened,
        independence_verdict=independence_result.verdict,
    )
    reason = (
        f"test_softened={test_softened} ({integrity_report.summary() if test_softened else 'clean'}); "
        f"reviewer_independence={independence_result.verdict.value} ({independence_result.reason})"
    )
    return verdict, reason


def guard_code_change_write(
    *,
    stager: WriteStager,
    rules: list[TierRule],
    operation: str,
    payload: dict[str, Any],
    actor: str,
    review: CodeChangeReview,
) -> dict[str, Any]:
    """The real enforcement entry point: assesses the code change's
    combined review risk FIRST, raising ReviewRiskTooHigh and never
    calling `guard_write()` at all if the risk is UNMITIGATED_HIGH_RISK.
    Any other verdict proceeds to the normal write-tier flow exactly as
    `guard_write()` already does it, with the computed verdict attached
    to the result for transparency/audit."""
    verdict, reason = assess_code_change_review(review)
    if verdict == CombinedRiskVerdict.UNMITIGATED_HIGH_RISK:
        raise ReviewRiskTooHigh(verdict, reason)

    result = guard_write(stager=stager, rules=rules, operation=operation, payload=payload, actor=actor)
    result["review_risk"] = verdict.value
    result["review_reason"] = reason
    return result
