"""Tests for negative_test_coverage.py, run against the real, unmodified
Kestrel fixtures copied from github.com/cloudbadal007/ground-ontology-method
(fixtures/kestrel_shapes.ttl, kestrel_ontology.ttl, kestrel_rule_catalogue.csv)."""

import sys
import unittest
from pathlib import Path

from rdflib import RDF, XSD, Graph, Literal, Namespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from negative_test_coverage import (  # noqa: E402
    CatalogueRule,
    Fixture,
    check_catalogue_against_shapes,
    check_coverage,
    extract_named_rules,
    load_catalogue_csv,
    run_fixture,
)

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"

KC = Namespace("https://example.org/kestrel#")
ID = Namespace("https://example.org/kestrel/id/")

RULE01_MSG = "The policy was not in force on the service date."
RULE03_MSG = "The amount is above the auto-approve limit of 1,000."


def load_real_shapes() -> Graph:
    return Graph().parse(FIXTURES_DIR / "kestrel_shapes.ttl")


def load_real_ontology() -> Graph:
    return Graph().parse(FIXTURES_DIR / "kestrel_ontology.ttl")


def _claim_graph(claim_id, policy_id, member_id, start, end, svc, amt):
    g = Graph()
    c, p, m = ID[claim_id], ID[policy_id], ID[member_id]
    g.add((m, RDF.type, KC.Member))
    g.add((p, RDF.type, KC.Policy))
    g.add((p, KC.holder, m))
    g.add((p, KC.startDate, Literal(start, datatype=XSD.date)))
    g.add((p, KC.endDate, Literal(end, datatype=XSD.date)))
    g.add((c, RDF.type, KC.Claim))
    g.add((c, KC.underPolicy, p))
    g.add((c, KC.serviceDate, Literal(svc, datatype=XSD.date)))
    g.add((c, KC.amount, Literal(f"{amt:.2f}", datatype=XSD.decimal)))
    return g, c


class TestExtractNamedRules(unittest.TestCase):
    def test_both_real_rules_extracted_with_correct_severity(self):
        rules = dict(extract_named_rules(load_real_shapes()))
        self.assertEqual(rules[RULE01_MSG], "Violation")
        self.assertEqual(rules[RULE03_MSG], "Warning")
        self.assertEqual(len(rules), 2)


class TestRunFixtureAgainstRealShapes(unittest.TestCase):
    def setUp(self):
        self.shapes = load_real_shapes()
        self.ontology = load_real_ontology()

    def test_claim_outside_policy_window_trips_rule01(self):
        g, c = _claim_graph("c1", "p1", "m1", "2025-01-01", "2026-12-31", "2027-06-01", 300.00)
        fired = run_fixture(Fixture("x", g, c, RULE01_MSG, True), self.shapes, self.ontology)
        self.assertIn(RULE01_MSG, fired)

    def test_claim_inside_policy_window_does_not_trip_rule01(self):
        g, c = _claim_graph("c2", "p2", "m2", "2025-01-01", "2026-12-31", "2026-06-01", 300.00)
        fired = run_fixture(Fixture("x", g, c, RULE01_MSG, False), self.shapes, self.ontology)
        self.assertNotIn(RULE01_MSG, fired)

    def test_claim_over_limit_trips_rule03(self):
        g, c = _claim_graph("c3", "p3", "m3", "2025-01-01", "2026-12-31", "2026-06-01", 5000.00)
        fired = run_fixture(Fixture("x", g, c, RULE03_MSG, True), self.shapes, self.ontology)
        self.assertIn(RULE03_MSG, fired)

    def test_claim_under_limit_does_not_trip_rule03(self):
        g, c = _claim_graph("c4", "p4", "m4", "2025-01-01", "2026-12-31", "2026-06-01", 300.00)
        fired = run_fixture(Fixture("x", g, c, RULE03_MSG, False), self.shapes, self.ontology)
        self.assertNotIn(RULE03_MSG, fired)


