"""Per-key bandit key selection.

Independent reimplementation of freellmapi's real "In-Model Key Selection
(Bandit per Key)" mechanism -- docs/en/architecture/01-routing-and-bandit-scoring.md
section 8 ("In-Model Key Selection (Bandit per Key)") and the "Key Selection
Strategy" table in section 12.1 -- verified directly against the real
server/src/__tests__/services/router-key-bandit.test.ts and
server/src/__tests__/routes/routing-semantics.test.ts behavioral tests at
commit dc8228c (unchanged from the round that built bandit_router.py).
Nothing here is copied from the TypeScript source; every rule below was
re-derived from reading the doc and the real tests, then independently
reimplemented in plain Python.

This is a SEPARATE, finer-grained bandit from bandit_router.py's own
provider/model-level scoring: freellmapi's own docs call this out explicitly
("model ranking and key selection are independent choices, and folding this
into the strategy enum would make switching key policy also switch the
model bandit"). It reuses bandit_router.py's already-proven reliability
posterior, Beta sampler and speed score -- it does not duplicate them.

Real formula (section 8):
    keyReliability = sampleBeta(alpha_key + community_alpha, beta_key + community_beta)
    keySpeed       = speedScore(keyStats.tokPerSec, keyStats.avgTtfbMs)
    keyScore       = 0.75 * keyReliability + 0.25 * keySpeed

Confirmed real rules, each backed by a specific real test read directly
before this module was written:
  - Falls back to round-robin rotation when no key among the AVAILABLE ones
    has any recorded data at all (router-key-bandit.test.ts: "with no data
    on any key, falls back to round-robin rotation").
  - A single available key always wins trivially, independent of its score
    or history (same file: "a single-key model always routes to that key").
  - A gate (cooldown / rate limit / disabled) excludes a key outright,
    regardless of how good its score is (same file: "cooldown still
    excludes a key regardless of its score").
  - `round-robin` strategy strictly rotates over available keys, ignoring
    every score, while the same gates still apply (same file's second
    describe block, and routing-semantics.test.ts's cooldown/rate-limit
    round-robin cases).
  - `least-remaining` "layers on top of the existing order (bandit ranking
    when there's data, else the round-robin rotation) -- ties fall back to
    that order instead of rowid." Confirmed by THREE real routing-semantics
    tests: it reorders by remaining quota when quotas differ even though
    rowid/round-robin order would pick the drained key first; it leaves the
    round-robin rotation COMPLETELY UNCHANGED ([first, second, first]) when
    no key has any quota observation at all; and it leaves the rotation
    unchanged when both keys share one account-wide quota pool (so their
    remaining fractions tie exactly). Both of those are the same underlying
    rule -- a tie in remaining-quota ranking falls back to the order that
    was already there -- read from two different real test scenarios.

One real design choice this module makes that the source doc does NOT
specify, stated plainly rather than silently assumed: the doc's own text
only ever shows "no quota observation at all" (both keys None) or "exactly
tied quota" (both keys equal) -- it never shows one key with a KNOWN
remaining fraction ranked against a key with an UNKNOWN one. This module
treats "unknown" as ranking behind every "known" key (so a key this build
genuinely has no quota signal for is never preferred over one it does, but
is never excluded either) -- this build's own choice, not confirmed from
the real source.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Literal, Optional

from bandit_router import _DEFAULT_RNG, reliability_posterior, sample_beta, speed_score

KEY_RELIABILITY_WEIGHT = 0.75
KEY_SPEED_WEIGHT = 0.25

KeySelectionStrategy = Literal["auto", "least-remaining", "round-robin"]
_VALID_STRATEGIES = {"auto", "least-remaining", "round-robin"}


@dataclass
class KeyState:
    key_id: str
    successes: float = 0.0
    failures: float = 0.0
    community_successes: float = 0.0
    community_failures: float = 0.0
    tokens_per_sec: Optional[float] = None
    ttfb_ms: Optional[float] = None
    remaining_fraction: Optional[float] = None
    available: bool = True


class NoAvailableKey(Exception):
    """Raised when every key is excluded by a gate (cooldown/rate-limit/disabled)."""


def key_has_data(key: KeyState) -> bool:
    return (key.successes + key.failures) > 0


def key_score(key: KeyState, rng: Optional[random.Random] = None) -> float:
    """keyScore = 0.75 * sampleBeta(...) + 0.25 * speedScore(...) -- the real
    formula from section 8, reusing bandit_router.py's own proven functions."""
    posterior = reliability_posterior(
        key.successes, key.failures, key.community_successes, key.community_failures
    )
    r = rng if rng is not None else _DEFAULT_RNG
    reliability_sample = sample_beta(posterior.alpha, posterior.beta, r)
    speed = speed_score(key.tokens_per_sec, key.ttfb_ms)
    return KEY_RELIABILITY_WEIGHT * reliability_sample + KEY_SPEED_WEIGHT * speed


def _remaining_sort_key(key: KeyState) -> tuple[int, float]:
    """Roomiest (highest remaining_fraction) first; unknown (None) ranks last.
    Used only as the sort key for a STABLE sort over an already-ordered list,
    so equal/unknown values fall back to that list's own existing order."""
    if key.remaining_fraction is None:
        return (1, 0.0)
    return (0, -key.remaining_fraction)


def select_key(
    keys: list[KeyState],
    strategy: KeySelectionStrategy = "auto",
    rng: Optional[random.Random] = None,
    round_robin_cursor: int = 0,
) -> tuple[KeyState, int]:
    """Picks one key from `keys` for a single model/platform's own pool.

    Returns (chosen_key, next_round_robin_cursor) -- the cursor is threaded
    through by the caller (this function is otherwise stateless) so repeated
    calls actually rotate rather than always starting from the same spot.

    Raises NoAvailableKey if every key is gated off (cooldown, rate limit,
    or disabled) -- the caller is responsible for setting `available`
    correctly on each KeyState before calling this; this module does not
    know about cooldowns or rate limits itself.
    """
    if strategy not in _VALID_STRATEGIES:
        raise ValueError(f"unknown key selection strategy: {strategy!r}")

    available = [k for k in keys if k.available]
    if not available:
        raise NoAvailableKey("every key is on cooldown, rate-limited, or disabled")

    if len(available) == 1:
        return available[0], round_robin_cursor

    if strategy == "round-robin":
        n = len(available)
        index = round_robin_cursor % n
        return available[index], round_robin_cursor + 1

    # auto / least-remaining both start from the same "existing order":
    # bandit-ranked when any available key has data, else a round-robin
    # rotation starting at the cursor -- exactly the rule the doc states
    # for least-remaining, and the behavior auto already has on its own.
    any_data = any(key_has_data(k) for k in available)
    if any_data:
        r = rng if rng is not None else _DEFAULT_RNG
        existing_order = sorted(available, key=lambda k: key_score(k, r), reverse=True)
        next_cursor = round_robin_cursor
    else:
        n = len(available)
        existing_order = [available[(round_robin_cursor + i) % n] for i in range(n)]
        next_cursor = round_robin_cursor + 1

    if strategy == "auto":
        return existing_order[0], next_cursor

    # least-remaining: re-rank existing_order by observed remaining quota,
    # roomiest first. A stable sort means any tie (including "both unknown"
    # or "both equal, e.g. one shared account-wide quota pool") falls back
    # to existing_order's own relative order -- confirmed by the real
    # "keeps the round-robin rotation when no key has a quota observation"
    # and "does not reorder keys on an account-scoped quota pool" tests.
    ranked = sorted(existing_order, key=_remaining_sort_key)
    return ranked[0], next_cursor
