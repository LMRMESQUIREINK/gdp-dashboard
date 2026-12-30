"""
Real-run test suite for speedup_gate.py.

Reproduces the real source's own documented properties directly where
possible (the exact "ABCCBABCAACBCABBAC" six-round pattern string, the
mix() reproducibility/distinctness properties), and otherwise
reconstructs the real `fa-stats` test suite's own named scenarios
(a clear 2x speedup, a 2% difference under 5% noise read as Same, a
minimum-gain floor that the whole interval must clear, a false-alarm
rate check across many A/A trials) as real, numeric assertions against
this independent Python reimplementation.
"""

import math
import random

from speedup_gate import (
    A,
    B,
    C,
    MIN_RUNS,
    NOISE_FLOOR,
    Side,
    Standing,
    bootstrap_ratio,
    decide,
    interleave,
    interleave_seeded,
    mix,
    noise,
)

_passed = 0
_failed = 0


def check(label, condition):
    global _passed, _failed
    if condition:
        _passed += 1
    else:
        _failed += 1
        print(f"FAILED: {label}")


def scaled(xs, by):
    return [x * by for x in xs]


BASE = [1.00, 1.02, 0.98, 1.01, 0.99, 1.03, 0.97]


def wobble(amount, shift, n):
    pattern = [-1.0, 0.6, 0.0, 0.9, -0.5, 0.3, -0.8]
    return [1.0 + amount * pattern[(i + shift) % len(pattern)] for i in range(n)]


# ---------------------------------------------------------------------------
# mix() -- reproducibility and distinctness
# ---------------------------------------------------------------------------

check("mix(5,1) is reproducible", mix(5, 1) == mix(5, 1))
check("mix(5,1) != mix(5,2) (different salt)", mix(5, 1) != mix(5, 2))
check("mix(5,1) != mix(6,1) (different seed)", mix(5, 1) != mix(6, 1))
check("mix(0,0) != 0", mix(0, 0) != 0)


# ---------------------------------------------------------------------------
# bootstrap_ratio() / noise()
# ---------------------------------------------------------------------------

i = bootstrap_ratio([2.0] * 5, [2.0] * 5, 500, 1)
check("identical samples give a ratio of exactly one", (i.low, i.mid, i.high) == (1.0, 1.0, 1.0))

i = bootstrap_ratio(BASE, scaled(BASE, 0.5), 2000, 7)
check("a clear two times speedup has mid == 2.0", abs(i.mid - 2.0) < 1e-9)
check("a clear two times speedup: low in (1.85, 2.0]", 1.85 < i.low <= 2.0)
check("a clear two times speedup: high in [2.0, 2.15)", 2.0 <= i.high < 2.15)

i = bootstrap_ratio(BASE, scaled(BASE, 2.0), 2000, 3)
check("a slowdown gives mid == 0.5", abs(i.mid - 0.5) < 1e-9)
check("a slowdown gives high < 0.55", i.high < 0.55)

candidate = scaled(BASE, 0.9)
a = bootstrap_ratio(BASE, candidate, 2000, 42)
b = bootstrap_ratio(BASE, candidate, 2000, 42)
check("the same seed gives the same interval", a == b)

check("empty base is unknown", not bootstrap_ratio([], [1.0], 100, 1).is_known())
check("empty candidate is unknown", not bootstrap_ratio([1.0], [], 100, 1).is_known())
check("a NaN entry makes the input unusable", not bootstrap_ratio([1.0, float("nan")], [1.0], 100, 1).is_known())
check("an infinite entry makes the input unusable", not bootstrap_ratio([1.0], [float("inf")], 100, 1).is_known())
check("a zero entry makes the input unusable", not bootstrap_ratio([1.0, 0.0], [1.0], 100, 1).is_known())
check("a negative entry makes the input unusable", not bootstrap_ratio([1.0, -1.0], [1.0], 100, 1).is_known())
check("zero resamples is unknown", not bootstrap_ratio([1.0], [1.0], 0, 1).is_known())

check("noise never drops below the floor on identical runs", noise([1.0] * 6, [1.0] * 6, 1) == NOISE_FLOOR)
tiny = scaled(BASE, 1.0001)
check("noise still clears the floor on a near-identical run", noise([1.0] * 6, tiny[:6], 1) >= NOISE_FLOOR)

quiet = [1.000, 1.002, 0.999, 1.001, 1.000, 0.998, 1.001]
loud = [1.0, 1.2, 0.85, 1.1, 0.9, 1.25, 0.8]
q = noise(quiet, scaled(quiet, 1.001), 9)
loud_n = noise(loud, scaled(loud, 1.001), 9)
check("noise grows a lot when the runs themselves are jumpy", loud_n > 10.0 * q)
check("a genuinely jumpy noise reading is well above the floor", loud_n > 0.1)

