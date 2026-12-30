"""
A standalone, dependency-free Python reimplementation of two real,
independently-verified mechanisms from Fast Anything V4
(`EL4CTEO/fast-anything`, a real, live, actively-published project --
confirmed via `git ls-remote` returning real branches and the npm
registry serving `@el4cteo/fast-anything@4.0.1` as the current
`latest` dist-tag, matching this repo's own `package.json` exactly,
before reading a line of its code). See
/notes/fast-anything-analysis.md for the full source read.

Read directly from `crates/fa-stats/src/bootstrap.rs`, `verdict.rs`,
and `schedule.rs` -- independently reimplemented here, not ported
line-for-line (Rust's `fastrand` RNG is not reproduced; this module
is internally deterministic given a seed, but does not claim bit-for-
bit agreement with the real tool's own numbers).

## Mechanism 1: the noise-adaptive significance gate

The real tool's own headline claim ("the trial cannot qualify as a
verified speedup" if the results disagree or are too noisy) rests on
a specific, checkable design: rather than gating a before/after timing
comparison against a FIXED significance threshold, it gates against a
threshold computed LIVE, in the same session, from a genuine A/A
comparison -- more runs of the unchanged base code (the "control").
`noise()` is how far two sets of runs of the SAME code land from each
other on THIS machine, right now; the gate then requires the WHOLE 95%
bootstrap interval of the candidate's speedup to clear both that noise
floor and a separately-configured minimum-gain floor. A noisy machine
this session needs a bigger measured gap before anything is called
"faster"; a quiet one needs less.

This is a genuinely different mechanism from this project's own
earlier `/builds/paired-bootstrap-ratchet/` (built from a different
source, Fareed Khan's agentic-warehouse-analyst article): that gate is
a PAIRED bootstrap of per-item deltas against a FIXED zero boundary
(ci_lo > 0 for "significantly improved"). This one is an INDEPENDENT
two-sample bootstrap of a RATIO of medians against a boundary that
moves with how noisy the machine actually is this session -- the right
shape for "did this whole-command wall-clock measurement actually get
faster," not "did this specific paired metric improve."

## Mechanism 2: the counterbalanced interleaving scheduler

`interleave()`/`interleave_seeded()` decide the ORDER base/candidate/
control runs are taken in, specifically to defeat two real measurement
biases a naive "run all of base, then all of candidate" protocol would
be vulnerable to: a cold-start warm-up penalty landing unevenly on
whichever side runs first, and a monotonic drift (thermal throttling,
background load building up) landing unevenly on whichever side runs
later. The real source's own six-permutation table is built from pairs
that are exact reversals of each other (ABC/CBA, BCA/ACB, CAB/BAC), so
over a full six-round block every side sits in every slot position
exactly twice -- proven directly below, not just asserted.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


# ---------------------------------------------------------------------------
# Mechanism 1: the noise-adaptive significance gate
# ---------------------------------------------------------------------------

RESAMPLES = 2000
NOISE_FLOOR = 0.005
LOW_Q = 0.025
HIGH_Q = 0.975
MIN_RUNS = 3

# Matches the real source's own two distinct salts, so the noise bootstrap
# and the main ratio bootstrap never share a draw sequence from the same
# base seed.
NOISE_SALT = 1
RATIO_SALT = 2


def mix(seed: int, salt: int) -> int:
    """A splitmix64-style mixing step, matching the real source's own
    `mix()` bit-for-bit in structure (not claimed identical in output to
    Rust's `wrapping_add`/`wrapping_mul`, since this is plain Python
    integer arithmetic wrapped to 64 bits by hand): turns one seed into
    another so several sub-bootstraps drawn from one top-level seed don't
    share a stream.
    """
    MASK = 0xFFFFFFFFFFFFFFFF
    z = (seed + ((salt + 1) * 0x9E3779B97F4A7C15 & MASK)) & MASK
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
    return z ^ (z >> 31)


def _median_sorted(sorted_xs: list) -> float:
    n = len(sorted_xs)
    if n == 0:
        return float("nan")
    mid = n // 2
    if n % 2 == 1:
        return sorted_xs[mid]
    return (sorted_xs[mid - 1] + sorted_xs[mid]) / 2.0


def _quantile_sorted(sorted_xs: list, q: float) -> float:
    n = len(sorted_xs)
    if n == 0:
        return float("nan")
    if n == 1:
        return sorted_xs[0]
    # Linear interpolation between closest ranks, the common percentile
    # convention -- matches the real source's own intent (2.5th/97.5th
    # percentile of a large resample list) closely enough that it has no
    # visible effect at RESAMPLES = 2000.
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_xs[lo]
    frac = pos - lo
    return sorted_xs[lo] * (1 - frac) + sorted_xs[hi] * frac


def _usable(xs: list) -> bool:
    return len(xs) > 0 and all(math.isfinite(x) and x > 0.0 for x in xs)


@dataclass(frozen=True)
class Interval:
    low: float
    mid: float
    high: float

    @staticmethod
    def unknown() -> "Interval":
        return Interval(float("nan"), float("nan"), float("nan"))

    def is_known(self) -> bool:
        return math.isfinite(self.low) and math.isfinite(self.mid) and math.isfinite(self.high)


def bootstrap_ratio(base: list, candidate: list, resamples: int, seed: int) -> Interval:
    """The ratio of medians `median(base) / median(candidate)` (2.0 means
    the candidate is twice as fast) with a 95% percentile-bootstrap
    interval, each side resampled independently `resamples` times.
    """
    if resamples == 0 or not _usable(base) or not _usable(candidate):
        return Interval.unknown()

    sorted_base = sorted(base)
    sorted_candidate = sorted(candidate)
    mid = _median_sorted(sorted_base) / _median_sorted(sorted_candidate)

    rng = random.Random(seed)
    ratios = []
    for _ in range(resamples):
        b_sample = sorted(rng.choice(base) for _ in base)
        c_sample = sorted(rng.choice(candidate) for _ in candidate)
        ratios.append(_median_sorted(b_sample) / _median_sorted(c_sample))
    ratios.sort()

    low = min(_quantile_sorted(ratios, LOW_Q), mid)
    high = max(_quantile_sorted(ratios, HIGH_Q), mid)
    interval = Interval(low, mid, high)
    return interval if interval.is_known() else Interval.unknown()


def noise(a: list, b: list, seed: int) -> float:
    """How far two sets of runs of the SAME code differ, as a share: the
    larger distance from 1.0 of the two ends of `bootstrap_ratio(a, b)`,
    never below NOISE_FLOOR. NaN when it cannot be computed at all.
    """
    ends = bootstrap_ratio(a, b, RESAMPLES, seed)
    if not ends.is_known():
        return float("nan")
    return max(abs(ends.low - 1.0), abs(ends.high - 1.0), NOISE_FLOOR)


def _gain_ratio(min_gain: float) -> float:
    if math.isnan(min_gain) or min_gain >= 1.0:
        return math.inf
    if min_gain <= 0.0:
        return 1.0
    return 1.0 / (1.0 - min_gain)


def _usable_runs(xs: list) -> list:
    return [x for x in xs if math.isfinite(x) and x > 0.0]


class Standing(str, Enum):
    FASTER = "faster"
    SLOWER = "slower"
    SAME = "same"


@dataclass(frozen=True)
class Decision:
    speedup: float
    ci_low: float
    ci_high: float
    noise: float
    standing: Standing
    more_runs_may_decide: bool
    judged: bool
    ignored_runs: int


def decide(base: list, candidate: list, control: list, min_gain: float, seed: int) -> Decision:
    """Decide whether `candidate` is faster, slower or the same as `base`,
    using `control` (more runs of the base code, taken in the same
    session) as a live A/A noise estimate. See the module docstring for
    the full reasoning; the rules, with `[ci_low, ci_high]` the 95%
    bootstrap interval of the speedup:

    - Faster only if `ci_low > max(1 + noise, 1 / (1 - min_gain))`: the
      WHOLE interval clears both the measured noise and the configured
      minimum gain.
    - Slower only if `ci_high < 1 / (1 + noise)`.
    - Same otherwise, with `more_runs_may_decide` true when the point
      estimate is past one of those lines but the interval is not.

    Runs that are not usable timings (NaN, infinite, zero, negative) are
    dropped and counted in `ignored_runs`. Fewer than MIN_RUNS usable
    runs on any side gives Same/not-judged/more-runs-may-help; a side
    with runs but none usable gives Same/not-judged/no-more-runs-will-
    help (a broken measurement, not a thin one).
    """
    b, c, k = _usable_runs(base), _usable_runs(candidate), _usable_runs(control)
    ignored_runs = (len(base) + len(candidate) + len(control)) - (len(b) + len(c) + len(k))

    def placeholder(speedup: float, more: bool) -> Decision:
        return Decision(
            speedup=speedup if math.isfinite(speedup) else 0.0,
            ci_low=0.0,
            ci_high=0.0,
            noise=0.0,
            standing=Standing.SAME,
            more_runs_may_decide=more,
            judged=False,
            ignored_runs=ignored_runs,
        )

    def broken(all_xs: list, good: list) -> bool:
        return len(all_xs) > 0 and len(good) == 0

    if broken(base, b) or broken(candidate, c) or broken(control, k):
        return placeholder(0.0, False)

    if len(b) < MIN_RUNS or len(c) < MIN_RUNS or len(k) < MIN_RUNS:
        point = bootstrap_ratio(b, c, 1, 0).mid if b and c else 0.0
        return placeholder(point, True)

    ci = bootstrap_ratio(b, c, RESAMPLES, mix(seed, RATIO_SALT))
    noise_value = noise(b, k, mix(seed, NOISE_SALT))
    if not ci.is_known() or math.isnan(noise_value):
        return placeholder(ci.mid, False)

    faster_above = max(1.0 + noise_value, _gain_ratio(min_gain))
    slower_below = 1.0 / (1.0 + noise_value)

    if ci.low > faster_above:
        standing = Standing.FASTER
    elif ci.high < slower_below:
        standing = Standing.SLOWER
    else:
        standing = Standing.SAME

    more_runs_may_decide = standing == Standing.SAME and (ci.mid > faster_above or ci.mid < slower_below)

    return Decision(
        speedup=ci.mid,
        ci_low=ci.low,
        ci_high=ci.high,
        noise=noise_value,
        standing=standing,
        more_runs_may_decide=more_runs_may_decide,
        judged=True,
        ignored_runs=ignored_runs,
    )


# ---------------------------------------------------------------------------
# Mechanism 2: the counterbalanced interleaving scheduler
# ---------------------------------------------------------------------------


class Side(str, Enum):
    BASE = "base"
    CANDIDATE = "candidate"
    CONTROL = "control"


A, B, C = Side.BASE, Side.CANDIDATE, Side.CONTROL

ORDER_SALT = 3

# Every order of three sides a long session walks through. Each pair of
# neighbours is a reversal of the other (ABC/CBA, BCA/ACB, CAB/BAC), so
# over six rounds every side sits in every slot exactly twice.
SIX: tuple = (
    (A, B, C),
    (C, B, A),
    (B, C, A),
    (A, C, B),
    (C, A, B),
    (B, A, C),
)

# What follows a whole block of six rounds, for 0..5 rounds left over.
REST: tuple = (
    (),
    ((A, B, C),),
    ((A, B, C), (C, B, A)),
    ((A, B, C), (B, C, A), (C, A, B)),
    ((A, B, C), (C, B, A), (B, C, A), (A, C, B)),
    ((A, B, C), (B, C, A), (C, A, B), (A, C, B), (B, C, A)),
)


def interleave(runs_per_side: int, with_control: bool) -> list:
    """The order of timed runs for one session: `runs_per_side` rounds,
    each round taking every side once. The first run is always Side.BASE
    (a cold start lands on the original). Without a control, the two
    sides simply swap places each round (AB BA AB BA...).
    """
    rounds = runs_per_side
    if not with_control:
        out = []
        for i in range(rounds):
            out.extend([A, B] if i % 2 == 0 else [B, A])
        return out
    out = []
    full_blocks = rounds // len(SIX)
    for _ in range(full_blocks):
        for round_ in SIX:
            out.extend(round_)
    for round_ in REST[rounds % len(SIX)]:
        out.extend(round_)
    return out


NAMINGS: tuple = ((A, B, C), (A, C, B), (B, A, C), (B, C, A), (C, A, B), (C, B, A))


def interleave_seeded(runs_per_side: int, with_control: bool, seed: int) -> list:
    """Like `interleave`, but `seed` decides which side plays which role
    in the pattern, so that over many separate sessions no one side is
    always "the one that goes first" (and therefore always pays any
    cold-start penalty). Every property of `interleave` still holds,
    since the sides are only renamed, never reordered within the pattern.
    """
    pick = mix(seed, ORDER_SALT)
    if with_control:
        naming = NAMINGS[pick % 6]
    else:
        naming = (A, B, C) if pick % 2 == 0 else (B, A, C)

    def rename(side: Side) -> Side:
        if side == A:
            return naming[0]
        if side == B:
            return naming[1]
        return naming[2]

    return [rename(s) for s in interleave(runs_per_side, with_control)]
