import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from cem_sampler import ContinuousCEMSampler
from falsification_harness import FalsificationHarness


class TestBasicLoop(unittest.TestCase):
    def test_classification_matches_real_comparison(self):
        """The real source's own comparison is `rho <= self.fal_thres`
        (strictly inclusive) -- a sample exactly at the threshold IS a
        counterexample here, the opposite convention from the sampler's
        own update gate (`rho >= thres` does nothing). Both are real,
        separately-read comparisons from the two different real source
        files, deliberately kept distinct rather than unified."""
        h = FalsificationHarness(
            dimension=1, robustness_fn=lambda p: 0.0, fal_thres=0.0,
            rng=random.Random(0),
        )
        h.run(5)
        self.assertEqual(len(h.error_table), 5)
        self.assertEqual(len(h.safe_table), 0)

    def test_negative_n_iters_rejected(self):
        h = FalsificationHarness(dimension=1, robustness_fn=lambda p: 1.0)
        with self.assertRaises(ValueError):
            h.run(-1)

    def test_rate_and_ci_require_samples(self):
        h = FalsificationHarness(dimension=1, robustness_fn=lambda p: 1.0)
        with self.assertRaises(ValueError):
            h.falsification_rate()
        with self.assertRaises(ValueError):
            h.confidence_interval()


class TestConfidenceIntervalAgainstStatsmodels(unittest.TestCase):
    """VerifAI's own real `get_confidence_interval` calls
    `statsmodels.stats.proportion.proportion_confint(c, N, method=
    'beta')` -- a real Clopper-Pearson interval. These four cases were
    cross-checked directly against statsmodels (installed for this
    check) before being locked in as fixtures, not assumed from the
    formula alone."""

    def _rig(self, n_ce, n_total):
        h = FalsificationHarness(dimension=1, robustness_fn=lambda p: 1.0)
        for _ in range(n_ce):
            h.error_table.append(object())
        for _ in range(n_total - n_ce):
            h.safe_table.append(object())
        return h

    def test_4_of_300(self):
        h = self._rig(4, 300)
        lo, hi = h.confidence_interval()
        self.assertAlmostEqual(lo, 0.0036445140520665223, places=10)
        self.assertAlmostEqual(hi, 0.03378489626191785, places=10)

    def test_204_of_300(self):
        h = self._rig(204, 300)
        lo, hi = h.confidence_interval()
        self.assertAlmostEqual(lo, 0.6239598587634911, places=10)
        self.assertAlmostEqual(hi, 0.732441652771838, places=10)

    def test_zero_counterexamples(self):
        h = self._rig(0, 50)
        lo, hi = h.confidence_interval()
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 0.07112173646419767, places=10)

    def test_all_counterexamples(self):
        h = self._rig(50, 50)
        lo, hi = h.confidence_interval()
        self.assertAlmostEqual(lo, 0.9288782635358024, places=10)
        self.assertEqual(hi, 1.0)

    def test_invalid_confidence_level_rejected(self):
        h = self._rig(1, 10)
        with self.assertRaises(ValueError):
            h.confidence_interval(confidence_level=1.5)


class TestKClosestCounterexamples(unittest.TestCase):
    """Reimplements the real source's own error_table.k_closest_samples:
    for each point, sum its distance to its k nearest neighbors
    (including itself), and return the group belonging to whichever
    point minimizes that sum -- the 'most representative, tightest
    cluster' of counterexamples."""

    def _harness_with_points(self, points):
        h = FalsificationHarness(dimension=2, robustness_fn=lambda p: 1.0)
        for p in points:
            from falsification_harness import SampleRecord
            h.error_table.append(SampleRecord(point=p, rho=-1.0, is_counterexample=True))
        return h

    def test_k_none_or_too_large_returns_everything(self):
        h = self._harness_with_points([(0.0, 0.0), (1.0, 1.0), (0.5, 0.5)])
        self.assertEqual(h.k_closest_counterexamples(None), [0, 1, 2])
        self.assertEqual(sorted(h.k_closest_counterexamples(10)), [0, 1, 2])

    def test_empty_table_returns_empty(self):
        h = self._harness_with_points([])
        self.assertEqual(h.k_closest_counterexamples(2), [])

    def test_finds_the_tight_cluster_not_the_outlier(self):
        # Two points tightly clustered near the origin, one far outlier.
        h = self._harness_with_points([(0.0, 0.0), (0.02, 0.02), (0.9, 0.9)])
        group = h.k_closest_counterexamples(2)
        self.assertEqual(sorted(group), [0, 1])

    def test_invalid_k_rejected(self):
        h = self._harness_with_points([(0.0, 0.0), (1.0, 1.0), (0.5, 0.5)])
        with self.assertRaises(ValueError):
            h.k_closest_counterexamples(0)

    def test_degenerate_identical_dimension_does_not_divide_by_zero(self):
        # Every point shares the same x -- real source's own
        # build_normalized has no guard for a zero span; this
        # reimplementation adds one deliberately (a stated, intentional
        # robustness improvement over the original, not silently
        # replicating a latent bug).
        h = self._harness_with_points([(0.5, 0.0), (0.5, 1.0), (0.5, 0.5)])
        group = h.k_closest_counterexamples(2)
        self.assertEqual(len(group), 2)


class TestActiveSamplingReallyHelps(unittest.TestCase):
    """The central, real-world property this whole project exists to
    prove: CEM-guided sampling finds a narrow failure region at a far
    higher rate than uniform random sampling, under the exact same
    robustness function and the exact same number of iterations.
    Numbers below were computed by an actual run with a fixed seed
    before being locked in -- not estimated."""

    @staticmethod
    def _narrow_failure(point):
        x, y = point
        return -1.0 if (x < 0.1 and y < 0.1) else 1.0

    def test_cem_beats_random_on_a_one_percent_region(self):
        h_random = FalsificationHarness(
            dimension=2, robustness_fn=self._narrow_failure,
            sampler=None, rng=random.Random(7),
        )
        h_random.run(300)

        rng = random.Random(7)
        cem = ContinuousCEMSampler(dimension=2, buckets=10, alpha=0.9,
                                    thres=0.0, rng=rng)
        h_cem = FalsificationHarness(
            dimension=2, robustness_fn=self._narrow_failure,
            sampler=cem, rng=rng,
        )
        h_cem.run(300)

        self.assertEqual(len(h_random.error_table), 4)
        self.assertEqual(len(h_cem.error_table), 204)
        self.assertGreater(h_cem.falsification_rate(), 10 * h_random.falsification_rate())


if __name__ == "__main__":
    unittest.main()
