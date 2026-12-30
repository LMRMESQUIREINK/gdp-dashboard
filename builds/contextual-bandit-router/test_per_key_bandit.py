"""Tests for per_key_bandit.py.

Scenarios 1-8 below are direct reproductions of the real behavioral tests
read from tashfeenahmed/freellmapi's
server/src/__tests__/services/router-key-bandit.test.ts and
server/src/__tests__/routes/routing-semantics.test.ts (commit dc8228c) --
same discipline as every other reproduced-real-test suite in this project
(active-falsification-harness, run-terminal-ledger, etc.): prove this
independent reimplementation reaches the same real, named outcomes the
actual source's own tests assert, not just that the formula "looks right."
"""

import random
import unittest

from per_key_bandit import KeyState, NoAvailableKey, select_key


def pick_counts(keys, strategy="auto", runs=300, rng=None):
    counts: dict[str, int] = {}
    cursor = 0
    for _ in range(runs):
        chosen, cursor = select_key(keys, strategy=strategy, rng=rng, round_robin_cursor=cursor)
        counts[chosen.key_id] = counts.get(chosen.key_id, 0) + 1
    return counts


class TestPrefersBetterSuccessRate(unittest.TestCase):
    # Real test: "prefers the key with the better recorded success rate"
    def test_good_key_dominates_bad_key(self):
        good = KeyState(key_id="good", successes=50, failures=1)
        bad = KeyState(key_id="bad", successes=4, failures=40)
        counts = pick_counts([good, bad], strategy="auto", runs=300, rng=random.Random(1))
        self.assertGreater(counts.get("good", 0), counts.get("bad", 0) * 3)


class TestStillExploresNoDataKey(unittest.TestCase):
    # Real test: "still explores a key with no recorded data" -- the real
    # test's own comment explains why it uses 3000 draws, not 300: Thompson
    # sampling gives an unmeasured key a small but non-zero chance each draw,
    # so a smaller run flakes. Reproduced at the same scale for the same reason.
    def test_fresh_key_still_gets_picked_sometimes(self):
        seasoned = KeyState(key_id="seasoned", successes=40, failures=2)
        fresh = KeyState(key_id="fresh", successes=0, failures=0)
        counts = pick_counts([seasoned, fresh], strategy="auto", runs=3000, rng=random.Random(2))
        self.assertGreater(counts.get("fresh", 0), 0)
        self.assertGreater(counts.get("seasoned", 0), 0)


class TestGatedKeyExcludedRegardlessOfScore(unittest.TestCase):
    # Real test: "cooldown still excludes a key regardless of its score"
    def test_unavailable_key_never_chosen(self):
        good = KeyState(key_id="good", successes=50, failures=0, available=False)
        other = KeyState(key_id="other", successes=5, failures=20, available=True)
        counts = pick_counts([good, other], strategy="auto", runs=50, rng=random.Random(3))
        self.assertEqual(counts.get("good", 0), 0)
        self.assertEqual(counts.get("other", 0), 50)


class TestSingleKeyAlwaysChosen(unittest.TestCase):
    # Real test: "a single-key model always routes to that key"
    def test_lone_key_ignores_its_own_bad_history(self):
        only = KeyState(key_id="only", successes=3, failures=30)
        counts = pick_counts([only], strategy="auto", runs=30, rng=random.Random(4))
        self.assertEqual(counts.get("only", 0), 30)


class TestFallsBackToRoundRobinWithNoData(unittest.TestCase):
    # Real test: "with no data on any key, falls back to round-robin rotation"
    def test_even_split_with_zero_history(self):
        a = KeyState(key_id="a")
        b = KeyState(key_id="b")
        counts = pick_counts([a, b], strategy="auto", runs=40, rng=random.Random(5))
        self.assertEqual(counts.get("a", 0), 20)
        self.assertEqual(counts.get("b", 0), 20)


class TestAllGatedRaises(unittest.TestCase):
    def test_no_available_key_raises(self):
        a = KeyState(key_id="a", available=False)
        b = KeyState(key_id="b", available=False)
        with self.assertRaises(NoAvailableKey):
            select_key([a, b], strategy="auto")


