import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from delivery_economics import (
    Baseline,
    BaselineComparison,
    CostBreakdown,
    NoAcceptedOutcomes,
    NoBaselineRecorded,
    compare_setups,
    compare_to_baseline,
    cost_per_accepted_outcome,
)


class TestReproducesArticlesOwnWorkedExample(unittest.TestCase):
    """The article's own numbers, invented for its example but stated
    exactly: Setup A $120 total / 30 accepted PRs = $4.00/PR; Setup B
    $200 total / 80 accepted PRs = $2.50/PR. The setup with the HIGHER
    total cost is the CHEAPER one per accepted result."""

    def test_setup_a_matches_the_articles_own_number(self):
        result = cost_per_accepted_outcome(CostBreakdown(inference=120), 30)
        self.assertEqual(result.total_cost, 120)
        self.assertEqual(result.accepted_outcomes, 30)
        self.assertAlmostEqual(result.cost_per_accepted_outcome, 4.00)

    def test_setup_b_matches_the_articles_own_number(self):
        result = cost_per_accepted_outcome(CostBreakdown(inference=200), 80)
        self.assertAlmostEqual(result.cost_per_accepted_outcome, 2.50)

    def test_higher_total_cost_setup_is_cheaper_per_accepted_outcome(self):
        comparison = compare_setups(
            "Setup A", CostBreakdown(inference=120), 30,
            "Setup B", CostBreakdown(inference=200), 80,
        )
        self.assertEqual(comparison.cheaper_total, "Setup A")
        self.assertEqual(comparison.cheaper_per_outcome, "Setup B")
        self.assertAlmostEqual(comparison.result_a.cost_per_accepted_outcome, 4.00)
        self.assertAlmostEqual(comparison.result_b.cost_per_accepted_outcome, 2.50)


class TestTheFullerFormula(unittest.TestCase):
    """The article's own fuller formula adds allocated fixed
    infrastructure, licenses, platform operations, and human review/
    rework to inference and execution -- all six fields sum, not just
    inference."""

    def test_all_six_cost_fields_are_summed(self):
        costs = CostBreakdown(
            inference=50,
            execution=20,
            allocated_fixed_infrastructure=10,
            licenses=5,
            platform_operations=10,
            human_review_rework=25,
        )
        result = cost_per_accepted_outcome(costs, 10)
        self.assertEqual(result.total_cost, 120)
        self.assertAlmostEqual(result.cost_per_accepted_outcome, 12.0)


class TestZeroAcceptedOutcomesIsUndefinedNotFree(unittest.TestCase):
    """The article's own explicit rule: "If no PRs are accepted, the
    metric is undefined. Don't let a zero in the numerator hide
    that." -- a real cost with zero accepted outcomes must raise, never
    silently report $0 or divide-by-zero into inf/NaN."""

    def test_zero_accepted_outcomes_raises_rather_than_returning_zero_or_inf(self):
        with self.assertRaises(NoAcceptedOutcomes):
            cost_per_accepted_outcome(CostBreakdown(inference=500), 0)

    def test_negative_accepted_outcomes_is_a_plain_value_error(self):
        with self.assertRaises(ValueError):
            cost_per_accepted_outcome(CostBreakdown(inference=500), -1)

    def test_compare_setups_propagates_the_zero_outcome_error(self):
        with self.assertRaises(NoAcceptedOutcomes):
            compare_setups(
                "A", CostBreakdown(inference=100), 0,
                "B", CostBreakdown(inference=100), 5,
            )


class TestBaselineComparisonRequiresARealBaseline(unittest.TestCase):
    """The article's second rule: "establish the baseline before the
    rollout, or you'll end up crediting the platform for a change in
    team behavior that had nothing to do with it." No baseline means no
    improvement claim -- never a silent zero-baseline default."""

    def test_no_baseline_raises_rather_than_assuming_zero(self):
        current = cost_per_accepted_outcome(CostBreakdown(inference=100), 20)
        with self.assertRaises(NoBaselineRecorded):
            compare_to_baseline(None, current)

    def test_a_real_baseline_correctly_detects_improvement(self):
        baseline = Baseline(recorded_at="2026-Q3 pre-rollout", cost_per_accepted_outcome=6.00)
        current = cost_per_accepted_outcome(CostBreakdown(inference=100), 25)  # 4.00/outcome
        comparison = compare_to_baseline(baseline, current)
        self.assertIsInstance(comparison, BaselineComparison)
        self.assertTrue(comparison.improved)
        self.assertAlmostEqual(comparison.delta, -2.00)

    def test_a_real_baseline_correctly_detects_regression_not_forced_to_improvement(self):
        baseline = Baseline(recorded_at="2026-Q3 pre-rollout", cost_per_accepted_outcome=2.00)
        current = cost_per_accepted_outcome(CostBreakdown(inference=100), 20)  # 5.00/outcome
        comparison = compare_to_baseline(baseline, current)
        self.assertFalse(comparison.improved)
        self.assertAlmostEqual(comparison.delta, 3.00)

    def test_exact_tie_is_not_reported_as_an_improvement(self):
        baseline = Baseline(recorded_at="2026-Q3 pre-rollout", cost_per_accepted_outcome=5.00)
        current = cost_per_accepted_outcome(CostBreakdown(inference=100), 20)  # 5.00/outcome
        comparison = compare_to_baseline(baseline, current)
        self.assertFalse(comparison.improved)
        self.assertAlmostEqual(comparison.delta, 0.0)


class TestCostBreakdownTotal(unittest.TestCase):
    def test_default_breakdown_is_all_zero(self):
        self.assertEqual(CostBreakdown().total(), 0.0)

    def test_total_is_a_plain_sum(self):
        costs = CostBreakdown(inference=1, execution=2, allocated_fixed_infrastructure=3)
        self.assertEqual(costs.total(), 6)


if __name__ == "__main__":
    unittest.main()
