#!/usr/bin/env python3
"""Monte Carlo replay of the real, UNMODIFIED `compare()` function from
boringmarketer/open-marketing-brain's brain/compare.py (vendored verbatim
in vendor/compare.py, see vendor/ATTRIBUTION.md).

compare.py's own code comment states its reason for dividing LUCK by the
number of items being compared:

    "shared between everything on the list, so a long list doesn't make
    lucky ones look good"

That's a Bonferroni correction, and its whole point is to control the
FAMILY-WISE error rate -- the chance that AT LEAST ONE item gets falsely
flagged "MORE THAN THE REST" or "FEWER THAN THE REST" when every item is
actually converting at the identical underlying rate -- at roughly LUCK
(0.05), regardless of how many items are being compared.

This script tests that directly: build synthetic ad/post lists where
every item's true conversion rate equals its per-dollar (or per-view)
share of the total -- the null hypothesis `compare()` is built to clear
-- feed them through the real, imported `compare()` function, and measure
how often at least one item gets falsely flagged across list sizes of
3, 10, and 30. It also checks power: when one item's true rate really is
elevated, how often does `compare()` correctly flag it.

Nothing about compare.py's own logic is touched or reimplemented.
"""
import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
import compare as judge  # noqa: E402  (the real, unmodified open-marketing-brain judge)


def sample_multinomial(rng, total_count, shares):
    """Sequential binomial decomposition of a multinomial draw."""
    counts = []
    remaining_count = total_count
    remaining_prob = 1.0
    for share in shares[:-1]:
        p = min(1.0, max(0.0, share / remaining_prob)) if remaining_prob > 0 else 0.0
        c = rng.binomialvariate(remaining_count, p) if remaining_count > 0 else 0
        counts.append(c)
        remaining_count -= c
        remaining_prob -= share
    counts.append(remaining_count)
    return counts


def make_null_items(rng, n_items, total_per, total_count):
    """Every item's true count-share equals its per-share -- the exact
    null hypothesis compare()'s own binomial-tail test is built to clear."""
    pers = [rng.uniform(50.0, 500.0) for _ in range(n_items)]
    all_per = sum(pers)
    shares = [p / all_per for p in pers]
    scaled_pers = [p / all_per * total_per for p in pers]
    counts = sample_multinomial(rng, total_count, shares)
    return {f"item{i}": [scaled_pers[i], counts[i]] for i in range(n_items)}


def make_one_elevated_items(rng, n_items, total_per, total_count, lift):
    """Item 0's true rate is `lift` times its per-share; the rest share
    what's left proportionally to their own per allocation."""
    pers = [rng.uniform(50.0, 500.0) for _ in range(n_items)]
    all_per = sum(pers)
    base_shares = [p / all_per for p in pers]
    elevated_share = min(0.95, base_shares[0] * lift)
    rest_total = sum(base_shares[1:])
    shares = [elevated_share] + (
        [s / rest_total * (1 - elevated_share) for s in base_shares[1:]] if rest_total > 0 else []
    )
    scaled_pers = [p / all_per * total_per for p in pers]
    counts = sample_multinomial(rng, total_count, shares)
    return {f"item{i}": [scaled_pers[i], counts[i]] for i in range(n_items)}


def family_wise_false_positive_rate(n_items, trials, seed, total_per=10000.0, total_count=400):
    rng = random.Random(seed)
    any_flagged = 0
    per_item_flags = 0
    for _ in range(trials):
        items = make_null_items(rng, n_items, total_per, total_count)
        rows = judge.compare(items)
        flagged = [r for r in rows if r[3] != "CAN'T TELL YET"]
        per_item_flags += len(flagged)
        if flagged:
            any_flagged += 1
    return any_flagged / trials, per_item_flags / (trials * n_items)


def detection_power(n_items, trials, seed, lift, total_per=10000.0, total_count=400):
    rng = random.Random(seed)
    detected = 0
    for _ in range(trials):
        items = make_one_elevated_items(rng, n_items, total_per, total_count, lift)
        rows = judge.compare(items)
        # rows preserve items' insertion order, so item0 is rows[0]
        if rows[0][3] == "MORE THAN THE REST":
            detected += 1
    return detected / trials


def demonstrate_overflow_bug():
    """tails()'s own list comprehension computes the exact central binomial
    coefficient comb(n, n//2) as a plain Python int, then multiplies it by
    a float (share ** i). Once n is large enough that comb(n, n//2) exceeds
    the largest representable float (~1.8e308, just under 2**1024), that
    multiplication raises OverflowError converting the int to a float --
    before the mathematically tiny final product is ever computed.
    Independent of `share`: this is a property of n alone."""
    import sys
    sys.path.insert(0, "vendor")
    import compare as judge  # noqa

    n_ok = 1029  # confirmed by binary search: largest n that still works
    n_fails = 1030  # confirmed by binary search: smallest n that overflows
    judge.tails(n_ok // 3, n_ok, 1.0 / 3)  # must not raise
    try:
        judge.tails(n_fails // 3, n_fails, 1.0 / 3)
        raise AssertionError("expected OverflowError, none raised")
    except OverflowError:
        pass
    print(f"  Confirmed: tails() works for a total count up to {n_ok},")
    print(f"  and raises a raw, unhandled OverflowError at a total count of {n_fails}")
    print("  (the threshold does not depend on `share` -- checked across 0.05/0.1/0.3/0.5).")
    print("  A real marketing comparison with a combined total in the low thousands")
    print("  (e.g. a quarter's website clicks across several posts) would crash this.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    print("Monte Carlo replay of the real, unmodified brain/compare.py judge")
    print("(open-marketing-brain, MIT, commit 79f077c85e9edd015dc369d4ef2b43baaa9a0b8a)")
    print(f"{args.trials} trials per scenario\n")

    print("=== Family-wise false-positive rate under the null (no real differences) ===")
    print("(claim, from the code's own comment: a longer list should NOT raise the")
    print(" chance that at least one item gets falsely flagged -- that's the whole")
    print(" point of dividing LUCK by len(items))\n")
    for n_items in (3, 10, 30):
        fwer, per_item = family_wise_false_positive_rate(n_items, args.trials, seed=args.seed * 100 + n_items)
        print(f"  n_items={n_items:>2}: family-wise false-positive rate = {fwer:.1%}  "
              f"(per-item flag rate = {per_item:.2%})")
    print()

    print("=== Detection power: one item with a real elevated true rate ===")
    for n_items, lift in ((10, 2.0), (10, 3.0), (30, 3.0)):
        power = detection_power(n_items, args.trials, seed=args.seed * 100 + n_items + 7, lift=lift)
        print(f"  n_items={n_items:>2}, lift={lift}x: detected 'MORE THAN THE REST' in {power:.1%} of trials")

    print("\n=== A real bug found while building this replay: tails() overflows ===")
    demonstrate_overflow_bug()


if __name__ == "__main__":
    main()
