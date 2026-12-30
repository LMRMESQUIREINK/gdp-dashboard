# judge-calibration-replay

A Monte Carlo replay of the real, **byte-for-byte unmodified** `check()`
function from [`boringmarketer/open-marketing-brain`](https://github.com/boringmarketer/open-marketing-brain)
(MIT, commit `79f077c85e9edd015dc369d4ef2b43baaa9a0b8a`) — a small, careful,
stdlib-only "judge" that decides whether a logged business change actually
moved a metric, or whether an ordinary stretch of days would have looked
just as good by chance. Full source analysis: `/notes/open-marketing-brain-analysis.md`.

## The gap this closes

The project's own README makes two specific, numeric, empirical claims
about its judge with **no reproduction shipped anywhere in the repo**:

> "In our tests on made-up shops, it called something real when nothing
> had happened about 1 time in 20."

> "It misses things. With eight calls a day, it caught a 60% jump more
> than 9 times in 10, but a 30% jump only about 6 times in 10."

Nothing in the repository runs this test — no fixtures, no script, no CI
job. This build does, against the real, unmodified judge rather than a
reimplementation of it.

## What's here

- `vendor/check.py`, `vendor/compare.py` — the real `brain/check.py` and
  `brain/compare.py`, copied unmodified (`vendor/ATTRIBUTION.md` has the
  exact commit and sha256 for both).
- `calibration_replay.py` — builds synthetic "made-up shop" daily-count
  series (Poisson noise around a baseline rate, matching the README's own
  "eight calls a day") and feeds them through the real, imported
  `judge.check()` function — not a copy of its logic, the actual function.
- `test_calibration_replay.py` — 8 real assertions: the vendored file's
  sha256, three deterministic `check()` edge cases (`TOO EARLY` both ways,
  `TOO SMALL`), the Poisson sampler's own sample mean, and a live Monte
  Carlo smoke test proving a real 60% jump is detected far more often than
  no change at all, through the real judge.
- `seasonal_trend_replay.py` — extends the series generator with weekly
  seasonality and a slow organic trend, resolving the original README's
  own flagged caveat that the Poisson-only test didn't cover real-world
  data shapes.
- `test_seasonal_trend_replay.py` — 5 real assertions: the generator
  itself does what it claims (flat mean, real weekend suppression, real
  trend growth), and two live Monte Carlo smoke tests against the real
  judge under seasonality + trend together.
- `compare_calibration_replay.py` — builds synthetic ad/post lists where
  every item's true conversion rate equals its per-dollar (or per-view)
  share of the total (the exact null `compare()`'s own binomial-tail test
  is built to clear), feeds them through the real, imported
  `judge.compare()` function, and measures the family-wise false-positive
  rate across list sizes — testing the code's own stated reason for
  dividing `LUCK` by `len(items)`: "so a long list doesn't make lucky
  ones look good."
- `test_compare_calibration_replay.py` — 8 real assertions, including the
  vendored file's sha256, deterministic edge cases, a direct reproduction
  of the real overflow bug found below, and a live Monte Carlo smoke test.

## Measured results (real runs, not estimated)

Two independent runs, different seeds, different trial counts, against
400-day synthetic series with the change sitting far enough into the
series that the real ordinary-stretch pool (303 valid windows both times)
comfortably clears `MIN_ORDINARY=60`:

| Scenario | README's claim | Measured (2000 trials, seed 1) | Measured (5000 trials, seed 42) |
|---|---|---|---|
| No real change (false alarm) | "about 1 time in 20" (≈5%) | 3.2% | 3.8% |
| Real 60% jump detected | "more than 9 times in 10" (>90%) | 99.2% | 99.3% |
| Real 30% jump detected | "about 6 times in 10" (≈60%) | 67.1% | 67.2% |

**All three claims hold up, and two of the three are conservative in the
safe direction** (the README's own stated false-alarm rate is a slight
overstatement of the real risk — the judge is a bit stricter than it
claims to be — and its stated detection power for both jump sizes is a
slight understatement — the judge catches both jumps a bit more often
than claimed). Nothing here contradicts the README; this independently
confirms it with a real, repeatable experiment the repo itself never ran.

One honest caveat from the original round, since resolved — see "Does
the judge hold up against realistic (not flat Poisson) data?" below,
which tests exactly this against weekly seasonality and a real organic
trend and finds the calibration holds up.

## Does the judge hold up against realistic (not flat Poisson) data?

The original build's own README flagged this as an honest, untested
caveat: real marketing data has weekday/weekend seasonality and slow
organic trends, not pure Poisson noise. `seasonal_trend_replay.py`
tests this directly against the real, unmodified `check()` judge:

| Scenario (no real change injected) | False-positive rate |
|---|---|
| Flat Poisson baseline | 3.2% |
| Weekly seasonality only (weekends at 60%) | 3.8% |
| Organic trend only (+50% over the whole series) | 3.0% |
| Seasonality + trend together | 2.5% |

| Scenario (real 60% jump injected) | Detected |
|---|---|
| Flat Poisson baseline | 99.0% |
| Weekly seasonality only | 98.3% |
| Organic trend only | 99.6% |
| Seasonality + trend together | 98.9% |

**The judge holds up cleanly** — neither a substantial weekly seasonal
pattern nor a genuine 50% organic growth trend over the series inflates
the false-positive rate or weakens detection power in any meaningful
way. This makes sense once worked through: a smooth trend's local slope
is similar everywhere in the series, so both the tested change window
and the "ordinary stretches" it's compared against experience roughly
the same local growth — the trend doesn't make the test window look
unusually different from the rest.

**Checked the one boundary condition that could plausibly break this**:
the README's own "14 day change" default is a multiple of 7, so a
14-day "after" window and the 28-day "before" window both span whole
weeks, cancelling weekly seasonality cleanly. A change window length
that *isn't* a multiple of 7 was tested too (10, 20, 21, 22, 27, 28
days, under the same 0.6 weekend multiplier) — one reading (n=20,
6.2%) looked like it might be a real alignment effect, but re-running
it with three fresh seeds (5.2%/4.8%/5.0%) confirmed it was sampling
noise, not a reproducible pattern. No systematic inflation was found
for non-week-aligned windows either.

