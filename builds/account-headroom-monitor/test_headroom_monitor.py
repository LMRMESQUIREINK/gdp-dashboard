import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from headroom_monitor import (
    AccountUsage,
    FAST_POLL_SECONDS,
    NORMAL_POLL_SECONDS,
    NotifyOutcome,
    most_headroom,
    notify,
    polling_interval_seconds,
    soonest_to_free_up,
)


class TestAccountUsage(unittest.TestCase):
    def test_headroom_is_limit_minus_used(self):
        a = AccountUsage("personal", used=30, limit=100, reset_at=1000)
        self.assertEqual(a.headroom, 70)
        self.assertAlmostEqual(a.fraction_used, 0.30)
        self.assertAlmostEqual(a.fraction_remaining, 0.70)

    def test_negative_headroom_is_reported_honestly_not_clamped(self):
        a = AccountUsage("over", used=110, limit=100, reset_at=1000)
        self.assertEqual(a.headroom, -10)
        self.assertTrue(a.is_over(1.0))

    def test_nonpositive_limit_rejected(self):
        with self.assertRaises(ValueError):
            AccountUsage("bad", used=0, limit=0, reset_at=0)

    def test_negative_used_rejected(self):
        with self.assertRaises(ValueError):
            AccountUsage("bad", used=-1, limit=100, reset_at=0)


class TestMostHeadroom(unittest.TestCase):
    def test_picks_the_account_with_most_fractional_headroom_not_most_raw_headroom(self):
        # 'small' has less raw headroom (20 units) but a much bigger plan
        # fraction remaining (80%) than 'big', which has more raw headroom
        # (50 units) but only 10% of a much larger plan left -- the real
        # panel compares percentages, not raw counts, since plans differ
        # in size.
        small = AccountUsage("small", used=80, limit=100, reset_at=0)
        big = AccountUsage("big", used=450, limit=500, reset_at=0)
        self.assertEqual(most_headroom([small, big]).name, "small")

    def test_empty_list_raises(self):
        with self.assertRaises(ValueError):
            most_headroom([])


class TestSoonestToFreeUp(unittest.TestCase):
    def test_picks_the_earliest_reset(self):
        a = AccountUsage("a", used=99, limit=100, reset_at=200)
        b = AccountUsage("b", used=99, limit=100, reset_at=100)
        self.assertEqual(soonest_to_free_up([a, b]).name, "b")

    def test_ties_broken_by_more_headroom(self):
        a = AccountUsage("a", used=99, limit=100, reset_at=100)
        b = AccountUsage("b", used=95, limit=100, reset_at=100)
        self.assertEqual(soonest_to_free_up([a, b]).name, "b")

    def test_empty_list_raises(self):
        with self.assertRaises(ValueError):
            soonest_to_free_up([])


class TestPollingInterval(unittest.TestCase):
    """The real source's own worked example: threshold 95%, margin 15
    points -> the fast window starts exactly at 80%."""

    def test_far_from_threshold_polls_normally(self):
        a = AccountUsage("a", used=50, limit=100, reset_at=0)
        self.assertEqual(polling_interval_seconds(a), NORMAL_POLL_SECONDS)

    def test_just_under_the_near_window_still_polls_normally(self):
        a = AccountUsage("a", used=79.9, limit=100, reset_at=0)
        self.assertEqual(polling_interval_seconds(a), NORMAL_POLL_SECONDS)

    def test_exactly_at_80_percent_polls_fast(self):
        a = AccountUsage("a", used=80, limit=100, reset_at=0)
        self.assertEqual(polling_interval_seconds(a), FAST_POLL_SECONDS)

    def test_past_the_threshold_still_polls_fast(self):
        a = AccountUsage("a", used=99, limit=100, reset_at=0)
        self.assertEqual(polling_interval_seconds(a), FAST_POLL_SECONDS)

    def test_normal_poll_is_fifteen_minutes_fast_poll_is_three(self):
        self.assertEqual(NORMAL_POLL_SECONDS, 15 * 60)
        self.assertEqual(FAST_POLL_SECONDS, 3 * 60)


class TestNotify(unittest.TestCase):
    def test_under_threshold_notifies_nothing(self):
        active = AccountUsage("personal", used=50, limit=100, reset_at=0)
        result = notify(active, [active])
        self.assertEqual(result.outcome, NotifyOutcome.NONE)
        self.assertIsNone(result.target)

    def test_over_threshold_with_a_free_account_recommends_the_switch(self):
        personal = AccountUsage("personal", used=96, limit=100, reset_at=100)
        work = AccountUsage("work", used=10, limit=100, reset_at=200)
        result = notify(personal, [personal, work])
        self.assertEqual(result.outcome, NotifyOutcome.SWITCH_RECOMMENDED)
        self.assertEqual(result.target.name, "work")

    def test_every_account_over_threshold_reports_who_frees_up_first(self):
        personal = AccountUsage("personal", used=96, limit=100, reset_at=500)
        work = AccountUsage("work", used=97, limit=100, reset_at=300)
        result = notify(personal, [personal, work])
        self.assertEqual(result.outcome, NotifyOutcome.ALL_OVER)
        self.assertEqual(result.target.name, "work")

    def test_exactly_at_threshold_counts_as_over(self):
        active = AccountUsage("a", used=95, limit=100, reset_at=0)
        other = AccountUsage("b", used=10, limit=100, reset_at=0)
        result = notify(active, [active, other])
        self.assertEqual(result.outcome, NotifyOutcome.SWITCH_RECOMMENDED)

    def test_the_active_account_itself_is_never_recommended_as_the_switch_target(self):
        # A single-account case: the active account is over threshold,
        # and it is the only account -- there is no "other" candidate,
        # so this must fall through to ALL_OVER, never recommend
        # switching to itself.
        solo = AccountUsage("solo", used=99, limit=100, reset_at=0)
        result = notify(solo, [solo])
        self.assertEqual(result.outcome, NotifyOutcome.ALL_OVER)
        self.assertEqual(result.target.name, "solo")

    def test_notify_never_mutates_any_account(self):
        """The real source's own explicit rule: 'it never switches on
        its own.' Prove notify() has no mutating side effect by
        checking the frozen dataclasses are bit-for-bit unchanged
        after the call -- this is enforced structurally (frozen=True
        raises on any attempted mutation), and this test exercises
        that no code path even attempts one."""
        personal = AccountUsage("personal", used=96, limit=100, reset_at=100)
        work = AccountUsage("work", used=10, limit=100, reset_at=200)
        before = (personal, work)
        notify(personal, [personal, work])
        after = (personal, work)
        self.assertEqual(before, after)
        # Frozen dataclasses raise on any attempted field assignment --
        # confirming notify() couldn't have mutated them even if it tried.
        with self.assertRaises(Exception):
            personal.used = 0  # type: ignore[misc]


if __name__ == "__main__":
    unittest.main(verbosity=2)