check("noise of unusable input is NaN, not quiet", math.isnan(noise([], [1.0], 1)))


# ---------------------------------------------------------------------------
# decide() -- the real fa-stats test scenarios, reproduced
# ---------------------------------------------------------------------------

xs = wobble(0.02, 0, 7)
d = decide(xs, xs, xs, 0.03, 1)
check("identical samples: speedup is 1.0", d.speedup == 1.0)
check("identical samples: standing is Same", d.standing == Standing.SAME)
check("identical samples: judged and nothing ignored", d.judged and d.ignored_runs == 0)
check("identical samples: does not ask for more runs", not d.more_runs_may_decide)

base = wobble(0.01, 0, 7)
d = decide(base, scaled(wobble(0.01, 3, 7), 0.5), wobble(0.01, 5, 7), 0.03, 1)
check("a clear 2x speedup with tight samples is Faster", d.standing == Standing.FASTER)
check("a clear 2x speedup: ci_low > 1.9 and ci_high < 2.1", d.ci_low > 1.9 and d.ci_high < 2.1)
check("a clear 2x speedup: noise stays low", d.noise < 0.05)
check("a clear verdict never asks for more runs", not d.more_runs_may_decide)

base = wobble(0.05, 0, 7)
candidate = scaled(wobble(0.05, 2, 7), 0.98)
control = wobble(0.05, 4, 7)
d = decide(base, candidate, control, 0.0, 1)
check("a 2% difference under 5% noise reads as Same", d.standing == Standing.SAME)
check("a 2% difference under 5% noise: noise > 0.02", d.noise > 0.02)

base = wobble(0.01, 0, 7)
d = decide(base, scaled(wobble(0.01, 3, 7), 1.5), wobble(0.01, 5, 7), 0.03, 1)
check("a clear slowdown is Slower", d.standing == Standing.SLOWER)
check("a clear slowdown: ci_high < 0.7", d.ci_high < 0.7)

base = wobble(0.001, 0, 7)
candidate = scaled(wobble(0.001, 3, 7), 0.98)
control = wobble(0.001, 5, 7)
any_gain = decide(base, candidate, control, 0.0, 1)
check("a real 2% gain is Faster with no minimum set", any_gain.standing == Standing.FASTER)
strict = decide(base, candidate, control, 0.03, 1)
check("the same 2% gain under a 3% minimum is Same", strict.standing == Standing.SAME)
check("a min_gain miss does not ask for more runs (it cannot ever clear)", not strict.more_runs_may_decide)
check("a 1% minimum lets the same gain through", decide(base, candidate, control, 0.01, 1).standing == Standing.FASTER)

base = wobble(0.001, 0, 7)
control = wobble(0.001, 5, 7)
d = decide(base, scaled(wobble(0.001, 3, 7), 0.97), control, 0.03, 1)
check("right on the 3% min-gain line (interval, not just estimate) is Same", d.standing == Standing.SAME)
d = decide(base, scaled(wobble(0.001, 3, 7), 0.95), control, 0.03, 1)
check("5% faster clears the 3% min-gain line", d.standing == Standing.FASTER)

base = wobble(0.01, 0, 7)
fast = scaled(wobble(0.01, 3, 7), 0.01)
control = wobble(0.01, 5, 7)
check("a min_gain of 1.0 (100%) can never be met", decide(base, fast, control, 1.0, 1).standing == Standing.SAME)
check("a min_gain of 2.0 can never be met", decide(base, fast, control, 2.0, 1).standing == Standing.SAME)
check("a NaN min_gain can never be met", decide(base, fast, control, float("nan"), 1).standing == Standing.SAME)
check("a min_gain of 0.5 can be met by a real 99% speedup", decide(base, fast, control, 0.5, 1).standing == Standing.FASTER)
check("a negative min_gain asks for nothing", decide(base, fast, control, -1.0, 1).standing == Standing.FASTER)

base = wobble(0.01, 0, 7)
slow = scaled(wobble(0.01, 3, 7), 1.04)
control = wobble(0.01, 5, 7)
for g in (0.0, 0.03, 0.5):
    check(f"min_gain={g} does not hold back a real slowdown", decide(base, slow, control, g, 1).standing == Standing.SLOWER)

