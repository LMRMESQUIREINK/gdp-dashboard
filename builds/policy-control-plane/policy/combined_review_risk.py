"""
Copied from /builds/test-integrity-guard/combined_review_risk.py
unmodified except for import paths (adjusted to this package's
`policy.` namespace) -- same cross-build-reuse convention as every
other copied-in module in this project (prop_firm_*.py into
trading-jarvis, okf_navigator.py across three builds).

Composes the two checks this build now has -- test_integrity_guard.py's
`same_session_risk()` (did an implementation change arrive alongside a
test-softening finding?) and independent_verification_check.py's
`check_independent_verification()` (did the review step that was
supposed to catch that actually use independent evidence?) -- into one
verdict, rather than leaving a caller to combine two booleans and an
enum by hand every time.

The two checks answer genuinely different questions and neither implies
the other: a session can soften its own tests with no review step
anywhere in the picture (same_session_risk alone), or a review can be
non-independent on a change that never touched tests at all
(independent_verification_check alone, no test-softening risk). This
module exists because the single MOST dangerous combination -- a
same-session test-softening risk that a non-independent review also
failed to catch -- deserves its own name and its own severity, not just
"two separate flags happened to both be true."
"""

from __future__ import annotations

from enum import Enum

from policy.independent_verification_check import IndependenceVerdict
from policy.test_integrity_guard import same_session_risk


class CombinedRiskVerdict(Enum):
    # Neither risk signal present.
    NO_RISK_SIGNALS = "no_risk_signals"
    # A same-session implementation+test-softening risk exists, but the
    # review step used genuinely independent evidence -- real coverage
    # (not a guarantee of catching the softening, but a real second
    # validation path existed).
    INDEPENDENT_REVIEW_MITIGATES = "independent_review_mitigates"
    # The worst case: a same-session test-softening risk, AND the review
    # step never ran independent evidence either -- nothing in the
    # pipeline had a real chance of catching the problem.
    UNMITIGATED_HIGH_RISK = "unmitigated_high_risk"
    # No test-softening/implementation-change risk detected, but the
    # review still wasn't independent -- a real process gap worth
    # flagging even though nothing concrete slipped through this time.
    REVIEW_GAP_NO_IMPLEMENTATION_RISK = "review_gap_no_implementation_risk"


def assess_combined_risk(
    implementation_changed: bool,
    test_softened: bool,
    independence_verdict: IndependenceVerdict,
) -> CombinedRiskVerdict:
    same_session = same_session_risk(implementation_changed, test_softened)
    independent = independence_verdict == IndependenceVerdict.GENUINELY_INDEPENDENT

    if same_session and not independent:
        return CombinedRiskVerdict.UNMITIGATED_HIGH_RISK
    if same_session and independent:
        return CombinedRiskVerdict.INDEPENDENT_REVIEW_MITIGATES
    if not same_session and not independent:
        return CombinedRiskVerdict.REVIEW_GAP_NO_IMPLEMENTATION_RISK
    return CombinedRiskVerdict.NO_RISK_SIGNALS
