"""The execution ledger -- from "A Blueprint for Production Agentic AI
Systems in the Enterprise" (Natarajan Selvaraj). First read in summary
form as part of the 5-article bundle analyzed in
/notes/okf-rag-agentic-bundle-analysis.md; this module is built from the
article's own FULL text, pasted in a later round (Addendum 2 there),
which gives the mechanism in enough detail to build for real: every
action an agent takes against a system of record gets a ledger row with
an explicit status -- `staged` / `confirmed` / `committed` / `failed` /
`unknown` -- and the article is specific that `unknown` is not an error
state to avoid, it's the honest answer to "the call timed out, did the
write actually land upstream or not," which a real production system
must reconcile rather than silently retry (risking a double-write) or
silently drop (risking a lost write).

Checked /builds/ first: `interface-lift-toolkit/toolkit/ledger.py` is a
PERFORMANCE ledger (model/tool calls, tokens, seconds) -- unrelated.
`agent-checkpoint-layer` checkpoints a linear WORKFLOW's own stage
transitions (WAL-logged, one row per stage of one run) -- a different
shape and a different purpose: it exists so a crashed multi-stage run
can resume without re-doing already-completed stages. This ledger is
about a SINGLE action's outcome being genuinely ambiguous because the
network itself failed partway through a call, which a workflow-level
checkpoint doesn't model at all (every stage transition there is always
known cleanly to have succeeded or not; none of its stages represent an
in-flight call to an external system that might have landed or not).

Ties directly into `write_tiers.py`'s `commit_write()`: that function
calls the real tool function `fn(**payload)` once a staged write clears
`verify_and_consume()`. This module is what SHOULD wrap that call in a
real deployment -- `record_execution()` takes the place of a bare
`fn(**payload)` call, so a timeout mid-call becomes a ledger row marked
`unknown` instead of an unhandled exception with no record of whether
the write happened.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional

from policy.approval_store import canonical_hash


class ActionStatus(str, Enum):
    STAGED = "staged"
    CONFIRMED = "confirmed"
    COMMITTED = "committed"
    FAILED = "failed"
    UNKNOWN = "unknown"  # the call's own outcome could not be determined


class AmbiguousOutcome(Exception):
    """Raised by the caller's own `fn` to mean 'I don't know whether this
    landed' (a timeout, a dropped connection) -- distinct from a plain
    exception, which this module treats as a clean, known failure."""

    def __init__(self, message: str, *, partial_result: Any = None) -> None:
        super().__init__(message)
        self.partial_result = partial_result


class LedgerEntryNotFound(ValueError):
    pass


class EntryNotUnknown(ValueError):
    pass


class EntryAlreadyResolved(ValueError):
    pass


@dataclass
class LedgerEntry:
    action_id: str
    operation: str
    payload_hash: str
    status: ActionStatus
    batch_id: Optional[str]
    started_at: float
    finished_at: Optional[float] = None
    result: Any = None
    error: Optional[str] = None
    reconciliation_attempts: int = 0
    compensating_action: Optional[Callable[[], Any]] = field(default=None, repr=False)
    compensated: bool = False


class ExecutionLedger:
    """One row per action. `batch_id` groups several actions that belong
    to the same multi-step write, so a partial-success batch (step 1
    committed, step 2 failed) can be found and compensated as a unit --
    the article's own named concern, distinct from a single action's
    ambiguous-outcome reconciliation."""

    def __init__(self) -> None:
        self._entries: dict[str, LedgerEntry] = {}
        self._counter = 0

    def begin(self, *, operation: str, payload: dict[str, Any],
               batch_id: Optional[str] = None) -> LedgerEntry:
        self._counter += 1
        entry = LedgerEntry(
            action_id=f"action-{self._counter}",
            operation=operation,
            payload_hash=canonical_hash(payload),
            status=ActionStatus.STAGED,
            batch_id=batch_id,
            started_at=time.time(),
        )
        self._entries[entry.action_id] = entry
        return entry

    def mark_confirmed(self, action_id: str) -> LedgerEntry:
        entry = self._require(action_id)
        entry.status = ActionStatus.CONFIRMED
        return entry

    def execute(self, action_id: str, fn: Callable[[], Any], *,
                compensating_action: Optional[Callable[[], Any]] = None) -> LedgerEntry:
        """Runs `fn()` exactly once and records the real outcome:
        - returns cleanly  -> COMMITTED, result stored.
        - raises AmbiguousOutcome -> UNKNOWN; the write's fate is genuinely
          undetermined and must go through `reconcile()`, never silently
          retried from here (retrying an unknown write risks a duplicate).
        - raises anything else -> FAILED; a plain exception means `fn`
          itself knows the write did not happen (e.g. the upstream API
          returned a clean 4xx before touching anything), so this is a
          known, not an ambiguous, outcome.
        """
        entry = self._require(action_id)
        if entry.status not in (ActionStatus.STAGED, ActionStatus.CONFIRMED):
            raise EntryAlreadyResolved(
                f"action {action_id} is already {entry.status.value}; execute() runs once"
            )
        entry.compensating_action = compensating_action
        try:
            result = fn()
        except AmbiguousOutcome as exc:
            entry.status = ActionStatus.UNKNOWN
            entry.finished_at = time.time()
            entry.error = str(exc)
            entry.result = exc.partial_result
            return entry
        except Exception as exc:  # noqa: BLE001 - a known, clean failure
            entry.status = ActionStatus.FAILED
            entry.finished_at = time.time()
            entry.error = str(exc)
            return entry
        entry.status = ActionStatus.COMMITTED
        entry.finished_at = time.time()
        entry.result = result
        return entry

    def reconcile(self, action_id: str, probe_fn: Callable[[], Optional[bool]]) -> LedgerEntry:
        """For an `unknown` entry only. `probe_fn` is an idempotent,
        caller-supplied check of the ACTUAL system of record (e.g. "does
        the payslip record already carry this exact field value") --
        returning True (it landed -> COMMITTED), False (it did not land
        -> FAILED), or None (still can't tell -> stays UNKNOWN, attempt
        count incremented so a caller can decide when to give up and
        escalate to a human rather than looping forever)."""
        entry = self._require(action_id)
        if entry.status != ActionStatus.UNKNOWN:
            raise EntryNotUnknown(
                f"action {action_id} is {entry.status.value}, not unknown -- nothing to reconcile"
            )
        entry.reconciliation_attempts += 1
        verdict = probe_fn()
        if verdict is True:
            entry.status = ActionStatus.COMMITTED
        elif verdict is False:
            entry.status = ActionStatus.FAILED
        return entry

    def batch_entries(self, batch_id: str) -> list[LedgerEntry]:
        return [e for e in self._entries.values() if e.batch_id == batch_id]

    def batch_needs_compensation(self, batch_id: str) -> bool:
        """True iff the batch has at least one COMMITTED entry and at
        least one FAILED entry -- a genuine partial success, the exact
        case a compensating action exists to undo. A batch that is still
        entirely STAGED/CONFIRMED, or fully committed, or fully failed,
        needs no compensation."""
        entries = self.batch_entries(batch_id)
        statuses = {e.status for e in entries}
        return ActionStatus.COMMITTED in statuses and ActionStatus.FAILED in statuses

    def compensate_batch(self, batch_id: str) -> list[LedgerEntry]:
        """Runs the registered compensating action for every COMMITTED
        entry in a batch that needs compensation, marking each FAILED
        (undone) afterward. Raises if called on a batch that doesn't
        actually need it, matching write_tiers.py's own 'refuse rather
        than guess' discipline -- compensation is not a default action,
        it only runs when a real partial failure is confirmed present."""
        if not self.batch_needs_compensation(batch_id):
            raise ValueError(f"batch {batch_id} does not need compensation (not a partial failure)")
        compensated = []
        for entry in self.batch_entries(batch_id):
            if entry.status == ActionStatus.COMMITTED and entry.compensating_action is not None:
                entry.compensating_action()
                entry.compensated = True
                entry.status = ActionStatus.FAILED
                compensated.append(entry)
        return compensated

    def get(self, action_id: str) -> LedgerEntry:
        return self._require(action_id)

    def _require(self, action_id: str) -> LedgerEntry:
        entry = self._entries.get(action_id)
        if entry is None:
            raise LedgerEntryNotFound(f"no such ledger entry: {action_id}")
        return entry
