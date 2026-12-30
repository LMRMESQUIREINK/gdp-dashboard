import unittest

from context_compaction_economics import (
    CompactionComparison,
    FlatRateApiPricing,
    SelfHostedThroughputModel,
    TokenUsage,
    compare_deployment_models,
)
from delivery_economics import CostBreakdown, cost_per_accepted_outcome


class TestTokenUsageValidation(unittest.TestCase):
    def test_negative_input_tokens_rejected(self):
        with self.assertRaises(ValueError):
            TokenUsage(input_tokens=-1, output_tokens=0, calls=1, peak_context_tokens=0)

    def test_negative_output_tokens_rejected(self):
        with self.assertRaises(ValueError):
            TokenUsage(input_tokens=0, output_tokens=-1, calls=1, peak_context_tokens=0)

    def test_zero_calls_rejected(self):
        with self.assertRaises(ValueError):
            TokenUsage(input_tokens=0, output_tokens=0, calls=0, peak_context_tokens=0)

    def test_negative_peak_context_rejected(self):
        with self.assertRaises(ValueError):
            TokenUsage(input_tokens=0, output_tokens=0, calls=1, peak_context_tokens=-1)

    def test_valid_usage_constructs(self):
        usage = TokenUsage(
            input_tokens=100, output_tokens=10, calls=1, peak_context_tokens=50
        )
        self.assertEqual(usage.input_tokens, 100)


class TestFlatRateApiPricing(unittest.TestCase):
    def test_cost_is_tokens_times_price_independent_of_context_length(self):
        pricing = FlatRateApiPricing(price_per_input_token=3e-6, price_per_output_token=15e-6)
        short = TokenUsage(input_tokens=1000, output_tokens=100, calls=1, peak_context_tokens=16_000)
        long = TokenUsage(input_tokens=1000, output_tokens=100, calls=1, peak_context_tokens=256_000)
        # Same token counts, different peak context -- flat-rate billing must
        # not care about peak context at all.
        self.assertAlmostEqual(pricing.cost(short), pricing.cost(long))

    def test_cost_formula_is_exact(self):
        pricing = FlatRateApiPricing(price_per_input_token=2e-6, price_per_output_token=10e-6)
        usage = TokenUsage(input_tokens=500_000, output_tokens=50_000, calls=10, peak_context_tokens=1000)
        expected = 500_000 * 2e-6 + 50_000 * 10e-6
        self.assertAlmostEqual(pricing.cost(usage), expected)


class TestSelfHostedThroughputModel(unittest.TestCase):
    def test_rejects_nonpositive_throughput_ratio(self):
        with self.assertRaises(ValueError):
            SelfHostedThroughputModel(
                baseline_context_tokens=256_000,
                short_context_tokens=16_000,
                throughput_ratio=0,
                base_cost_per_decode_token=1e-5,
            )

    def test_rejects_short_context_larger_than_baseline(self):
        with self.assertRaises(ValueError):
            SelfHostedThroughputModel(
                baseline_context_tokens=16_000,
                short_context_tokens=256_000,
                throughput_ratio=3.6,
                base_cost_per_decode_token=1e-5,
            )

    def test_cost_per_decode_token_falls_by_exactly_the_throughput_ratio(self):
        model = SelfHostedThroughputModel(
            baseline_context_tokens=256_000,
            short_context_tokens=16_000,
            throughput_ratio=3.6,
            base_cost_per_decode_token=1e-5,
        )
        self.assertAlmostEqual(model.cost_per_decode_token_at(256_000), 1e-5)
        self.assertAlmostEqual(model.cost_per_decode_token_at(16_000), 1e-5 / 3.6)

    def test_unknown_context_length_raises(self):
        model = SelfHostedThroughputModel(
            baseline_context_tokens=256_000,
            short_context_tokens=16_000,
            throughput_ratio=3.6,
            base_cost_per_decode_token=1e-5,
        )
        with self.assertRaises(ValueError):
            model.cost_per_decode_token_at(100_000)

    def test_shrinking_context_is_a_structural_win_here(self):
        model = SelfHostedThroughputModel(
            baseline_context_tokens=256_000,
            short_context_tokens=16_000,
            throughput_ratio=5.6,  # the source's own reported Kimi K2.6 figure
            base_cost_per_decode_token=1e-5,
        )
        baseline = TokenUsage(input_tokens=0, output_tokens=1_000_000, calls=1, peak_context_tokens=256_000)
        compacted = TokenUsage(input_tokens=0, output_tokens=1_000_000, calls=1, peak_context_tokens=16_000)
        self.assertLess(model.cost(compacted), model.cost(baseline))
        self.assertAlmostEqual(model.cost(baseline) / model.cost(compacted), 5.6)


