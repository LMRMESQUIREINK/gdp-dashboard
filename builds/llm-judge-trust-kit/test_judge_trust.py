import unittest

from judge_trust import (
    corrected_pass_rate,
    mcnemar_exact,
    position_bias_rate,
    rogan_gladen,
    swap_test,
    tpr_tnr,
)


class TestTprTnr(unittest.TestCase):
    def test_hand_computed_mixed_case(self):
        human = ["PASS", "PASS", "PASS", "FAIL", "FAIL", "FAIL", "FAIL"]
        judge = ["PASS", "PASS", "FAIL", "FAIL", "FAIL", "PASS", "ERROR"]
        r = tpr_tnr(human, judge)
        self.assertEqual(r["TPR"], 0.667)  # 2 of 3 human-PASS traces judged PASS
        self.assertEqual(r["TNR"], 0.5)    # 2 of 4 human-FAIL traces judged FAIL
        self.assertEqual(r["human_pass"], 3)
        self.assertEqual(r["human_fail"], 4)
        self.assertEqual(r["judge_errors"], 1)

    def test_case_insensitive_and_whitespace_tolerant(self):
        human = ["pass ", " Fail"]
        judge = [" Pass", "fail "]
        r = tpr_tnr(human, judge)
        self.assertEqual(r["TPR"], 1.0)
        self.assertEqual(r["TNR"], 1.0)
        self.assertNotIn("judge_errors", r)

    def test_no_fail_labels_gives_nan_tnr(self):
        r = tpr_tnr(["PASS", "PASS"], ["PASS", "FAIL"])
        self.assertEqual(r["TPR"], 0.5)
        self.assertNotEqual(r["TNR"], r["TNR"])  # NaN != NaN

    def test_mismatched_lengths_rejected(self):
        with self.assertRaises(ValueError):
            tpr_tnr(["PASS"], ["PASS", "FAIL"])


class TestRoganGladen(unittest.TestCase):
    def test_hand_computed_correction(self):
        # (0.5 + 0.8 - 1) / (0.9 + 0.8 - 1) = 0.3 / 0.7
        self.assertAlmostEqual(rogan_gladen(0.5, 0.9, 0.8), 0.3 / 0.7)

    def test_perfect_judge_is_a_no_op(self):
        self.assertAlmostEqual(rogan_gladen(0.42, 1.0, 1.0), 0.42)

    def test_coin_flip_judge_rejected(self):
        with self.assertRaises(ValueError):
            rogan_gladen(0.5, 0.5, 0.4)  # TPR + TNR == 0.9, not > 1

    def test_exactly_one_rejected_boundary_is_exclusive(self):
        # TPR + TNR == 1.0 exactly must still raise (the source requires > 1, not >=)
        with self.assertRaises(ValueError):
            rogan_gladen(0.5, 0.6, 0.4)

    def test_nan_tnr_rejected(self):
        with self.assertRaises(ValueError):
            rogan_gladen(0.5, 0.9, float("nan"))

    def test_result_clipped_to_unit_interval(self):
        # An observed rate below what the correction can explain clips to 0, not negative.
        self.assertEqual(rogan_gladen(0.0, 0.95, 0.6), 0.0)


class TestCorrectedPassRate(unittest.TestCase):
    def test_point_estimate_matches_rogan_gladen_on_rounded_rates(self):
        test_human = ["PASS"] * 18 + ["FAIL"] * 12
        test_judge = ["PASS"] * 16 + ["FAIL"] * 2 + ["FAIL"] * 10 + ["PASS"] * 2
        production = ["PASS"] * 70 + ["FAIL"] * 30
        result = corrected_pass_rate(test_human, test_judge, production, n_boot=50, seed=1)
        rates = tpr_tnr(test_human, test_judge)
        expected_point = rogan_gladen(0.70, rates["TPR"], rates["TNR"])
        self.assertAlmostEqual(result.corrected, round(expected_point, 3))
        self.assertEqual(result.observed, 0.7)

    def test_interval_brackets_the_point_estimate(self):
        test_human = ["PASS"] * 15 + ["FAIL"] * 15
        test_judge = ["PASS"] * 13 + ["FAIL"] * 2 + ["FAIL"] * 13 + ["PASS"] * 2
        production = ["PASS"] * 40 + ["FAIL"] * 60
        result = corrected_pass_rate(test_human, test_judge, production, n_boot=500, seed=7)
        low, high = result.interval_95
        self.assertLessEqual(low, result.corrected)
        self.assertGreaterEqual(high, result.corrected)

    def test_deterministic_given_the_same_seed(self):
        test_human = ["PASS"] * 10 + ["FAIL"] * 10
        test_judge = ["PASS"] * 9 + ["FAIL"] + ["FAIL"] * 8 + ["PASS"] * 2
        production = ["PASS"] * 30 + ["FAIL"] * 20
        a = corrected_pass_rate(test_human, test_judge, production, n_boot=200, seed=42)
        b = corrected_pass_rate(test_human, test_judge, production, n_boot=200, seed=42)
        self.assertEqual(a, b)


