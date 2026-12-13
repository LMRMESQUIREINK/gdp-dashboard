"""Failure Classification & Bookkeeping dispatch table.

Independent reimplementation of freellmapi's real "Failure Classification
& Bookkeeping" table and the model-level failure benching / empty-
completion exemption rules around it -- docs/en/architecture/
01-routing-and-bandit-scoring.md section 9 ("Fallback Loop & Exhaustion
Diagnostics"), read directly against commit dc8228c (unchanged from the
round that built bandit_router.py). Nothing here is copied from the real
TypeScript source; every rule below was re-derived from reading the real
doc's table and prose, then independently reimplemented.

This is the "two-week" move from round 1's own "Deliberately not built"
list: a dispatch table around network-call failure handling, closer in
kind to ai-system-design-toolkit's provider_breaker.py (a generic
closed/open/half-open circuit breaker) than to bandit_router.py's
Thompson-sampling scoring algorithm -- built as its own module since it
implements freellmapi's specific multi-key/multi-model fallback-loop
semantics, which provider_breaker.py's generic breaker does not cover
(it has no notion of "skip this key only" vs. "skip this whole model"
vs. "skip this whole platform").

The real table (section 9), transcribed verbatim from the doc before any
code was written:

    | Error                        | Skip         | Cooldown                 | Model Penalty | Limit Learning |
    |-------------------------------|--------------|--------------------------|---------------|-----------------|
    | 401 invalid key                | key only     | 5 min                    | no            | no              |
    | 402 payment required            | key only     | 24h                      | no            | no              |
    | 403 account suspended          | key on every model of platform; platform for this request | 24h | no | no |
    | 403 model forbidden            | model        | 24h                      | light (1)*    | no              |
    | 429 daily exhausted            | model+key    | Retry-After, else next UTC midnight (Gemini: next midnight Pacific, never shorter) | heavy (3)* | yes |
    | 429 transient (rpm/tpm)        | key only     | 90s / escalation ladder  | heavy (3)*    | yes             |
    | 5xx / timeout / transport      | platform     | 90s / ladder             | light (1)*    | no              |
    | empty completion (reasoning)   | key only     | exempt (until 3 in a row)| no           | no              |
    | context too large              | model        | --                       | no            | yes (context window) |
    | response_format ignored        | model        | --                       | no            | no              |

    * Only when no other usable key of the model remains. With provider-
      moment attribution on (routing_provider_moment_attribution), 429 /
      5xx / timeout / transport failures get no model penalty.

    - Model-level failure benching (#806): 3 retryable failures across
      keys within 15 min -> bench model on all its keys for 10 min
      (heuristic, probe-eligible). Key- and account-scoped failures
      (401, 402, account suspended) and APINex check-in do not count.
    - Empty-completion streak limit (#751): 3 consecutive reasoning-
      truncated completions on same model+key lifts the exemption.

Two places where the source text leaves a real gap, both stated plainly
rather than silently resolved, consistent with this project's standing
discipline for every under-specified real-source detail:

  1. The real "escalation ladder" for 429-transient / 5xx-timeout-
     transport cooldowns is never given exact values beyond "90s /
     escalation ladder" -- this module's ESCALATION_LADDER_SECONDS is
     this build's own reasonable doubling schedule (90, 180, 360, 720,
     1440), not something confirmed from the real source.
  2. "3 retryable failures across keys" for model benching doesn't say
     whether the 3 failures must be on 3 distinct keys, or just 3
     qualifying events for the model regardless of key -- this module
     counts any 3 qualifying events within the window, on any key(s),
     which is the more conservative (easier-to-trigger) reading; the
     "probe-eligible" detail is similarly under-specified beyond that
     one phrase, and this module's single-probe-per-bench-cycle
     mechanism is this build's own reasonable interpretation of it.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

try:
    from zoneinfo import ZoneInfo

    _PACIFIC = ZoneInfo("America/Los_Angeles")
except Exception:  # pragma: no cover - sandbox-dependent
    _PACIFIC = None


class ErrorKind(Enum):
    INVALID_KEY = "401_invalid_key"
    PAYMENT_REQUIRED = "402_payment_required"
    ACCOUNT_SUSPENDED = "403_account_suspended"
    MODEL_FORBIDDEN = "403_model_forbidden"
    DAILY_EXHAUSTED = "429_daily_exhausted"
    RATE_LIMITED_TRANSIENT = "429_transient"
    SERVER_ERROR = "5xx_timeout_transport"
    EMPTY_COMPLETION = "empty_completion"
    CONTEXT_TOO_LARGE = "context_too_large"
    RESPONSE_FORMAT_IGNORED = "response_format_ignored"


class SkipScope(Enum):
    KEY = "key"
    KEY_ALL_MODELS_ON_PLATFORM_AND_PLATFORM = "key_all_models_on_platform_and_platform"
    MODEL = "model"
    MODEL_AND_KEY = "model_and_key"
    PLATFORM = "platform"


@dataclass(frozen=True)
class Classification:
    skip_scope: SkipScope
    cooldown_seconds: Optional[float]  # None means no fixed duration (see cooldown_policy)
    cooldown_policy: str  # human-readable; "none", "fixed", "retry_after_or_midnight", "escalation_ladder", "exempt"
    model_penalty: int  # 0, 1 (light), or 3 (heavy) -- before any suppression below
    counts_for_limit_learning: bool


FIVE_MINUTES = 5 * 60.0
TWENTY_FOUR_HOURS = 24 * 60 * 60.0
ESCALATION_LADDER_SECONDS = (90.0, 180.0, 360.0, 720.0, 1440.0)  # this build's own schedule, see module docstring

# Error kinds whose documented penalty carries the "*" footnote: only
# applied when no other usable key of the model remains.
_ASTERISK_KINDS = {
    ErrorKind.MODEL_FORBIDDEN,
    ErrorKind.DAILY_EXHAUSTED,
    ErrorKind.RATE_LIMITED_TRANSIENT,
    ErrorKind.SERVER_ERROR,
}

# Error kinds exempted from model penalty entirely when provider-moment
# attribution is on -- this is a DIFFERENT, narrower set than the
# asterisk set above: it excludes MODEL_FORBIDDEN (403), matching the
# real footnote's literal "429 / 5xx / timeout / transport" wording.
_PROVIDER_MOMENT_EXEMPT_KINDS = {
    ErrorKind.DAILY_EXHAUSTED,
    ErrorKind.RATE_LIMITED_TRANSIENT,
    ErrorKind.SERVER_ERROR,
}

_BASE_TABLE: dict[ErrorKind, Classification] = {
    ErrorKind.INVALID_KEY: Classification(
        SkipScope.KEY, FIVE_MINUTES, "fixed", 0, False
    ),
    ErrorKind.PAYMENT_REQUIRED: Classification(
        SkipScope.KEY, TWENTY_FOUR_HOURS, "fixed", 0, False
    ),
    ErrorKind.ACCOUNT_SUSPENDED: Classification(
        SkipScope.KEY_ALL_MODELS_ON_PLATFORM_AND_PLATFORM, TWENTY_FOUR_HOURS, "fixed", 0, False
    ),
    ErrorKind.MODEL_FORBIDDEN: Classification(
        SkipScope.MODEL, TWENTY_FOUR_HOURS, "fixed", 1, False
    ),
    ErrorKind.DAILY_EXHAUSTED: Classification(
        SkipScope.MODEL_AND_KEY, None, "retry_after_or_midnight", 3, True
    ),
    ErrorKind.RATE_LIMITED_TRANSIENT: Classification(
        SkipScope.KEY, ESCALATION_LADDER_SECONDS[0], "escalation_ladder", 3, True
    ),
    ErrorKind.SERVER_ERROR: Classification(
        SkipScope.PLATFORM, ESCALATION_LADDER_SECONDS[0], "escalation_ladder", 1, False
    ),
    ErrorKind.EMPTY_COMPLETION: Classification(
        SkipScope.KEY, None, "exempt", 0, False
    ),
    ErrorKind.CONTEXT_TOO_LARGE: Classification(
        SkipScope.MODEL, None, "none", 0, True
    ),
    ErrorKind.RESPONSE_FORMAT_IGNORED: Classification(
        SkipScope.MODEL, None, "none", 0, False
    ),
}


def classify(
    error_kind: ErrorKind,
    *,
    other_usable_keys_remain: bool = False,
    provider_moment_attribution: bool = False,
) -> Classification:
    """Returns the real table's row for `error_kind`, with the asterisk
    and provider-moment-attribution penalty suppressions applied."""
    base = _BASE_TABLE[error_kind]
    penalty = base.model_penalty
    if penalty > 0:
        if error_kind in _ASTERISK_KINDS and other_usable_keys_remain:
            penalty = 0
        elif error_kind in _PROVIDER_MOMENT_EXEMPT_KINDS and provider_moment_attribution:
            penalty = 0
    if penalty == base.model_penalty:
        return base
    return Classification(
        base.skip_scope, base.cooldown_seconds, base.cooldown_policy, penalty, base.counts_for_limit_learning
    )


def escalation_ladder_cooldown(attempt_index: int) -> float:
    """attempt_index is 0 for the first occurrence, 1 for the second, etc.
    Clamps to the ladder's last rung once attempts exceed its length."""
    if attempt_index < 0:
        raise ValueError("attempt_index must be non-negative")
    idx = min(attempt_index, len(ESCALATION_LADDER_SECONDS) - 1)
    return ESCALATION_LADDER_SECONDS[idx]


