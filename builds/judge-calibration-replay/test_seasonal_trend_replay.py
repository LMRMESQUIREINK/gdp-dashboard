#!/usr/bin/env python3
"""Real tests for seasonal_trend_replay.py, run with:
python3 test_seasonal_trend_replay.py"""
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from seasonal_trend_replay import make_series_seasonal_trend, monte_carlo  # noqa: E402

PASS, FAIL = [], []


def check(name, cond):
    (PASS if cond else FAIL).append(name)
    print(f"{'ok ' if cond else 'FAIL'} - {name}")


def main():
    import random
    rng = random.Random(11)

    # 1. weekend_mult=1.0, trend_total_pct=0.0 reduces to a flat baseline:
    #    mean value should be close to baseline_rate across a long series.
    series, _ = make_series_seasonal_trend(2000, 10_000, 14, 8.0, 1.0, 1.0, 0.0, rng)
    mean_val = sum(series.values()) / len(series)
    check(f"weekend_mult=1.0/trend=0.0 gives a flat mean near baseline (got {mean_val:.2f})",
          abs(mean_val - 8.0) < 0.5)

    # 2. weekend_mult=0.6 really does lower weekend days relative to weekdays.
    rng2 = random.Random(12)
    series2, day0 = make_series_seasonal_trend(700, 10_000, 14, 20.0, 1.0, 0.6, 0.0, rng2)
    weekday_vals = [v for i, v in enumerate(series2.values()) if i % 7 not in (5, 6)]
    weekend_vals = [v for i, v in enumerate(series2.values()) if i % 7 in (5, 6)]
    wd_mean, we_mean = sum(weekday_vals) / len(weekday_vals), sum(weekend_vals) / len(weekend_vals)
    check(f"weekend_mult=0.6 really lowers weekend days (weekday mean {wd_mean:.1f} vs "
          f"weekend mean {we_mean:.1f})", we_mean < wd_mean * 0.8)

    # 3. A real organic trend genuinely makes the back half higher than the
    #    front half, on average, with no seasonality or injected change.
    rng3 = random.Random(13)
    series3, _ = make_series_seasonal_trend(1000, 10_000, 14, 20.0, 1.0, 1.0, 0.5, rng3)
    vals = list(series3.values())
    front_mean = sum(vals[:200]) / 200
    back_mean = sum(vals[-200:]) / 200
    check(f"a +50% trend makes the back of the series higher than the front "
          f"(front {front_mean:.1f}, back {back_mean:.1f})", back_mean > front_mean * 1.2)

    # 4. Monte Carlo smoke test: the real judge's false-positive rate stays
    #    controlled under BOTH seasonality and a real organic trend together,
    #    the exact caveat the original build's own README flagged as untested.
    TOTAL_DAYS, CHANGE_INDEX, N, BASELINE, TRIALS = 400, 300, 14, 8.0, 500
    tally = monte_carlo(TOTAL_DAYS, CHANGE_INDEX, N, BASELINE, 1.0, 0.6, 0.5, TRIALS, seed=990011)
    fp_rate = tally.get("LOOKS REAL", 0) / TRIALS
    check(f"false-positive rate stays low under seasonality + trend together "
          f"(got {fp_rate:.1%})", fp_rate < 0.10)

    # 5. Monte Carlo smoke test: detection power for a real 60% jump holds up
    #    under seasonality + trend together too, not just flat noise.
    tally2 = monte_carlo(TOTAL_DAYS, CHANGE_INDEX, N, BASELINE, 1.6, 0.6, 0.5, TRIALS, seed=990012)
    power = tally2.get("LOOKS REAL", 0) / TRIALS
    check(f"a real 60% jump is still detected most of the time under "
          f"seasonality + trend (got {power:.1%})", power > 0.80)

    print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
    if FAIL:
        sys.exit(1)


if __name__ == "__main__":
    main()
