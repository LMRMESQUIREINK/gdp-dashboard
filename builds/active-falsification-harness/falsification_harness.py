"""
A standalone, independent reimplementation of VerifAI's generic
falsification loop (github.com/BerkeleyLearnVerify/VerifAI,
src/verifai/falsifier.py's `falsifier.run_falsifier` and
src/verifai/error_table.py's statistical/clustering analysis), built
from reading the real source directly rather than cloning the whole
research toolkit -- which needs CARLA/Webots/X-Plane/Scenic simulators
this sandbox doesn't have. This module keeps the three mechanisms that
are fully specified and testable with no simulator at all:

1. The sample -> evaluate -> classify loop, where a sample counts as a
   counterexample exactly when its robustness value rho satisfies
   ``rho <= fal_thres`` (the real source's own comparison, matching
   `falsifier.run_falsifier`'s ``ce = rho <= self.fal_thres`` line).

2. A Clopper-Pearson (exact "beta") confidence interval on the
   empirical falsification rate, reimplementing the real source's own
   call to ``statsmodels.stats.proportion.proportion_confint(c, N,
   method='beta')`` via ``scipy.stats.beta.ppf`` directly, so this
   module stays a close, checkable match to VerifAI's own statistical
   choice rather than inventing a different interval.

3. A min-sum-nearest-neighbor "closest cluster" analysis over the
   found counterexamples (the real source's own
   ``error_table.k_closest_samples``), reimplemented without sklearn/
   kmodes -- this build's error table is purely numerical, a narrower,
   stated scope than the real source's numerical+categorical table.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence, Tuple

from scipy.stats import beta as _beta_dist


@dataclass(frozen=True)
class SampleRecord:
    point: Tuple[float, ...]
    rho: float
    is_counterexample: bool


@dataclass
class FalsificationHarness:
    """Runs the real falsify loop against a user-supplied robustness
    function, with an optional adaptive sampler.

    ``sampler``: anything with ``.sample() -> (point, info)`` and
    ``.update(info, rho)``. Pass ``None`` (the default) to sample
    uniformly at random over [0, 1]^dimension -- VerifAI's own real
    fallback ("if self.sampler_type is None: self.sampler_type =
    'random'").
    """

    dimension: int
    robustness_fn: Callable[[Tuple[float, ...]], float]
    sampler: Optional[object] = None
    fal_thres: float = 0.0
    rng: object = field(default_factory=lambda: __import__("random").Random())

    def __post_init__(self) -> None:
        self.error_table: List[SampleRecord] = []
        self.safe_table: List[SampleRecord] = []

    def _random_sample(self) -> Tuple[Tuple[float, ...], None]:
        point = tuple(self.rng.random() for _ in range(self.dimension))
        return point, None

    def run(self, n_iters: int) -> None:
        if n_iters < 0:
            raise ValueError("n_iters must be non-negative")
        for _ in range(n_iters):
            if self.sampler is None:
                point, info = self._random_sample()
            else:
                point, info = self.sampler.sample()
            rho = self.robustness_fn(point)
            is_ce = rho <= self.fal_thres
            record = SampleRecord(point=point, rho=rho, is_counterexample=is_ce)
            if is_ce:
                self.error_table.append(record)
            else:
                self.safe_table.append(record)
            if self.sampler is not None:
                self.sampler.update(info, rho)

    @property
    def total_samples(self) -> int:
        return len(self.error_table) + len(self.safe_table)

    def falsification_rate(self) -> float:
        n = self.total_samples
        if n == 0:
            raise ValueError("no samples have been run yet")
        return len(self.error_table) / n

    def confidence_interval(self, confidence_level: float = 0.95) -> Tuple[float, float]:
        """Clopper-Pearson exact interval on the falsification rate,
        matching VerifAI's own real ``proportion_confint(..., method=
        'beta')`` call exactly."""
        if not (0.0 < confidence_level < 1.0):
            raise ValueError("confidence_level must be in (0, 1)")
        n = self.total_samples
        if n == 0:
            raise ValueError("no samples have been run yet")
        c = len(self.error_table)
        alpha = 1.0 - confidence_level
        lo = 0.0 if c == 0 else _beta_dist.ppf(alpha / 2, c, n - c + 1)
        hi = 1.0 if c == n else _beta_dist.ppf(1 - alpha / 2, c + 1, n - c)
        return (lo, hi)

    def k_closest_counterexamples(self, k: int) -> List[int]:
        """Index (into ``error_table``) of the k counterexamples with
        the smallest total normalized-Euclidean distance to each
        other -- the real source's own "most representative cluster"
        heuristic, reimplemented without sklearn/kmodes since this
        module's table is purely numerical.

        Returns the index list unchanged (0..len-1) when ``k`` is None
        or at least as large as the table, matching the real source's
        own "nothing to cluster" shortcut exactly.
        """
        n = len(self.error_table)
        if k is None or k >= n or n == 0:
            return list(range(n))
        if k < 1:
            raise ValueError("k must be at least 1")

        points = [r.point for r in self.error_table]
        mins = [min(p[d] for p in points) for d in range(self.dimension)]
        maxs = [max(p[d] for p in points) for d in range(self.dimension)]
        spans = [(maxs[d] - mins[d]) or 1.0 for d in range(self.dimension)]
        normalized = [
            tuple((p[d] - mins[d]) / spans[d] for d in range(self.dimension))
            for p in points
        ]

        def dist(a, b):
            return sum((a[d] - b[d]) ** 2 for d in range(self.dimension)) ** 0.5

        best_sum = None
        best_group: List[int] = []
        for i in range(n):
            dists = sorted(range(n), key=lambda j: dist(normalized[i], normalized[j]))
            group = dists[:k]
            total = sum(dist(normalized[i], normalized[j]) for j in group)
            if best_sum is None or total < best_sum:
                best_sum = total
                best_group = group
        return best_group