class TestMcNemarExact(unittest.TestCase):
    def test_hand_computed_case(self):
        before = ["FAIL", "FAIL", "PASS", "PASS", "FAIL"]
        after = ["PASS", "FAIL", "PASS", "FAIL", "PASS"]
        result = mcnemar_exact(before, after)
        self.assertEqual(result.fixed, 2)
        self.assertEqual(result.broke, 1)
        self.assertEqual(result.p_value, 1.0)  # tail = (C(3,0)+C(3,1))/8 = 0.5, doubled = 1.0

    def test_no_flips_is_fully_insignificant(self):
        result = mcnemar_exact(["PASS", "FAIL"], ["PASS", "FAIL"])
        self.assertEqual((result.fixed, result.broke), (0, 0))
        self.assertEqual(result.p_value, 1.0)

    def test_lopsided_flips_are_significant(self):
        # 9 fixed, 0 broke out of 9 flips is a strong, significant improvement.
        before = ["FAIL"] * 9 + ["PASS"] * 5
        after = ["PASS"] * 9 + ["PASS"] * 5
        result = mcnemar_exact(before, after)
        self.assertEqual(result.fixed, 9)
        self.assertEqual(result.broke, 0)
        self.assertLess(result.p_value, 0.01)

    def test_unchanged_cases_excluded_from_the_test(self):
        # Only the 2 flips matter; the 8 unchanged cases must not dilute the p-value.
        before = ["PASS"] * 4 + ["FAIL"] * 4 + ["FAIL", "PASS"]
        after = ["PASS"] * 4 + ["FAIL"] * 4 + ["PASS", "FAIL"]
        result_small = mcnemar_exact(before, after)
        result_direct = mcnemar_exact(["FAIL", "PASS"], ["PASS", "FAIL"])
        self.assertEqual(result_small.p_value, result_direct.p_value)
        self.assertEqual((result_small.fixed, result_small.broke), (1, 1))


class TestSwapTest(unittest.TestCase):
    PAIRS = [
        {"Question": "How do I reset it?", "Answer A": "Short answer.", "Answer B": "Much longer, detailed answer."},
        {"Question": "Is it waterproof?", "Answer A": "Yes, fully.", "Answer B": "No."},
    ]

    @staticmethod
    def _position_biased_judge(question, reply_1, reply_2):
        return "1"  # always prefers whichever reply was shown first

    @staticmethod
    def _content_based_judge(question, reply_1, reply_2):
        # Picks whichever reply is longer, regardless of which slot it's in.
        return "1" if len(reply_1) >= len(reply_2) else "2"

    def test_position_biased_judge_is_always_inconsistent(self):
        rows = swap_test(self.PAIRS, self._position_biased_judge)
        for row in rows:
            self.assertFalse(row.consistent)
        summary = position_bias_rate(rows)
        self.assertEqual(summary["inconsistency_rate"], 1.0)
        self.assertEqual(summary["unclear"], 0)

    def test_content_based_judge_is_consistent(self):
        rows = swap_test(self.PAIRS, self._content_based_judge)
        for row in rows:
            self.assertTrue(row.consistent)
        summary = position_bias_rate(rows)
        self.assertEqual(summary["inconsistency_rate"], 0.0)

    def test_unclear_verdicts_are_not_consistent_and_counted_separately(self):
        def unclear_judge(question, reply_1, reply_2):
            return "banana"

        rows = swap_test(self.PAIRS, unclear_judge)
        for row in rows:
            self.assertFalse(row.consistent)
            self.assertEqual(row.pick_first_order, "?")
        summary = position_bias_rate(rows)
        self.assertEqual(summary["unclear"], 2)
        self.assertEqual(summary["decided"], 0)
        self.assertIsNone(summary["inconsistency_rate"])

    def test_mixed_consistency_rate(self):
        calls = {"n": 0}

        def flaky_judge(question, reply_1, reply_2):
            calls["n"] += 1
            # Consistent on the first pair's both calls, biased on the second pair's both calls.
            if calls["n"] <= 2:
                return "1" if len(reply_1) >= len(reply_2) else "2"
            return "1"

        rows = swap_test(self.PAIRS, flaky_judge)
        summary = position_bias_rate(rows)
        self.assertEqual(summary["decided"], 2)
        self.assertEqual(summary["inconsistent"], 1)
        self.assertEqual(summary["inconsistency_rate"], 0.5)

    def test_position_bias_rate_rejects_empty_input(self):
        with self.assertRaises(ValueError):
            position_bias_rate([])


if __name__ == "__main__":
    unittest.main()
