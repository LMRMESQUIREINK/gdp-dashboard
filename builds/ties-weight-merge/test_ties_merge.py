import unittest

from ties_merge import sign, top_fraction_mask, ties_merge_layer


class TestSign(unittest.TestCase):
    def test_positive_is_one(self):
        self.assertEqual(sign(3.2), 1)

    def test_negative_is_minus_one(self):
        self.assertEqual(sign(-0.1), -1)

    def test_zero_is_zero(self):
        self.assertEqual(sign(0.0), 0)


class TestTopFractionMask(unittest.TestCase):
    def test_keeps_the_largest_magnitude_half_of_four(self):
        # |5.0| and |3.0| are the two largest magnitudes; the other two
        # (1.0, -0.5) are trimmed to zero.
        self.assertEqual(
            top_fraction_mask([5.0, 3.0, 1.0, -0.5], density=0.5),
            [5.0, 3.0, 0.0, 0.0],
        )

    def test_density_one_keeps_everything(self):
        values = [1.0, -2.0, 0.0, 3.5]
        self.assertEqual(top_fraction_mask(values, density=1.0), values)

    def test_rejects_density_of_zero(self):
        with self.assertRaises(ValueError):
            top_fraction_mask([1.0, 2.0], density=0.0)

    def test_rejects_density_above_one(self):
        with self.assertRaises(ValueError):
            top_fraction_mask([1.0, 2.0], density=1.5)

    def test_rounds_up_to_at_least_one_kept_entry(self):
        # density=0.1 on 3 entries rounds to 0 kept without the floor of 1.
        result = top_fraction_mask([1.0, 2.0, 3.0], density=0.1)
        self.assertEqual(sum(1 for v in result if v != 0.0), 1)

    def test_ties_break_toward_the_earlier_index(self):
        # Two entries tie at magnitude 2.0; keeping 1 of 2 must keep the
        # earlier index (stable sort), matching torch.topk's own stable
        # tie-break.
        result = top_fraction_mask([2.0, -2.0, 1.0], density=1 / 3)
        self.assertEqual(result, [2.0, 0.0, 0.0])


class TestTiesMergeLayer(unittest.TestCase):
    """The article's own worked, hand-described four-entry example
    ("Four weights put to a vote"): "The first entry keeps both changes
    and averages them, and the second keeps only the change that agrees
    with the vote. Trimming sets the other two entries to zero." The
    article's figure shows no raw numbers (an image, not transcribable
    text), so this fixture is this build's own construction, chosen to
    reproduce exactly those three described properties -- stated plainly
    as this build's own numbers, not claimed as the article's literal
    figure.
    """

    def setUp(self):
        self.base = [0.0, 0.0, 0.0, 0.0]
        # Trims (density=0.5, top 2 of 4 by magnitude) to [5.0, 3.0, 0, 0]
        self.delta_a = [5.0, 3.0, 1.0, -0.5]
        # Trims (density=0.5, top 2 of 4 by magnitude) to [4.0, -2.0, 0, 0]
        self.delta_b = [4.0, -2.0, 0.8, 0.3]

    def test_the_first_entry_keeps_both_changes_and_averages_them(self):
        merged = ties_merge_layer(self.base, [self.delta_a, self.delta_b], density=0.5)
        # Both trimmed values (5.0, 4.0) agree in sign and are averaged.
        self.assertAlmostEqual(merged[0], (5.0 + 4.0) / 2)

    def test_the_second_entry_keeps_only_the_change_that_agrees_with_the_vote(self):
        merged = ties_merge_layer(self.base, [self.delta_a, self.delta_b], density=0.5)
        # Column is [3.0, -2.0]; sum is +1.0, so +1 is elected, and only
        # the +3.0 entry (from delta_a) agrees -- -2.0 is excluded.
        self.assertAlmostEqual(merged[1], 3.0)

    def test_trimming_sets_the_other_two_entries_to_zero(self):
        merged = ties_merge_layer(self.base, [self.delta_a, self.delta_b], density=0.5)
        # Both deltas trim entries 2 and 3 to 0.0, so the elected sign is
        # 0 there and the base value (0.0) passes through untouched.
        self.assertAlmostEqual(merged[2], 0.0)
        self.assertAlmostEqual(merged[3], 0.0)

    def test_lambda_scales_the_merged_delta_before_adding_to_base(self):
        base = [10.0]
        merged_once = ties_merge_layer(base, [[2.0]], density=1.0, lam=1.0)
        merged_doubled = ties_merge_layer(base, [[2.0]], density=1.0, lam=2.0)
        self.assertAlmostEqual(merged_once[0], 12.0)
        self.assertAlmostEqual(merged_doubled[0], 14.0)

    def test_base_is_untouched_when_the_single_delta_survives_trimming(self):
        # A single-model "merge" with density=1.0 should just add the
        # whole delta back onto the base.
        merged = ties_merge_layer([1.0, 1.0], [[0.5, -0.3]], density=1.0)
        self.assertAlmostEqual(merged[0], 1.5)
        self.assertAlmostEqual(merged[1], 0.7)

    def test_an_exact_sign_cancellation_leaves_the_base_value_unchanged(self):
        # Two surviving entries of equal magnitude and opposite sign sum
        # to exactly zero -- the elected sign is 0, so no delta applies,
        # the same code path as full trimming to zero.
        merged = ties_merge_layer([7.0], [[3.0], [-3.0]], density=1.0)
        self.assertAlmostEqual(merged[0], 7.0)

    def test_three_models_merge_by_majority_sign(self):
        # Two deltas agree positive, one disagrees negative; the minority
        # is excluded from the average even though it survives trimming.
        merged = ties_merge_layer([0.0], [[2.0], [4.0], [-1.0]], density=1.0)
        self.assertAlmostEqual(merged[0], (2.0 + 4.0) / 2)

    def test_mismatched_delta_length_raises(self):
        with self.assertRaises(ValueError):
            ties_merge_layer([0.0, 0.0], [[1.0, 1.0], [1.0]])

    def test_no_deltas_raises(self):
        with self.assertRaises(ValueError):
            ties_merge_layer([0.0], [])

    def test_base_and_inputs_are_never_mutated(self):
        base = [1.0, 2.0]
        delta = [0.5, -0.5]
        base_copy, delta_copy = list(base), list(delta)
        ties_merge_layer(base, [delta], density=1.0)
        self.assertEqual(base, base_copy)
        self.assertEqual(delta, delta_copy)


if __name__ == "__main__":
    unittest.main()