def daily_exhausted_cooldown_until(
    now: datetime.datetime,
    retry_after_seconds: Optional[float] = None,
    gemini_pacific_midnight: bool = False,
) -> datetime.datetime:
    """"Retry-After, else next UTC midnight (Gemini: next midnight
    Pacific, never shorter)."""
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")

    if gemini_pacific_midnight:
        # "Gemini: next midnight Pacific, never shorter" -- the floor
        # applies regardless of whether Retry-After is given.
        if _PACIFIC is None:  # pragma: no cover - sandbox-dependent
            raise RuntimeError("Pacific timezone data unavailable in this environment")
        now_pacific = now.astimezone(_PACIFIC)
        next_midnight_pacific = datetime.datetime(
            now_pacific.year, now_pacific.month, now_pacific.day, tzinfo=_PACIFIC
        ) + datetime.timedelta(days=1)
        floor = next_midnight_pacific.astimezone(datetime.timezone.utc)
        if retry_after_seconds:
            return max(now + datetime.timedelta(seconds=retry_after_seconds), floor)
        return floor

    # Non-Gemini: "Retry-After, else next UTC midnight" -- a plain
    # either/or, no floor when Retry-After is given.
    if retry_after_seconds:
        return now + datetime.timedelta(seconds=retry_after_seconds)
    return datetime.datetime(now.year, now.month, now.day, tzinfo=datetime.timezone.utc) + datetime.timedelta(days=1)


