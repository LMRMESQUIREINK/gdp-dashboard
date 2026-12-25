"""
Proof of `walk_forward()` against Akaunting's own real test's exact
scenario and against the pathological-generator asymmetry this module
exists to demonstrate.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from number_resolver import (
    DocumentStyleGenerator,
    StuckGenerator,
    TransactionStyleGenerator,
    walk_forward,
)


class InMemoryExistsCheck:
    """A plain, correctly-behaved "does this number already exist"
    check over an in-memory set -- the sane case every real install
    actually runs, used as the control in every test below."""

    def __init__(self, taken: set[str]) -> None:
        self.taken = set(taken)

    def __call__(self, number: str) -> bool:
        return number in self.taken


class TestNoConflict(unittest.TestCase):
    def test_a_free_submitted_number_is_returned_unchanged(self):
        gen = DocumentStyleGenerator(prefix="IN-", next_value=5, digits=3)
        exists = InMemoryExistsCheck(taken={"IN-001"})

        result = walk_forward(gen.get_next, gen.increase_next, exists, "IN-999")

        self.assertEqual(result.resolved_number, "IN-999")
        self.assertEqual(result.attempts, 0)
        self.assertFalse(result.gave_up)

    def test_an_empty_submitted_number_is_a_no_op(self):
        gen = DocumentStyleGenerator(prefix="IN-", next_value=5, digits=3)
        exists = InMemoryExistsCheck(taken=set())

        result = walk_forward(gen.get_next, gen.increase_next, exists, "")

        self.assertEqual(result.resolved_number, "")
        self.assertEqual(result.attempts, 0)


class TestRealConflictResolution(unittest.TestCase):
    """Matches NextNumberTest::testItShouldGiveTheNextNumberToADocument
    WhoseNumberWasTakenOnTheWay and ::testItShouldSkipMoreThanAHundred
    DocumentNumbersInUse exactly: a taken number resolves forward to
    the next genuinely free one, skipping an arbitrary run of
    already-used numbers."""

    def test_a_taken_number_resolves_to_the_next_free_one(self):
        gen = DocumentStyleGenerator(prefix="IN-", next_value=12, digits=3)
        exists = InMemoryExistsCheck(taken={"IN-012"})

        result = walk_forward(gen.get_next, gen.increase_next, exists, "IN-012")

        self.assertEqual(result.resolved_number, "IN-013")
        self.assertFalse(result.gave_up)
        self.assertEqual(gen.next_value, 13)

    def test_skips_more_than_a_hundred_numbers_already_in_use(self):
        gen = DocumentStyleGenerator(prefix="IN-", next_value=1, digits=4)
        taken = {f"IN-{n:04d}" for n in range(1, 151)}  # IN-0001 .. IN-0150
        exists = InMemoryExistsCheck(taken=taken)

        result = walk_forward(gen.get_next, gen.increase_next, exists, "IN-0001")

        self.assertEqual(result.resolved_number, "IN-0151")
        self.assertFalse(result.gave_up)


class TestTheRealDeliberateTradeOff(unittest.TestCase):
    """Matches NextNumberTest::testItShouldKeepTheNumberWhenTheNumbering
    GivesNoNewOne exactly -- a stuck generator (always returns the same
    taken number, or always returns '') makes the resolver GIVE UP and
    keep the original, already-taken number -- a real, intentional
    choice to accept a duplicate rather than hang or refuse."""

    def test_a_generator_that_repeats_the_same_taken_number_forever_gives_up(self):
        stuck = StuckGenerator(fixed_value="IN-040")
        exists = InMemoryExistsCheck(taken={"IN-040"})

        result = walk_forward(stuck.get_next, stuck.increase_next, exists, "IN-040")

        self.assertTrue(result.gave_up)
        self.assertEqual(result.resolved_number, "IN-040")  # kept, duplicate and all
        self.assertTrue(exists("IN-040"))  # still taken -- a real duplicate would now exist
        # Matches the real NextNumberTest's own asserted call count for
        # checkNumber()'s own contribution in this exact scenario: one
        # increase_next() call before the repeat is detected.
        self.assertEqual(stuck.increase_calls, 1)

    def test_a_generator_that_always_returns_empty_gives_up_without_a_single_increase(self):
        stuck = StuckGenerator(fixed_value="")
        exists = InMemoryExistsCheck(taken={"TXN-007"})

        result = walk_forward(stuck.get_next, stuck.increase_next, exists, "TXN-007")

        self.assertTrue(result.gave_up)
        self.assertEqual(result.resolved_number, "TXN-007")
        # Matches the real test's own asserted count: the empty-string
        # branch returns on the very first check, before ever calling
        # increase_next().
        self.assertEqual(stuck.increase_calls, 0)


class TestTheRealAsymmetry(unittest.TestCase):
    """The central finding, stated carefully: an infinitely-lying
    `exists()` breaks EITHER shape (no design can terminate against a
    check that never admits a candidate is free) -- that is NOT the
    asymmetry. The real, narrower, honest difference is about WHERE a
    bounded-but-wrong `exists()` burns its cost, and whether that cost
    is OBSERVABLE to the caller:

    - Document-style has no generator-internal loop at all, so every
      `exists()` call the resolution needs happens in `walk_forward`
      itself -- the caller's own `attempts` count IS the true cost,
      directly visible.
    - Transaction-style's generator does its own existence-checking
      internally; a bounded run of false positives there is fully
      absorbed before `get_next()` ever returns, so the exact same
      real cost is invisible to the caller -- `walk_forward`'s own
      `attempts` stays at 1 no matter how much internal work happened.

    A SEPARATE, clearly-labeled test below (not this one) demonstrates
    the worse, unbounded version of the same gap, capped by this
    port's own test-only safety valve so it can't hang the suite.
    """

    def test_document_style_cost_of_a_buggy_exists_is_visible_to_the_caller(self):
        # A realistic bug: the exists() check incorrectly reports the
        # first 2,000 candidates as taken, then correctly admits the
        # 2,001st is free -- a bounded, finite bug (e.g. a query
        # condition matching too broadly over an old import), not an
        # unbounded liar.
        false_positive_cutoff = 2000

        def buggy_bounded_exists(number: str) -> bool:
            n = int(number.removeprefix("IN-"))
            return n <= false_positive_cutoff

        gen = DocumentStyleGenerator(prefix="IN-", next_value=1, digits=4)

        result = walk_forward(gen.get_next, gen.increase_next, buggy_bounded_exists, "IN-0001")

        self.assertFalse(result.gave_up)
        self.assertEqual(result.resolved_number, f"IN-{false_positive_cutoff + 1:04d}")
        # The true cost of the buggy check is right there in the
        # result the caller gets back: one loop iteration per
        # candidate tested, from IN-0001 through the first free one.
        self.assertEqual(result.attempts, false_positive_cutoff + 1)

    def test_transaction_style_cost_of_the_identical_bug_is_hidden_from_the_caller(self):
        false_positive_cutoff = 2000

        def buggy_bounded_exists(number: str) -> bool:
            n = int(number.removeprefix("PAY-"))
            return n <= false_positive_cutoff

        gen = TransactionStyleGenerator(
            prefix="PAY-", next_value=1, digits=4, exists=buggy_bounded_exists, max_internal_attempts=10_000,
        )

        result = walk_forward(gen.get_next, gen.increase_next, buggy_bounded_exists, "PAY-0001")

        self.assertFalse(result.gave_up)
        self.assertEqual(result.resolved_number, f"PAY-{false_positive_cutoff + 1:04d}")
        # The identical real cost -- exactly as many exists() checks
        # as Document-style's own visible `attempts` count above --
        # was genuinely incurred, confirmed on the generator's own
        # internal counter. But walk_forward's caller-visible attempt
        # count has no way to see any of it: get_next() absorbed the
        # entire retry internally and returned a value that looked
        # free on the very first outer call.
        self.assertEqual(gen.internal_exists_calls, false_positive_cutoff + 1)
        self.assertEqual(result.attempts, 1)

    def test_transaction_shape_spins_unboundedly_on_the_same_always_conflicting_exists(self):
        def always_conflicting(_number: str) -> bool:
            return True

        gen = TransactionStyleGenerator(
            prefix="PAY-", next_value=1, digits=4, exists=always_conflicting, max_internal_attempts=500,
        )

        with self.assertRaises(RuntimeError):
            walk_forward(gen.get_next, gen.increase_next, always_conflicting, "PAY-0001")

        # It did not fail instantly or on the first try -- it ground
        # through hundreds of internal exists() calls before this
        # port's own safety cap (which the real code has no equivalent
        # of) stopped it. The real PHP has no such cap.
        self.assertGreater(gen.internal_exists_calls, 400)

    def test_transaction_shape_terminates_fine_with_a_correctly_behaved_exists(self):
        # The asymmetry is about a MISBEHAVING generator/exists pairing,
        # not about the shipped default being broken in ordinary use --
        # confirmed directly: a normal, correctly-behaved exists() still
        # resolves fine through the Transaction shape.
        taken = {f"PAY-{n:04d}" for n in range(1, 6)}
        exists = InMemoryExistsCheck(taken=taken)

        gen = TransactionStyleGenerator(prefix="PAY-", next_value=1, digits=4, exists=exists)
        candidate = gen.get_next()

        self.assertEqual(candidate, "PAY-0006")
        self.assertFalse(exists(candidate))


if __name__ == "__main__":
    unittest.main()