base = wobble(0.02, 0, 7)
control = wobble(0.02, 5, 7)
wild_candidate = wobble(0.02, 3, 7)
wild_candidate[2] *= 10.0
check(
    "one wild run on the candidate side does not flip same code to a verdict",
    decide(base, wild_candidate, control, 0.03, 1).standing == Standing.SAME,
)
wild_base = list(base)
wild_base[4] *= 10.0
check(
    "one wild run on the base side does not flip same code to a verdict",
    decide(wild_base, wobble(0.02, 3, 7), control, 0.03, 1).standing == Standing.SAME,
)
halved = scaled(wobble(0.02, 3, 7), 0.5)
halved[2] *= 10.0
check("a real 2x speedup survives one wild run too", decide(base, halved, control, 0.03, 1).standing == Standing.FASTER)

good = wobble(0.01, 0, 7)
fast_short = scaled(good, 0.5)
for b_, c_, k_ in (
    (good[:2], fast_short, good),
    (good, fast_short[:2], good),
    (good, fast_short, good[:2]),
):
    d = decide(b_, c_, k_, 0.03, 1)
    check(f"fewer than {MIN_RUNS} usable runs: Same", d.standing == Standing.SAME)
    check(f"fewer than {MIN_RUNS} usable runs: not judged, asks for more", d.more_runs_may_decide and not d.judged)

none = decide([], [], [], 0.03, 1)
check("no runs at all: Same and asks for more", (none.standing, none.more_runs_may_decide) == (Standing.SAME, True))
check("no runs at all: everything else is zero", (none.speedup, none.ci_low, none.ci_high, none.noise) == (0.0, 0.0, 0.0, 0.0))

good = wobble(0.01, 0, 7)
for bad in ([float("nan")] * 7, [0.0] * 7, [-1.0] * 7, [float("inf")] * 7):
    for d in (decide(bad, good, good, 0.03, 1), decide(good, bad, good, 0.03, 1), decide(good, good, bad, 0.03, 1)):
        check("a fully broken side reads Same", d.standing == Standing.SAME)
        check("a fully broken side is not judged and does not ask for more runs", not d.more_runs_may_decide and not d.judged)
        check("a fully broken side ignores every one of its runs", d.ignored_runs == 7)

base = wobble(0.01, 0, 9)
control = wobble(0.01, 5, 9)
fast = scaled(wobble(0.01, 3, 9), 0.5)
b2, c2, k2 = list(base), list(fast), list(control)
b2[2] = 0.0
c2[4] = float("nan")
k2[0] = -0.5
d = decide(b2, c2, k2, 0.03, 1)
check("one bad run per side (3 total) is dropped, not thrown away", d.ignored_runs == 3)
check("a clean verdict still comes through after dropping the 3 bad runs", d.judged and d.standing == Standing.FASTER)

base = wobble(0.001, 0, 7)
control = wobble(0.001, 5, 7)
jumpy_fast = [1.2, 0.7, 0.8, 1.1, 0.85, 1.0, 0.8]
d = decide(base, jumpy_fast, control, 0.03, 1)
check("a jumpy candidate whose point estimate looks fast reads Same", d.standing == Standing.SAME)
check("a jumpy candidate whose point estimate looks fast asks for more runs", d.more_runs_may_decide)


def false_alarms(n, sd, min_gain, seeds=500):
    faster = 0
    slower = 0
    for seed in range(seeds):
        base_runs = _noisy_runs(seed, n, sd, 0)
        candidate_runs = _noisy_runs(seed, n, sd, 1)
        control_runs = _noisy_runs(seed, n, sd, 2)
        d = decide(base_runs, candidate_runs, control_runs, min_gain, seed)
        if d.standing == Standing.FASTER:
            faster += 1
        elif d.standing == Standing.SLOWER:
            slower += 1
    return faster, slower


def _noisy_runs(seed, n, sd, stream):
    rng = random.Random(f"{seed}:{stream}")
    out = []
    for _ in range(n):
        u1 = 1.0 - rng.random()
        u2 = rng.random()
        z = math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)
        t = math.exp(sd * z)
        if rng.random() < 0.08:
            t *= 1.5 + 2.0 * rng.random()
        out.append(t)
    return out


for n, sd in ((7, 0.05), (5, 0.15), (11, 0.02)):
    faster, slower = false_alarms(n, sd, 0.0)
    rate = (faster + slower) / 500.0
    check(
        f"A/A comparison (n={n}, sd={sd}): false-alarm rate under 5% ({faster} faster, {slower} slower)",
        rate < 0.05,
    )

faster, slower = false_alarms(7, 0.05, 0.03)
check(
    f"A/A comparison with the usual 3% minimum gain: false alarms are rarer still ({faster} faster, {slower} slower)",
    faster + slower <= 10,
)

