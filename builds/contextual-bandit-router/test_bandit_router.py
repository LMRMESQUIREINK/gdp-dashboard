import math
import random
import statistics
import unittest

from bandit_router import (
    HALF_LIFE_DAYS,
    MAX_PENALTY,
    RATE_LIMIT_MAX_DAMP,
    RoutingWeights,
    ScoreInputs,
    combine_score,
    decay_weight,
    decay_weighted_counts,
    decayed_penalty,
    expected_reliability,
    headroom_factor,
    intelligence_composite,
    normalize_min_max,
    rate_limit_factor,
    reliability_posterior,
    sample_beta,
    speed_score,
    throughput_score,
    ttfb_score,
)


class TestDecayWeight(unittest.TestCase):
    def test_zero_age_is_full_weight(self):
        self.assertAlmostEqual(decay_weight(0.0), 1.0)

    def test_one_half_life_is_half_weight(self):
        self.assertAlmostEqual(decay_weight(HALF_LIFE_DAYS), 0.5)

    def test_two_half_lives_is_quarter_weight(self):
        self.assertAlmostEqual(decay_weight(2 * HALF_LIFE_DAYS), 0.25)

    def test_negative_age_clamped_to_full_weight(self):
        self.assertAlmostEqual(decay_weight(-5.0), 1.0)


class TestReliabilityPosterior(unittest.TestCase):
    def test_uniform_prior_with_no_data(self):
        p = reliability_posterior(0, 0)
        self.assertEqual((p.alpha, p.beta), (1.0, 1.0))
        self.assertAlmostEqual(expected_reliability(p), 0.5)

    def test_all_successes_skews_high(self):
        p = reliability_posterior(100, 0)
        self.assertGreater(expected_reliability(p), 0.98)

    def test_all_failures_skews_low(self):
        p = reliability_posterior(0, 100)
        self.assertLess(expected_reliability(p), 0.02)

    def test_community_prior_shifts_posterior_with_no_local_data(self):
        p = reliability_posterior(0, 0, community_successes=50, community_failures=0)
        self.assertGreater(expected_reliability(p), 0.95)

    def test_negative_counts_rejected(self):
        with self.assertRaises(ValueError):
            reliability_posterior(-1, 0)


class TestDecayWeightedCounts(unittest.TestCase):
    def test_recent_events_weigh_more_than_old(self):
        recent = decay_weighted_counts([(0.0, True)])
        old = decay_weighted_counts([(HALF_LIFE_DAYS * 3, True)])
        self.assertGreater(recent[0], old[0])

    def test_events_outside_window_are_dropped(self):
        s, f = decay_weighted_counts([(100.0, True)])
        self.assertEqual((s, f), (0.0, 0.0))

    def test_mixed_events_accumulate_separately(self):
        s, f = decay_weighted_counts([(0.0, True), (0.0, True), (0.0, False)])
        self.assertAlmostEqual(s, 2.0)
        self.assertAlmostEqual(f, 1.0)


class TestSampleBeta(unittest.TestCase):
    def test_rejects_nonpositive_params(self):
        with self.assertRaises(ValueError):
            sample_beta(0, 1)
        with self.assertRaises(ValueError):
            sample_beta(1, -1)

    def test_sample_is_always_in_unit_interval(self):
        rng = random.Random(42)
        for _ in range(2000):
            x = sample_beta(3.0, 7.0, rng=rng)
            self.assertGreaterEqual(x, 0.0)
            self.assertLessEqual(x, 1.0)

    def test_sample_mean_matches_theoretical_beta_mean(self):
        """A real statistical correctness check on the independently
        reimplemented Marsaglia & Tsang Gamma sampler, not just a
        structural match against the documented formula."""
        rng = random.Random(7)
        alpha, beta = 4.0, 12.0
        samples = [sample_beta(alpha, beta, rng=rng) for _ in range(20000)]
        theoretical_mean = alpha / (alpha + beta)
        self.assertAlmostEqual(statistics.fmean(samples), theoretical_mean, delta=0.01)

    def test_sample_variance_matches_theoretical_beta_variance(self):
        rng = random.Random(11)
        alpha, beta = 2.0, 2.0
        samples = [sample_beta(alpha, beta, rng=rng) for _ in range(30000)]
        theoretical_var = (alpha * beta) / (((alpha + beta) ** 2) * (alpha + beta + 1))
        self.assertAlmostEqual(statistics.variance(samples), theoretical_var, delta=0.01)

    def test_more_confident_posterior_has_tighter_spread(self):
        rng = random.Random(3)
        wide = [sample_beta(2.0, 2.0, rng=rng) for _ in range(5000)]
        narrow = [sample_beta(200.0, 200.0, rng=rng) for _ in range(5000)]
        self.assertGreater(statistics.pstdev(wide), statistics.pstdev(narrow))


