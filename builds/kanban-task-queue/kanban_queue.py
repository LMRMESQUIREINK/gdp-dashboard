"""Kanban-style multi-task queue.

Generalizes the article's own section 6 ("Work with queues instead of
infinite loops", "Matt Pocock's Agentic Engineering Workflow",
vijayasekhardeepak.com):

    BACKLOG -> READY -> IN PROGRESS -> REVIEW -> DONE

    "Each task moves through a defined process. The agent picks up an
    available task, implements it, and submits the result for review.
    If the implementation fails, the task returns to the appropriate
    state... This also makes parallel execution easier. Multiple agents
    can work on independent tasks without every agent attempting to
    control the entire project... You still need to manage dependencies
    and avoid conflicting changes to shared files."

The article never specifies, in code-checkable terms:
  (a) which state a failed review actually returns to,
  (b) how "managing dependencies" is enforced, or
  (c) how two agents claiming from the same pool avoid claiming the
      same task twice.

This build makes all three explicit and concurrency-safe, rather than
leaving them as prose. The dependency convention (a task declaring the
tasks that block it) is lifted directly from a real primary source this
project already read in full: `mattpocock/skills`'
`skills/engineering/to-tickets/SKILL.md` -- "Break a plan, spec, or
conversation into a set of tickets: tracer-bullet vertical slices, each
declaring the tickets that block it."

Deliberate design decisions, stated plainly rather than silently picked:

- A review failure may route a task to IN_PROGRESS (minor fix, same
  claim kept), READY (back in the shared pool, claim cleared), or
  BACKLOG (needs rescoping, claim cleared). The caller names which --
  this module does not guess from the failure reason.
- Moving a task INTO BACKLOG never auto-promotes it back out, even if
  its blockers are still satisfied -- that would be a pointless instant
  bounce. Re-entering the pool after a BACKLOG stay always needs an
  explicit `promote_ready()` call. The only automatic promotion is the
  forward one: completing a task (DONE) rescans every BACKLOG task that
  named it as a blocker and promotes the ones whose blockers are now
  all satisfied.
- A READY task can be claimed by exactly one agent at a time. Claiming
  is a single atomic database transaction, proven safe under real
  concurrent threads, not just assumed from the code's shape.
"""

from __future__ import annotations

import sqlite3
import threading
import time
import uuid
from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class TaskStatus(Enum):
    BACKLOG = "backlog"
    READY = "ready"
    IN_PROGRESS = "in_progress"
    REVIEW = "review"
    DONE = "done"


class TaskQueueError(Exception):
    """Base error for invalid queue operations."""


class UnknownTaskError(TaskQueueError):
    pass


class InvalidTransitionError(TaskQueueError):
    pass


class BlockersNotDoneError(TaskQueueError):
    pass


class NoReadyTaskError(TaskQueueError):
    """Raised by claim_next_ready() when the READY pool is empty."""


class WrongClaimantError(TaskQueueError):
    """Raised when an agent operates on a task it did not claim."""


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    status: TaskStatus
    blocked_by: tuple[str, ...]
    claimed_by: str | None
    created_at: float
    updated_at: float


_VALID_REVIEW_FAIL_TARGETS = (
    TaskStatus.IN_PROGRESS,
    TaskStatus.READY,
    TaskStatus.BACKLOG,
)


