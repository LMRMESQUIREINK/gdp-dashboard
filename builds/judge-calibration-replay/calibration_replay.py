#!/usr/bin/env python3
"""Monte Carlo replay of the real, UNMODIFIED `check()` function from
boringmarketer/open-marketing-brain's brain/check.py (vendored verbatim
in vendor/check.py, see vendor/ATTRIBUTION.md).

The README of that project states two empirical claims with no shipped
reproduction anywhere in the repo:

    "In our tests on made-up shops, it called something real when
    nothing had happened about 1 time in 20."

    "It misses things. With eight calls a day, it caught a 60% jump
    more than 9 times in 10, but a 30% jump only about 6 times in 10."

This script builds synthetic "made-up shop" daily-count series (Poisson
noise around a baseline rate, matching the README's own "eight calls a
day" framing), feeds them through the real, unmodified judge function,
and reports the empirical rates -- nothing about check.py's own logic
is touched or reimplemented.

Usage:
    python3 calibration_replay.py [--trials N] [--seed N]
"""
import argparse
import math
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
import check as judge  # noqa: E402  (the real, unmodified open-marketing-brain judge)


def poisson(rng, lam):
    """Knuth's algorithm. stdlib `random` has no Poisson sampler."""
    threshold = math.exp(-lam)
    k, p = 0, 1.0
    while True:
        k += 1
        p *= rng.random()
        if p <= threshold:
            return k - 1


def make_series(total_days, change_index, n, baseline_rate, lift_mult, rng):
    """{date: count}, Poisson(baseline_rate) every day except the n days
    starting at change_index, which use Poisson(baseline_rate * lift_mult).
    lift_mult == 1.0 means no real change happened at all."""
    day0 = date(2025, 1, 1)
    series = {}
    for i in range(total_days):
        rate = baseline_rate * lift_mult if change_index <= i < change_index + n else baseline_rate
        series[day0 + timedelta(i)] = float(poisson(rng, rate))
    return series, day0


def run_trial(total_days, change_index, n, baseline_rate, lift_mult, rng):
    series, day0 = make_series(total_days, change_index, n, baseline_rate, lift_mult, rng)
    start = day0 + timedelta(change_index)
    change = {
        "id": "1", "what": "t", "why": "t",
        "date": start.isoformat(), "metric": "m", "expect": "up", "days": str(n),
    }
    log = [change]
    numbers = {"m": series}
    today = day0 + timedelta(total_days - 1)
    verdict, _, facts = judge.check(change, log, numbers, today)
    return verdict, facts


def monte_carlo(total_days, change_index, n, baseline_rate, lift_mult, trials, seed):
    rng = random.Random(seed)
    tally = {}
    ordinary_sizes = []
    for _ in range(trials):
        v, facts = run_trial(total_days, change_index, n, baseline_rate, lift_mult, rng)
        tally[v] = tally.get(v, 0) + 1
        if "ordinary" in facts:
            ordinary_sizes.append(facts["ordinary"])
    return tally, ordinary_sizes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    TOTAL_DAYS = 400
    CHANGE_INDEX = 300
    N = 14
    BASELINE = 8.0

    print(f"Monte Carlo replay of the real, unmodified brain/check.py judge")
    print(f"(open-marketing-brain, MIT, commit 79f077c85e9edd015dc369d4ef2b43baaa9a0b8a)")
    print(f"{args.trials} trials per scenario, total_days={TOTAL_DAYS}, n={N}, "
          f"baseline={BASELINE}/day (the README's own 'eight calls a day')\n")

    scenarios = [
        ("no real change at all (false-positive check)", 1.0),
        ("real 30% jump", 1.3),
        ("real 60% jump", 1.6),
    ]
    results = {}
    for i, (label, mult) in enumerate(scenarios):
        tally, ordinary_sizes = monte_carlo(
            TOTAL_DAYS, CHANGE_INDEX, N, BASELINE, mult, args.trials, seed=args.seed * 1000 + i
        )
        looks_real = tally.get("LOOKS REAL", 0)
        rate = looks_real / args.trials
        results[label] = rate
        print(f"--- {label} (lift x{mult}) ---")
        for k, v in sorted(tally.items(), key=lambda kv: -kv[1]):
            print(f"  {k}: {v}/{args.trials} ({v / args.trials:.1%})")
        if ordinary_sizes:
            print(f"  ordinary-stretch pool size: min={min(ordinary_sizes)}, "
                  f"max={max(ordinary_sizes)} (MIN_ORDINARY={judge.MIN_ORDINARY})")
        print(f"  => LOOKS REAL rate: {rate:.1%}\n")

    print("=== Comparison against the README's stated claims ===")
    fp = results["no real change at all (false-positive check)"]
    p30 = results["real 30% jump"]
    p60 = results["real 60% jump"]
    print(f"False-positive rate (claimed 'about 1 time in 20' = 5%): measured {fp:.1%}")
    print(f"60% jump detection power (claimed 'more than 9 times in 10' = >90%): measured {p60:.1%}")
    print(f"30% jump detection power (claimed 'about 6 times in 10' = ~60%): measured {p30:.1%}")


if __name__ == "__main__":
    main()
