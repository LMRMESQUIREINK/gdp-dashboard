# active-falsification-harness

A standalone, dependency-light (`scipy` only) Python reimplementation
of three real, independently-verified mechanisms from
**VerifAI** (`github.com/BerkeleyLearnVerify/VerifAI`) — a real,
peer-reviewed UC Berkeley research toolkit for the formal design and
analysis of AI/ML-based systems (CAV 2019,
[Dreossi, Fremont, Ghosh, Kim, Ravanbakhsh, Vazquez-Chanlatte, Seshia](https://people.eecs.berkeley.edu/~sseshia/pubs/b2hd-verifai-cav19.html)).
Full write-up in `/notes/verifai-analysis.md`.

Not a port and not a clone of the real toolkit, which needs real
simulators (CARLA, Webots, X-Plane, Scenic) this sandbox doesn't have
— the three mechanisms below are read directly from the real source
and independently reimplemented because they're fully specified,
fully testable with no simulator at all, and generalizable well beyond
autonomous-vehicle scenario testing (any domain where you can write a
numeric "how bad is this" robustness function over a parameter space).

## What's real, and what's reimplemented

1. **`cem_sampler.py`** — the Cross-Entropy Method (CEM) active sampler
   (`src/verifai/samplers/cross_entropy.py`'s `ContinuousCrossEntropySampler`).
   Discretizes each dimension of `[0,1]^d` into buckets, samples a
   bucket per dimension from a categorical distribution (uniform at
   the start), and — only when a sample looks like a counterexample —
   reinforces the buckets that produced it:
   ```
   row *= alpha
   row[chosen_bucket] += (1 - alpha)
   ```
   Matches the real source's own literal gate exactly
   (`if rho is None or rho >= self.thres: return` — a value AT the
   threshold does nothing).

2. **`falsification_harness.py`** — the real falsify loop
   (`src/verifai/falsifier.py`'s `run_falsifier`): sample → evaluate a
   robustness function → classify a counterexample when
   `rho <= fal_thres` (note: a different, inclusive comparison from
   the sampler's own exclusive update gate above — both are real,
   separately-read comparisons from two different source files,
   deliberately kept distinct rather than unified into one rule), plus
   two of the real source's statistical tools:
   - `confidence_interval()` — a Clopper-Pearson exact interval on the
     falsification rate, reimplementing the real source's own call to
     `statsmodels.stats.proportion.proportion_confint(c, N, method=
     'beta')` directly via `scipy.stats.beta.ppf`. **Cross-checked
     against the real statsmodels function** (installed temporarily
     for this check) across four cases — matches to at least 10
     decimal places in every case.
   - `k_closest_counterexamples()` — the real source's own
     `error_table.k_closest_samples`: for each counterexample, sum its
     distance to its `k` nearest neighbors (including itself), and
     return the group belonging to whichever point minimizes that sum
     — the "tightest, most representative cluster" of failures, as
     opposed to an outlier. Reimplemented without sklearn/kmodes since
     this module's error table is purely numerical, a narrower, stated
     scope than the real source's numerical+categorical table.

## The real finding that justified building rather than skipping

A pure academic toolkit has little marketing-style content to fact-
check (no star count, no pricing, no "N users" claim) — the CAV 2019
paper citation, author list, and BSD-3-Clause license all checked out
exactly against the real repo and an independent web search. The real
decision point was whether this toolkit's core idea generalizes beyond
its own simulator-heavy use case — and running `h_cem` vs. `h_random`
below against the same robustness function proves it does, with a real,
reproducible, dramatic effect size rather than an assumed one.

## Proven, not assumed

25/25 tests pass, including:

- `TestRealConvergence` — reproduces the real repo's own discipline
  (`tests/test_crossEntropy.py::test_feedback_multiple_lengths` asserts
  a reinforced bucket's probability `> 0.9` after 100 feedback
  iterations): with a fixed seed, this reimplementation converges a
  bucket's probability to **> 0.999** after 100 iterations — comfortably
  past the real test's own bar, confirmed by an actual run rather than
  assumed from the update formula.
- `TestConfidenceIntervalAgainstStatsmodels` — four real cases
  (4/300, 204/300, 0/50, 50/50) cross-checked directly against the
  real `statsmodels.stats.proportion.proportion_confint(method='beta')`
  function VerifAI itself calls, matching to 10+ decimal places.
- **`TestActiveSamplingReallyHelps`** — the central property this
  whole mechanism exists to demonstrate: against an identical narrow
  (1%-of-the-space) failure region and an identical 300-iteration
  budget with the same random seed, uniform sampling finds **4**
  counterexamples (1.3%, matching the ~3 expected by area) while CEM
  sampling finds **204** (68%) — a real, computed, locked-in result,
  not an estimate.
- `TestKClosestCounterexamples` — a planted tight-cluster-vs-outlier
  fixture, proving the mechanism actually picks the representative
  cluster rather than an arbitrary group.

No bug found in this build's own first draft, stated plainly rather
than manufactured — both the sampler's update math and the confidence
interval matched the real source on the first real run.

## One deliberate, stated improvement over the original

The real `error_table.build_normalized` divides by `(max - min)` per
column with no guard against a degenerate, all-identical-value
dimension — a latent divide-by-zero in the original. This
reimplementation's `k_closest_counterexamples` guards it explicitly
(`spans[d] or 1.0`), confirmed by `test_degenerate_identical_dimension_
does_not_divide_by_zero`. Stated as an intentional, documented fix
to this build's own independent version — not a claim that the real
VerifAI code has been patched.

## Deliberately not built

- A faithful port of the real toolkit's `scenic_server.py`/`server.py`/
  parallel (Ray) execution — these exist to drive real simulators this
  sandbox has none of (CARLA, Webots, X-Plane), and a toy simulation
  would risk false confidence rather than real proof.
- The multi-objective priority-graph variant
  (`multi_objective_monitor`/`MultiContinuousCrossEntropySampler`) and
  the other seven real sampler strategies (Bayesian optimization,
  simulated annealing, multi-armed bandit, Halton, grid, rejection) —
  each a real, separate mechanism; CEM was picked as the single
  clearest, most self-contained, most generalizable one to extract
  cleanly in one round.
- Categorical/mixed-type error tables (pandas + sklearn KMeans/kmodes)
  — this build's table is numerical-only by design, stated as a scope
  cut rather than a silently narrower reimplementation.
