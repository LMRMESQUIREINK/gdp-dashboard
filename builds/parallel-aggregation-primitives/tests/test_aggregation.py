import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from aggregation import (
    CombineResult,
    SectionResult,
    VoteResult,
    combine_sections,
    majority_vote,
    plurality_vote,
    run_sections,
    weighted_vote,
)


class TestMajorityVote(unittest.TestCase):
    def test_clear_majority_wins(self):
        r = majority_vote([True, True, False])
        self.assertTrue(r.consensus)
        self.assertEqual(r.winner, True)

    def test_exact_tie_no_consensus(self):
        r = majority_vote([True, False])
        self.assertFalse(r.consensus)
        self.assertIsNone(r.winner)

    def test_non_majority_plurality_still_no_consensus(self):
        # "a" has the most votes but not a strict majority (2 of 5)
        r = majority_vote(["a", "a", "b", "c", "d"])
        self.assertFalse(r.consensus)
        self.assertIsNone(r.winner)

    def test_empty_outcomes(self):
        r = majority_vote([])
        self.assertFalse(r.consensus)
        self.assertEqual(r.total_votes, 0)

    def test_three_way_tie_never_arbitrarily_picks_one(self):
        r = majority_vote(["a", "b", "c"])
        self.assertFalse(r.consensus)
        self.assertIsNone(r.winner)
        self.assertIn("tie", r.reason)


class TestDefenderLoopVerifierReproduction(unittest.TestCase):
    """Reproduces defender_loop_verifier.verify_crash()'s exact inline rule
    (crashed >= (runs // 2 + 1)) through the generalized majority_vote
    primitive, for every outcome a 3-run detonation can actually produce.
    If these disagree, the extraction is wrong, not just imprecise.
    """

    @staticmethod
    def _original_rule(crashed: int, runs: int) -> bool:
        return crashed >= (runs // 2 + 1)

    def test_all_crash_combinations_for_three_runs(self):
        for crashed in range(0, 4):
            runs = 3
            outcomes = [True] * crashed + [False] * (runs - crashed)
            original = self._original_rule(crashed, runs)
            generalized = majority_vote(outcomes).consensus and majority_vote(outcomes).winner is True
            self.assertEqual(
                original, generalized,
                f"crashed={crashed}/{runs}: original rule says {original}, "
                f"generalized majority_vote says {generalized}",
            )

    def test_all_crash_combinations_for_five_runs(self):
        # confirms the equivalence isn't an artifact of runs=3 specifically
        for crashed in range(0, 6):
            runs = 5
            outcomes = [True] * crashed + [False] * (runs - crashed)
            original = self._original_rule(crashed, runs)
            vote = majority_vote(outcomes)
            generalized = vote.consensus and vote.winner is True
            self.assertEqual(original, generalized, f"crashed={crashed}/{runs}")


class TestPluralityVote(unittest.TestCase):
    def test_plurality_winner_with_no_majority(self):
        r = plurality_vote(["a", "a", "b", "c"])
        self.assertTrue(r.consensus)
        self.assertEqual(r.winner, "a")

    def test_plurality_tie_no_winner(self):
        r = plurality_vote(["a", "a", "b", "b", "c"])
        self.assertFalse(r.consensus)
        self.assertIsNone(r.winner)

    def test_empty(self):
        r = plurality_vote([])
        self.assertFalse(r.consensus)


class TestWeightedVote(unittest.TestCase):
    def test_weighted_winner(self):
        # "b" wins on total weight despite fewer raw votes
        r = weighted_vote([("a", 0.3), ("a", 0.3), ("b", 0.9)])
        self.assertTrue(r.consensus)
        self.assertEqual(r.winner, "b")
        self.assertAlmostEqual(r.counts["b"], 0.9)
        self.assertAlmostEqual(r.counts["a"], 0.6)

    def test_weighted_tie(self):
        r = weighted_vote([("a", 0.5), ("b", 0.5)])
        self.assertFalse(r.consensus)
        self.assertIsNone(r.winner)

    def test_zero_weight_rejected(self):
        with self.assertRaises(ValueError):
            weighted_vote([("a", 0.0)])

    def test_negative_weight_rejected(self):
        with self.assertRaises(ValueError):
            weighted_vote([("a", -1.0)])

    def test_empty(self):
        r = weighted_vote([])
        self.assertFalse(r.consensus)


class TestRunSections(unittest.TestCase):
    def test_all_sections_run_independently(self):
        def worker(x):
            if x == "boom":
                raise RuntimeError("section blew up")
            return x.upper()

        sections = {"s1": "ok1", "s2": "boom", "s3": "ok3"}
        results = run_sections(sections, worker)
        by_id = {r.section_id: r for r in results}

        # the failing section is recorded as failed...
        self.assertFalse(by_id["s2"].ok)
        self.assertIn("RuntimeError", by_id["s2"].error)
        # ...but it does NOT prevent the other two independent sections
        # from running and succeeding, which is the whole point of
        # "sectioning" as distinct from a sequential pipeline.
        self.assertTrue(by_id["s1"].ok)
        self.assertEqual(by_id["s1"].value, "OK1")
        self.assertTrue(by_id["s3"].ok)
        self.assertEqual(by_id["s3"].value, "OK3")

    def test_empty_sections(self):
        results = run_sections({}, lambda x: x)
        self.assertEqual(results, [])


class TestCombineSections(unittest.TestCase):
    def test_require_all_refuses_on_any_failure(self):
        results = [
            SectionResult("s1", True, value=1),
            SectionResult("s2", False, error="boom"),
        ]
        combined = combine_sections(results, lambda d: sum(d.values()), require_all=True)
        self.assertFalse(combined.ok)
        self.assertEqual(combined.failed_sections, ["s2"])
        self.assertIsNone(combined.value)

    def test_require_all_combines_when_everything_succeeded(self):
        results = [
            SectionResult("s1", True, value=1),
            SectionResult("s2", True, value=2),
            SectionResult("s3", True, value=3),
        ]
        combined = combine_sections(results, lambda d: sum(d.values()), require_all=True)
        self.assertTrue(combined.ok)
        self.assertEqual(combined.value, 6)
        self.assertEqual(combined.failed_sections, [])

    def test_partial_combine_names_failed_sections_explicitly(self):
        results = [
            SectionResult("s1", True, value=10),
            SectionResult("s2", False, error="boom"),
            SectionResult("s3", True, value=30),
        ]
        combined = combine_sections(results, lambda d: sum(d.values()), require_all=False)
        self.assertTrue(combined.ok)
        self.assertEqual(combined.value, 40)
        self.assertEqual(combined.failed_sections, ["s2"])
        self.assertIn("s2", combined.reason)

    def test_all_failed_with_require_all_false_still_calls_combiner_on_empty(self):
        results = [SectionResult("s1", False, error="boom")]
        combined = combine_sections(results, lambda d: len(d), require_all=False)
        self.assertTrue(combined.ok)
        self.assertEqual(combined.value, 0)
        self.assertEqual(combined.failed_sections, ["s1"])


if __name__ == "__main__":
    unittest.main()