class TestCompareDeploymentModelsDirectionMatters(unittest.TestCase):
    """The central finding this build generalizes: under a real,
    flat-rate per-token billing model, a compaction strategy can cost
    MORE in total dollars even though it uses a much shorter peak
    context -- while the SAME two usage profiles, read through a
    self-hosted throughput-dependent cost model, show the opposite
    direction. Neither verdict is wrong; they describe different
    deployments."""

    def setUp(self):
        # An illustrative fixture built to land close to -- not claimed
        # identical to -- the one source available this round's reported
        # real figures for GPT 5.6 Sol on SWE-bench Verified (500 real
        # tasks): a reported $167.68 baseline cost rising to roughly
        # $184-203 under compaction. This fixture is this build's own
        # construction (the per-call token breakdown behind those totals
        # was never available from the source), tuned to land in that
        # same range and direction, not an exact reproduction.
        self.baseline_usage = TokenUsage(
            input_tokens=50_000_000,
            output_tokens=1_200_000,
            calls=500,
            peak_context_tokens=256_000,  # the source's own reported baseline context
        )
        self.compacted_usage = TokenUsage(
            input_tokens=62_000_000,
            output_tokens=1_300_000,
            calls=2_500,  # SAC: many more, smaller calls -- more round-trip overhead
            peak_context_tokens=16_000,  # the source's own reported short-context setting
        )
        self.pricing = FlatRateApiPricing(
            price_per_input_token=3e-6, price_per_output_token=15e-6
        )

    def test_flat_rate_billing_makes_compaction_more_expensive_here(self):
        result = compare_deployment_models(
            self.baseline_usage, self.compacted_usage, self.pricing
        )
        self.assertEqual(result.cheaper_under_flat_rate, "baseline")
        self.assertLess(result.flat_rate_savings, 0)
        # Lands close to the one source's reported real figures without
        # claiming to reproduce them exactly.
        self.assertAlmostEqual(result.flat_rate_baseline_cost, 168.0, delta=5.0)
        self.assertGreaterEqual(result.flat_rate_compacted_cost, 184.0)
        self.assertAlmostEqual(result.flat_rate_compacted_cost, 205.5, delta=15.0)

    def test_self_hosted_model_shows_the_opposite_direction_for_the_same_usage(self):
        self_hosted = SelfHostedThroughputModel(
            baseline_context_tokens=256_000,
            short_context_tokens=16_000,
            throughput_ratio=3.6,  # the source's own reported GLM 5.2 figure
            base_cost_per_decode_token=1e-5,
        )
        result = compare_deployment_models(
            self.baseline_usage, self.compacted_usage, self.pricing, self_hosted
        )
        self.assertEqual(result.cheaper_under_flat_rate, "baseline")
        self.assertEqual(result.cheaper_under_self_hosted, "compacted")
        self.assertGreater(result.self_hosted_savings, 0)

    def test_without_a_self_hosted_model_those_fields_stay_none(self):
        result = compare_deployment_models(
            self.baseline_usage, self.compacted_usage, self.pricing
        )
        self.assertIsNone(result.self_hosted_baseline_cost)
        self.assertIsNone(result.self_hosted_compacted_cost)
        self.assertIsNone(result.self_hosted_savings)
        self.assertIsNone(result.cheaper_under_self_hosted)

    def test_identical_usage_is_a_tie_under_flat_rate(self):
        result = compare_deployment_models(
            self.baseline_usage, self.baseline_usage, self.pricing
        )
        self.assertEqual(result.cheaper_under_flat_rate, "tie")
        self.assertEqual(result.flat_rate_savings, 0)

    def test_returns_the_full_comparison_dataclass(self):
        result = compare_deployment_models(
            self.baseline_usage, self.compacted_usage, self.pricing
        )
        self.assertIsInstance(result, CompactionComparison)
        self.assertEqual(result.baseline_usage, self.baseline_usage)
        self.assertEqual(result.compacted_usage, self.compacted_usage)


class TestWiredIntoDeliveryEconomics(unittest.TestCase):
    """This build adds no new accuracy-vs-cost logic -- it reuses
    delivery_economics.cost_per_accepted_outcome() directly, since that
    is exactly the right metric once a real dollar cost AND a real
    accuracy delta both exist for a baseline vs. a compacted run."""

    def test_baseline_is_cheaper_per_accepted_outcome_too_under_flat_rate(self):
        pricing = FlatRateApiPricing(price_per_input_token=3e-6, price_per_output_token=15e-6)
        baseline_usage = TokenUsage(
            input_tokens=50_000_000, output_tokens=1_200_000, calls=500, peak_context_tokens=130_000
        )
        compacted_usage = TokenUsage(
            input_tokens=62_000_000, output_tokens=1_300_000, calls=2_500, peak_context_tokens=16_000
        )
        comparison = compare_deployment_models(baseline_usage, compacted_usage, pricing)

        # The source's own reported SWE-bench Verified accuracy for GPT
        # 5.6 Sol under SAC: 84.4% full-context -> 82.4% compacted, out of
        # 500 real tasks.
        baseline_accepted = round(500 * 0.844)
        compacted_accepted = round(500 * 0.824)

        baseline_result = cost_per_accepted_outcome(
            CostBreakdown(inference=comparison.flat_rate_baseline_cost), baseline_accepted
        )
        compacted_result = cost_per_accepted_outcome(
            CostBreakdown(inference=comparison.flat_rate_compacted_cost), compacted_accepted
        )
        self.assertLess(
            baseline_result.cost_per_accepted_outcome,
            compacted_result.cost_per_accepted_outcome,
        )


if __name__ == "__main__":
    unittest.main()
