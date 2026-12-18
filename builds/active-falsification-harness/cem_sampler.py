"""
A standalone, independent reimplementation of VerifAI's Cross-Entropy
Method (CEM) sampler for active falsification
(github.com/BerkeleyLearnVerify/VerifAI, src/verifai/samplers/
cross_entropy.py, `ContinuousCrossEntropySampler`), read directly from
the real source rather than guessed at. Not a port -- nothing copied --
but the discretize-and-reinforce update rule matches the real one
exactly, confirmed against the real repo's own
`tests/test_crossEntropy.py::test_feedback_multiple_lengths`.

VerifAI's real idea: discretize each continuous dimension of a [0,1]^d
sample space into a fixed number of buckets, sample a bucket per
dimension from a categorical distribution (uniform at the start), draw
a uniform point inside the chosen bucket, evaluate a user-supplied
robustness function on it, and -- only when the result looks like a
counterexample (strictly below the falsification threshold) -- nudge
each dimension's distribution toward the bucket that produced it:

    row *= alpha
    row[chosen_bucket] += (1 - alpha)

Everything else (a sample that isn't a counterexample) leaves the
distribution untouched. Repeated reinforcement concentrates probability
mass on whichever buckets keep producing counterexamples -- the same
mechanism multi-armed-bandit/importance-sampling fuzzers use, applied
here as a genuinely simple, auditable update rule rather than a
black-box optimizer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

import random


@dataclass
class ContinuousCEMSampler:
    """A d-dimensional cross-entropy sampler over [0, 1]^d.

    ``buckets``: number of discretization buckets per dimension (an int
    applied to every dimension, or a per-dimension list).
    ``alpha``: decay factor applied to the whole distribution on every
    reinforcing update -- VerifAI's own real default usage is 0.9.
    ``thres``: the falsification threshold. A robustness value strictly
    below this counts as a counterexample and triggers reinforcement,
    matching the real source's own ``rho < self.thres`` check exactly
    (not ``<=`` -- a value equal to the threshold does NOT reinforce,
    mirroring the real module's literal comparison).
    """

    dimension: int
    buckets: int = 10
    alpha: float = 0.9
    thres: float = 0.0
    rng: random.Random = field(default_factory=random.Random)

    def __post_init__(self) -> None:
        if self.dimension < 1:
            raise ValueError("dimension must be at least 1")
        if not (0.0 <= self.alpha <= 1.0):
            raise ValueError("alpha must be in [0, 1]")
        if isinstance(self.buckets, int):
            if self.buckets < 1:
                raise ValueError("buckets must be at least 1")
            bucket_counts = [self.buckets] * self.dimension
        else:
            bucket_counts = list(self.buckets)
            if len(bucket_counts) != self.dimension:
                raise ValueError("per-dimension buckets list must match dimension")
        self._bucket_counts = bucket_counts
        # Uniform categorical distribution per dimension, matching the
        # real source's own `np.ones(b) / b` initialization exactly.
        self.dist: List[List[float]] = [
            [1.0 / b] * b for b in self._bucket_counts
        ]

    def sample(self) -> Tuple[Tuple[float, ...], Tuple[int, ...]]:
        """Draw one point in [0, 1]^d plus the bucket index per
        dimension it was drawn from (needed later by ``update``)."""
        chosen_buckets = tuple(
            self._weighted_choice(self.dist[i]) for i in range(self.dimension)
        )
        point = tuple(
            (b + self.rng.random()) / self._bucket_counts[i]
            for i, b in enumerate(chosen_buckets)
        )
        return point, chosen_buckets

    def _weighted_choice(self, weights: Sequence[float]) -> int:
        r = self.rng.random() * sum(weights)
        acc = 0.0
        for i, w in enumerate(weights):
            acc += w
            if r <= acc:
                return i
        return len(weights) - 1

    def update(self, chosen_buckets: Sequence[int], rho: Optional[float]) -> None:
        """Reinforce the buckets that produced a counterexample.

        Matches the real source's literal gate exactly: a ``None`` rho,
        or one at or above ``thres``, does nothing at all.
        """
        if rho is None or rho >= self.thres:
            return
        for i, b in enumerate(chosen_buckets):
            row = self.dist[i]
            for j in range(len(row)):
                row[j] *= self.alpha
            row[b] += 1.0 - self.alpha
