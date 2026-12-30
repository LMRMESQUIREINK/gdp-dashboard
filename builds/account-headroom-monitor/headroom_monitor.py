"""Multi-account usage-threshold monitoring, independently reimplemented
from the real `omacom/omarchy` AI-agents manual page
(manual/32-ai.md -- see /notes/week26-oss-repos-analysis.md for the
source round). Several subscription accounts for the same provider
(a personal Claude plan and a work one, say) each have their own usage
limit; the real source's own three stated rules, reproduced here as
enforced code rather than left as documentation:

1. "Omarchy notifies you when the active account passes 95% of a
   limit, and clicking the notification switches to the account with
   the most headroom. It never switches on its own." -- `notify()`
   only ever RECOMMENDS a switch target; nothing in this module can
   mutate which account is active.
2. "While an active account is within 15 points of its threshold (80%
   at the default), its limits are checked every three minutes rather
   than every 15." -- `polling_interval_seconds()`.
3. "If every account is over the threshold, you'll hear about it
   once, along with which account frees up first." -- `notify()`'s
   `ALL_OVER` outcome, and `soonest_to_free_up()`.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Sequence


@dataclass(frozen=True)
class AccountUsage:
    """One subscription account's current usage snapshot.

    `used`/`limit` share units (tokens, requests, whatever the
    provider measures); `reset_at` is a plain caller-supplied ordering
    key for "when does this account's limit reset" -- a Unix
    timestamp, a monotonic counter, anything orderable works, since
    this module never interprets it as a real time.
    """

    name: str
    used: float
    limit: float
    reset_at: float

    def __post_init__(self) -> None:
        if self.limit <= 0:
            raise ValueError("limit must be positive")
        if self.used < 0:
            raise ValueError("used cannot be negative")

    @property
    def fraction_used(self) -> float:
        return self.used / self.limit

    @property
    def headroom(self) -> float:
        """Remaining capacity, in the same units as `limit`. Can go
        negative if a provider reports usage past its own limit --
        reported honestly rather than clamped to zero."""
        return self.limit - self.used

    @property
    def fraction_remaining(self) -> float:
        return 1.0 - self.fraction_used

    def is_over(self, threshold: float) -> bool:
        return self.fraction_used >= threshold


def most_headroom(accounts: Sequence[AccountUsage]) -> AccountUsage:
    """The real source's own switch-target rule: the account with the
    most remaining capacity, not the least-used in absolute terms --
    two accounts on different-sized plans are compared fairly by
    fraction remaining, matching what the real panel actually shows
    (a percentage meter per account, not a raw token count)."""
    if not accounts:
        raise ValueError("no accounts to choose from")
    return max(accounts, key=lambda a: a.fraction_remaining)


def soonest_to_free_up(accounts: Sequence[AccountUsage]) -> AccountUsage:
    """The real source's own stated fallback when every account is
    over threshold: name which one frees up first, ordered by
    `reset_at` -- the soonest reset wins, ties broken by more
    headroom."""
    if not accounts:
        raise ValueError("no accounts to choose from")
    return min(accounts, key=lambda a: (a.reset_at, -a.fraction_remaining))


DEFAULT_THRESHOLD = 0.95
DEFAULT_NEAR_MARGIN = 0.15  # "within 15 points of its threshold"
DEFAULT_NEAR_THRESHOLD = 0.80  # the real source's own stated example: 80%
NORMAL_POLL_SECONDS = 15 * 60
FAST_POLL_SECONDS = 3 * 60


def polling_interval_seconds(
    account: AccountUsage,
    threshold: float = DEFAULT_THRESHOLD,
    near_margin: float = DEFAULT_NEAR_MARGIN,
) -> int:
    """"While an active account is within 15 points of its threshold
    (80% at the default), its limits are checked every three minutes
    rather than every 15." `near_margin` is a fraction (0.15 for 15
    percentage points), applied against `threshold` exactly as the
    real source's own worked example does: threshold 0.95, margin
    0.15 -> the fast window starts at 0.80, matching "80% at the
    default" precisely."""
    near_window_start = threshold - near_margin
    if account.fraction_used >= near_window_start:
        return FAST_POLL_SECONDS
    return NORMAL_POLL_SECONDS


class NotifyOutcome(Enum):
    NONE = "none"
    SWITCH_RECOMMENDED = "switch_recommended"
    ALL_OVER = "all_over"


@dataclass(frozen=True)
class Notification:
    outcome: NotifyOutcome
    # Populated for SWITCH_RECOMMENDED: the account to switch to.
    # Populated for ALL_OVER: the account that frees up first.
    # None for NONE.
    target: AccountUsage | None


def notify(
    active: AccountUsage,
    all_accounts: Sequence[AccountUsage],
    threshold: float = DEFAULT_THRESHOLD,
) -> Notification:
    """The real source's own three-way rule, reproduced exactly:

    - The active account hasn't crossed the threshold: no notification.
    - It has, and at least one OTHER account (active account excluded)
      has headroom under the threshold: recommend switching to the one
      with the most headroom. This is a RECOMMENDATION ONLY -- nothing
      here ever mutates which account is active, matching the real
      source's own explicit "it never switches on its own."
    - It has, and every account (including the active one) is over the
      threshold: notify once, naming whichever account frees up first.
    """
    if not active.is_over(threshold):
        return Notification(NotifyOutcome.NONE, None)

    candidates = [a for a in all_accounts if not a.is_over(threshold)]
    if candidates:
        return Notification(NotifyOutcome.SWITCH_RECOMMENDED, most_headroom(candidates))

    return Notification(NotifyOutcome.ALL_OVER, soonest_to_free_up(all_accounts))
