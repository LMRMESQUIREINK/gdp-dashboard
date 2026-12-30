import unittest

from breakdown_reconciler import (
    weighted_average,
    reconcile,
    check_claimed_multiple,
    unit_economics_total,
    check_headline_against_worked_total,
)


# Real sample sizes from "The Great AI Re-Architecture"'s own Methodology
# section: Americas (US 600 + Canada 100 + Brazil 100 = 800), EMEA
# (S. Africa 100 + Spain 100 + UK 200 = 400), APAC (Singapore 100 + India 100
# + Japan 100 = 300). Total n=1500, matching the report's own stated total.
REAL_WEIGHTS = {"AMER": 800, "EMEA": 400, "APAC": 300}


class TestRealReportFiguresReconcileCleanly(unittest.TestCase):
    """The report's own two headline figures that ARE stated directly in its
    body text reconstruct almost exactly from its own regional breakdown."""

    def test_overhaul_needed_72_percent(self):
        values = {"AMER": 70, "EMEA": 81, "APAC": 68}
        result = reconcile(values, REAL_WEIGHTS, stated_headline=72)
        self.assertAlmostEqual(result.computed, 72.53, places=2)
        self.assertTrue(result.matches)

    def test_six_plus_projects_canceled_55_percent(self):
        values = {"AMER": 54, "EMEA": 60, "APAC": 50}
        result = reconcile(values, REAL_WEIGHTS, stated_headline=55)
        self.assertAlmostEqual(result.computed, 54.8, places=1)
        self.assertTrue(result.matches)


class TestRealFinding_UnstatedGovernanceFigure(unittest.TestCase):
    """The round's central finding: recomputing the weighted average of the
    report's own regional "agree" breakdown for data-governance complexity
    (AMER 81%, EMEA 65%, APAC 61%) gives 72.7% -- matching a "73%" figure
    independent press (Campus Technology) reported for this same question,
    even though the report's own body text never states that rolled-up
    number directly. It only states a narrower "29% strongly agree" figure
    for the same question, which is NOT the same metric and correctly fails
    to reconcile against the regional "agree" breakdown."""

    def setUp(self):
        self.values = {"AMER": 81, "EMEA": 65, "APAC": 61}

    def test_recomputed_figure_matches_the_press_reported_73_percent(self):
        result = reconcile(self.values, REAL_WEIGHTS, stated_headline=73)
        self.assertAlmostEqual(result.computed, 72.73, places=2)
        self.assertTrue(result.matches)

    def test_recomputed_figure_does_not_match_the_reports_own_stated_29_percent(self):
        # Correctly fails: "29% strongly agree" is a different, narrower
        # question than "% who agree" -- this is not a reconciliation bug,
        # it's proof the tool can tell these apart rather than forcing a
        # match against the wrong headline.
        result = reconcile(self.values, REAL_WEIGHTS, stated_headline=29)
        self.assertFalse(result.matches)
        self.assertGreater(abs(result.delta), 40)

    def test_with_no_stated_headline_just_reports_the_computed_value(self):
        result = reconcile(self.values, REAL_WEIGHTS)
        self.assertAlmostEqual(result.computed, 72.73, places=2)
        self.assertIsNone(result.stated)
        self.assertIsNone(result.delta)
        self.assertIsNone(result.matches)


class TestRealFinding_ClaimedMultiple(unittest.TestCase):
    """"7 Elements of a Winning Enterprise Data Strategy" (2022) claims
    hybrid/multi-cloud adoption is "set to triple (from 12% to 36%)" --
    a self-contained before/after/multiplier claim, checked directly."""

    def test_the_real_triple_claim_checks_out_exactly(self):
        result = check_claimed_multiple(before=12, after=36, claimed_multiple=3.0)
        self.assertEqual(result.computed_multiple, 3.0)
        self.assertTrue(result.matches)