# the real 15%-gain power test, reconstructed with this module's own RNG
found = 0
for seed in range(200):
    rng = random.Random(f"power:{seed}")

    def runs(n, sd, scale):
        out = []
        for _ in range(n):
            u1 = 1.0 - rng.random()
            u2 = rng.random()
            z = math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)
            t = scale * math.exp(sd * z)
            if rng.random() < 0.08:
                t *= 1.5 + 2.0 * rng.random()
            out.append(t)
        return out

    base_runs = runs(11, 0.03, 1.0)
    candidate_runs = runs(11, 0.03, 0.85)
    control_runs = runs(11, 0.03, 1.0)
    if decide(base_runs, candidate_runs, control_runs, 0.03, seed).standing == Standing.FASTER:
        found += 1
check(f"a real 15% gain is usually found (found {found} of 200)", found >= 150)


# ---------------------------------------------------------------------------
# interleave() / interleave_seeded()
# ---------------------------------------------------------------------------

letters = {A: "A", B: "B", C: "C"}


def as_letters(order):
    return "".join(letters[s] for s in order)


check(
    "a full block of six rounds follows the documented ABCCBABCAACBCABBAC pattern exactly",
    as_letters(interleave(6, True)) == "ABCCBABCAACBCABBAC",
)
check(
    "without a control the two sides simply swap each round",
    interleave(4, False) == [A, B, B, A, A, B, B, A],
)
check("zero runs gives an empty plan", interleave(0, True) == [] and interleave(0, False) == [])
check("one run each is exactly one round", interleave(1, True) == [A, B, C] and interleave(1, False) == [A, B])

for runs in range(0, 31):
    order = interleave(runs, True)
    check(f"with control, runs={runs}: every side appears exactly {runs} times", len(order) == runs * 3)
    for side in (A, B, C):
        check(f"with control, runs={runs}: {side} appears exactly {runs} times", order.count(side) == runs)

    order2 = interleave(runs, False)
    check(f"without control, runs={runs}: length is {runs*2}", len(order2) == runs * 2)
    check(f"without control, runs={runs}: Control never appears", C not in order2)

for runs in range(1, 14):
    order = interleave(runs, True)
    rounds = [order[i : i + 3] for i in range(0, len(order), 3)]
    check(
        f"runs={runs}: every round of three takes each side exactly once",
        all(sorted(r, key=str) == sorted([A, B, C], key=str) for r in rounds),
    )


def at_slot(order, width, side, slot):
    rounds = [order[i : i + width] for i in range(0, len(order), width)]
    return sum(1 for r in rounds if r[slot] == side)


def spread(counts):
    counts = list(counts)
    return max(counts) - min(counts)


for runs in range(1, 11):
    order = interleave(runs, True)
    firsts = spread(at_slot(order, 3, s, 0) for s in (A, B, C))
    lasts = spread(at_slot(order, 3, s, 2) for s in (A, B, C))
    check(f"runs={runs}: no side is systematically first or last (firsts {firsts}, lasts {lasts})", firsts <= 1 and lasts <= 1)

for runs in range(1, 31):
    order = interleave(runs, True)
    rounds = [order[i : i + 3] for i in range(0, len(order), 3)]

    def slot_sum(side):
        return sum(r.index(side) for r in rounds)

    gap = spread(slot_sum(s) for s in (A, B, C))
    if runs % 6 == 1:
        check(f"runs={runs}: average-slot gap is small right after a lone leftover round", gap <= 2)
    else:
        check(f"runs={runs}: average slot position is exactly equal across sides", gap == 0)

for seed in range(40):
    for runs in range(1, 11):
        order = interleave_seeded(runs, True, seed)
        check(
            f"seed={seed} runs={runs}: a seeded order is reproducible",
            order == interleave_seeded(runs, True, seed),
        )
        for side in (A, B, C):
            check(
                f"seed={seed} runs={runs}: {side} still appears exactly {runs} times after seeding",
                order.count(side) == runs,
            )
        plain = interleave_seeded(runs, False, seed)
        check(f"seed={seed} runs={runs}: a seeded no-control order has length {runs*2}", len(plain) == runs * 2)
        check(f"seed={seed} runs={runs}: a seeded no-control order never contains Control", C not in plain)

firsts = {interleave_seeded(3, True, seed)[0] for seed in range(60)}
check("across many seeds (with control), every one of the 3 sides takes a turn going first", firsts == {A, B, C})
firsts_nc = {interleave_seeded(3, False, seed)[0] for seed in range(60)}
check("across many seeds (no control), both sides take a turn going first", firsts_nc == {A, B})

base_first = sum(1 for s in range(300) if interleave_seeded(5, True, s)[0] == A)
check(
    f"the original is not systematically first across many sessions (base first {base_first}/300)",
    60 <= base_first <= 140,
)


print(f"\n{_passed} passed, {_failed} failed")
if _failed:
    raise SystemExit(1)
