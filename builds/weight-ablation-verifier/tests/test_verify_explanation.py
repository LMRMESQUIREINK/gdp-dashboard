import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from verify_explanation import Part, measure_drops, verify_parts_matter


def _build_fixture():
    """A real, hand-computed toy linear classifier, not a synthetic claim:
    w=[2.0, 0.5], bias=[-1.0], decoy=[1.0, 1.0] (never read by the score
    function at all). The dataset's own labels come from these exact
    weights, so the classifier starts at 100% accuracy -- then ablating
    each real weight produces a real, independently-computed drop."""
    rng = random.Random(42)

    def label_of(x0, x1):
        return 1 if (2.0 * x0 + 0.5 * x1 - 1.0) > 0 else -1

    dataset = []
    for _ in range(200):
        x0 = rng.uniform(-3, 3)
        x1 = rng.uniform(-3, 3)
        dataset.append((x0, x1, label_of(x0, x1)))

    def score_fn(params):
        w0, w1 = params["w"]
        (b,) = params["bias"]
        correct = 0
        for x0, x1, y in dataset:
            pred = 1 if (w0 * x0 + w1 * x1 + b) > 0 else -1
            if pred == y:
                correct += 1
        return correct / len(dataset)

    params = {"w": [2.0, 0.5], "bias": [-1.0], "decoy": [1.0, 1.0]}
    return params, score_fn


class TestPartValidation(unittest.TestCase):
    def test_part_with_no_targets_rejected(self):
        with self.assertRaises(ValueError):
            Part(name="x", targets=[], min_drop=0.1)

    def test_part_with_negative_min_drop_rejected(self):
        with self.assertRaises(ValueError):
            Part(name="x", targets=["w"], min_drop=-0.1)


class TestMeasureDropsAgainstRealFixture(unittest.TestCase):
    """Reproduces the exact real numbers computed by hand before writing
    any test: intact=1.0; w0 off -> 0.56 (drop 0.44); w1 off -> 0.93
    (drop 0.07); bias off -> 0.95 (drop 0.05); decoy off -> no change at
    all, since decoy is never read by score_fn."""

    def test_real_drop_values(self):
        params, score_fn = _build_fixture()
        parts = [
            Part(name="w0", targets=[("w", 0)], min_drop=0.0),
            Part(name="w1", targets=[("w", 1)], min_drop=0.0),
            Part(name="bias", targets=["bias"], min_drop=0.0),
            Part(name="decoy", targets=["decoy"], min_drop=0.0),
        ]
        drops = measure_drops(params, score_fn, parts)
        by_name = {d.part: d for d in drops}

        self.assertAlmostEqual(by_name["w0"].intact_score, 1.0)
        self.assertAlmostEqual(by_name["w0"].drop, 0.44)
        self.assertAlmostEqual(by_name["w1"].drop, 0.07)
        self.assertAlmostEqual(by_name["bias"].drop, 0.05)
        self.assertAlmostEqual(by_name["decoy"].drop, 0.0)

    def test_params_are_unchanged_after_measuring(self):
        params, score_fn = _build_fixture()
        parts = [Part(name="w0", targets=[("w", 0)], min_drop=0.0)]
        measure_drops(params, score_fn, parts)
        self.assertEqual(params["w"], [2.0, 0.5])
        self.assertEqual(params["bias"], [-1.0])
        self.assertEqual(params["decoy"], [1.0, 1.0])


class TestVerifyPartsMatter(unittest.TestCase):
    """The central property this module adds beyond the real source's
    own `drops()`: an explicit claim ('this part should drop accuracy by
    at least X') is held to a real pass/fail, not just reported as a
    number."""

    def test_a_truthful_explanation_passes(self):
        params, score_fn = _build_fixture()
        parts = [
            Part(name="w0 (load-bearing)", targets=[("w", 0)], min_drop=0.3),
            Part(name="w1 (minor)", targets=[("w", 1)], min_drop=0.02),
            Part(name="decoy (irrelevant)", targets=["decoy"], min_drop=0.0),
        ]
        report = verify_parts_matter(params, score_fn, parts)
        self.assertTrue(report.all_parts_matter)
        self.assertEqual(report.failing_parts, [])
        self.assertAlmostEqual(report.intact_score, 1.0)

    def test_an_overclaiming_explanation_fails(self):
        # A real negative case: a part claims it should drop accuracy by
        # at least 0.5, but w1's real, computed drop is only 0.07.
        params, score_fn = _build_fixture()
        parts = [Part(name="w1 (overclaimed)", targets=[("w", 1)], min_drop=0.5)]
        report = verify_parts_matter(params, score_fn, parts)
        self.assertFalse(report.all_parts_matter)
        self.assertEqual(report.failing_parts, ["w1 (overclaimed)"])
        verdict = report.verdicts[0]
        self.assertAlmostEqual(verdict.drop.drop, 0.07)
        self.assertFalse(verdict.matters_as_claimed)

    def test_claiming_an_irrelevant_part_matters_fails(self):
        # The honest discrimination case this project always builds in:
        # a part that claims to matter but is never read by the score
        # function at all should fail a nonzero min_drop claim.
        params, score_fn = _build_fixture()
        parts = [Part(name="decoy (falsely claimed load-bearing)",
                       targets=["decoy"], min_drop=0.1)]
        report = verify_parts_matter(params, score_fn, parts)
        self.assertFalse(report.all_parts_matter)
        self.assertAlmostEqual(report.verdicts[0].drop.drop, 0.0)

    def test_params_are_unchanged_after_verifying(self):
        params, score_fn = _build_fixture()
        parts = [Part(name="w0", targets=[("w", 0)], min_drop=0.1)]
        verify_parts_matter(params, score_fn, parts)
        self.assertEqual(params["w"], [2.0, 0.5])


if __name__ == "__main__":
    unittest.main()