class TestRoundRobinStrategy(unittest.TestCase):
    # Real test: "splits traffic evenly even when the bandit would favour one key"
    def test_ignores_scores_even_with_strong_history(self):
        good = KeyState(key_id="good", successes=50, failures=1)
        bad = KeyState(key_id="bad", successes=4, failures=40)
        fresh = KeyState(key_id="fresh")

        auto_counts = pick_counts([good, bad, fresh], strategy="auto", runs=300, rng=random.Random(6))
        self.assertGreater(auto_counts.get("good", 0), auto_counts.get("bad", 0) * 3)

        rr_counts = pick_counts([good, bad, fresh], strategy="round-robin", runs=300)
        self.assertEqual(rr_counts, {"good": 100, "bad": 100, "fresh": 100})

    # Real test: "skips a key on cooldown and keeps rotating over the rest"
    def test_skips_gated_key_and_keeps_rotating(self):
        a = KeyState(key_id="a")
        benched = KeyState(key_id="benched", available=False)
        c = KeyState(key_id="c")
        counts = pick_counts([a, benched, c], strategy="round-robin", runs=60)
        self.assertEqual(counts.get("benched", 0), 0)
        self.assertEqual(counts.get("a", 0), 30)
        self.assertEqual(counts.get("c", 0), 30)

    def test_cursor_actually_rotates_in_order(self):
        a = KeyState(key_id="a")
        b = KeyState(key_id="b")
        c = KeyState(key_id="c")
        cursor = 0
        picked = []
        for _ in range(7):
            chosen, cursor = select_key([a, b, c], strategy="round-robin", round_robin_cursor=cursor)
            picked.append(chosen.key_id)
        self.assertEqual(picked, ["a", "b", "c", "a", "b", "c", "a"])


class TestLeastRemainingStrategy(unittest.TestCase):
    # Real test: "routes to the key with the MOST quota left, even though it
    # was added last" -- rowid/round-robin order would pick 'drained' first.
    def test_reorders_by_remaining_quota_over_rowid_order(self):
        drained = KeyState(key_id="drained", remaining_fraction=0.02)
        roomy = KeyState(key_id="roomy", remaining_fraction=0.95)
        chosen, _ = select_key([drained, roomy], strategy="least-remaining", round_robin_cursor=0)
        self.assertEqual(chosen.key_id, "roomy")

    # Real test: "leaves the rotation alone under the default 'auto' selection"
    # -- same data, strategy left on auto: the round-robin cursor still picks
    # the first key added (drained), proving the reordering came from the knob.
    def test_auto_ignores_remaining_fraction_entirely(self):
        drained = KeyState(key_id="drained", remaining_fraction=0.02)
        roomy = KeyState(key_id="roomy", remaining_fraction=0.95)
        chosen, _ = select_key([drained, roomy], strategy="auto", round_robin_cursor=0)
        self.assertEqual(chosen.key_id, "drained")

    # Real test: "keeps the round-robin rotation when no key has a quota
    # observation" -- exact real expected sequence: [first, second, first].
    def test_falls_back_to_round_robin_when_no_quota_observed(self):
        first = KeyState(key_id="first")
        second = KeyState(key_id="second")
        cursor = 0
        picked = []
        for _ in range(3):
            chosen, cursor = select_key([first, second], strategy="least-remaining", round_robin_cursor=cursor)
            picked.append(chosen.key_id)
        self.assertEqual(picked, ["first", "second", "first"])

    # Real test: "does not reorder keys on an account-scoped quota pool" --
    # both keys share one pooled remaining_fraction, so the tie falls back
    # to the existing (round-robin) order instead of being treated as
    # "no data" or re-sorted arbitrarily.
    def test_tied_known_remaining_fraction_falls_back_to_existing_order(self):
        first = KeyState(key_id="first", remaining_fraction=0.37)
        second = KeyState(key_id="second", remaining_fraction=0.37)
        chosen, _ = select_key([first, second], strategy="least-remaining", round_robin_cursor=0)
        self.assertEqual(chosen.key_id, "first")

    def test_bandit_order_is_the_existing_order_when_quota_ties(self):
        # Two keys tie on remaining_fraction, but one has a much better
        # success history than the other -- the doc says least-remaining
        # layers ON TOP of the bandit-ranked order, so a quota tie should
        # fall back to THAT order, not insertion order.
        good = KeyState(key_id="good", successes=50, failures=1, remaining_fraction=0.5)
        bad = KeyState(key_id="bad", successes=4, failures=40, remaining_fraction=0.5)
        counts = pick_counts([bad, good], strategy="least-remaining", runs=300, rng=random.Random(7))
        self.assertGreater(counts.get("good", 0), counts.get("bad", 0) * 3)

    def test_unknown_remaining_fraction_ranks_behind_a_known_one(self):
        # This module's own stated design choice (see module docstring):
        # an unknown remaining_fraction (None) never outranks a known one,
        # even though nothing in the real source shows this exact case.
        unknown = KeyState(key_id="unknown", remaining_fraction=None)
        known_low = KeyState(key_id="known_low", remaining_fraction=0.05)
        chosen, _ = select_key([unknown, known_low], strategy="least-remaining", round_robin_cursor=0)
        self.assertEqual(chosen.key_id, "known_low")

    def test_single_available_key_bypasses_ranking_entirely(self):
        only = KeyState(key_id="only", successes=1, failures=99, remaining_fraction=0.0)
        chosen, _ = select_key([only], strategy="least-remaining", round_robin_cursor=0)
        self.assertEqual(chosen.key_id, "only")


class TestInvalidStrategy(unittest.TestCase):
    def test_unknown_strategy_raises(self):
        a = KeyState(key_id="a")
        b = KeyState(key_id="b")
        with self.assertRaises(ValueError):
            select_key([a, b], strategy="banana")  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