class TestSpeedScore(unittest.TestCase):
    def test_no_data_returns_prior(self):
        self.assertAlmostEqual(speed_score(None, None), 0.6)

    def test_throughput_only(self):
        self.assertAlmostEqual(speed_score(60.0, None), throughput_score(60.0))

    def test_ttfb_only(self):
        self.assertAlmostEqual(speed_score(None, 1000.0), ttfb_score(1000.0))

    def test_blend_is_sixty_forty(self):
        combined = speed_score(60.0, 1000.0)
        expected = 0.6 * throughput_score(60.0) + 0.4 * ttfb_score(1000.0)
        self.assertAlmostEqual(combined, expected)

    def test_sixty_tokens_per_sec_is_about_0_63(self):
        self.assertAlmostEqual(throughput_score(60.0), 1 - math.exp(-1), delta=0.001)

    def test_ttfb_boundaries(self):
        self.assertAlmostEqual(ttfb_score(300.0), 1.0)
        self.assertAlmostEqual(ttfb_score(5000.0), 0.0)
        self.assertAlmostEqual(ttfb_score(100.0), 1.0)  # clamped below best
        self.assertAlmostEqual(ttfb_score(9000.0), 0.0)  # clamped above worst

    def test_rejects_negative_throughput(self):
        with self.assertRaises(ValueError):
            throughput_score(-1.0)


class TestIntelligenceComposite(unittest.TestCase):
    def test_worst_rank_in_higher_tier_beats_best_rank_in_lower_tier(self):
        """Tier dominates strictly, per the real repo's own stated property."""
        worst_in_frontier = intelligence_composite("frontier", 1000)
        best_in_large = intelligence_composite("large", 1)
        self.assertGreater(worst_in_frontier, best_in_large)

    def test_better_rank_within_same_tier_scores_higher(self):
        rank1 = intelligence_composite("medium", 1)
        rank10 = intelligence_composite("medium", 10)
        self.assertGreater(rank1, rank10)

    def test_unknown_tier_rejected(self):
        with self.assertRaises(ValueError):
            intelligence_composite("legendary", 1)

    def test_negative_rank_rejected(self):
        with self.assertRaises(ValueError):
            intelligence_composite("large", -1)

    def test_normalize_min_max_degenerate_population(self):
        self.assertAlmostEqual(normalize_min_max(5.0, [5.0, 5.0]), 1.0)

    def test_normalize_min_max_spread(self):
        self.assertAlmostEqual(normalize_min_max(5.0, [0.0, 10.0]), 0.5)
        self.assertAlmostEqual(normalize_min_max(0.0, [0.0, 10.0]), 0.0)
        self.assertAlmostEqual(normalize_min_max(10.0, [0.0, 10.0]), 1.0)