# ---------------------------------------------------------------------
# Empty-completion streak tracking (#751)
# ---------------------------------------------------------------------


@dataclass
class EmptyCompletionTracker:
    """Per (model_id, key_id) consecutive empty-completion streak. The
    exemption is lifted once the streak reaches 3; any non-empty
    response resets the streak to 0."""

    _streaks: dict[tuple[str, str], int] = field(default_factory=dict)

    def record(self, model_id: str, key_id: str, is_empty_completion: bool) -> bool:
        """Returns True if the exemption is currently LIFTED (i.e. this
        empty completion should actually be skipped/cooled down per the
        table), False if it's still exempt."""
        k = (model_id, key_id)
        if not is_empty_completion:
            self._streaks[k] = 0
            return False
        streak = self._streaks.get(k, 0) + 1
        self._streaks[k] = streak
        return streak >= 3


# ---------------------------------------------------------------------
# Model-level failure benching (#806)
# ---------------------------------------------------------------------

COUNTS_FOR_MODEL_BENCHING = {
    ErrorKind.MODEL_FORBIDDEN,
    ErrorKind.DAILY_EXHAUSTED,
    ErrorKind.RATE_LIMITED_TRANSIENT,
    ErrorKind.SERVER_ERROR,
}
_BENCH_WINDOW_SECONDS = 15 * 60.0
_BENCH_DURATION_SECONDS = 10 * 60.0
_BENCH_THRESHOLD = 3


@dataclass
class ModelBenchTracker:
    """Tracks qualifying failures per model and benches a model on all
    its keys once 3 qualifying failures land within a 15-minute window,
    for 10 minutes -- "heuristic, probe-eligible" (see module docstring
    for this build's own single-probe-per-cycle interpretation)."""

    _events: dict[str, list[datetime.datetime]] = field(default_factory=dict)
    _bench_until: dict[str, datetime.datetime] = field(default_factory=dict)
    _probe_consumed: dict[str, bool] = field(default_factory=dict)

    def record_failure(self, model_id: str, key_id: str, error_kind: ErrorKind, now: datetime.datetime) -> None:
        if error_kind not in COUNTS_FOR_MODEL_BENCHING:
            return
        events = self._events.setdefault(model_id, [])
        cutoff = now - datetime.timedelta(seconds=_BENCH_WINDOW_SECONDS)
        events[:] = [t for t in events if t >= cutoff]
        events.append(now)
        if len(events) >= _BENCH_THRESHOLD:
            self._bench_until[model_id] = now + datetime.timedelta(seconds=_BENCH_DURATION_SECONDS)
            self._probe_consumed[model_id] = False
            events.clear()

    def is_benched(self, model_id: str, now: datetime.datetime) -> bool:
        until = self._bench_until.get(model_id)
        return until is not None and now < until

    def try_probe(self, model_id: str, now: datetime.datetime) -> bool:
        """While benched, allow exactly one probe attempt through per
        bench cycle. Returns True if this call may proceed as the probe."""
        if not self.is_benched(model_id, now):
            return False
        if self._probe_consumed.get(model_id, True):
            return False
        self._probe_consumed[model_id] = True
        return True
