import unittest

from agreement_stats import cohens_kappa, failure_rate, raw_agreement, wilson_interval


class TestWilsonInterval(unittest.TestCase):
    def test_hand_computed_8_of_25(self):
        # Hand-verified via a standalone script before writing this assertion.
        low, high = wilson_interval(8, 25)
        self.assertAlmostEqual(low, 0.17204987516891143, places=10)
        self.assertAlmostEqual(high, 0.5159008626542329, places=10)

    def test_zero_out_of_zero_is_zero_not_a_division_error(self):
        self.assertEqual(wilson_interval(0, 0), (0.0, 0.0))

    def test_zero_fails_still_gives_a_nonzero_upper_bound(self):
        # 0/10 fails doesn't mean the true rate is provably 0 -- the
        # interval's upper bound must still be above zero.
        low, high = wilson_interval(0, 10)
        self.assertEqual(low, 0.0)
        self.assertGreater(high, 0.0)

    def test_more_observations_narrows_the_interval(self):
        narrow = wilson_interval(20, 100)
        wide = wilson_interval(2, 10)
        # Same observed rate (20%), but 100 observations should pin it down
        # tighter than 10 observations do.
        self.assertLess(narrow[1] - narrow[0], wide[1] - wide[0])


class TestFailureRate(unittest.TestCase):
    def test_hand_computed(self):
        result = failure_rate(["FAIL", "PASS", "FAIL", "PASS", "PASS"])
        self.assertEqual(result["fails"], 2)
        self.assertEqual(result["out_of"], 5)
        self.assertAlmostEqual(result["rate"], 0.4)
        low, high = result["interval_95"]
        self.assertAlmostEqual(low, 0.1176182311592533, places=10)
        self.assertAlmostEqual(high, 0.769280067791163, places=10)

    def test_case_and_whitespace_tolerant(self):
        self.assertEqual(failure_rate([" fail ", "Pass"])["fails"], 1)

    def test_labels_outside_pass_fail_excluded_from_denominator(self):
        result = failure_rate(["PASS", "FAIL", "UNSURE"])
        self.assertEqual(result["out_of"], 2)

    def test_no_labeled_rows_gives_none_rate_not_a_division_error(self):
        result = failure_rate(["UNSURE", "N/A"])
        self.assertEqual(result["out_of"], 0)
        self.assertIsNone(result["rate"])
        self.assertIsNone(result["interval_95"])


class TestRawAgreement(unittest.TestCase):
    def test_hand_computed(self):
        a = ["PASS", "FAIL", "PASS", "FAIL", "PASS"]
        b = ["PASS", "FAIL", "FAIL", "FAIL", "PASS"]
        self.assertAlmostEqual(raw_agreement(a, b), 0.8)

    def test_mismatched_lengths_rejected(self):
        with self.assertRaises(ValueError):
            raw_agreement(["PASS"], ["PASS", "FAIL"])

    def test_empty_lists_are_zero_not_a_division_error(self):
        self.assertEqual(raw_agreement([], []), 0.0)


class TestCohensKappa(unittest.TestCase):
    def test_hand_computed(self):
        a = ["PASS", "FAIL", "PASS", "FAIL", "PASS"]
        b = ["PASS", "FAIL", "FAIL", "FAIL", "PASS"]
        self.assertAlmostEqual(cohens_kappa(a, b), 0.6153846153846155, places=10)

    def test_constant_identical_labels_is_perfect_not_a_division_error(self):
        # expected == 1 (both raters always use the one label) -- the
        # source's own guard against 0/0, reproduced exactly.
        a = ["PASS", "PASS", "PASS"]
        self.assertEqual(cohens_kappa(a, list(a)), 1.0)

    def test_perfect_agreement_with_varied_labels_is_also_one(self):
        a = ["PASS", "FAIL", "PASS", "FAIL"]
        self.assertEqual(cohens_kappa(a, list(a)), 1.0)

    def test_mismatched_lengths_rejected(self):
        with self.assertRaises(ValueError):
            cohens_kappa(["PASS"], ["PASS", "FAIL"])

    def test_empty_lists_rejected_rather_than_dividing_by_zero(self):
        with self.assertRaises(ValueError):
            cohens_kappa([], [])

    def test_worse_than_chance_can_be_negative(self):
        # Two raters who systematically disagree more than chance would
        # predict -- kappa should go negative, not clamp to zero.
        a = ["PASS", "PASS", "FAIL", "FAIL"]
        b = ["FAIL", "FAIL", "PASS", "PASS"]
        self.assertLess(cohens_kappa(a, b), 0.0)


if __name__ == "__main__":
    unittest.main()
