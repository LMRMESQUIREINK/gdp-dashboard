import unittest

from independent_verification_check import (
    EvidenceItem,
    EvidenceKind,
    VerificationRecord,
    IndependenceVerdict,
    check_independent_verification,
)


def claim(id_):
    return EvidenceItem(id=id_, kind=EvidenceKind.CLAIM, description="asserted without evidence")


def artifact_read(id_, description=""):
    return EvidenceItem(id=id_, kind=EvidenceKind.ARTIFACT_READ, description=description)


def executed(id_, tool, target, description=""):
    return EvidenceItem(id=id_, kind=EvidenceKind.EXECUTED_CHECK, tool=tool, target=target, description=description)


class TestNoIndependentExecution(unittest.TestCase):
    def test_pure_claim_review_is_flagged(self):
        record = VerificationRecord(
            implementer_evidence=[executed("i1", "pytest", "tests/test_orders.py")],
            reviewer_evidence=[claim("r1")],
        )
        result = check_independent_verification(record)
        self.assertEqual(result.verdict, IndependenceVerdict.NO_INDEPENDENT_EXECUTION)

    def test_artifact_read_only_review_is_flagged(self):
        # The reviewer only reads the implementer's own diff/explanation --
        # no new check was ever run.
        record = VerificationRecord(
            implementer_evidence=[
                executed("i1", "pytest", "tests/test_orders.py"),
                artifact_read("i2", "implementer's own explanation"),
            ],
            reviewer_evidence=[
                artifact_read("r1", "re-read the implementer's diff"),
                artifact_read("r2", "re-read the implementer's explanation"),
            ],
        )
        result = check_independent_verification(record)
        self.assertEqual(result.verdict, IndependenceVerdict.NO_INDEPENDENT_EXECUTION)

    def test_empty_reviewer_evidence_is_flagged(self):
        record = VerificationRecord(
            implementer_evidence=[executed("i1", "pytest", "tests/test_orders.py")],
            reviewer_evidence=[],
        )
        result = check_independent_verification(record)
        self.assertEqual(result.verdict, IndependenceVerdict.NO_INDEPENDENT_EXECUTION)


class TestDuplicateCheckNotIndependent(unittest.TestCase):
    def test_rerunning_the_identical_check_is_flagged(self):
        record = VerificationRecord(
            implementer_evidence=[executed("i1", "pytest", "tests/test_orders.py")],
            reviewer_evidence=[executed("r1", "pytest", "tests/test_orders.py")],
        )
        result = check_independent_verification(record)
        self.assertEqual(result.verdict, IndependenceVerdict.DUPLICATE_CHECK_NOT_INDEPENDENT)
        self.assertEqual(len(result.relevant_items), 1)
        self.assertEqual(result.relevant_items[0].id, "r1")

    def test_multiple_duplicate_checks_all_flagged_as_duplicates(self):
        record = VerificationRecord(
            implementer_evidence=[
                executed("i1", "pytest", "tests/test_orders.py"),
                executed("i2", "mypy", "src/orders.py"),
            ],
            reviewer_evidence=[
                executed("r1", "pytest", "tests/test_orders.py"),
                executed("r2", "mypy", "src/orders.py"),
            ],
        )
        result = check_independent_verification(record)
        self.assertEqual(result.verdict, IndependenceVerdict.DUPLICATE_CHECK_NOT_INDEPENDENT)
        self.assertEqual({item.id for item in result.relevant_items}, {"r1", "r2"})