class TestHeadroomFactor(unittest.TestCase):
    def test_above_ramp_start_is_full_score(self):
        self.assertAlmostEqual(headroom_factor(0.5), 1.0)
        self.assertAlmostEqual(headroom_factor(0.2), 1.0)  # exactly at rampStart

    def test_zero_remaining_hits_the_floor(self):
        self.assertAlmostEqual(headroom_factor(0.0), 0.1)

    def test_midway_down_the_ramp(self):
        # remaining=0.1, rampStart=0.2 -> halfway: floor + (1-floor)*0.5
        self.assertAlmostEqual(headroom_factor(0.1), 0.1 + 0.9 * 0.5)

    def test_negative_remaining_clamped_to_floor_behavior(self):
        self.assertAlmostEqual(headroom_factor(-1.0), 0.1)

    def test_custom_thresholds(self):
        self.assertAlmostEqual(headroom_factor(0.0, ramp_start=0.5, floor=0.3), 0.3)


class TestRateLimitFactor(unittest.TestCase):
    def test_no_penalty_is_full_score(self):
        self.assertAlmostEqual(rate_limit_factor(0), 1.0)

    def test_max_penalty_keeps_forty_percent(self):
        self.assertAlmostEqual(rate_limit_factor(MAX_PENALTY), 1.0 - RATE_LIMIT_MAX_DAMP)
        self.assertAlmostEqual(rate_limit_factor(10), 0.4)

    def test_penalty_above_max_is_clamped(self):
        self.assertAlmostEqual(rate_limit_factor(999), 0.4)

    def test_negative_penalty_is_clamped_to_zero(self):
        self.assertAlmostEqual(rate_limit_factor(-5), 1.0)


class TestDecayedPenalty(unittest.TestCase):
    def test_no_time_elapsed_no_decay(self):
        self.assertAlmostEqual(decayed_penalty(10.0, 0.0), 10.0)

    def test_two_minutes_removes_one_point(self):
        self.assertAlmostEqual(decayed_penalty(10.0, 120.0), 9.0)

    def test_four_minutes_removes_two_points(self):
        self.assertAlmostEqual(decayed_penalty(10.0, 240.0), 8.0)

    def test_partial_interval_does_not_decay(self):
        self.assertAlmostEqual(decayed_penalty(10.0, 119.0), 10.0)

    def test_never_decays_below_zero(self):
        self.assertAlmostEqual(decayed_penalty(1.0, 10_000.0), 0.0)

    def test_negative_elapsed_rejected(self):
        with self.assertRaises(ValueError):
            decayed_penalty(1.0, -1.0)


class TestCombineScore(unittest.TestCase):
    def test_pure_reliability_weight(self):
        inputs = ScoreInputs(reliability=0.8, speed=0.1, intelligence=0.1)
        weights = RoutingWeights(reliability=1.0, speed=0.0, intelligence=0.0)
        self.assertAlmostEqual(combine_score(inputs, weights), 0.8)

    def test_balanced_weights_match_real_default_preset(self):
        inputs = ScoreInputs(reliability=1.0, speed=1.0, intelligence=1.0)
        weights = RoutingWeights(reliability=0.5, speed=0.25, intelligence=0.25)
        self.assertAlmostEqual(combine_score(inputs, weights), 1.0)

    def test_guardrails_multiply_the_base_not_add(self):
        inputs = ScoreInputs(reliability=1.0, speed=1.0, intelligence=1.0, headroom=0.5, rate_limit=0.4)
        weights = RoutingWeights(reliability=1.0, speed=0.0, intelligence=0.0)
        self.assertAlmostEqual(combine_score(inputs, weights), 0.5 * 0.4)

    def test_zero_weight_sum_falls_back_to_dividing_by_one(self):
        inputs = ScoreInputs(reliability=0.0, speed=0.0, intelligence=0.0)
        weights = RoutingWeights(reliability=0.0, speed=0.0, intelligence=0.0)
        self.assertAlmostEqual(combine_score(inputs, weights), 0.0)


