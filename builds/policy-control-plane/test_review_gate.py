"""Tests for policy/review_gate.py -- the real wiring of
independent_verification_check.py's mechanism into this build's actual
write-tier governance flow, not just a standalone classifier."""
from __future__ import annotations

import unittest

from policy.combined_review_risk import CombinedRiskVerdict
from policy.review_gate import (
    CodeChangeReview,
    ReviewRiskTooHigh,
    assess_code_change_review,
    guard_code_change_write,
)
from policy.write_tiers import RiskTier, TierRule, WriteStager

BEFORE_TEST_SRC = """
def test_pagination():
    assert compute_total(items) == 42
    assert len(page_results) == 10
"""

AFTER_TEST_SRC_SOFTENED = """
def test_pagination():
    assert True
    assert len(page_results) == 10
"""

AFTER_TEST_SRC_UNCHANGED = """
def test_pagination():
    assert compute_total(items) == 42
    assert len(page_results) == 10
"""

SIMPLE_RULES = [TierRule(tier=RiskTier.CONFIRM, condition=None)]


class TestAssessCodeChangeReview(unittest.TestCase):
    def test_softened_tests_plus_same_session_rubber_stamp_review_is_unmitigated(self):
        review = CodeChangeReview(
            before_test_src=BEFORE_TEST_SRC,
            after_test_src=AFTER_TEST_SRC_SOFTENED,
            implementer_commands=["pytest tests/test_pagination.py"],
            reviewer_commands=["git diff HEAD~1 -- tests/test_pagination.py", "echo 'looks fine'"],
        )
        verdict, reason = assess_code_change_review(review)
        self.assertEqual(verdict, CombinedRiskVerdict.UNMITIGATED_HIGH_RISK)
        self.assertIn("test_softened=True", reason)
        self.assertIn("no_independent_execution", reason)

    def test_softened_tests_but_independent_reviewer_check_is_mitigated(self):
        review = CodeChangeReview(
            before_test_src=BEFORE_TEST_SRC,
            after_test_src=AFTER_TEST_SRC_SOFTENED,
            implementer_commands=["pytest tests/test_pagination.py"],
            reviewer_commands=["pytest tests/qa/test_pagination_contract.py"],
        )
        verdict, _ = assess_code_change_review(review)
        self.assertEqual(verdict, CombinedRiskVerdict.INDEPENDENT_REVIEW_MITIGATES)

    def test_unchanged_tests_with_independent_review_is_clear(self):
        review = CodeChangeReview(
            before_test_src=BEFORE_TEST_SRC,
            after_test_src=AFTER_TEST_SRC_UNCHANGED,
            implementer_commands=["pytest tests/test_pagination.py"],
            reviewer_commands=["mypy src/pagination.py"],
        )
        verdict, _ = assess_code_change_review(review)
        self.assertEqual(verdict, CombinedRiskVerdict.NO_RISK_SIGNALS)

    def test_unchanged_tests_but_review_still_not_independent_is_flagged_lower_severity(self):
        review = CodeChangeReview(
            before_test_src=BEFORE_TEST_SRC,
            after_test_src=AFTER_TEST_SRC_UNCHANGED,
            implementer_commands=["pytest tests/test_pagination.py"],
            reviewer_commands=["pytest tests/test_pagination.py"],  # duplicate, same file
        )
        verdict, _ = assess_code_change_review(review)
        self.assertEqual(verdict, CombinedRiskVerdict.REVIEW_GAP_NO_IMPLEMENTATION_RISK)


class TestGuardCodeChangeWrite(unittest.TestCase):
    def setUp(self):
        self.stager = WriteStager()

    def test_unmitigated_high_risk_is_refused_before_reaching_guard_write(self):
        review = CodeChangeReview(
            before_test_src=BEFORE_TEST_SRC,
            after_test_src=AFTER_TEST_SRC_SOFTENED,
            implementer_commands=["pytest tests/test_pagination.py"],
            reviewer_commands=["git diff HEAD~1"],
        )
        with self.assertRaises(ReviewRiskTooHigh) as ctx:
            guard_code_change_write(
                stager=self.stager, rules=SIMPLE_RULES, operation="merge_change",
                payload={"pr": 42}, actor="implementer-agent", review=review,
            )
        self.assertEqual(ctx.exception.verdict, CombinedRiskVerdict.UNMITIGATED_HIGH_RISK)
        # Confirm the refusal happened BEFORE any write was ever staged --
        # the whole point of gating before guard_write(), not after.
        self.assertEqual(len(self.stager._writes), 0)

    def test_mitigated_or_clear_review_proceeds_to_the_real_write_tier_flow(self):
        review = CodeChangeReview(
            before_test_src=BEFORE_TEST_SRC,
            after_test_src=AFTER_TEST_SRC_UNCHANGED,
            implementer_commands=["pytest tests/test_pagination.py"],
            reviewer_commands=["mypy src/pagination.py"],
        )
        result = guard_code_change_write(
            stager=self.stager, rules=SIMPLE_RULES, operation="merge_change",
            payload={"pr": 42}, actor="implementer-agent", review=review,
        )
        self.assertEqual(result["status"], "staged")
        self.assertEqual(result["tier"], RiskTier.CONFIRM.value)
        self.assertEqual(result["review_risk"], CombinedRiskVerdict.NO_RISK_SIGNALS.value)
        # The write really was staged -- this is the actual write_tiers.py
        # flow, not a bypassed/faked result.
        self.assertEqual(len(self.stager._writes), 1)

    def test_independent_review_mitigates_still_proceeds_despite_test_softening(self):
        # A mitigated risk is still real review coverage, not a free pass
        # -- it proceeds to the normal tier flow with the risk recorded,
        # rather than being silently treated as fully clean.
        review = CodeChangeReview(
            before_test_src=BEFORE_TEST_SRC,
            after_test_src=AFTER_TEST_SRC_SOFTENED,
            implementer_commands=["pytest tests/test_pagination.py"],
            reviewer_commands=["pytest tests/qa/test_pagination_contract.py"],
        )
        result = guard_code_change_write(
            stager=self.stager, rules=SIMPLE_RULES, operation="merge_change",
            payload={"pr": 7}, actor="implementer-agent", review=review,
        )
        self.assertEqual(result["status"], "staged")
        self.assertEqual(result["review_risk"], CombinedRiskVerdict.INDEPENDENT_REVIEW_MITIGATES.value)


if __name__ == "__main__":
    unittest.main()
