import unittest

from independent_verification_check import (
    EvidenceKind,
    VerificationRecord,
    IndependenceVerdict,
    check_independent_verification,
)
from evidence_collector import classify_command, collect_evidence_from_commands


class TestClassifyCommand(unittest.TestCase):
    def test_bare_pytest_invocation(self):
        item = classify_command("pytest tests/test_orders.py -v")
        self.assertEqual(item.kind, EvidenceKind.EXECUTED_CHECK)
        self.assertEqual(item.tool, "pytest")
        self.assertEqual(item.target, "tests/test_orders.py")

    def test_python_module_form_pytest(self):
        item = classify_command("python3 -m pytest tests/test_orders.py")
        self.assertEqual(item.kind, EvidenceKind.EXECUTED_CHECK)
        self.assertEqual(item.tool, "pytest")
        self.assertEqual(item.target, "tests/test_orders.py")

    def test_mypy_invocation(self):
        item = classify_command("mypy src/orders.py")
        self.assertEqual(item.kind, EvidenceKind.EXECUTED_CHECK)
        self.assertEqual(item.tool, "mypy")
        self.assertEqual(item.target, "src/orders.py")

    def test_ruff_check_invocation(self):
        item = classify_command("ruff check src/orders.py")
        self.assertEqual(item.kind, EvidenceKind.EXECUTED_CHECK)
        self.assertEqual(item.tool, "ruff")
        self.assertEqual(item.target, "src/orders.py")

    def test_bandit_with_recursive_flag(self):
        item = classify_command("bandit -r src/")
        self.assertEqual(item.kind, EvidenceKind.EXECUTED_CHECK)
        self.assertEqual(item.tool, "bandit")
        self.assertEqual(item.target, "src/")

    def test_pytest_with_no_target_is_whole_suite(self):
        item = classify_command("pytest -v")
        self.assertEqual(item.kind, EvidenceKind.EXECUTED_CHECK)
        self.assertEqual(item.tool, "pytest")
        self.assertIsNone(item.target)

    def test_git_diff_is_artifact_read_not_executed_check(self):
        item = classify_command("git diff HEAD~1 -- src/orders.py")
        self.assertEqual(item.kind, EvidenceKind.ARTIFACT_READ)

    def test_cat_is_artifact_read(self):
        item = classify_command("cat src/orders.py")
        self.assertEqual(item.kind, EvidenceKind.ARTIFACT_READ)

    def test_unrecognized_command_defaults_to_claim_not_a_guess(self):
        # A command this module has no pattern for must NOT be guessed
        # into EXECUTED_CHECK or ARTIFACT_READ -- the safety-biased
        # default is the weakest tier, CLAIM.
        item = classify_command("echo 'looks correct to me'")
        self.assertEqual(item.kind, EvidenceKind.CLAIM)

    def test_empty_command_does_not_crash(self):
        item = classify_command("")
        self.assertEqual(item.kind, EvidenceKind.CLAIM)


class TestCollectEvidenceFromCommands(unittest.TestCase):
    def test_assigns_stable_ordered_ids(self):
        items = collect_evidence_from_commands(
            ["pytest tests/test_orders.py", "mypy src/orders.py"], id_prefix="reviewer",
        )
        self.assertEqual([i.id for i in items], ["reviewer-0", "reviewer-1"])

    def test_preserves_classification_per_command(self):
        items = collect_evidence_from_commands(
            ["git diff HEAD~1", "pytest tests/", "echo done"], id_prefix="r",
        )
        self.assertEqual(
            [i.kind for i in items],
            [EvidenceKind.ARTIFACT_READ, EvidenceKind.EXECUTED_CHECK, EvidenceKind.CLAIM],
        )


class TestEndToEndFromRealCommandTranscripts(unittest.TestCase):
    """The actual point of this module: go straight from two agents'
    real shell-command transcripts to an independence verdict, with no
    hand-built EvidenceItem anywhere in between."""

    def test_same_session_reviewer_that_only_reads_the_diff(self):
        implementer_commands = ["pytest tests/test_order_history.py -v"]
        reviewer_commands = ["git diff HEAD~1 -- src/order_history.py", "echo 'looks good'"]

        record = VerificationRecord(
            implementer_evidence=collect_evidence_from_commands(implementer_commands, "impl"),
            reviewer_evidence=collect_evidence_from_commands(reviewer_commands, "rev"),
        )
        result = check_independent_verification(record)
        self.assertEqual(result.verdict, IndependenceVerdict.NO_INDEPENDENT_EXECUTION)

    def test_reviewer_rerunning_the_identical_suite_is_not_independent(self):
        implementer_commands = ["pytest tests/test_order_history.py"]
        reviewer_commands = ["pytest tests/test_order_history.py"]

        record = VerificationRecord(
            implementer_evidence=collect_evidence_from_commands(implementer_commands, "impl"),
            reviewer_evidence=collect_evidence_from_commands(reviewer_commands, "rev"),
        )
        result = check_independent_verification(record)
        self.assertEqual(result.verdict, IndependenceVerdict.DUPLICATE_CHECK_NOT_INDEPENDENT)

    def test_separate_qa_session_running_a_distinct_check_is_independent(self):
        implementer_commands = ["pytest tests/test_order_history.py"]
        reviewer_commands = [
            "git diff HEAD~1 -- src/order_history.py",
            "pytest tests/qa/test_order_history_contract.py",
        ]

        record = VerificationRecord(
            implementer_evidence=collect_evidence_from_commands(implementer_commands, "impl"),
            reviewer_evidence=collect_evidence_from_commands(reviewer_commands, "rev"),
        )
        result = check_independent_verification(record)
        self.assertEqual(result.verdict, IndependenceVerdict.GENUINELY_INDEPENDENT)


if __name__ == "__main__":
    unittest.main()