class KanbanQueue:
    """A durable, concurrency-safe Kanban task queue, SQLite+WAL backed
    (same journaling convention as `/builds/agent-checkpoint-layer/` and
    `/builds/ralph-loop-runner/` in this project)."""

    def __init__(self, db_path: str | Path):
        self._path = str(db_path)
        self._conn = sqlite3.connect(
            self._path, check_same_thread=False, timeout=30.0
        )
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._lock = threading.RLock()
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    status TEXT NOT NULL,
                    claimed_by TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS blockers (
                    task_id TEXT NOT NULL,
                    blocker_id TEXT NOT NULL,
                    PRIMARY KEY (task_id, blocker_id)
                )
                """
            )
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # --- internal helpers -------------------------------------------------

    def _row_to_task(self, row, blocked_by: tuple[str, ...]) -> Task:
        return Task(
            id=row[0],
            title=row[1],
            status=TaskStatus(row[2]),
            blocked_by=blocked_by,
            claimed_by=row[3],
            created_at=row[4],
            updated_at=row[5],
        )

    def _fetch_blockers(self, task_id: str) -> tuple[str, ...]:
        cur = self._conn.execute(
            "SELECT blocker_id FROM blockers WHERE task_id = ? ORDER BY blocker_id",
            (task_id,),
        )
        return tuple(r[0] for r in cur.fetchall())

    def _fetch_task_row(self, task_id: str):
        cur = self._conn.execute(
            "SELECT id, title, status, claimed_by, created_at, updated_at "
            "FROM tasks WHERE id = ?",
            (task_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise UnknownTaskError(f"no task with id {task_id!r}")
        return row

    def _blockers_all_done(self, task_id: str) -> bool:
        blockers = self._fetch_blockers(task_id)
        if not blockers:
            return True
        placeholders = ",".join("?" for _ in blockers)
        cur = self._conn.execute(
            f"SELECT COUNT(*) FROM tasks WHERE id IN ({placeholders}) AND status != ?",
            (*blockers, TaskStatus.DONE.value),
        )
        (not_done_count,) = cur.fetchone()
        return not_done_count == 0

    # --- public API ---------------------------------------------------

    def add_task(self, title: str, blocked_by: list[str] | None = None) -> str:
        """Add a new task, always starting in BACKLOG. Blockers, if any,
        must already exist as task ids."""
        task_id = str(uuid.uuid4())
        now = time.time()
        blocked_by = blocked_by or []
        with self._lock:
            for b in blocked_by:
                self._fetch_task_row(b)  # raises UnknownTaskError if missing
            self._conn.execute(
                "INSERT INTO tasks (id, title, status, claimed_by, created_at, updated_at) "
                "VALUES (?, ?, ?, NULL, ?, ?)",
                (task_id, title, TaskStatus.BACKLOG.value, now, now),
            )
            for b in blocked_by:
                self._conn.execute(
                    "INSERT INTO blockers (task_id, blocker_id) VALUES (?, ?)",
                    (task_id, b),
                )
            self._conn.commit()
        return task_id

    def get_task(self, task_id: str) -> Task:
        with self._lock:
            row = self._fetch_task_row(task_id)
            return self._row_to_task(row, self._fetch_blockers(task_id))

    def list_by_status(self, status: TaskStatus) -> list[Task]:
        with self._lock:
            cur = self._conn.execute(
                "SELECT id, title, status, claimed_by, created_at, updated_at "
                "FROM tasks WHERE status = ? ORDER BY created_at",
                (status.value,),
            )
            rows = cur.fetchall()
            return [self._row_to_task(r, self._fetch_blockers(r[0])) for r in rows]

    def promote_ready(self, task_id: str) -> None:
        """BACKLOG -> READY. Requires every blocker to be DONE. The only
        way a task leaves BACKLOG, whether on first entry or after being
        sent back here by a failed review."""
        with self._lock:
            row = self._fetch_task_row(task_id)
            status = TaskStatus(row[2])
            if status is not TaskStatus.BACKLOG:
                raise InvalidTransitionError(
                    f"task {task_id!r} is {status.value!r}, not backlog"
                )
            if not self._blockers_all_done(task_id):
                raise BlockersNotDoneError(
                    f"task {task_id!r} has unfinished blockers"
                )
            now = time.time()
            self._conn.execute(
                "UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?",
                (TaskStatus.READY.value, now, task_id),
            )
            self._conn.commit()

    def claim_next_ready(self, agent_id: str) -> Task:
        """Atomically claim one READY task and move it to IN_PROGRESS.
        Concurrency-safe: under real concurrent callers, each READY task
        is claimed by exactly one agent, never two."""
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                cur = self._conn.execute(
                    "SELECT id FROM tasks WHERE status = ? ORDER BY created_at LIMIT 1",
                    (TaskStatus.READY.value,),
                )
                row = cur.fetchone()
                if row is None:
                    raise NoReadyTaskError("no ready task available")
                task_id = row[0]
                now = time.time()
                self._conn.execute(
                    "UPDATE tasks SET status = ?, claimed_by = ?, updated_at = ? "
                    "WHERE id = ?",
                    (TaskStatus.IN_PROGRESS.value, agent_id, now, task_id),
                )
                self._conn.execute("COMMIT")
            except Exception:
                self._conn.execute("ROLLBACK")
                raise
            return self.get_task(task_id)

    def submit_for_review(self, task_id: str, agent_id: str) -> None:
        """IN_PROGRESS -> REVIEW. Only the claiming agent may submit."""
        with self._lock:
            row = self._fetch_task_row(task_id)
            status = TaskStatus(row[2])
            if status is not TaskStatus.IN_PROGRESS:
                raise InvalidTransitionError(
                    f"task {task_id!r} is {status.value!r}, not in_progress"
                )
            if row[3] != agent_id:
                raise WrongClaimantError(
                    f"task {task_id!r} is claimed by {row[3]!r}, not {agent_id!r}"
                )
            now = time.time()
            self._conn.execute(
                "UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?",
                (TaskStatus.REVIEW.value, now, task_id),
            )
            self._conn.commit()

    def review_pass(self, task_id: str) -> list[str]:
        """REVIEW -> DONE. Returns the list of task ids auto-promoted to
        READY as a result (their blockers are now all satisfied)."""
        with self._lock:
            row = self._fetch_task_row(task_id)
            status = TaskStatus(row[2])
            if status is not TaskStatus.REVIEW:
                raise InvalidTransitionError(
                    f"task {task_id!r} is {status.value!r}, not review"
                )
            now = time.time()
            self._conn.execute(
                "UPDATE tasks SET status = ?, claimed_by = NULL, updated_at = ? "
                "WHERE id = ?",
                (TaskStatus.DONE.value, now, task_id),
            )
            self._conn.commit()
            return self._auto_promote_dependents(task_id)

    def _auto_promote_dependents(self, done_task_id: str) -> list[str]:
        cur = self._conn.execute(
            "SELECT DISTINCT task_id FROM blockers WHERE blocker_id = ?",
            (done_task_id,),
        )
        candidates = [r[0] for r in cur.fetchall()]
        promoted: list[str] = []
        for cand in candidates:
            row = self._fetch_task_row(cand)
            if TaskStatus(row[2]) is not TaskStatus.BACKLOG:
                continue
            if self._blockers_all_done(cand):
                now = time.time()
                self._conn.execute(
                    "UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?",
                    (TaskStatus.READY.value, now, cand),
                )
                self._conn.commit()
                promoted.append(cand)
        return promoted

    def review_fail(self, task_id: str, return_to: TaskStatus) -> None:
        """REVIEW -> one of IN_PROGRESS / READY / BACKLOG, caller's
        choice. IN_PROGRESS keeps the existing claim; READY and BACKLOG
        clear it."""
        if return_to not in _VALID_REVIEW_FAIL_TARGETS:
            raise InvalidTransitionError(
                f"review_fail must return to one of "
                f"{[s.value for s in _VALID_REVIEW_FAIL_TARGETS]}, got "
                f"{return_to.value!r}"
            )
        with self._lock:
            row = self._fetch_task_row(task_id)
            status = TaskStatus(row[2])
            if status is not TaskStatus.REVIEW:
                raise InvalidTransitionError(
                    f"task {task_id!r} is {status.value!r}, not review"
                )
            now = time.time()
            if return_to is TaskStatus.IN_PROGRESS:
                self._conn.execute(
                    "UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?",
                    (TaskStatus.IN_PROGRESS.value, now, task_id),
                )
            else:
                self._conn.execute(
                    "UPDATE tasks SET status = ?, claimed_by = NULL, updated_at = ? "
                    "WHERE id = ?",
                    (return_to.value, now, task_id),
                )
            self._conn.commit()
