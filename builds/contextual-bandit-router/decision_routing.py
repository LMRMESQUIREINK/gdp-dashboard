"""Decision Routing: a cheap, cached per-turn strategy-preset picker.

Independent reimplementation of freellmapi's real "Decision Routing
(opt-in, #1354)" mechanism -- docs/en/architecture/
01-routing-and-bandit-scoring.md section 12.1, read directly against
commit dc8228c (unchanged). Nothing here is copied from the real
TypeScript source.

This is the "three-week" move from round 1's own "Deliberately not
built" list: the LLM-based decision-routing strategy-picker. No live
decision-model API exists in this sandbox (the same standing
restriction as every model-dependent build in this project), so the
actual decision CALL is a pluggable `Decider` interface; everything
else below -- the system/user-message excerpting, the judged-text
cache with its real 30-minute TTL, the four documented
when-in-doubt-Balanced fallback triggers, and the strategy-preset
weight table -- is real, tested logic, reusing bandit_router.py's own
`RoutingWeights` dataclass rather than inventing a parallel one.

Real mechanism, transcribed from the doc before any code was written:

    With `decision` selected, a decision model... reads each request
    and answers one `choice` question: which of smartest/fastest/
    balanced/reliable serves it best. That preset's weights score the
    chain for that one request.

    - What it reads: the opening of the system prompt (400 chars) and
      the latest user message (1,600 chars). Never the whole
      conversation.
    - When it asks: once per user turn. The answer is cached on the
      text it judged (30 min).
    - When in doubt, Balanced: the top probability is below the
      minimum confidence (default 0.5), the decision takes longer than
      1.5s, no decision model has a usable key, or the call fails.
    - Requests that pin a model, or that a sticky session already maps
      to one, are never asked about.

And the "Strategy Presets" table (section 12), reused here as the real
weight values each preset resolves to:

    | Strategy | Reliability | Speed | Intelligence |
    |----------|-------------|-------|--------------|
    | balanced | 0.50        | 0.25  | 0.25         |
    | smartest | 0.35        | 0.10  | 0.55         |
    | fastest  | 0.35        | 0.55  | 0.10         |
    | reliable | 0.70        | 0.15  | 0.15         |

(`priority` and `decision` itself are excluded from this table --
`priority` is a manual-order mechanism with no fixed weight triple, and
`decision` is the mechanism this module implements, not a preset it
can resolve to.)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional, Protocol

from bandit_router import RoutingWeights

SYSTEM_PROMPT_EXCERPT_CHARS = 400
USER_MESSAGE_EXCERPT_CHARS = 1600
DEFAULT_MIN_PROBABILITY = 0.5
DEFAULT_TIMEOUT_SECONDS = 1.5
DEFAULT_CACHE_TTL_SECONDS = 30 * 60.0

STRATEGY_PRESETS: dict[str, RoutingWeights] = {
    "balanced": RoutingWeights(reliability=0.50, speed=0.25, intelligence=0.25),
    "smartest": RoutingWeights(reliability=0.35, speed=0.10, intelligence=0.55),
    "fastest": RoutingWeights(reliability=0.35, speed=0.55, intelligence=0.10),
    "reliable": RoutingWeights(reliability=0.70, speed=0.15, intelligence=0.15),
}

DECIDABLE_PRESETS = frozenset(("smartest", "fastest", "balanced", "reliable"))


def excerpt_for_decision(system_prompt: str, user_message: str) -> str:
    """The exact text the real decision model reads, and the exact
    text the judged-text cache is keyed on."""
    return system_prompt[:SYSTEM_PROMPT_EXCERPT_CHARS] + "\x1e" + user_message[:USER_MESSAGE_EXCERPT_CHARS]


class DecisionUnavailable(Exception):
    """Raised by a Decider when no decision model has a usable key."""


@dataclass(frozen=True)
class DecisionResult:
    top_choice: str
    top_probability: float


class Decider(Protocol):
    def decide(self, judged_text: str) -> DecisionResult: ...


@dataclass(frozen=True)
class DecisionOutcome:
    preset: Optional[str]  # None only for "pinned_skip" -- caller keeps whatever routing it already has
    reason: str  # "decided" | "low_confidence" | "timeout" | "unavailable" | "error" | "cached" | "pinned_skip"


@dataclass
class _CacheEntry:
    preset: str
    expires_at: float


class DecisionRouter:
    """Stateful wrapper holding the judged-text cache. Pass an explicit
    `clock` (defaulting to time.monotonic) for deterministic tests."""

    def __init__(
        self,
        decider: Decider,
        *,
        min_probability: float = DEFAULT_MIN_PROBABILITY,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        cache_ttl_seconds: float = DEFAULT_CACHE_TTL_SECONDS,
        clock: Optional[Callable[[], float]] = None,
    ) -> None:
        if clock is None:
            import time

            clock = time.monotonic
        self._decider = decider
        self._min_probability = min_probability
        self._timeout_seconds = timeout_seconds
        self._cache_ttl_seconds = cache_ttl_seconds
        self._clock = clock
        self._cache: dict[str, _CacheEntry] = {}

    def route(
        self,
        system_prompt: str,
        user_message: str,
        *,
        already_pinned: bool = False,
    ) -> DecisionOutcome:
        if already_pinned:
            return DecisionOutcome(preset=None, reason="pinned_skip")

        judged_text = excerpt_for_decision(system_prompt, user_message)
        now = self._clock()

        cached = self._cache.get(judged_text)
        if cached is not None and now < cached.expires_at:
            return DecisionOutcome(preset=cached.preset, reason="cached")

        start = self._clock()
        try:
            result = self._decider.decide(judged_text)
        except DecisionUnavailable:
            return self._store_and_return(judged_text, "balanced", now, "unavailable")
        except Exception:
            # "the call fails" -- never let a raw decider exception
            # propagate; Balanced is the documented fallback for exactly
            # this case.
            return self._store_and_return(judged_text, "balanced", now, "error")
        elapsed = self._clock() - start

        if elapsed > self._timeout_seconds:
            return self._store_and_return(judged_text, "balanced", now, "timeout")
        if result.top_probability < self._min_probability:
            return self._store_and_return(judged_text, "balanced", now, "low_confidence")
        if result.top_choice not in DECIDABLE_PRESETS:
            return self._store_and_return(judged_text, "balanced", now, "error")

        return self._store_and_return(judged_text, result.top_choice, now, "decided")

    def _store_and_return(self, judged_text: str, preset: str, now: float, reason: str) -> DecisionOutcome:
        self._cache[judged_text] = _CacheEntry(preset=preset, expires_at=now + self._cache_ttl_seconds)
        return DecisionOutcome(preset=preset, reason=reason)