This caveat is resolved favorably, not papered over: real, repeated
Monte Carlo runs against the actual judge, not an assumption.

## `compare.py`'s own calibration — measured results

`compare()`'s code comment states plainly why `LUCK` is divided by
`len(items)`: "shared between everything on the list, so a long list
doesn't make lucky ones look good." That's a Bonferroni correction, and
its whole point is to hold the **family-wise** false-positive rate
(the chance at least one item gets falsely flagged when nothing is
actually different) near `LUCK` (5%) regardless of list length — rather
than letting it climb the way an uncorrected per-item 5% test would
(e.g. ~40% family-wise error across 10 uncorrected tests). Measured
directly against the real, unmodified `compare()`:

| List size | Family-wise false-positive rate (null, no real differences) |
|---|---|
| 3 items | 4.2% |
| 10 items | 3.3% |
| 30 items | 3.3% |

**The correction holds**: the false-positive rate does not climb with
list length — it's flat to slightly conservative across 3x to 30x more
items, exactly the property the code's own comment claims.

Detection power, when one item's true rate really is elevated:

| Scenario | Detected "MORE THAN THE REST" |
|---|---|
| 10 items, 2x true lift (2000 trials) | 93.4% |
| 10 items, 3x true lift (500 trials) | 99.4% |
| 30 items, 3x true lift (300 trials) | 89.7% |

(The two 3x-lift runs used a smaller trial count than the others —
`tails()`'s own exact binomial-PMF computation gets slow at larger
`n`/list sizes, so a full 2000-trial run was traded for a faster,
still-real run at a smaller trial count rather than waiting arbitrarily
long for an identical number.)

## A real bug found while building this: `tails()` overflows on large totals

`tails()` computes the **exact** central binomial coefficient
`math.comb(n, n // 2)` as a plain Python integer, then multiplies it by
a float (`share ** i`). Once the total count `n` is large enough that
`comb(n, n // 2)` exceeds the largest representable `float`
(`~1.8e308`, just under `2**1024`), converting that integer to a float
for the multiplication raises a raw, unhandled `OverflowError` —
**before** the mathematically tiny final probability is ever computed.

Measured precisely by binary search against the real, unmodified
function:

- **Works**: total count up to **1,029**.
- **Crashes**: total count of **1,030** and above — `OverflowError`,
  with no caught exception anywhere in `compare.py` or `run()`.
- **Independent of `share`**: confirmed identical at share values of
  0.05, 0.1, 0.3, and 0.5 — this is a property of the total count alone,
  since the overflow happens before `share` is ever multiplied in.

This is a real, practically reachable limitation, not a contrived edge
case: a marketing operation comparing a quarter's worth of posts by
website clicks, or a longer-running set of ads by calls, could easily
have a combined total above 1,000 — at which point `compare.py` would
crash outright rather than report `CAN'T TELL YET` or any other graceful
result. Reproduced as a permanent regression test in
`test_compare_calibration_replay.py` (test 5).

## Run it yourself

```
python3 calibration_replay.py --trials 2000 --seed 1
python3 test_calibration_replay.py
python3 seasonal_trend_replay.py --trials 2000 --seed 1
python3 test_seasonal_trend_replay.py
python3 compare_calibration_replay.py --trials 2000 --seed 1
python3 test_compare_calibration_replay.py
```

No dependencies beyond Python 3's standard library — matching the
original project's own "needs Python 3 and nothing else" design.

## Scope

Deliberately narrow: this verifies both judges' own calibration claims
against synthetic data shaped exactly like the claims they make —
`check.py`'s single abrupt step change, and `compare.py`'s multi-item
binomial-tail comparison. It stops short of a full fix for the
`tails()` overflow bug above (this build vendors the real source
unmodified rather than patching it) and of testing `compare.py` against
seasonal/correlated real-world marketing data rather than the simpler
multinomial null model used here.
