import unittest

from retrieval_metrics import hit_rate, ndcg, precision, recall, reciprocal_rank

RETRIEVED = ["faq#1", "policies#2", "faq#1", "other#3"]
RELEVANT = {"policies#2", "other#3"}


class TestHitRate(unittest.TestCase):
    def test_hand_computed_miss_then_hit(self):
        # Hand-verified via a standalone script before writing this assertion.
        self.assertEqual(hit_rate(RETRIEVED, RELEVANT, k=1), 0.0)
        self.assertEqual(hit_rate(RETRIEVED, RELEVANT, k=2), 1.0)

    def test_duplicate_retrieval_does_not_consume_two_slots_of_k(self):
        # Hand-verified: dedup runs BEFORE the k-window is taken, so the
        # repeated "faq#1" collapses to one slot and "policies#2" is
        # correctly promoted into the top-2 window instead of being pushed
        # out by its own duplicate.
        self.assertEqual(hit_rate(["faq#1", "faq#1", "policies#2"], RELEVANT, k=1), 0.0)
        self.assertEqual(hit_rate(["faq#1", "faq#1", "policies#2"], RELEVANT, k=2), 1.0)


class TestRecall(unittest.TestCase):
    def test_hand_computed(self):
        self.assertAlmostEqual(recall(RETRIEVED, RELEVANT, k=2), 0.5)
        self.assertAlmostEqual(recall(RETRIEVED, RELEVANT, k=3), 1.0)

    def test_empty_relevant_set_is_zero_not_a_division_error(self):
        self.assertEqual(recall(RETRIEVED, set(), k=3), 0.0)


class TestPrecision(unittest.TestCase):
    def test_hand_computed(self):
        self.assertAlmostEqual(precision(RETRIEVED, RELEVANT, k=2), 0.5)
        self.assertAlmostEqual(precision(RETRIEVED, RELEVANT, k=3), 2 / 3)

    def test_fewer_than_k_retrieved_counts_missing_slots_as_not_relevant(self):
        # Only 3 unique sections exist in RETRIEVED; k=5 still divides by 5.
        self.assertAlmostEqual(precision(RETRIEVED, RELEVANT, k=5), 2 / 5)

    def test_k_zero_is_zero_not_a_division_error(self):
        self.assertEqual(precision(RETRIEVED, RELEVANT, k=0), 0.0)


class TestReciprocalRank(unittest.TestCase):
    def test_hand_computed_second_place(self):
        self.assertAlmostEqual(reciprocal_rank(RETRIEVED, RELEVANT), 0.5)

    def test_first_place(self):
        self.assertAlmostEqual(reciprocal_rank(["policies#2", "faq#1"], RELEVANT), 1.0)

    def test_no_relevant_section_at_all_is_zero(self):
        self.assertEqual(reciprocal_rank(RETRIEVED, set()), 0.0)

    def test_k_window_can_exclude_the_only_relevant_hit(self):
        # The relevant section is at rank 2; a k=1 window never sees it.
        self.assertEqual(reciprocal_rank(RETRIEVED, RELEVANT, k=1), 0.0)


class TestNdcg(unittest.TestCase):
    def test_hand_computed(self):
        relevance = {"policies#2": 2, "other#3": 1}
        # Hand-verified via a standalone script: dcg ~= 1.76186, idcg ~= 2.63093.
        self.assertAlmostEqual(ndcg(RETRIEVED, relevance, k=3), 0.66967181649423, places=10)

    def test_zero_idcg_is_zero_not_a_division_error(self):
        self.assertEqual(ndcg(RETRIEVED, {}, k=3), 0.0)

    def test_k_zero_is_zero(self):
        self.assertEqual(ndcg(RETRIEVED, {"policies#2": 2}, k=0), 0.0)

    def test_perfect_ranking_scores_one(self):
        relevance = {"policies#2": 2, "other#3": 1}
        self.assertAlmostEqual(ndcg(["policies#2", "other#3", "faq#1"], relevance, k=3), 1.0)


if __name__ == "__main__":
    unittest.main()
