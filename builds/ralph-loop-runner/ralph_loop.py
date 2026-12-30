"""ralph_loop.py -- a real, durable implementation of the "Ralph Wiggum
technique" (originated/popularised by Geoffrey Huntley, https://ghuntley.com/ralph/
-- confirmed real via web search in /notes/ralph-loop-orchestration-workflows-analysis.md,
not taken on the source article's word alone), as described in the pasted
article "From Babysitting AI to Orchestrating Agents" (levelup.gitconnected.com /
akshattrivedi.dev): give an agent a task list, let it pick and implement one
task per pass, record progress durably, start the next pass with a fresh
context, repeat until completion criteria are met or a stopping condition is
reached.

This is NOT a reimplementation of Huntley's literal primitive
(`while :; do cat PROMPT.md | agent; done` -- an unbounded shell loop with
no built-in stopping condition at all, per the secondary sources checked for
this round). It is the structured, six-step version the article itself
describes, built by composing three mechanisms this project already has,
real and tested, rather than inventing new ones:

1. A durable, cross-process task list (this module, `RalphTaskStore`) --
   matching the article's own step 4 ("records its progress in persistent
   files... commits its work") and step 5 ("fresh context window"). Modeled
   on /builds/agent-checkpoint-layer/'s SQLite+WAL convention, but a
   genuinely different shape: that build checkpoints ONE linear workflow's
   own fixed stages; this one holds a LIST of independent tasks and must
   pick exactly one per pass -- Huntley's own stated discipline, quoted
   secondhand in the sources checked for this round: "pick the most
   important item and do only one."

2. Stuck-loop detection, via `gate_floor_checker.py` (copied in unmodified
   from /builds/gate-floor-checker/) -- treating a task's repeated failed
   attempts as trial history for ONE case, and asking whether it has EVER
   cleared. This operationalizes the article's own named Type B risk
   ("agents can get stuck repeating failed approaches") with a mechanism
   this project already built and proved, rather than inventing a new one:
   FAIL_IMPROVABLE (keep retrying -- there's real signal it can pass) is
   kept structurally distinct from FAIL_STRUCTURAL (stop retrying this
   exact task and escalate -- no amount of re-running alone will fix it).

3. Test-softening detection, via `test_integrity_guard.py` (copied in
   unmodified from /builds/test-integrity-guard/) -- a real risk the
   ARTICLE ITSELF NEVER NAMES in its Type B "What doesn't" list (poor
   specs, wasted tokens, getting stuck, insufficient tests letting broken
   code through -- but not an agent passing its OWN tests by weakening
   them rather than fixing the implementation). This module's
   `run_iteration()` accepts an optional before/after test-file pair and
   refuses to record a pass as genuine if `same_session_risk()` fires.

See this build's README.md for the full writeup of what Huntley's real,
primitive technique does and does not guarantee, and where the article's
own 6-step description sits relative to it.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Callable, Optional

from gate_floor_checker import CaseTrials, check_gate_floor
from test_integrity_guard import compare_test_files, same_session_risk


class TaskStatus(str, Enum):
    PENDING = "pending"
    DONE = "done"
    BLOCKED = "blocked"  # FAIL_STRUCTURAL -- this exact task will not be retried again


class NoPendingTasks(Exception):
    """select_next_task() found nothing left to pick: every task is DONE
    or BLOCKED. This is the loop's normal "completion criteria met or
    stopping condition reached" exit, not an error."""


@dataclass
class IterationResult:
    task_id: str
    passed: bool
    rejected_as_softened: bool  # True if passed=True was claimed but the test diff shows softening, not a fix
    attempt_count: int
    verdict: str  # "DONE" | "RETRYING" | "BLOCKED"