class TestCheckCoverage(unittest.TestCase):
    def setUp(self):
        self.shapes = load_real_shapes()
        self.ontology = load_real_ontology()

    def _both_rules_proven_fixtures(self):
        f1, c1 = _claim_graph("fx01f", "fxp1", "fxm1", "2025-01-01", "2026-12-31", "2027-01-15", 300.00)
        f2, c2 = _claim_graph("fx01p", "fxp2", "fxm2", "2025-01-01", "2026-12-31", "2026-06-01", 300.00)
        f3, c3 = _claim_graph("fx03f", "fxp3", "fxm3", "2025-01-01", "2026-12-31", "2026-06-01", 5000.00)
        f4, c4 = _claim_graph("fx03p", "fxp4", "fxm4", "2025-01-01", "2026-12-31", "2026-06-01", 300.00)
        return [
            Fixture("fx01f", f1, c1, RULE01_MSG, True),
            Fixture("fx01p", f2, c2, RULE01_MSG, False),
            Fixture("fx03f", f3, c3, RULE03_MSG, True),
            Fixture("fx03p", f4, c4, RULE03_MSG, False),
        ]

    def test_both_real_rules_fully_proven_with_matching_fixtures(self):
        results = check_coverage(self.shapes, self.ontology, self._both_rules_proven_fixtures())
        self.assertEqual(len(results), 2)
        for rc in results:
            self.assertTrue(rc.proven, f"{rc.message!r} should be proven")
            self.assertEqual(rc.false_negatives, [])
            self.assertEqual(rc.false_positives, [])

    def test_rule_with_zero_fixtures_is_not_proven(self):
        results = check_coverage(self.shapes, self.ontology, [])
        self.assertEqual(len(results), 2)
        for rc in results:
            self.assertFalse(rc.proven)
            self.assertEqual(rc.must_fail_fixtures, [])

    def test_rule_with_only_a_must_pass_fixture_is_not_proven(self):
        g, c = _claim_graph("onlypass", "op", "om", "2025-01-01", "2026-12-31", "2026-06-01", 300.00)
        results = check_coverage(
            self.shapes, self.ontology, [Fixture("onlypass", g, c, RULE03_MSG, False)]
        )
        rule03 = next(r for r in results if r.message == RULE03_MSG)
        self.assertFalse(rule03.proven, "a must-pass case alone does not prove a rule")
        self.assertEqual(rule03.must_fail_fixtures, [])
        self.assertEqual(rule03.must_pass_fixtures, ["onlypass"])

    def test_false_negative_detected_when_claimed_must_fail_case_does_not_fire(self):
        # A claim well under the limit, wrongly labeled as a must-fail case for RULE-03.
        g, c = _claim_graph("wrong", "wp", "wm", "2025-01-01", "2026-12-31", "2026-06-01", 50.00)
        results = check_coverage(
            self.shapes, self.ontology, [Fixture("wrong", g, c, RULE03_MSG, True)]
        )
        rule03 = next(r for r in results if r.message == RULE03_MSG)
        self.assertFalse(rule03.proven)
        self.assertEqual(rule03.false_negatives, ["wrong"])
        self.assertEqual(rule03.must_fail_fixtures, [])

    def test_false_positive_detected_when_claimed_must_pass_case_fires_anyway(self):
        # A claim over the limit, wrongly labeled as a clean must-pass case for RULE-03.
        g, c = _claim_graph("sneaky", "sp", "sm", "2025-01-01", "2026-12-31", "2026-06-01", 5000.00)
        results = check_coverage(
            self.shapes, self.ontology, [Fixture("sneaky", g, c, RULE03_MSG, False)]
        )
        rule03 = next(r for r in results if r.message == RULE03_MSG)
        self.assertFalse(rule03.proven)
        self.assertEqual(rule03.false_positives, ["sneaky"])
        self.assertEqual(rule03.must_pass_fixtures, [])

    def test_fixture_naming_unknown_rule_message_raises(self):
        g, c = _claim_graph("bad", "bp", "bm", "2025-01-01", "2026-12-31", "2026-06-01", 300.00)
        with self.assertRaises(ValueError):
            check_coverage(
                self.shapes, self.ontology, [Fixture("bad", g, c, "not a real rule message", True)]
            )


class TestCatalogueAgainstShapes(unittest.TestCase):
    """Reproduces the round's own central finding against the real,
    unmodified rule-catalogue.csv and shapes.ttl."""

    def setUp(self):
        self.shapes = load_real_shapes()
        self.rows = load_catalogue_csv(FIXTURES_DIR / "kestrel_rule_catalogue.csv")

    def test_six_rules_loaded_from_real_catalogue(self):
        self.assertEqual(len(self.rows), 6)
        self.assertEqual([r.rule_id for r in self.rows], [f"RULE-0{i}" for i in range(1, 7)])

    def test_rule01_and_rule03_are_implemented(self):
        results = {r.rule_id: r for r in check_catalogue_against_shapes(self.rows, self.shapes)}
        self.assertTrue(results["RULE-01"].implemented)
        self.assertTrue(results["RULE-03"].implemented)

    def test_rule02_04_05_06_are_not_implemented(self):
        results = {r.rule_id: r for r in check_catalogue_against_shapes(self.rows, self.shapes)}
        for rule_id in ("RULE-02", "RULE-04", "RULE-05", "RULE-06"):
            self.assertFalse(results[rule_id].implemented, f"{rule_id} should show as not implemented")

    def test_rule06_status_is_agreed_with_no_recorded_reason(self):
        """The specific finding this round surfaced: RULE-06's status is
        the same bare "Agreed" word used for the two rules that ARE
        implemented (RULE-01, RULE-03) -- with no inline caveat at all,
        unlike RULE-02 ("needs plan-version data"), RULE-04 ("no owner
        for provider data yet") or RULE-05 ("added in G")."""
        rule06 = next(r for r in self.rows if r.rule_id == "RULE-06")
        self.assertEqual(rule06.status, "Agreed")
        results = {r.rule_id: r for r in check_catalogue_against_shapes(self.rows, self.shapes)}
        self.assertFalse(results["RULE-06"].implemented)

    def test_comma_formatting_difference_does_not_cause_a_false_mismatch(self):
        """RULE-03's catalogue message has no comma in '1000'; the real
        shapes.ttl message spells it '1,000.' -- read the line, never
        the raw match: confirms the normalizer treats these the same."""
        rule03 = next(r for r in self.rows if r.rule_id == "RULE-03")
        self.assertNotIn(",", rule03.message)
        self.assertIn(",", "The amount is above the auto-approve limit of 1,000.")
        results = {r.rule_id: r for r in check_catalogue_against_shapes(self.rows, self.shapes)}
        self.assertTrue(results["RULE-03"].implemented)

    def test_unimplemented_catalogue_rule_discrimination(self):
        """A planted counterexample: a fabricated catalogue naming a rule
        that genuinely IS implemented must report implemented=True, not
        always False -- proving this is a real check, not a constant."""
        rows = [CatalogueRule(rule_id="RULE-99", message=RULE01_MSG, status="Agreed")]
        results = check_catalogue_against_shapes(rows, self.shapes)
        self.assertTrue(results[0].implemented)


if __name__ == "__main__":
    unittest.main()
