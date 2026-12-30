"""Contextual-bandit model/provider router.

Independent reimplementation of the scoring engine documented in
tashfeenahmed/freellmapi's docs/en/architecture/01-routing-and-bandit-scoring.md
and read directly from its real server/src/services/scoring.ts and router.ts.
Nothing here is copied from that TypeScript source; every formula and
constant was re-derived from understanding the real algorithm (confirmed
exact: MAX_PENALTY=10, DECAY_INTERVAL_MS=2 minutes, RATE_LIMIT_MAX_DAMP=0.6,
the Marsaglia & Tsang Gamma sampler, the 2-day reliability half-life) and
then independently re-implemented in plain Python with no dependencies.

The core idea: when you're spreading requests across many unreliable,
rate-limited free-tier LLM providers, a round-robin or fixed-priority chain
either starves a genuinely-better provider of traffic or keeps hammering a
provider that's currently failing. A Thompson-sampling contextual bandit
solves both: it learns each provider's live reliability from a Beta
posterior, explores automatically in proportion to its own uncertainty
(no separate epsilon-greedy schedule needed), and demotes (never excludes)
a provider that's near its rate limit or quota via multiplicative
guardrails rather than hard gates.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Decay-weighted reliability: Beta posterior over (successes, failures)
# ---------------------------------------------------------------------------

HALF_LIFE_DAYS = 2.0
WINDOW_DAYS = 7.0


def decay_weight(age_days: float) -> float:
    """0.5 ** (age_days / half_life) — the real repo's exact decay formula."""
    if age_days < 0:
        age_days = 0.0
    return 0.5 ** (age_days / HALF_LIFE_DAYS)


@dataclass
class ReliabilityPosterior:
    alpha: float
    beta: float


def reliability_posterior(
    successes: float, failures: float, community_successes: float = 0.0, community_failures: float = 0.0
) -> ReliabilityPosterior:
    """alpha = successes + community_successes + 1, beta = failures + community_failures + 1
    (Beta(1,1) uniform prior, matching the real repo exactly)."""
    if successes < 0 or failures < 0 or community_successes < 0 or community_failures < 0:
        raise ValueError("counts must be non-negative")
    return ReliabilityPosterior(
        alpha=successes + community_successes + 1.0,
        beta=failures + community_failures + 1.0,
    )


def expected_reliability(posterior: ReliabilityPosterior) -> float:
    """Deterministic alpha / (alpha + beta) — stable for display/sorting."""
    return posterior.alpha / (posterior.alpha + posterior.beta)


def decay_weighted_counts(events: list[tuple[float, bool]]) -> tuple[float, float]:
    """events: list of (age_days, success) pairs. Returns (successes, failures)
    as decay-weighted pseudo-counts, each weighted by decay_weight(age_days)."""
    successes = 0.0
    failures = 0.0
    for age_days, success in events:
        if age_days > WINDOW_DAYS:
            continue
        w = decay_weight(age_days)
        if success:
            successes += w
        else:
            failures += w
    return successes, failures


# ---------------------------------------------------------------------------
# Beta sampler: Marsaglia & Tsang via two Gamma draws (Thompson sampling)
# ---------------------------------------------------------------------------


def _sample_gamma(shape: float, rng: random.Random) -> float:
    """Marsaglia & Tsang's rejection-sampling Gamma(shape, 1) generator."""
    if shape <= 0:
        raise ValueError("shape must be positive")
    if shape < 1:
        u = rng.random() or 1e-300
        return _sample_gamma(shape + 1.0, rng) * (u ** (1.0 / shape))
    d = shape - 1.0 / 3.0
    c = 1.0 / math.sqrt(9.0 * d)
    while True:
        x = rng.gauss(0.0, 1.0)
        v = 1.0 + c * x
        if v <= 0:
            continue
        v = v ** 3
        u = rng.random()
        if u < 1.0 - 0.0331 * (x ** 4):
            return d * v
        if math.log(u) < 0.5 * x * x + d * (1.0 - v + math.log(v)):
            return d * v


_DEFAULT_RNG = random.Random()


def sample_beta(alpha: float, beta: float, rng: random.Random | None = None) -> float:
    """Thompson sample from Beta(alpha, beta) via two independent Gamma draws
    from the same rng stream (sequential calls), matching how a real router
    draws one sample per scoring pass. Pass an explicit rng for reproducible
    tests; omit it for real routing (a fresh draw each call)."""
    if alpha <= 0 or beta <= 0:
        raise ValueError("alpha and beta must be positive")
    r = rng if rng is not None else _DEFAULT_RNG
    x = _sample_gamma(alpha, r)
    y = _sample_gamma(beta, r)
    total = x + y
    return x / total if total > 0 else 0.5


