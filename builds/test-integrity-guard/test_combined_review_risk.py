import unittest

from independent_verification_check import IndependenceVerdict
from combined_review_risk import CombinedRiskVerdict, assess_combined_risk


class TestAssessCombinedRisk(unittest.TestCase):
    def test_no_signals_at_all(self):
        verdict = assess_combined_risk(
            implementation_changed=False,
            test_softened=False,
            independence_verdict=IndependenceVerdict.GENUINELY_INDEPENDENT,
        )
        self.assertEqual(verdict, CombinedRiskVerdict.NO_RISK_SIGNALS)

    def test_same_session_risk_with_independent_review_is_mitigated(self):
        verdict = assess_combined_risk(
            implementation_changed=True,
            test_softened=True,
            independence_verdict=IndependenceVerdict.GENUINELY_INDEPENDENT,
        )
        self.assertEqual(verdict, CombinedRiskVerdict.INDEPENDENT_REVIEW_MITIGATES)

    def test_same_session_risk_with_non_independent_review_is_unmitigated(self):
        verdict = assess_combined_risk(
            implementation_changed=True,
            test_softened=True,
            independence_verdict=IndependenceVerdict.NO_INDEPENDENT_EXECUTION,
        )
        self.assertEqual(verdict, CombinedRiskVerdict.UNMITIGATED_HIGH_RISK)

    def test_same_session_risk_with_duplicate_check_review_is_unmitigated(self):
        # A reviewer re-running the exact same check the implementer ran
        # is, per independent_verification_check's own design, NOT
        # independent -- so this must resolve the same way as
        # NO_INDEPENDENT_EXECUTION, not as a lesser risk.
        verdict = assess_combined_risk(
            implementation_changed=True,
            test_softened=True,
            independence_verdict=IndependenceVerdict.DUPLICATE_CHECK_NOT_INDEPENDENT,
        )
        self.assertEqual(verdict, CombinedRiskVerdict.UNMITIGATED_HIGH_RISK)

    def test_no_implementation_risk_but_review_still_not_independent(self):
        # Implementation didn't change (or tests weren't softened), but
        # the review process itself is still a real, flaggable gap.
        verdict = assess_combined_risk(
            implementation_changed=False,
            test_softened=False,
            independence_verdict=IndependenceVerdict.NO_INDEPENDENT_EXECUTION,
        )
        self.assertEqual(verdict, CombinedRiskVerdict.REVIEW_GAP_NO_IMPLEMENTATION_RISK)

    def test_implementation_changed_alone_with_no_softening_and_independent_review_is_clear(self):
        # Routine case the article itself names as fine on its own: a
        # legitimate implementation change with no test softening at all,
        # reviewed independently.
        verdict = assess_combined_risk(
            implementation_changed=True,
            test_softened=False,
            independence_verdict=IndependenceVerdict.GENUINELY_INDEPENDENT,
        )
        self.assertEqual(verdict, CombinedRiskVerdict.NO_RISK_SIGNALS)

    def test_test_softened_alone_without_implementation_change_is_not_same_session_risk(self):
        # same_session_risk requires BOTH halves -- a standalone test
        # update (e.g. a legitimate rewrite) with no implementation
        # change isn't "same_session_risk" by test_integrity_guard's own
        # definition, so with an independent review this stays clear.
        verdict = assess_combined_risk(
            implementation_changed=False,
            test_softened=True,
            independence_verdict=IndependenceVerdict.GENUINELY_INDEPENDENT,
        )
        self.assertEqual(verdict, CombinedRiskVerdict.NO_RISK_SIGNALS)


if __name__ == "__main__":
    unittest.main()