class TestThompsonSamplingActuallyWorks(unittest.TestCase):
    """The central proof this build exists to make: that routing real,
    simulated traffic through Thompson sampling converges toward the
    genuinely-better provider, the same kind of 'does the mechanism
    actually work, not just read plausibly' demonstration this project's
    active-falsification-harness build made for CEM-guided sampling."""

    def test_bandit_converges_to_the_better_provider_over_simulated_traffic(self):
        rng = random.Random(1234)
        true_rate_a = 0.95  # genuinely reliable provider
        true_rate_b = 0.55  # genuinely flaky provider

        successes_a = failures_a = 0.0
        successes_b = failures_b = 0.0
        picks_a_last_200 = 0
        rounds = 1000

        for i in range(rounds):
            posterior_a = reliability_posterior(successes_a, failures_a)
            posterior_b = reliability_posterior(successes_b, failures_b)
            score_a = sample_beta(posterior_a.alpha, posterior_a.beta, rng=rng)
            score_b = sample_beta(posterior_b.alpha, posterior_b.beta, rng=rng)

            pick_a = score_a >= score_b
            if i >= rounds - 200 and pick_a:
                picks_a_last_200 += 1

            if pick_a:
                if rng.random() < true_rate_a:
                    successes_a += 1
                else:
                    failures_a += 1
            else:
                if rng.random() < true_rate_b:
                    successes_b += 1
                else:
                    failures_b += 1

        # Early on, the bandit must try both (it has no information yet) —
        # that's automatic exploration, not a separate schedule.
        self.assertGreater(successes_a + failures_a, 0)
        self.assertGreater(successes_b + failures_b, 0)

        # By the end, traffic should have overwhelmingly converged to the
        # genuinely better provider (A), not stayed near a 50/50 split.
        self.assertGreater(picks_a_last_200, 170)  # > 85% of the last 200 picks

        # And the better provider should have received the bulk of all
        # traffic across the whole run, not just the tail.
        self.assertGreater(successes_a + failures_a, successes_b + failures_b)

    def test_bandit_recovers_when_a_leading_provider_degrades(self):
        """Exploration never truly stops: a provider that was reliable for
        400 rounds and then starts failing should lose share to the
        alternative within a bounded number of rounds, since the bandit's
        own reliability is tracked on raw counts here (this test exercises
        the shift, not the real repo's time-decay recency weighting, which
        decay_weighted_counts covers separately)."""
        rng = random.Random(99)
        successes_a = failures_a = 0.0
        successes_b = failures_b = 0.0

        # Phase 1: A is reliable, B is flaky — A should win most picks.
        for _ in range(300):
            pa = reliability_posterior(successes_a, failures_a)
            pb = reliability_posterior(successes_b, failures_b)
            if sample_beta(pa.alpha, pa.beta, rng=rng) >= sample_beta(pb.alpha, pb.beta, rng=rng):
                successes_a += 1 if rng.random() < 0.95 else 0
                failures_a += 1 if rng.random() >= 0.95 else 0
            else:
                successes_b += 1 if rng.random() < 0.2 else 0
                failures_b += 1 if rng.random() >= 0.2 else 0

        self.assertGreater(successes_a, successes_b)

        # Phase 2: A suddenly degrades hard; B is now reliable.
        picks_b_in_recovery_window = 0
        for i in range(400):
            pa = reliability_posterior(successes_a, failures_a)
            pb = reliability_posterior(successes_b, failures_b)
            pick_a = sample_beta(pa.alpha, pa.beta, rng=rng) >= sample_beta(pb.alpha, pb.beta, rng=rng)
            if i >= 200 and not pick_a:
                picks_b_in_recovery_window += 1
            if pick_a:
                if rng.random() < 0.05:
                    successes_a += 1
                else:
                    failures_a += 1
            else:
                if rng.random() < 0.95:
                    successes_b += 1
                else:
                    failures_b += 1

        # In the later half of phase 2, traffic must have shifted decisively
        # toward B — the bandit is not permanently frozen on its early read.
        self.assertGreater(picks_b_in_recovery_window, 140)  # > 70% of 200


if __name__ == "__main__":
    unittest.main()
