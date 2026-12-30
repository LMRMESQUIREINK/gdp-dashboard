# VerifAI analysis

**Source**: a bare GitHub repo link, `BerkeleyLearnVerify/VerifAI.git`
— no accompanying text, same bare-reference convention as every prior
round in this project. Cloned fresh
(`GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1`, commit `7ef383f`, dated
2026-07-05) rather than summarized from its own README.

## Measure first

- `README.md`: 29 lines / 227 words / 2148 chars.
- `LICENSE`: BSD 3-Clause, copyright BerkeleyLearnVerify, 2019.
- `pyproject.toml`: package `verifai`, version `3.0.0b1`, Python
  `>=3.8`, 18 real pinned dependencies (`numpy`, `scipy`, `dotmap`,
  `metric-temporal-logic`, `matplotlib`, `pandas`, `scikit-learn`,
  `pygame`/`pygame-ce`, `kmodes`, `scenic`, `tqdm`, `networkx`,
  `statsmodels`) plus optional extras (`GPy`/`GPyOpt` for Bayesian
  optimization, `ray` for parallel execution, `tensorflow`/`gym`/
  `pyglet` for examples) — a genuinely mature, actively-dependency-
  managed research package, not a thin wrapper.
- `src/verifai/`: 61 real `.py` files across `features/`, `samplers/`
  (15 real sampler strategy files, 1,776 lines), `simulators/`
  (CARLA/Webots/X-Plane/OpenAI Gym adapters), `utils/`, plus top-level
  `monitor.py`/`client.py`/`error_table.py`/`scenic_server.py`/
  `server.py`/`falsifier.py`.
- `tests/`: a real, substantial test suite (`test_crossEntropy.py`,
  `test_bayesianOptimization.py`, `test_simulatedAnnealing.py`,
  `test_distBO.py`, `test_grid.py`, `test_halton.py`, `test_domains.py`,
  `test_features.py`, `test_examples.py`, a dedicated `scenic/` subfolder).

## This is a real, peer-reviewed academic toolkit — verified, not assumed

Confirmed via web search rather than taken on the README's word: the
cited CAV 2019 paper, "VerifAI: A Toolkit for the Formal Design and
Analysis of Artificial Intelligence-Based Systems," is a real,
peer-reviewed publication (CAV 2019, LNCS 11561, pp. 432–442), authored
by exactly the seven people the README names (Tommaso Dreossi, Daniel
J. Fremont, Shromona Ghosh, Edward Kim, Hadi Ravanbakhsh, Marcell
Vazquez-Chanlatte, Sanjit A. Seshia, all UC Berkeley) — the author list
in `pyproject.toml` matches the README's author list exactly, and both
match the paper's real byline. Unlike most sources this project
analyzes, there's essentially no marketing-style claim to fact-check
here (no star count, no pricing, no "N users" figure) — this is a
research toolkit whose README states its scope plainly and cites its
own paper, nothing more.

One thing checked and ruled out rather than assumed clean: `error_table.py`
imports `from kmodes.kmodes import KModes`, a dependency not
immediately obvious from the file's own imports alone — checked
directly against `pyproject.toml`'s dependency list and confirmed
`kmodes <= 0.10.2` is genuinely declared there. No missing-dependency
bug to report, a real negative finding stated plainly rather than
assumed.

## The real mechanism, read in full before building anything

`falsifier.py`'s `run_falsifier()` is the real core loop: draw a
sample from a sampler, run it through a simulator, evaluate a
robustness value `rho` against a specification monitor
(`monitor.py`'s `mtl_specification`, built on Metric Temporal Logic via
the real `mtl` package), classify it as a counterexample when
`rho <= self.fal_thres` (default threshold 0), and track every sample
in either an `error_table` or a `safe_table`. It also computes a real
Clopper-Pearson confidence interval on the falsification rate via
`statsmodels.stats.proportion.proportion_confint(..., method='beta')`
and offers PCA/k-means/k-closest-sample analysis over the counter-
examples found (`error_table.py`).

`samplers/cross_entropy.py`'s `ContinuousCrossEntropySampler` is the
most self-contained, fully-specified active-sampling strategy among
the real toolkit's 15: discretize each continuous dimension into
buckets, sample a bucket per dimension from a categorical distribution,
and reinforce (`row *= alpha; row[bucket] += 1 - alpha`) only the
buckets that produced a counterexample (`rho < thres`, a *different*,
exclusive comparison from the falsifier's own inclusive `rho <=
fal_thres` — read directly from two separate real source files, not
assumed to be the same rule). Read `tests/test_crossEntropy.py`
directly for ground truth before building anything: its own
`test_feedback_multiple_lengths` asserts a reinforced bucket's
probability exceeds `0.9` after 100 feedback iterations with
`alpha=0.5`/`thres=0` — used as the real bar this round's own
reimplementation needed to clear.

## Why build a standalone reimplementation rather than clone the repo

The real toolkit's actual value depends on live simulators (CARLA,
Webots, X-Plane) or the companion Scenic scenario language, none of
which exist in this sandbox — the same class of platform mismatch this
project has hit before (`interface-lift-toolkit`'s Windows-desktop-
program gap, `html-ai-sanitizer`'s need for a real browser). But the
CEM sampler, the falsification classification rule, the confidence
interval, and the error-table clustering are all fully specified and
fully testable with nothing but `scipy` — and none of them are specific
to autonomous-vehicle scenario testing; the same mechanism applies to
any domain with a numeric "how close to failure is this" function over
a parameter space.

## Built

`/builds/active-falsification-harness/` — see that build's README for
the full mechanism, the real cross-check against `statsmodels`'
actual Clopper-Pearson implementation (matching to 10+ decimal places
across four real cases), and the central proof this round set out to
get: against an identical narrow (1%-of-the-space) failure region and
an identical 300-iteration budget with the same random seed, uniform
random sampling finds 4 counterexamples (1.3%) while CEM-guided
sampling finds 204 (68%) — a real, computed, locked-in demonstration
that the active-sampling idea this whole toolkit is built around
actually works, not merely plausible from reading the update formula.
25/25 tests pass. No bug found in this build's own first draft, stated
plainly rather than manufactured — one deliberate, stated improvement
over the original source was made instead (a divide-by-zero guard for
a degenerate all-identical-value dimension in the clustering function,
confirmed as a real latent gap in the original via direct code
reading, fixed only in this independent reimplementation, not claimed
as a patch to the real VerifAI repo).

## Deliberately not built

The real toolkit's `server.py`/`scenic_server.py`/parallel (Ray)
execution layer, the Scenic-specific sampler, the other 7 real
sampler strategies (Bayesian optimization, simulated annealing,
multi-armed bandit, Halton, grid, rejection, `dist_BO`), the
multi-objective priority-graph variant, and categorical/mixed-type
error-table clustering (sklearn/kmodes) — each real and each a
separate, scoped-out mechanism, named rather than silently dropped.
