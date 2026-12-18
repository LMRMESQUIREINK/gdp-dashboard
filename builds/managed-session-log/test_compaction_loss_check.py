import unittest

from compaction_loss_check import (
    CompactionLossReport,
    FailedAttempt,
    check_compaction_preserves_failure_reasons,
)

# The article's own worked example, reproduced verbatim (section 6):
# three real attempts to fix a database migration, each failing for a
# different, stated reason.
MIGRATION_ATTEMPTS = [
    FailedAttempt(
        action="Changed the column type.",
        reason="Failed because existing records contain incompatible values.",
    ),
    FailedAttempt(
        action="Added a default value.",
        reason="Failed because the migration runs before the required column is available.",
    ),
    FailedAttempt(
        action="Modified the migration order.",
        reason="Failed because another migration depends on the original schema.",
    ),
]

# The article's own named BAD compaction -- drops every reason.
BAD_COMPACTION = "Database migration is failing."

# The article's own named GOOD compaction -- preserves every reason.
GOOD_COMPACTION = """Attempt 1:
Changed the column type. Failed because existing records
contain incompatible values.

Attempt 2:
Added a default value. Failed because the migration runs
before the required column is available.

Attempt 3:
Modified the migration order. Failed because another
migration depends on the original schema.

Current conclusion:
Investigate migration dependencies before attempting
another schema change."""


class TestValidation(unittest.TestCase):
    def test_rejects_zero_overlap_fraction(self):
        with self.assertRaises(ValueError):
            check_compaction_preserves_failure_reasons(MIGRATION_ATTEMPTS, GOOD_COMPACTION, 0.0)

    def test_rejects_overlap_fraction_above_one(self):
        with self.assertRaises(ValueError):
            check_compaction_preserves_failure_reasons(MIGRATION_ATTEMPTS, GOOD_COMPACTION, 1.1)

    def test_rejects_negative_overlap_fraction(self):
        with self.assertRaises(ValueError):
            check_compaction_preserves_failure_reasons(MIGRATION_ATTEMPTS, GOOD_COMPACTION, -0.1)


class TestArticlesOwnWorkedExample(unittest.TestCase):
    """The central discrimination proof: the article's own two named
    compactions of the same three failed attempts must land on opposite
    verdicts."""

    def test_bad_compaction_loses_every_reason(self):
        report = check_compaction_preserves_failure_reasons(MIGRATION_ATTEMPTS, BAD_COMPACTION)
        self.assertIsInstance(report, CompactionLossReport)
        self.assertTrue(report.is_lossy)
        self.assertEqual(len(report.findings), 3)
        flagged_actions = {f.attempt.action for f in report.findings}
        self.assertEqual(
            flagged_actions,
            {a.action for a in MIGRATION_ATTEMPTS},
        )

    def test_good_compaction_preserves_every_reason(self):
        report = check_compaction_preserves_failure_reasons(MIGRATION_ATTEMPTS, GOOD_COMPACTION)
        self.assertFalse(report.is_lossy)
        self.assertEqual(len(report.findings), 0)


class TestPartialLoss(unittest.TestCase):
    """Not every real compaction is all-or-nothing -- a compaction that
    keeps two of three reasons and drops the third must flag exactly
    the dropped one, not all three and not none."""

    def test_flags_only_the_one_dropped_reason(self):
        partial = """Attempt 1:
Changed the column type. Failed because existing records
contain incompatible values.

Attempt 2:
Added a default value. Failed because the migration runs
before the required column is available.

Attempt 3:
Modified the migration order."""  # the third reason is dropped here on purpose

        report = check_compaction_preserves_failure_reasons(MIGRATION_ATTEMPTS, partial)
        self.assertEqual(len(report.findings), 1)
        self.assertEqual(report.findings[0].attempt.action, "Modified the migration order.")


class TestParaphraseIsNotAutomaticallyFlagged(unittest.TestCase):
    """A true-negative check: a reworded-but-substantively-identical
    reason should still count as preserved, since this is a lexical
    overlap check, not an exact-phrase match -- the same discipline
    this project's other lexical-grounding checks already apply."""

    def test_reworded_reason_with_most_significant_words_shared_is_not_flagged(self):
        attempts = [
            FailedAttempt(
                action="Tried approach X.",
                reason="Failed because existing records contain incompatible values.",
            )
        ]
        reworded_compaction = (
            "Approach X was ruled out: existing records contain values "
            "incompatible with the new column type."
        )
        report = check_compaction_preserves_failure_reasons(attempts, reworded_compaction)
        self.assertFalse(report.is_lossy)


class TestEmptyOrBareReasonIsSkippedNotFlagged(unittest.TestCase):
    def test_a_reason_with_no_significant_words_is_never_flagged(self):
        attempts = [FailedAttempt(action="Tried something.", reason="It did not.")]
        report = check_compaction_preserves_failure_reasons(attempts, "Totally unrelated text.")
        self.assertEqual(len(report.findings), 0)


if __name__ == "__main__":
    unittest.main()
