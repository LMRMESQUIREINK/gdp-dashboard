"""Tests for policy/execution_ledger.py -- the Blueprint article's
staged/confirmed/committed/failed/unknown execution ledger, with
ambiguous-outcome reconciliation and batch partial-success compensation.
Exercises the real `set_position_size()` tool (demo_write_tiers.py,
itself reusing demo_policies.py's real `size_check_tool()`) rather than
a toy stand-in function, same convention as test_write_tiers.py."""
from __future__ import annotations

import unittest

from demo_write_tiers import set_position_size
from policy.execution_ledger import (
    ActionStatus,
    AmbiguousOutcome,
    EntryAlreadyResolved,
    EntryNotUnknown,
    ExecutionLedger,
    LedgerEntryNotFound,
)


class TestCleanOutcomes(unittest.TestCase):
    def test_begin_starts_staged(self):
        ledger = ExecutionLedger()
        entry = ledger.begin(operation="set_position_size",
                              payload={"tier": "50K", "symbol": "MES", "contracts": 1})
        self.assertEqual(entry.status, ActionStatus.STAGED)
        self.assertIsNone(entry.finished_at)

    def test_mark_confirmed_then_execute_succeeds_with_real_tool(self):
        ledger = ExecutionLedger()
        payload = {"tier": "50K", "symbol": "MES", "contracts": 1}
        entry = ledger.begin(operation="set_position_size", payload=payload)
        ledger.mark_confirmed(entry.action_id)
        resolved = ledger.execute(entry.action_id, lambda: set_position_size(**payload))
        self.assertEqual(resolved.status, ActionStatus.COMMITTED)
        self.assertIsNotNone(resolved.finished_at)
        # the real tool's own result really came back, not a stub
        self.assertEqual(resolved.result, set_position_size(**payload))

    def test_fn_raising_a_plain_exception_is_a_known_failure(self):
        ledger = ExecutionLedger()
        entry = ledger.begin(operation="set_position_size",
                              payload={"tier": "bogus-tier", "symbol": "MES", "contracts": 1})

        def boom():
            raise ValueError("bogus-tier is not a real account tier")

        resolved = ledger.execute(entry.action_id, boom)
        self.assertEqual(resolved.status, ActionStatus.FAILED)
        self.assertIn("bogus-tier", resolved.error)

    def test_execute_runs_exactly_once(self):
        ledger = ExecutionLedger()
        entry = ledger.begin(operation="op", payload={"x": 1})
        ledger.execute(entry.action_id, lambda: "ok")
        with self.assertRaises(EntryAlreadyResolved):
            ledger.execute(entry.action_id, lambda: "ok again")

    def test_unknown_action_id_raises(self):
        ledger = ExecutionLedger()
        with self.assertRaises(LedgerEntryNotFound):
            ledger.get("action-999")


class TestAmbiguousOutcomeReconciliation(unittest.TestCase):
    """The article's own named central concern: a call that times out is
    neither a known success nor a known failure, and must be reconciled
    against the real system of record, never assumed either way."""

    def test_ambiguous_outcome_lands_as_unknown_not_failed(self):
        ledger = ExecutionLedger()
        entry = ledger.begin(operation="set_position_size",
                              payload={"tier": "50K", "symbol": "MES", "contracts": 2})

        def flaky():
            raise AmbiguousOutcome("upstream call timed out after the request was sent")

        resolved = ledger.execute(entry.action_id, flaky)
        self.assertEqual(resolved.status, ActionStatus.UNKNOWN)

    def test_reconcile_unknown_to_committed_when_probe_confirms_it_landed(self):
        ledger = ExecutionLedger()
        entry = ledger.begin(operation="op", payload={"x": 1})
        ledger.execute(entry.action_id, lambda: (_ for _ in ()).throw(
            AmbiguousOutcome("timeout")))
        resolved = ledger.reconcile(entry.action_id, probe_fn=lambda: True)
        self.assertEqual(resolved.status, ActionStatus.COMMITTED)
        self.assertEqual(resolved.reconciliation_attempts, 1)

    def test_reconcile_unknown_to_failed_when_probe_confirms_it_did_not_land(self):
        ledger = ExecutionLedger()
        entry = ledger.begin(operation="op", payload={"x": 1})
        ledger.execute(entry.action_id, lambda: (_ for _ in ()).throw(
            AmbiguousOutcome("timeout")))
        resolved = ledger.reconcile(entry.action_id, probe_fn=lambda: False)
        self.assertEqual(resolved.status, ActionStatus.FAILED)

    def test_reconcile_still_inconclusive_stays_unknown_and_counts_the_attempt(self):
        ledger = ExecutionLedger()
        entry = ledger.begin(operation="op", payload={"x": 1})
        ledger.execute(entry.action_id, lambda: (_ for _ in ()).throw(
            AmbiguousOutcome("timeout")))
        resolved = ledger.reconcile(entry.action_id, probe_fn=lambda: None)
        self.assertEqual(resolved.status, ActionStatus.UNKNOWN)
        self.assertEqual(resolved.reconciliation_attempts, 1)
        # a second inconclusive attempt keeps counting rather than giving up silently
        resolved = ledger.reconcile(entry.action_id, probe_fn=lambda: None)
        self.assertEqual(resolved.reconciliation_attempts, 2)

    def test_reconcile_refuses_on_an_already_known_entry(self):
        ledger = ExecutionLedger()
        entry = ledger.begin(operation="op", payload={"x": 1})
        ledger.execute(entry.action_id, lambda: "committed cleanly")
        with self.assertRaises(EntryNotUnknown):
            ledger.reconcile(entry.action_id, probe_fn=lambda: True)