class TestGenuinelyIndependent(unittest.TestCase):
    def test_a_different_tool_against_the_same_target_counts_as_independent(self):
        # Implementer only ran pytest; reviewer separately runs a static
        # analyzer against the same file -- a genuinely different
        # validation path, not mere agreement.
        record = VerificationRecord(
            implementer_evidence=[executed("i1", "pytest", "tests/test_orders.py")],
            reviewer_evidence=[executed("r1", "mypy", "src/orders.py")],
        )
        result = check_independent_verification(record)
        self.assertEqual(result.verdict, IndependenceVerdict.GENUINELY_INDEPENDENT)
        self.assertEqual(result.relevant_items[0].id, "r1")

    def test_the_same_tool_against_a_different_target_counts_as_independent(self):
        # Reviewer runs pytest too, but against an integration suite the
        # implementer never touched -- same tool, different target,
        # genuinely new coverage.
        record = VerificationRecord(
            implementer_evidence=[executed("i1", "pytest", "tests/test_orders.py")],
            reviewer_evidence=[executed("r1", "pytest", "tests/integration/test_order_flow.py")],
        )
        result = check_independent_verification(record)
        self.assertEqual(result.verdict, IndependenceVerdict.GENUINELY_INDEPENDENT)

    def test_mixed_evidence_with_one_independent_check_is_still_independent(self):
        # A reviewer can also read artifacts and make claims alongside a
        # real independent check -- one genuine check is enough to clear
        # the bar, since the point is "at least one separate validation
        # path," not "every item must be independent."
        record = VerificationRecord(
            implementer_evidence=[executed("i1", "pytest", "tests/test_orders.py")],
            reviewer_evidence=[
                artifact_read("r1", "read the diff"),
                claim("r2"),
                executed("r3", "bandit", "src/orders.py"),
            ],
        )
        result = check_independent_verification(record)
        self.assertEqual(result.verdict, IndependenceVerdict.GENUINELY_INDEPENDENT)
        self.assertEqual(result.relevant_items[0].id, "r3")

    def test_discrimination_mixed_duplicate_and_independent_prefers_independent_verdict(self):
        # Even when the reviewer ALSO reran a duplicate check, having at
        # least one genuinely independent check is enough for the overall
        # verdict -- the duplicate doesn't poison an otherwise-real
        # independent validation.
        record = VerificationRecord(
            implementer_evidence=[
                executed("i1", "pytest", "tests/test_orders.py"),
            ],
            reviewer_evidence=[
                executed("r1", "pytest", "tests/test_orders.py"),  # duplicate
                executed("r2", "mypy", "src/orders.py"),  # independent
            ],
        )
        result = check_independent_verification(record)
        self.assertEqual(result.verdict, IndependenceVerdict.GENUINELY_INDEPENDENT)
        self.assertEqual(result.relevant_items[0].id, "r2")


class TestGoogleCodelabCorrelatedFailureScenario(unittest.TestCase):
    """Reproduces, in miniature, the exact risk the source article names:
    a single model implements the order-history API, writes its own
    tests, and then a 'reviewer' pass (same model, same session) just
    re-reads its own diff and declares it correct -- no independent
    evidence anywhere."""

    def test_same_session_review_with_zero_new_evidence_is_flagged(self):
        record = VerificationRecord(
            implementer_evidence=[
                executed("i1", "pytest", "tests/test_order_history.py"),
                artifact_read("i2", "implementation diff"),
            ],
            reviewer_evidence=[
                artifact_read("r1", "implementation diff"),
                claim("r2"),
            ],
        )
        result = check_independent_verification(record)
        self.assertEqual(result.verdict, IndependenceVerdict.NO_INDEPENDENT_EXECUTION)

    def test_separate_qa_session_running_a_distinct_test_suite_clears_the_bar(self):
        # The fix the codelab itself describes: a distinct QA session
        # with its own sandbox runs an independent test suite.
        record = VerificationRecord(
            implementer_evidence=[
                executed("i1", "pytest", "tests/test_order_history.py"),
            ],
            reviewer_evidence=[
                executed("r1", "pytest", "tests/qa/test_order_history_contract.py"),
            ],
        )
        result = check_independent_verification(record)
        self.assertEqual(result.verdict, IndependenceVerdict.GENUINELY_INDEPENDENT)


if __name__ == "__main__":
    unittest.main()
