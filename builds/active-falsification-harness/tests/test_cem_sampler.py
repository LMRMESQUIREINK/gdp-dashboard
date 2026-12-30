import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from cem_sampler import ContinuousCEMSampler


class TestValidation(unittest.TestCase):
    def test_zero_dimension_rejected(self):
        with self.assertRaises(ValueError):
            ContinuousCEMSampler(dimension=0)

    def test_alpha_out_of_range_rejected(self):
        with self.assertRaises(ValueError):
            ContinuousCEMSampler(dimension=1, alpha=1.5)

    def test_zero_buckets_rejected(self):
        with self.assertRaises(ValueError):
            ContinuousCEMSampler(dimension=1, buckets=0)

    def test_mismatched_per_dimension_buckets_rejected(self):
        with self.assertRaises(ValueError):
            ContinuousCEMSampler(dimension=2, buckets=[5])


class TestUniformInitialization(unittest.TestCase):
    """Matches the real source's own initialization exactly:
    `np.ones(b) / b` per dimension."""

    def test_uniform_start(self):
        s = ContinuousCEMSampler(dimension=2, buckets=4, rng=random.Random(1))
        for row in s.dist:
            self.assertEqual(len(row), 4)
            for p in row:
                self.assertAlmostEqual(p, 0.25)

    def test_per_dimension_bucket_counts(self):
        s = ContinuousCEMSampler(dimension=2, buckets=[3, 5], rng=random.Random(1))
        self.assertEqual(len(s.dist[0]), 3)
        self.assertEqual(len(s.dist[1]), 5)


class TestUpdateGate(unittest.TestCase):
    """The real source's own literal gate: `if rho is None or rho >=
    self.thres: return`. A rho AT the threshold does nothing -- it is
    not a counterexample under this sampler's own comparison."""

    def test_none_rho_does_nothing(self):
        s = ContinuousCEMSampler(dimension=1, buckets=2, alpha=0.5, thres=0.0)
        before = [row[:] for row in s.dist]
        s.update((0,), None)
        self.assertEqual(s.dist, before)

    def test_rho_at_threshold_does_nothing(self):
        s = ContinuousCEMSampler(dimension=1, buckets=2, alpha=0.5, thres=0.0)
        before = [row[:] for row in s.dist]
        s.update((0,), 0.0)
        self.assertEqual(s.dist, before)

    def test_rho_below_threshold_reinforces(self):
        s = ContinuousCEMSampler(dimension=1, buckets=2, alpha=0.5, thres=0.0)
        s.update((0,), -1.0)
        self.assertGreater(s.dist[0][0], 0.5)
        # The update is exactly alpha*old + (1-alpha): 0.5*0.5 + 0.5 = 0.75
        self.assertAlmostEqual(s.dist[0][0], 0.75)
        self.assertAlmostEqual(s.dist[0][1], 0.25)

    def test_distribution_stays_normalized_after_update(self):
        s = ContinuousCEMSampler(dimension=1, buckets=5, alpha=0.9, thres=0.0)
        for _ in range(20):
            s.update((2,), -1.0)
        self.assertAlmostEqual(sum(s.dist[0]), 1.0)


class TestRealConvergence(unittest.TestCase):
    """Reproduces the real repo's own discipline (tests/test_crossEntropy.py
    ::test_feedback_multiple_lengths asserts `l1dist[0] > 0.9` after 100
    feedback iterations): a bucket that reliably produces counterexamples
    should see its probability converge well above 0.9, confirmed by an
    actual, reproducible run with a fixed seed -- not assumed."""

    def test_converges_to_the_counterexample_bucket(self):
        rng = random.Random(42)
        s = ContinuousCEMSampler(dimension=1, buckets=2, alpha=0.5, thres=0.0, rng=rng)

        def f(point):
            return -1.0 if point[0] < 0.5 else 1.0

        for _ in range(100):
            point, buckets = s.sample()
            rho = f(point)
            s.update(buckets, rho)

        self.assertGreater(s.dist[0][0], 0.9)


if __name__ == "__main__":
    unittest.main()
