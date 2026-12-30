#!/usr/bin/env python3
"""Within-a-week follow-up to calibration_replay.py: does the real
brain/check.py judge's false-positive rate hold up against more realistic
marketing-data shapes -- weekday/weekend seasonality and a slow organic
trend layered under the noise -- rather than pure, flat Poisson noise?

This was flagged as an honest caveat in the original build's own README:
"these are synthetic Poisson series with one injected step change, not
real-world marketing data (which has weekday/weekend seasonality, slow
trends, and correlated noise)."

Reuses the real, unmodified judge from calibration_replay.py -- nothing
about check.py's own logic is touched or reimplemented here either.
"""
import argparse
from datetime import date, timedelta

from calibration_replay import judge, poisson


def make_series_seasonal_trend(total_days, change_index, n, baseline_rate,
                                lift_mult, weekend_mult, trend_total_pct, rng):
    """Like calibration_replay.make_series, but with two real-world
    complications layered on top of the flat Poisson baseline:

    - weekend_mult: a weekly seasonality multiplier applied on days 5
      and 6 of every 7-day cycle (e.g. 0.6 means weekends run at 60% of
      a weekday's rate) -- a very common real pattern for business
      calls/clicks.
    - trend_total_pct: a slow linear organic trend across the WHOLE
      series, growing (or shrinking, if negative) smoothly from
      baseline*(1 - trend_total_pct/2) at day 0 to
      baseline*(1 + trend_total_pct/2) at the last day, independent of
      any logged change.

    lift_mult == 1.0 and trend_total_pct == 0.0 and weekend_mult == 1.0
    reduces to the original flat-Poisson generator exactly.
    """
    day0 = date(2025, 1, 1)
    series = {}
    for i in range(total_days):
        rate = baseline_rate
        dow = i % 7
        if dow in (5, 6):
            rate *= weekend_mult
        if total_days > 1:
            trend_factor = 1.0 + trend_total_pct * (i / (total_days - 1) - 0.5)
            rate *= trend_factor
        if change_index <= i < change_index + n:
            rate *= lift_mult
        series[day0 + timedelta(i)] = float(poisson(rng, max(rate, 0.01)))
    return series, day0


def run_trial(total_days, change_index, n, baseline_rate, lift_mult,
              weekend_mult, trend_total_pct, rng):
    series, day0 = make_series_seasonal_trend(
        total_days, change_index, n, baseline_rate, lift_mult,
        weekend_mult, trend_total_pct, rng,
    )
    start = day0 + timedelta(change_index)
    change = {
        "id": "1", "what": "t", "why": "t",
        "date": start.isoformat(), "metric": "m", "expect": "up", "days": str(n),
    }
    log = [change]
    numbers = {"m": series}
    today = day0 + timedelta(total_days - 1)
    verdict, _, _ = judge.check(change, log, numbers, today)
    return verdict


def monte_carlo(total_days, change_index, n, baseline_rate, lift_mult,
                weekend_mult, trend_total_pct, trials, seed):
    import random
    rng = random.Random(seed)
    tally = {}
    for _ in range(trials):
        v = run_trial(total_days, change_index, n, baseline_rate, lift_mult,
                       weekend_mult, trend_total_pct, rng)
        tally[v] = tally.get(v, 0) + 1
    return tally


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    TOTAL_DAYS, CHANGE_INDEX, N, BASELINE = 400, 300, 14, 8.0

    print("Does the real, unmodified check.py judge hold up against")
    print("weekday/weekend seasonality and a slow organic trend?")
    print(f"({args.trials} trials per scenario, total_days={TOTAL_DAYS}, n={N})\n")

    scenarios = [
        ("flat Poisson baseline (no seasonality, no trend)", 1.0, 0.0),
        ("weekly seasonality only (weekends at 60%)", 0.6, 0.0),
        ("organic trend only (+50% over the whole series)", 1.0, 0.5),
        ("seasonality + trend together", 0.6, 0.5),
    ]
    results = {}
    for i, (label, weekend_mult, trend_pct) in enumerate(scenarios):
        tally = monte_carlo(TOTAL_DAYS, CHANGE_INDEX, N, BASELINE, 1.0,
                             weekend_mult, trend_pct, args.trials, seed=args.seed * 1000 + i)
        looks_real = tally.get("LOOKS REAL", 0)
        rate = looks_real / args.trials
        results[label] = rate
        print(f"--- {label} (no real change injected) ---")
        for k, v in sorted(tally.items(), key=lambda kv: -kv[1]):
            print(f"  {k}: {v}/{args.trials} ({v / args.trials:.1%})")
        print(f"  => false-positive rate: {rate:.1%}\n")

    print("=== Detection power with a real 60% jump, same seasonality/trend ===")
    for i, (label, weekend_mult, trend_pct) in enumerate(scenarios):
        tally = monte_carlo(TOTAL_DAYS, CHANGE_INDEX, N, BASELINE, 1.6,
                             weekend_mult, trend_pct, args.trials, seed=args.seed * 2000 + i)
        rate = tally.get("LOOKS REAL", 0) / args.trials
        print(f"  {label}: detected in {rate:.1%} of trials")


if __name__ == "__main__":
    main()
