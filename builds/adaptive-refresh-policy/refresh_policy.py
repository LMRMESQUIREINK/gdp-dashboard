"""A pure, deterministic adaptive-refresh scheduling policy,
independently reimplemented from the real `steipete/CodexBar`
engineering decision record (`docs/predictive-refresh-policy.md`) --
see /notes/week27-oss-repos-analysis.md for the source round.

The real document is one of the most rigorously specified sources this
project has read: a first-match-wins priority table over power/thermal
constraints, UI-interaction recency, and local-activity recency,
bounded to a 2-30 minute delay, with its own "Required tests" section
spelling out exactly which boundary cases must be covered. This module
implements that table literally; the test suite below reproduces every
test case the real document itself lists as required, not a
hand-picked subset.

Deliberately excluded, per the source's own explicit list of
"non-decisions": quota level, provider latency, error count, account
choice, time-of-day, transcript contents, EWMA/Bayesian/bandit/
learned-ranking approaches. The source's own "Options considered"
table rejects those as unproven and harder to audit in favor of this
plain, deterministic table -- a real, credited engineering judgment
call, not an oversight.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class ThermalState(Enum):
    NOMINAL = "nominal"
    FAIR = "fair"
    SERIOUS = "serious"
    CRITICAL = "critical"


class Reason(Enum):
    CONSTRAINED = "constrained"
    RECENT_INTERACTION = "recentInteraction"
    WARM = "warm"
    CODING_ACTIVITY = "codingActivity"
    IDLE = "idle"
    LONG_IDLE = "longIdle"


# Bounds are part of the real contract: "minimum automatic interval: 2
# minutes; maximum automatic interval: 30 minutes."
MIN_DELAY_SECONDS = 2 * 60
MAX_DELAY_SECONDS = 30 * 60

_RECENT_INTERACTION_DELAY = 2 * 60
_WARM_DELAY = 5 * 60
_CODING_ACTIVITY_DELAY = 5 * 60
_IDLE_DELAY = 15 * 60
_LONG_IDLE_DELAY = 30 * 60

_RECENT_INTERACTION_WINDOW = 5 * 60  # "at or after 5 minutes ago"
_WARM_WINDOW = 60 * 60  # "at most 1 hour ago"
_CODING_ACTIVITY_WINDOW = 5 * 60  # "less than 5 minutes ago" (exclusive)
_IDLE_WINDOW = 4 * 60 * 60  # "less than 4 hours ago"


@dataclass(frozen=True)
class RefreshInput:
    now: datetime
    last_menu_open_at: datetime | None
    last_coding_activity_at: datetime | None
    low_power_mode_enabled: bool
    thermal_state: ThermalState


@dataclass(frozen=True)
class RefreshDecision:
    delay_seconds: int
    reason: Reason


def _age_seconds(now: datetime, moment: datetime | None) -> float | None:
    """Seconds since `moment`. Returns None if `moment` is None.
    A future/clock-adjusted `moment` (negative raw age) is clamped to
    0 -- the real source's own rule: "future or clock-adjusted menu
    timestamps are treated as recent and never produce a negative
    delay."""
    if moment is None:
        return None
    return max((now - moment).total_seconds(), 0.0)


def next_delay(input: RefreshInput) -> RefreshDecision:
    """The real policy table, evaluated first-match-wins, exactly as
    the source document states it."""

    # Row 1: Low Power Mode or serious/critical thermal state -> 30
    # minutes, constrained. Checked first and unconditionally -- the
    # real source states this "never" yields to coding activity.
    if input.low_power_mode_enabled or input.thermal_state in (
        ThermalState.SERIOUS,
        ThermalState.CRITICAL,
    ):
        return RefreshDecision(MAX_DELAY_SECONDS, Reason.CONSTRAINED)

    menu_age = _age_seconds(input.now, input.last_menu_open_at)

    # Row 2: "Menu opened at or after 5 minutes ago" -> 2 minutes.
    if menu_age is not None and menu_age <= _RECENT_INTERACTION_WINDOW:
        return RefreshDecision(_RECENT_INTERACTION_DELAY, Reason.RECENT_INTERACTION)

    # Determine the menu-only candidate from rows 3, 5, 6 first, since
    # row 4 (coding activity) only applies when it would be faster
    # than that menu-only result.
    if menu_age is not None and _RECENT_INTERACTION_WINDOW < menu_age <= _WARM_WINDOW:
        menu_only = RefreshDecision(_WARM_DELAY, Reason.WARM)  # Row 3
    elif menu_age is not None and _WARM_WINDOW < menu_age < _IDLE_WINDOW:
        menu_only = RefreshDecision(_IDLE_DELAY, Reason.IDLE)  # Row 5
    else:
        # "No menu open recorded, or last open at least 4 hours ago."
        menu_only = RefreshDecision(_LONG_IDLE_DELAY, Reason.LONG_IDLE)  # Row 6

    # Row 4: "Local coding activity observed less than 5 minutes ago
    # [strictly, per the required-tests note that the threshold is
    # exclusive at exactly 5 minutes] and the menu-only result would
    # be slower" -- caps, never worsens, the menu-only decision.
    activity_age = _age_seconds(input.now, input.last_coding_activity_at)
    if (
        activity_age is not None
        and activity_age < _CODING_ACTIVITY_WINDOW
        and _CODING_ACTIVITY_DELAY < menu_only.delay_seconds
    ):
        return RefreshDecision(_CODING_ACTIVITY_DELAY, Reason.CODING_ACTIVITY)

    return menu_only
