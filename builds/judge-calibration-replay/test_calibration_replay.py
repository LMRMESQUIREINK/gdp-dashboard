#!/usr/bin/env python3
"""Real tests for this build, run with: python3 test_calibration_replay.py"""
import hashlib
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "vendor"))
sys.path.insert(0, str(HERE))
import check as judge  # noqa: E402
from calibration_replay import monte_carlo, poisson  # noqa: E402

PASS, FAIL = [], []


def check(name, cond):
    (PASS if cond else FAIL).append(name)
    print(f"{'ok ' if cond else 'FAIL'} - {name}")


def main():
    # 1. The vendored judge really is byte-identical to the real repo's file.
    recorded = "5894c7c672c09e0447b581b1059136d5a94dcfc450dcf278ba5e6f562472fc63"
    actual = hashlib.sha256((HERE / "vendor" / "check.py").read_bytes()).hexdigest()
    check("vendored check.py matches the recorded sha256 (unmodified)", actual == recorded)

    # 2. Deterministic case: not enough days have elapsed yet -> TOO EARLY.
    day0 = date(2025, 1, 1)
    series = {day0 + timedelta(i): 8.0 for i in range(60)}
    change = {"id": "1", "what": "t", "why": "t", "date": (day0 + timedelta(40)).isoformat(),
              "metric": "m", "expect": "up", "days": "14"}
    verdict, _, _ = judge.check(change, [change], {"m": series}, today=day0 + timedelta(45))
    check("TOO EARLY when the watch window hasn't elapsed", verdict == "TOO EARLY")

    # 3. Deterministic case: combined count below MIN_COUNT -> TOO SMALL.
    series_small = {day0 + timedelta(i): 0.5 for i in range(200)}
    change_small = {"id": "1", "what": "t", "why": "t", "date": (day0 + timedelta(100)).isoformat(),
                     "metric": "m", "expect": "up", "days": "14"}
    verdict, _, _ = judge.check(change_small, [change_small], {"m": series_small}, today=day0 + timedelta(199))
    check("TOO SMALL when combined count is under MIN_COUNT", verdict == "TOO SMALL")

    # 4. Deterministic case: too few ordinary stretches yet -> TOO EARLY (the other reason).
    series_short = {day0 + timedelta(i): 8.0 for i in range(60)}
    change_short = {"id": "1", "what": "t", "why": "t", "date": (day0 + timedelta(40)).isoformat(),
                     "metric": "m", "expect": "up", "days": "14"}
    verdict, _, _ = judge.check(change_short, [change_short], {"m": series_short}, today=day0 + timedelta(59))
    check("TOO EARLY when fewer than MIN_ORDINARY stretches exist", verdict == "TOO EARLY")

    # 5. poisson() sampler sanity: mean over many draws is close to lambda.
    import random
    rng = random.Random(7)
    lam = 8.0
    draws = [poisson(rng, lam) for _ in range(20000)]
    mean = sum(draws) / len(draws)
    check(f"poisson(lambda=8) sample mean is close to 8 (got {mean:.2f})", abs(mean - lam) < 0.25)

    # 6. Monte Carlo smoke test: a real 60% jump is detected far more often
    #    than a real no-change series, using the ACTUAL judge, not a stub.
    TOTAL_DAYS, CHANGE_INDEX, N, BASE, TRIALS = 400, 300, 14, 8.0, 300
    tally_none, _ = monte_carlo(TOTAL_DAYS, CHANGE_INDEX, N, BASE, 1.0, TRIALS, seed=99001)
    tally_60, _ = monte_carlo(TOTAL_DAYS, CHANGE_INDEX, N, BASE, 1.6, TRIALS, seed=99002)
    fp_rate = tally_none.get("LOOKS REAL", 0) / TRIALS
    power_60 = tally_60.get("LOOKS REAL", 0) / TRIALS
    check(f"false-positive rate stays low with no real change (got {fp_rate:.1%})", fp_rate < 0.10)
    check(f"a real 60% jump is detected most of the time (got {power_60:.1%})", power_60 > 0.80)
    check("a real 60% jump is detected far more often than no change at all",
          power_60 > fp_rate + 0.5)

    print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
    if FAIL:
        sys.exit(1)


if __name__ == "__main__":
    main()