class TestRealFinding_HeadlineVsWorkedRevenue(unittest.TestCase):
    """"5 Boring B2B, Dev & E-Commerce Micro-SaaS Utilities Clearing
    $10K/Month" (Medium, bruteforceartist) states a dollar figure in each of
    its five opportunity titles, then works out a DIFFERENT total a few
    lines later in its own "Business Model & Revenue Math" section. All
    five titles overstate their own worked math, by five different ratios
    -- not a constant multiplier, and never reconciled or explained
    anywhere in the piece. Every worked total below is itself recomputed
    from the article's own stated unit count and price first, not taken
    from the article's own prose number, so this is two independent checks
    stacked: does count x price match the article's stated MRR, and does
    the title's figure match that."""

    def test_opportunity_1_supplier_price_hike_radar(self):
        # "Just 165 merchants on a $62 blended ARPU clears $10,230 MRR" vs.
        # the title's "($26,400/mo Model)".
        worked = unit_economics_total(165, 62)
        self.assertEqual(worked, 10230)
        result = check_headline_against_worked_total(26400, worked)
        self.assertFalse(result.matches)
        self.assertEqual(result.direction, "claim_exceeds_worked")
        self.assertAlmostEqual(result.ratio, 2.581, places=3)

    def test_opportunity_2_worker_memory_leak_watchdog(self):
        # "Reaching 260 builders and studios on a $39 blended average
        # generates $10,140 MRR" vs. the title's "($19,800/mo Model)".
        worked = unit_economics_total(260, 39)
        self.assertEqual(worked, 10140)
        result = check_headline_against_worked_total(19800, worked)
        self.assertFalse(result.matches)
        self.assertEqual(result.direction, "claim_exceeds_worked")
        self.assertAlmostEqual(result.ratio, 1.9527, places=4)

    def test_opportunity_3_chrome_deal_room_side_panel(self):
        # "Reaching 425 active closers clears $10,200 MRR" vs. the title's
        # "($18,200/mo Model)".
        worked = unit_economics_total(425, 24)
        self.assertEqual(worked, 10200)
        result = check_headline_against_worked_total(18200, worked)
        self.assertFalse(result.matches)
        self.assertEqual(result.direction, "claim_exceeds_worked")
        self.assertAlmostEqual(result.ratio, 1.7843, places=4)

    def test_opportunity_4_churn_risk_renewal_rescue_bridge(self):
        # "Serving 165 startups on a $62 blended ARPU generates $10,230
        # MRR" vs. the title's "($23,600/mo Model)" -- the same 165-count,
        # $62-ARPU, $10,230-MRR figures as opportunity 1, for a completely
        # different product, a second real oddity worth naming alongside
        # the title mismatch itself.
        worked = unit_economics_total(165, 62)
        self.assertEqual(worked, 10230)
        self.assertEqual(worked, unit_economics_total(165, 62))  # same as opp. 1
        result = check_headline_against_worked_total(23600, worked)
        self.assertFalse(result.matches)
        self.assertEqual(result.direction, "claim_exceeds_worked")
        self.assertAlmostEqual(result.ratio, 2.3069, places=4)

    def test_opportunity_5_offline_audio_to_markdown_studio(self):
        # "Selling 350 licenses/subscriptions a month clears $10,150/month"
        # vs. the title's "($11,500/mo Model)" -- the smallest ratio of the
        # five (1.13x), and the only one where the worked total's own
        # implied per-unit figure ($10,150 / 350 = $29) doesn't match
        # either stated price ($24 one-time or $49/year Pro) -- flagged as
        # the loosest-connected of the five, not assumed exact.
        implied_price = 10150 / 350
        self.assertAlmostEqual(implied_price, 29.0, places=1)
        result = check_headline_against_worked_total(11500, 10150)
        self.assertFalse(result.matches)
        self.assertEqual(result.direction, "claim_exceeds_worked")
        self.assertAlmostEqual(result.ratio, 1.1330, places=4)

    def test_all_five_mismatches_run_the_same_direction(self):
        # Every one of the five titles OVERSTATES its own worked math --
        # never understates -- which is itself worth asserting directly
        # rather than leaving as five separate pass/fail checks.
        items = [(26400, 10230), (19800, 10140), (18200, 10200), (23600, 10230), (11500, 10150)]
        for claimed, worked in items:
            result = check_headline_against_worked_total(claimed, worked)
            self.assertEqual(result.direction, "claim_exceeds_worked")


class TestDiscrimination(unittest.TestCase):
    def test_claimed_multiple_within_tolerance_matches(self):
        result = check_claimed_multiple(before=10, after=19, claimed_multiple=2.0, tolerance=0.1)
        self.assertAlmostEqual(result.computed_multiple, 1.9)
        self.assertTrue(result.matches)

    def test_claimed_multiple_outside_tolerance_does_not_match(self):
        result = check_claimed_multiple(before=10, after=15, claimed_multiple=2.0, tolerance=0.1)
        self.assertAlmostEqual(result.computed_multiple, 1.5)
        self.assertFalse(result.matches)

    def test_claimed_multiple_rejects_zero_before(self):
        with self.assertRaises(ValueError):
            check_claimed_multiple(before=0, after=10, claimed_multiple=2.0)

    def test_exact_match_at_zero_tolerance(self):
        values = {"A": 50, "B": 50}
        weights = {"A": 1, "B": 1}
        result = reconcile(values, weights, stated_headline=50, tolerance=0)
        self.assertEqual(result.computed, 50)
        self.assertTrue(result.matches)

    def test_mismatch_is_reported_not_hidden(self):
        values = {"A": 10, "B": 90}
        weights = {"A": 1, "B": 1}
        result = reconcile(values, weights, stated_headline=10, tolerance=1)
        self.assertAlmostEqual(result.computed, 50.0)
        self.assertFalse(result.matches)
        self.assertAlmostEqual(result.delta, 40.0)

    def test_mismatched_keys_raise(self):
        with self.assertRaises(ValueError):
            weighted_average({"A": 1}, {"B": 1})

    def test_zero_total_weight_raises(self):
        with self.assertRaises(ValueError):
            weighted_average({"A": 1}, {"A": 0})

    def test_headline_matches_worked_total_within_tolerance(self):
        result = check_headline_against_worked_total(10230, 10000, tolerance=0.05)
        self.assertTrue(result.matches)
        self.assertEqual(result.direction, "matches")

    def test_headline_below_worked_total_is_a_different_direction(self):
        # The "5 Boring B2B" round only ever found overstatement; this
        # proves the function can tell the opposite direction apart too.
        result = check_headline_against_worked_total(5000, 10000)
        self.assertFalse(result.matches)
        self.assertEqual(result.direction, "claim_below_worked")
        self.assertAlmostEqual(result.ratio, 0.5)

    def test_headline_against_worked_total_rejects_zero_worked_total(self):
        with self.assertRaises(ValueError):
            check_headline_against_worked_total(100, 0)

    def test_unit_economics_total_is_a_plain_multiplication(self):
        self.assertEqual(unit_economics_total(165, 62), 10230)
        self.assertEqual(unit_economics_total(0, 62), 0)


if __name__ == "__main__":
    unittest.main()
