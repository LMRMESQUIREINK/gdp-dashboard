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

- `vendor/check.py` — the real `brain/check.py`, copied unmodified
  (`vendor/ATTRIBUTION.md` has the exact commit and sha256).
- `calibration_replay.py` — builds synthetic "made-up shop" daily-count
  series (Poisson noise around a baseline rate, matching the README's own
  "eight calls a day") and feeds them through the real, imported
  `judge.check()` function — not a copy of its logic, the actual function.
- `test_calibration_replay.py` — 8 real assertions: the vendored file's
  sha256, three deterministic `check()` edge cases (`TOO EARLY` both ways,
  `TOO SMALL`), the Poisson sampler's own sample mean, and a live Monte
  Carlo smoke test proving a real 60% jump is detected far more often than
  no change at all, through the real judge.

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

One honest caveat, stated plainly: these are synthetic Poisson series
with one injected step change, not real-world marketing data (which has
weekday/weekend seasonality, slow trends, and correlated noise the
judge's own `WOBBLE`/`MIN_SIZE` guards are partly there to protect against).
The measured figures are a calibration check on the judge's own stated
math and its real code — they are not a claim that real shop data will
behave identically to Poisson noise.

## Run it yourself

```
python3 calibration_replay.py --trials 2000 --seed 1
python3 test_calibration_replay.py
```

No dependencies beyond Python 3's standard library — matching the
original project's own "needs Python 3 and nothing else" design.

## Scope

Deliberately narrow: this verifies the judge's calibration against
synthetic data with a single abrupt step change, which is exactly the
shape of claim the README makes and exactly the shape `check()`'s own
sliding-window "ordinary stretches" logic is built to detect. It does not
attempt to reproduce `brain/compare.py`'s separate binomial-tail ad/post
comparison (a different mechanism, with no comparable unverified claim
attached to it in the README).