class TestBatchPartialSuccessCompensation(unittest.TestCase):
    """The article's other named concern: a multi-step write where an
    earlier step committed and a later one failed is a genuine partial
    success, which needs an explicit compensating action to undo --
    never silently left half-applied, and never compensated reflexively
    when nothing actually failed."""

    def test_fully_committed_batch_needs_no_compensation(self):
        ledger = ExecutionLedger()
        e1 = ledger.begin(operation="step1", payload={"x": 1}, batch_id="b1")
        e2 = ledger.begin(operation="step2", payload={"x": 2}, batch_id="b1")
        ledger.execute(e1.action_id, lambda: "ok1")
        ledger.execute(e2.action_id, lambda: "ok2")
        self.assertFalse(ledger.batch_needs_compensation("b1"))

    def test_fully_failed_batch_needs_no_compensation(self):
        ledger = ExecutionLedger()
        e1 = ledger.begin(operation="step1", payload={"x": 1}, batch_id="b2")
        e2 = ledger.begin(operation="step2", payload={"x": 2}, batch_id="b2")

        def boom():
            raise ValueError("nope")

        ledger.execute(e1.action_id, boom)
        ledger.execute(e2.action_id, boom)
        self.assertFalse(ledger.batch_needs_compensation("b2"))

    def test_partial_success_batch_needs_compensation_and_compensate_batch_undoes_it(self):
        ledger = ExecutionLedger()
        undone = []
        e1 = ledger.begin(operation="reserve_seat", payload={"seat": "12A"}, batch_id="b3")
        e2 = ledger.begin(operation="charge_card", payload={"amount": 400}, batch_id="b3")

        ledger.execute(e1.action_id, lambda: "seat reserved",
                        compensating_action=lambda: undone.append("release_seat_12A"))

        def charge_fails():
            raise ValueError("card declined")

        ledger.execute(e2.action_id, charge_fails)

        self.assertTrue(ledger.batch_needs_compensation("b3"))
        compensated = ledger.compensate_batch("b3")

        self.assertEqual(len(compensated), 1)
        self.assertEqual(compensated[0].action_id, e1.action_id)
        self.assertTrue(compensated[0].compensated)
        self.assertEqual(compensated[0].status, ActionStatus.FAILED)
        self.assertEqual(undone, ["release_seat_12A"])

    def test_compensate_batch_refuses_when_not_actually_a_partial_failure(self):
        ledger = ExecutionLedger()
        e1 = ledger.begin(operation="step1", payload={"x": 1}, batch_id="b4")
        ledger.execute(e1.action_id, lambda: "ok")
        with self.assertRaises(ValueError):
            ledger.compensate_batch("b4")

    def test_entry_with_no_batch_id_is_excluded_from_any_batch(self):
        ledger = ExecutionLedger()
        e1 = ledger.begin(operation="standalone", payload={"x": 1})
        self.assertEqual(ledger.batch_entries("nonexistent-batch"), [])
        self.assertIsNone(e1.batch_id)


if __name__ == "__main__":
    unittest.main()