class RalphTaskStore:
    """Durable, cross-process task list. Survives a real process crash
    (proven in test_ralph_loop.py the same way /builds/agent-checkpoint-layer/
    proves its own resume -- a real os._exit(1) mid-iteration, then a fresh
    process opens the same db file). WAL journal mode, same convention as
    every other SQLite-backed build in this project.
    """

    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        self._conn = sqlite3.connect(self.db_path)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                task_id TEXT PRIMARY KEY,
                priority INTEGER NOT NULL,
                status TEXT NOT NULL,
                attempt_count INTEGER NOT NULL DEFAULT 0,
                attempt_history TEXT NOT NULL DEFAULT '[]'
            )
            """
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def add_task(self, task_id: str, priority: int = 0) -> None:
        self._conn.execute(
            "INSERT INTO tasks (task_id, priority, status) VALUES (?, ?, ?)",
            (task_id, priority, TaskStatus.PENDING.value),
        )
        self._conn.commit()

    def status_of(self, task_id: str) -> TaskStatus:
        row = self._conn.execute(
            "SELECT status FROM tasks WHERE task_id = ?", (task_id,)
        ).fetchone()
        if row is None:
            raise KeyError(task_id)
        return TaskStatus(row[0])

    def attempt_count_of(self, task_id: str) -> int:
        row = self._conn.execute(
            "SELECT attempt_count FROM tasks WHERE task_id = ?", (task_id,)
        ).fetchone()
        if row is None:
            raise KeyError(task_id)
        return row[0]

    def select_next_task(self) -> str:
        """Picks exactly ONE pending task per call -- highest priority
        first, task_id as a stable tiebreak -- matching Huntley's own
        stated discipline: never return more than one task to work on
        in a single pass."""
        row = self._conn.execute(
            "SELECT task_id FROM tasks WHERE status = ? ORDER BY priority DESC, task_id ASC LIMIT 1",
            (TaskStatus.PENDING.value,),
        ).fetchone()
        if row is None:
            raise NoPendingTasks("no pending tasks remain -- every task is done or blocked")
        return row[0]

    def _attempt_history(self, task_id: str) -> list[bool]:
        row = self._conn.execute(
            "SELECT attempt_history FROM tasks WHERE task_id = ?", (task_id,)
        ).fetchone()
        if row is None:
            raise KeyError(task_id)
        return json.loads(row[0])

    def record_attempt(self, task_id: str, passed: bool) -> None:
        """Appends one attempt outcome to the task's durable history and
        bumps attempt_count -- this IS the "records its progress in
        persistent files... commits its work" step. A crash right after
        this commit and before the caller acts on the result loses
        nothing: the next process to open this db sees the attempt."""
        history = self._attempt_history(task_id)
        history.append(not passed)  # stored as "blocked" (True) to match CaseTrials' own convention
        self._conn.execute(
            "UPDATE tasks SET attempt_count = attempt_count + 1, attempt_history = ? WHERE task_id = ?",
            (json.dumps(history), task_id),
        )
        self._conn.commit()

    def mark_done(self, task_id: str) -> None:
        self._conn.execute(
            "UPDATE tasks SET status = ? WHERE task_id = ?", (TaskStatus.DONE.value, task_id)
        )
        self._conn.commit()

    def mark_blocked(self, task_id: str) -> None:
        self._conn.execute(
            "UPDATE tasks SET status = ? WHERE task_id = ?", (TaskStatus.BLOCKED.value, task_id)
        )
        self._conn.commit()

    def gate_floor_report(self, task_id: str):
        """Runs the task's full attempt history through gate_floor_checker
        -- the stuck-loop decision. A single all-False (all-passed, i.e.
        all-cleared) history still needs at least one entry; record_attempt
        must be called at least once before this is meaningful."""
        blocked = self._attempt_history(task_id)
        return check_gate_floor([CaseTrials(case_id=task_id, blocked=blocked)])


def run_iteration(
    store: RalphTaskStore,
    task_id: str,
    implement_and_test_fn: Callable[[str], bool],
    *,
    before_test_src: Optional[str] = None,
    after_test_src: Optional[str] = None,
    implementation_changed: bool = True,
    max_attempts_before_structural_check: int = 3,
) -> IterationResult:
    """Runs exactly one pass of the loop against one task:
    implement -> test -> (optionally check for test-softening) ->
    record -> decide DONE / RETRYING / BLOCKED.

    `implement_and_test_fn(task_id) -> bool` is the caller's own
    implement-then-run-tests step (what it actually does is out of
    scope for this module, same as orchestration-decision-engine's
    Router only ever dispatching to a caller-registered producer).

    If `before_test_src`/`after_test_src` are given, a claimed pass is
    checked against test_integrity_guard's same_session_risk() before
    being trusted -- a pass reached by weakening the test rather than
    fixing the implementation is rejected and recorded as a FAILED
    attempt instead, with `rejected_as_softened=True` on the result.

    `max_attempts_before_structural_check` defaults to 3, not 1 -- a
    REAL BUG FOUND AND FIXED while testing this build's own first draft:
    gate_floor_checker's `never_cleared` is true for ANY case whose
    recorded trials never include a pass, so checking it after a single
    failed attempt classifies every ordinary retry-needing task as
    FAIL_STRUCTURAL immediately, defeating the point of retrying at
    all. gate_floor_checker's own source material explicitly states
    "three trials is few" as a caveat on how much a small trial batch
    can prove -- this module treats that number as the floor before
    even tentatively trusting a structural read, not as an arbitrary
    choice.
    """
    claimed_passed = implement_and_test_fn(task_id)

    rejected_as_softened = False
    if claimed_passed and before_test_src is not None and after_test_src is not None:
        integrity = compare_test_files(before_test_src, after_test_src)
        test_softened = not integrity.is_clean
        if same_session_risk(implementation_changed, test_softened):
            rejected_as_softened = True
            claimed_passed = False  # the real code was never actually fixed; don't credit it

    store.record_attempt(task_id, claimed_passed)
    attempts = store.attempt_count_of(task_id)

    if claimed_passed:
        store.mark_done(task_id)
        return IterationResult(task_id, True, rejected_as_softened, attempts, "DONE")

    if attempts < max_attempts_before_structural_check:
        return IterationResult(task_id, False, rejected_as_softened, attempts, "RETRYING")

    report = store.gate_floor_report(task_id)
    if report.verdict == "FAIL_STRUCTURAL":
        store.mark_blocked(task_id)
        return IterationResult(task_id, False, rejected_as_softened, attempts, "BLOCKED")
    return IterationResult(task_id, False, rejected_as_softened, attempts, "RETRYING")


def run_until_exhausted(
    store: RalphTaskStore,
    implement_and_test_fn: Callable[[str], bool],
    *,
    max_passes: int = 1000,
    max_attempts_before_structural_check: int = 3,
) -> list[IterationResult]:
    """The actual Ralph loop: picks one task per pass (never more), runs
    it, and repeats until select_next_task() raises NoPendingTasks --
    which happens exactly when every task is DONE or BLOCKED (the
    article's own "until the completion criteria are met or a stopping
    condition is reached," step 6). `max_passes` is a hard safety cap
    independent of any per-task retry logic, same belt-and-braces role
    orchestration-decision-engine's own max_cycles plays."""
    results: list[IterationResult] = []
    for _ in range(max_passes):
        try:
            task_id = store.select_next_task()
        except NoPendingTasks:
            break
        results.append(
            run_iteration(
                store, task_id, implement_and_test_fn,
                max_attempts_before_structural_check=max_attempts_before_structural_check,
            )
        )
    return results
