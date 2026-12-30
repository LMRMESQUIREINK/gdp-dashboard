import os
import sys
import unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from refresh_policy import (
    MAX_DELAY_SECONDS,
    MIN_DELAY_SECONDS,
    Reason,
    RefreshInput,
    ThermalState,
    next_delay,
)

NOW = datetime(2026, 12, 2, 12, 0, 0)


def inp(
    menu_minutes_ago: float | None = None,
    activity_minutes_ago: float | None = None,
    low_power: bool = False,
    thermal: ThermalState = ThermalState.NOMINAL,
) -> RefreshInput:
    return RefreshInput(
        now=NOW,
        last_menu_open_at=None if menu_minutes_ago is None else NOW - timedelta(minutes=menu_minutes_ago),
        last_coding_activity_at=None if activity_minutes_ago is None else NOW - timedelta(minutes=activity_minutes_ago),
        low_power_mode_enabled=low_power,
        thermal_state=thermal,
    )


class TestEveryTableBoundary(unittest.TestCase):
    """"every table boundary, including exactly 5 minutes, 1 hour, and
    4 hours" -- the real source's own required test, reproduced
    literally rather than a hand-picked subset."""

    def test_menu_well_within_recent_interaction(self):
        d = next_delay(inp(menu_minutes_ago=1))
        self.assertEqual(d.reason, Reason.RECENT_INTERACTION)
        self.assertEqual(d.delay_seconds, 2 * 60)

    def test_menu_exactly_5_minutes_is_still_recent_interaction(self):
        # "Menu opened at or after 5 minutes ago" -- inclusive of exactly 5.
        d = next_delay(inp(menu_minutes_ago=5))
        self.assertEqual(d.reason, Reason.RECENT_INTERACTION)

    def test_menu_just_over_5_minutes_is_warm(self):
        d = next_delay(inp(menu_minutes_ago=5.0001))
        self.assertEqual(d.reason, Reason.WARM)
        self.assertEqual(d.delay_seconds, 5 * 60)

    def test_menu_exactly_1_hour_is_still_warm(self):
        # "at most 1 hour ago" -- inclusive of exactly 60 minutes.
        d = next_delay(inp(menu_minutes_ago=60))
        self.assertEqual(d.reason, Reason.WARM)

    def test_menu_just_over_1_hour_is_idle(self):
        d = next_delay(inp(menu_minutes_ago=60.0001))
        self.assertEqual(d.reason, Reason.IDLE)
        self.assertEqual(d.delay_seconds, 15 * 60)

    def test_menu_just_under_4_hours_is_still_idle(self):
        d = next_delay(inp(menu_minutes_ago=239.9999))
        self.assertEqual(d.reason, Reason.IDLE)

    def test_menu_exactly_4_hours_is_long_idle(self):
        # "No menu open recorded, or last open at least 4 hours ago."
        d = next_delay(inp(menu_minutes_ago=240))
        self.assertEqual(d.reason, Reason.LONG_IDLE)
        self.assertEqual(d.delay_seconds, 30 * 60)

    def test_no_menu_history_at_all_is_long_idle(self):
        d = next_delay(inp(menu_minutes_ago=None))
        self.assertEqual(d.reason, Reason.LONG_IDLE)


class TestLowPowerWinsOverRecentInteraction(unittest.TestCase):
    def test_low_power_overrides_an_otherwise_recent_interaction(self):
        d = next_delay(inp(menu_minutes_ago=0.1, low_power=True))
        self.assertEqual(d.reason, Reason.CONSTRAINED)
        self.assertEqual(d.delay_seconds, MAX_DELAY_SECONDS)


class TestThermalState(unittest.TestCase):
    def test_serious_thermal_selects_30_minutes(self):
        d = next_delay(inp(thermal=ThermalState.SERIOUS))
        self.assertEqual(d.reason, Reason.CONSTRAINED)
        self.assertEqual(d.delay_seconds, 30 * 60)

    def test_critical_thermal_selects_30_minutes(self):
        d = next_delay(inp(thermal=ThermalState.CRITICAL))
        self.assertEqual(d.reason, Reason.CONSTRAINED)
        self.assertEqual(d.delay_seconds, 30 * 60)

    def test_nominal_thermal_does_not_force_constrained(self):
        d = next_delay(inp(menu_minutes_ago=1, thermal=ThermalState.NOMINAL))
        self.assertNotEqual(d.reason, Reason.CONSTRAINED)

    def test_fair_thermal_does_not_force_constrained(self):
        d = next_delay(inp(menu_minutes_ago=1, thermal=ThermalState.FAIR))
        self.assertNotEqual(d.reason, Reason.CONSTRAINED)