# ---------------------------------------------------------------------------
# Speed axis: throughput + TTFB blended, [0, 1]
# ---------------------------------------------------------------------------

SPEED_PRIOR = 0.6
TTFB_BEST_MS = 300.0
TTFB_WORST_MS = 5000.0


def throughput_score(tokens_per_sec: float) -> float:
    if tokens_per_sec < 0:
        raise ValueError("tokens_per_sec must be non-negative")
    return 1.0 - math.exp(-tokens_per_sec / 60.0)


def ttfb_score(ttfb_ms: float) -> float:
    """Linear ramp: 300ms -> 1.0, 5000ms -> 0.0, clamped outside that range."""
    if ttfb_ms <= TTFB_BEST_MS:
        return 1.0
    if ttfb_ms >= TTFB_WORST_MS:
        return 0.0
    return 1.0 - (ttfb_ms - TTFB_BEST_MS) / (TTFB_WORST_MS - TTFB_BEST_MS)


def speed_score(tokens_per_sec: float | None, ttfb_ms: float | None) -> float:
    if tokens_per_sec is None and ttfb_ms is None:
        return SPEED_PRIOR
    if tokens_per_sec is not None and ttfb_ms is not None:
        return 0.6 * throughput_score(tokens_per_sec) + 0.4 * ttfb_score(ttfb_ms)
    if tokens_per_sec is not None:
        return throughput_score(tokens_per_sec)
    return ttfb_score(ttfb_ms)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Intelligence axis: tier-first, sqrt-compressed rank
# ---------------------------------------------------------------------------

TIER_VALUES = {"frontier": 4, "large": 3, "medium": 2, "small": 1, "unknown": 0}
RANK_SCALE = 31.0


def intelligence_composite(tier: str, rank: float) -> float:
    tier_key = tier.lower()
    if tier_key not in TIER_VALUES:
        raise ValueError(f"unknown tier: {tier!r}")
    if rank < 0:
        raise ValueError("rank must be non-negative")
    return TIER_VALUES[tier_key] * 1000.0 - math.sqrt(rank) * RANK_SCALE


def normalize_min_max(value: float, values: list[float]) -> float:
    """Min-max normalize `value` against the full `values` population to [0,1]."""
    lo, hi = min(values), max(values)
    if hi == lo:
        return 1.0
    return (value - lo) / (hi - lo)


# ---------------------------------------------------------------------------
# Guardrails: multiplicative, demote-never-exclude
# ---------------------------------------------------------------------------

DEFAULT_RAMP_START = 0.2
DEFAULT_FLOOR = 0.1
MAX_PENALTY = 10.0
RATE_LIMIT_MAX_DAMP = 0.6


def headroom_factor(remaining_fraction: float, ramp_start: float = DEFAULT_RAMP_START, floor: float = DEFAULT_FLOOR) -> float:
    """remaining_fraction = 1 - used/budget (or 1 - used_window_fraction).
    None means "no opinion" and must be handled by the caller as factor=1."""
    if remaining_fraction >= ramp_start:
        return 1.0
    if remaining_fraction < 0:
        remaining_fraction = 0.0
    return floor + (1.0 - floor) * (remaining_fraction / ramp_start)


def rate_limit_factor(penalty: float) -> float:
    p = min(max(0.0, penalty), MAX_PENALTY)
    return 1.0 - (p / MAX_PENALTY) * RATE_LIMIT_MAX_DAMP


DECAY_INTERVAL_SECONDS = 120.0
DECAY_AMOUNT = 1.0


def decayed_penalty(penalty: float, seconds_since_last_hit: float) -> float:
    """Penalty decays by DECAY_AMOUNT every DECAY_INTERVAL_SECONDS."""
    if seconds_since_last_hit < 0:
        raise ValueError("elapsed time must be non-negative")
    steps = math.floor(seconds_since_last_hit / DECAY_INTERVAL_SECONDS)
    return max(0.0, penalty - steps * DECAY_AMOUNT)


# ---------------------------------------------------------------------------
# Combined score
# ---------------------------------------------------------------------------


@dataclass
class RoutingWeights:
    reliability: float
    speed: float
    intelligence: float


@dataclass
class ScoreInputs:
    reliability: float
    speed: float
    intelligence: float
    headroom: float = 1.0
    rate_limit: float = 1.0


def combine_score(inputs: ScoreInputs, weights: RoutingWeights) -> float:
    w_sum = weights.reliability + weights.speed + weights.intelligence
    if w_sum <= 0:
        w_sum = 1.0
    base = (
        weights.reliability * inputs.reliability
        + weights.speed * inputs.speed
        + weights.intelligence * inputs.intelligence
    ) / w_sum
    return base * inputs.headroom * inputs.rate_limit
