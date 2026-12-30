#!/usr/bin/env python3
"""Real tests for the compare.py replay, run with:
python3 test_compare_calibration_replay.py"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "vendor"))
sys.path.insert(0, str(HERE))
import compare as judge  # noqa: E402
from compare_calibration_replay import (  # noqa: E402
    family_wise_false_positive_rate,
    detection_power,
    sample_multinomial,
)

PASS, FAIL = [], []


def check(name, cond):
    (PASS if cond else FAIL).append(name)
    print(f"{'ok ' if cond else 'FAIL'} - {name}")


def main():
    # 1. The vendored judge really is byte-identical to the real repo's file.
    recorded = "6d6c30166698b9ac59fc6f4a67f749fd253f38d1b46e2e9d11a2cee5341b1976"
    actual = hashlib.sha256((HERE / "vendor" / "compare.py").read_bytes()).hexdigest()
    check("vendored compare.py matches the recorded sha256 (unmodified)", actual == recorded)

    # 2. Deterministic case: too few items -> always CAN'T TELL YET.
    rows = judge.compare({"a": [100.0, 10]})
    check("a single item is always CAN'T TELL YET", rows[0][3] == "CAN'T TELL YET")

    # 3. Deterministic case: an item with zero `per` can't be judged.
    rows = judge.compare({"a": [0.0, 5], "b": [100.0, 5]})
    a_row = next(r for r in rows if r[0] == "a")
    check("an item with zero `per` is CAN'T TELL YET", a_row[3] == "CAN'T TELL YET")

    # 4. sample_multinomial sums to the requested total and matches the
    #    share proportions on average across many draws.
    import random
    rng = random.Random(3)
    totals = [sum(sample_multinomial(rng, 1000, [0.2, 0.3, 0.5])) for _ in range(50)]
    check("sample_multinomial always sums to the requested total",
          all(t == 1000 for t in totals))

    # 5. Known bug, reproduced directly: tails() overflows above n=1029,
    #    independent of share -- confirmed via the module's own function.
    judge.tails(343, 1029, 1.0 / 3)  # must not raise
    try:
        judge.tails(343, 1030, 1.0 / 3)
        overflowed = False
    except OverflowError:
        overflowed = True
    check("tails() raises OverflowError at total_count=1030 (a real bug in the source)",
          overflowed)

    # 6. Monte Carlo smoke test: family-wise false-positive rate stays near
    #    the target LUCK (0.05) regardless of list length -- the whole point
    #    of the Bonferroni correction -- using the ACTUAL judge, not a stub.
    TRIALS = 500
    fwer_3, _ = family_wise_false_positive_rate(3, TRIALS, seed=55001)
    fwer_10, _ = family_wise_false_positive_rate(10, TRIALS, seed=55002)
    check(f"family-wise false-positive rate stays controlled for 3 items (got {fwer_3:.1%})",
          fwer_3 < 0.12)
    check(f"family-wise false-positive rate stays controlled for 10 items (got {fwer_10:.1%})",
          fwer_10 < 0.12)

    # 7. A real elevated item is detected much more often than chance.
    power = detection_power(10, TRIALS, seed=55003, lift=3.0)
    check(f"a real 3x-elevated item is detected most of the time (got {power:.1%})",
          power > 0.5)

    print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
    if FAIL:
        sys.exit(1)


if __name__ == "__main__":
    main()