class TestFutureOrClockAdjustedTimestamps(unittest.TestCase):
    def test_a_future_menu_open_timestamp_is_treated_as_recent(self):
        future_open = RefreshInput(
            now=NOW,
            last_menu_open_at=NOW + timedelta(minutes=10),  # clock skew / future
            last_coding_activity_at=None,
            low_power_mode_enabled=False,
            thermal_state=ThermalState.NOMINAL,
        )
        d = next_delay(future_open)
        self.assertEqual(d.reason, Reason.RECENT_INTERACTION)
        self.assertGreaterEqual(d.delay_seconds, 0)


class TestCodingActivityOnlyCapsSlowerDecisions(unittest.TestCase):
    def test_recent_activity_caps_an_otherwise_long_idle_decision(self):
        d = next_delay(inp(menu_minutes_ago=None, activity_minutes_ago=1))
        self.assertEqual(d.reason, Reason.CODING_ACTIVITY)
        self.assertEqual(d.delay_seconds, 5 * 60)

    def test_recent_activity_caps_an_otherwise_idle_decision(self):
        d = next_delay(inp(menu_minutes_ago=90, activity_minutes_ago=1))
        self.assertEqual(d.reason, Reason.CODING_ACTIVITY)

    def test_recent_activity_never_slows_down_an_already_faster_warm_decision(self):
        d = next_delay(inp(menu_minutes_ago=10, activity_minutes_ago=1))
        # warm is already 5 minutes -- same speed, so the table's own
        # menu-only WARM reason wins (coding activity never "worsens",
        # and here it isn't even faster, so it simply doesn't apply).
        self.assertEqual(d.reason, Reason.WARM)

    def test_recent_activity_never_overrides_recent_interaction(self):
        d = next_delay(inp(menu_minutes_ago=1, activity_minutes_ago=1))
        self.assertEqual(d.reason, Reason.RECENT_INTERACTION)
        self.assertEqual(d.delay_seconds, 2 * 60)

    def test_recent_activity_never_overrides_a_constrained_decision(self):
        d = next_delay(
            inp(menu_minutes_ago=None, activity_minutes_ago=0.1, low_power=True)
        )
        self.assertEqual(d.reason, Reason.CONSTRAINED)
        self.assertEqual(d.delay_seconds, MAX_DELAY_SECONDS)


class TestCodingActivityThresholdIsExclusiveAtFiveMinutes(unittest.TestCase):
    def test_activity_just_under_5_minutes_caps_the_decision(self):
        d = next_delay(inp(menu_minutes_ago=None, activity_minutes_ago=4.9999))
        self.assertEqual(d.reason, Reason.CODING_ACTIVITY)

    def test_activity_exactly_5_minutes_does_not_cap_the_decision(self):
        d = next_delay(inp(menu_minutes_ago=None, activity_minutes_ago=5))
        self.assertEqual(d.reason, Reason.LONG_IDLE)

    def test_activity_just_over_5_minutes_does_not_cap_the_decision(self):
        d = next_delay(inp(menu_minutes_ago=None, activity_minutes_ago=5.0001))
        self.assertEqual(d.reason, Reason.LONG_IDLE)


class TestBounds(unittest.TestCase):
    def test_every_decision_in_this_suite_stays_within_bounds(self):
        cases = [
            inp(menu_minutes_ago=0),
            inp(menu_minutes_ago=5),
            inp(menu_minutes_ago=30),
            inp(menu_minutes_ago=90),
            inp(menu_minutes_ago=300),
            inp(menu_minutes_ago=None),
            inp(menu_minutes_ago=None, activity_minutes_ago=1),
            inp(low_power=True),
            inp(thermal=ThermalState.CRITICAL),
        ]
        for case in cases:
            d = next_delay(case)
            self.assertGreaterEqual(d.delay_seconds, MIN_DELAY_SECONDS)
            self.assertLessEqual(d.delay_seconds, MAX_DELAY_SECONDS)

    def test_bounds_constants_match_the_real_sources_own_contract(self):
        self.assertEqual(MIN_DELAY_SECONDS, 2 * 60)
        self.assertEqual(MAX_DELAY_SECONDS, 30 * 60)


if __name__ == "__main__":
    unittest.main(verbosity=2)
