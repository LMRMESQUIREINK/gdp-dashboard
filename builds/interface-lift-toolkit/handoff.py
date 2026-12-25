"""
Block-then-background tool-call handoff, with idempotent async notice
delivery that survives a crash of the process that started the call.

Reimplements, independently and from reading the real source directly (not
copied), the mechanism in opencode's `packages/core/src/codemode/job.ts` +
`handoff-signal.ts` + `tool.ts` (anomalyco/opencode, MIT): a long-running
tool call blocks on its own result up to a timeout. If the work finishes in
time, the caller gets it directly. If not, the call does NOT fail or keep
blocking -- it returns immediately with an explicit "moved to the
background, don't poll/sleep/run it again" message, and the real result is
delivered later as an async notice. If the owning process dies while the
job is still live, the job is not lost and not wrongly reported as
cancelled: either it is "parked" for a resuming process to finish watching
and deliver the one true outcome, or -- if no resume will ever come -- it
is settled once, honestly, as a restart interruption.

Three endings are kept structurally distinct, matching the real source's
own distinction between a loud caller cancel, a quiet session-teardown
cancel (no notice, must not wake anything), and a restart interruption
(never reported as "cancelled" -- the job was not cancelled, the process
watching it just changed):

  - cancel(job_id, caller=True)   -> loud: settles "cancelled", one notice
  - cancel(job_id, caller=False)  -> quiet: settles "cancelled", NO notice
  - park_for_restart(job_id)      -> neither; the real work keeps running
                                      and is picked up by resume_at_boot()
  - discard_parked(job_id)        -> a parked job whose resume will never
                                      come settles once as a restart
                                      failure, not silently lost

Notice delivery is idempotent: the notice id is derived purely from the
job id (same property as the real `noticeID`), and the store only ever
keeps the first delivery for a given id -- so a notice written just before
a crash and a notice written again by a resume never produce two notices.
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from server_handoff import HandoffRefused, REFUSED_MESSAGE, ServerHandoff


DONT_POLL_TEMPLATE = (
    "Script {id} is still running after {waited} and moved to the background. "
    "You'll be notified when it finishes. Don't poll, sleep, or run it again."
)

RESTART_INTERRUPTED_MESSAGE = "Interrupted by server restart."

# Statuses a job can carry in the store. "backgrounded" and "parked" are
# both non-terminal: the job is still alive somewhere, just not being
# watched by a blocking caller right now.
NON_TERMINAL_STATUSES = ("running", "backgrounded", "parked")
TERMINAL_STATUSES = ("completed", "error", "cancelled")


def notice_id(job_id: str) -> str:
    """Deterministic: recomputing this for the same job id always gives the
    same string, so a notice from a crashed attempt and one from the
    resume that finishes it collapse onto one row."""
    return f"ntc_{job_id}"


# --------------------------------------------------------------------------
# Recovery descriptor: enough to reattach to a job's real underlying work
# from a brand-new process, the same role the real `recovery` field plays.
# --------------------------------------------------------------------------


@dataclass
class Recovery:
    """Describes work running in a detached OS subprocess, independent of
    the process that started it -- so the work genuinely survives a crash
    of the harness, the same property the real codemode jobs rely on."""

    pid: int
    done_marker: str

    def to_json(self) -> str:
        return json.dumps({"pid": self.pid, "done_marker": self.done_marker})

    @staticmethod
    def from_json(text: str) -> "Recovery":
        data = json.loads(text)
        return Recovery(pid=data["pid"], done_marker=data["done_marker"])


def start_detached(cmd: list[str], done_marker: Path, cwd: Optional[str] = None) -> Recovery:
    """Launches `cmd` as a real detached subprocess (its own session, so it
    is not a child the parent's death would kill) that is expected to write
    a JSON outcome to `done_marker` when it finishes."""
    import subprocess

    if done_marker.exists():
        done_marker.unlink()
    proc = subprocess.Popen(cmd, cwd=cwd, start_new_session=True)
    return Recovery(pid=proc.pid, done_marker=str(done_marker))


def watch_until_done(recovery: Recovery, poll_interval: float = 0.02, timeout: Optional[float] = None) -> dict:
    """Blocks until the real detached process's done-marker file appears,
    from ANY process -- this is what both the original waiter and a
    resumed one call."""
    marker = Path(recovery.done_marker)
    deadline = None if timeout is None else time.monotonic() + timeout
    while not marker.exists():
        if deadline is not None and time.monotonic() >= deadline:
            raise TimeoutError(f"{recovery.done_marker} never appeared")
        time.sleep(poll_interval)
    return json.loads(marker.read_text())


# --------------------------------------------------------------------------
# Durable store
# --------------------------------------------------------------------------


class JobStore:
    """SQLite + WAL, matching this project's existing checkpoint/ledger
    convention (agent-checkpoint-layer, run-terminal-ledger): one real
    write-ahead-log journal plus an explicit status column, not an
    in-memory dict that a crash would simply erase."""

    def __init__(self, path: str):
        self.path = path
        # The watcher thread that detects a background job's real
        # completion settles it directly, from its own thread -- so this
        # connection must be usable across threads, serialized by a lock
        # (sqlite3 connections are not safe for concurrent use even with
        # check_same_thread off).
        self._conn = sqlite3.connect(path, timeout=30, check_same_thread=False)
        self._lock = threading.RLock()
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                recovery_json TEXT,
                output TEXT,
                error TEXT,
                quiet INTEGER NOT NULL DEFAULT 0,
                time_created REAL NOT NULL,
                time_updated REAL NOT NULL
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS notices (
                notification_id TEXT PRIMARY KEY,
                job_id TEXT NOT NULL,
                body TEXT NOT NULL,
                time_created REAL NOT NULL
            )
            """
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def upsert_job(
        self,
        job_id: str,
        status: str,
        recovery_json: Optional[str] = None,
        output: Optional[str] = None,
        error: Optional[str] = None,
    ) -> None:
        # The DB column is TEXT. The real source's own `output` is always a
        # string; found by actually integrating this against a caller whose
        # tools return dicts (interface-lift-toolkit's background_tool_
        # wrapper.py) that a plain string column can't bind a dict to.
        # JSON-encode anything that isn't already a string so persisting an
        # arbitrary JSON-serializable outcome never crashes -- a plain
        # string is stored exactly as before, unchanged.
        output_text = output if output is None or isinstance(output, str) else json.dumps(output, default=str)
        with self._lock:
            now = time.time()
            existing = self._get_job_locked(job_id)
            if existing is None:
                self._conn.execute(
                    "INSERT INTO jobs (id, status, recovery_json, output, error, time_created, time_updated) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (job_id, status, recovery_json, output_text, error, now, now),
                )
            else:
                self._conn.execute(
                    "UPDATE jobs SET status=?, "
                    "recovery_json=COALESCE(?, recovery_json), "
                    "output=COALESCE(?, output), "
                    "error=COALESCE(?, error), "
                    "time_updated=? WHERE id=?",
                    (status, recovery_json, output_text, error, now, job_id),
                )
            self._conn.commit()

    def _get_job_locked(self, job_id: str) -> Optional[dict]:
        row = self._conn.execute(
            "SELECT id, status, recovery_json, output, error, quiet FROM jobs WHERE id=?",
            (job_id,),
        ).fetchone()
        if row is None:
            return None
        return {
            "id": row[0],
            "status": row[1],
            "recovery_json": row[2],
            "output": row[3],
            "error": row[4],
            "quiet": bool(row[5]),
        }

    def get_job(self, job_id: str) -> Optional[dict]:
        with self._lock:
            return self._get_job_locked(job_id)

    def mark_quiet(self, job_id: str) -> None:
        with self._lock:
            self._conn.execute("UPDATE jobs SET quiet=1 WHERE id=?", (job_id,))
            self._conn.commit()

    def is_quiet(self, job_id: str) -> bool:
        with self._lock:
            job = self._get_job_locked(job_id)
            return bool(job and job["quiet"])

    def pending_jobs(self) -> list[dict]:
        """Jobs still alive somewhere (not yet terminally settled), with a
        recovery descriptor to reattach to -- what a boot-time resume
        scans."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT id FROM jobs WHERE status IN (?, ?, ?) AND recovery_json IS NOT NULL",
                NON_TERMINAL_STATUSES,
            ).fetchall()
            return [self._get_job_locked(r[0]) for r in rows]

    def deliver_notice(self, job_id: str, body: str) -> bool:
        """Idempotent: returns True only if this call actually inserted a
        new notice. A second delivery attempt for the same job id (e.g.
        a resume re-delivering what a crash may already have written) is a
        safe no-op, never a duplicate and never an error."""
        with self._lock:
            try:
                self._conn.execute(
                    "INSERT INTO notices (notification_id, job_id, body, time_created) VALUES (?, ?, ?, ?)",
                    (notice_id(job_id), job_id, body, time.time()),
                )
                self._conn.commit()
                return True
            except sqlite3.IntegrityError:
                return False

    def notices_for(self, job_id: str) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT notification_id, body, time_created FROM notices WHERE job_id=? ORDER BY time_created",
                (job_id,),
            ).fetchall()
            return [{"notification_id": r[0], "body": r[1], "time_created": r[2]} for r in rows]


# --------------------------------------------------------------------------
# The handoff mechanism itself
# --------------------------------------------------------------------------


def _notice_body(job_id: str, outcome: dict) -> str:
    status = outcome.get("status", "completed")
    if status == "cancelled":
        return f'Script {job_id} was cancelled.'
    if status == "error":
        return f'Script {job_id} failed: {outcome.get("error", "unknown error")}'
    return f'Script {job_id} finished: {outcome.get("output", "")}'


@dataclass
class BlockingHandoff:
    store: JobStore
    # Called exactly once per job, only on a genuine (non-duplicate) real
    # notice delivery -- never on a quiet settle, never a second time for
    # the same job across a crash+resume. Lets a caller (e.g. a durable
    # session-event log) treat a real notice as a real event, without
    # this module knowing anything about sessions or logs itself.
    on_notice: Optional[Callable[[str, str], None]] = None
    _events: dict = field(default_factory=dict)
    _outcomes: dict = field(default_factory=dict)

    def start(
        self,
        job_id: str,
        recovery: Recovery,
        handoff_signal: Optional[ServerHandoff] = None,
    ) -> None:
        """Refuses to start a brand-new call at all while `handoff_signal`
        is active -- nothing is persisted, no thread is spawned. This is
        a different situation, with different correct advice, from a
        call already running that times out into the background: here
        nothing happened yet, so the caller should simply retry after
        the restart (see `server_handoff.REFUSED_MESSAGE`)."""
        if handoff_signal is not None and handoff_signal.active():
            raise HandoffRefused(REFUSED_MESSAGE)
        self.store.upsert_job(job_id, status="running", recovery_json=recovery.to_json())
        event = threading.Event()
        self._events[job_id] = event

        # This thread only ever detects completion and records the raw
        # outcome -- it never settles the job or delivers a notice by
        # itself. Whether a notice is ever produced depends entirely on
        # whether the call actually crossed into "backgrounded" (decided
        # in `block`), matching the real source: a call that resolves
        # within its own blocking wait never gets a notificationID at
        # all, so it can never produce one.
        def watcher():
            outcome = watch_until_done(recovery)
            self._outcomes[job_id] = outcome
            event.set()

        threading.Thread(target=watcher, daemon=True).start()

    def block(self, job_id: str, timeout_seconds: float):
        """Returns ("finished", outcome) if the work completed within the
        timeout, or ("backgrounded", message) if it did not -- the message
        is the exact text a model would see, explicitly telling it not to
        poll, sleep, or re-run the call."""
        event = self._events[job_id]
        finished = event.wait(timeout_seconds)
        if finished:
            # Settles the job's recorded status, but -- deliberately --
            # never delivers a notice: nothing is waiting to be woken,
            # since the caller is about to receive this result directly.
            outcome = self._outcomes[job_id]
            self.store.upsert_job(
                job_id,
                status=outcome.get("status", "completed"),
                output=outcome.get("output"),
                error=outcome.get("error"),
            )
            return "finished", outcome
        self.store.upsert_job(job_id, status="backgrounded")

        # Only now is the job eligible to ever produce a notice. A second
        # thread waits (with no timeout this time) for the same
        # completion signal and settles+notifies once it arrives, however
        # long that takes.
        def deliver_when_ready():
            event.wait()
            self._settle(job_id, self._outcomes[job_id])

        threading.Thread(target=deliver_when_ready, daemon=True).start()

        waited = f"{timeout_seconds:g} seconds"
        return "backgrounded", DONT_POLL_TEMPLATE.format(id=job_id, waited=waited)

    def _settle(self, job_id: str, outcome: dict) -> None:
        # First settlement wins: an explicit cancel racing against the
        # background work's own eventual completion must not have its
        # outcome overwritten once the job is already terminal.
        current = self.store.get_job(job_id)
        if current is not None and current["status"] in TERMINAL_STATUSES:
            return
        quiet = self.store.is_quiet(job_id)
        self.store.upsert_job(
            job_id,
            status=outcome.get("status", "completed"),
            output=outcome.get("output"),
            error=outcome.get("error"),
        )
        if quiet:
            return
        body = _notice_body(job_id, outcome)
        delivered = self.store.deliver_notice(job_id, body)
        if delivered and self.on_notice:
            self.on_notice(job_id, body)

    def cancel(self, job_id: str, caller: bool) -> None:
        """caller=True is a loud, explicit cancel: a real notice is
        delivered. caller=False is a quiet session-teardown cancel: the
        job is marked cancelled in the store but produces no notice at
        all, since nothing is left listening to be woken by it."""
        if not caller:
            self.store.mark_quiet(job_id)
        self._settle(job_id, {"status": "cancelled"})

    def park_for_restart(self, job_id: str) -> bool:
        """Called when the owning process is about to die while the job is
        still alive and not yet settled -- whether or not it had already
        timed out into 'backgrounded'. This is NOT a cancel: the real work
        keeps running (it lives in its own detached process), and a
        resuming process is expected to finish watching it and deliver the
        one true outcome. Returns False only if the store itself could not
        be written (e.g. disk gone) -- the caller then has no persisted
        record to resume from at all."""
        try:
            self.store.upsert_job(job_id, status="parked")
            return True
        except sqlite3.Error:
            return False

    def discard_parked(self, job_id: str) -> None:
        """A parked job whose handoff will never be resumed (the restart
        that would have picked it up isn't actually happening). Settles
        it once, honestly, as a restart interruption -- never silently
        left with no outcome at all, and never mislabelled 'cancelled'
        (it wasn't; the process watching it just isn't coming back).

        Only valid on a job that was explicitly parked. A plain
        'running'/'backgrounded' job was never handed to anyone for a
        discard decision -- it can only be resumed, never given up on --
        so discarding one is refused rather than silently accepted."""
        job = self.store.get_job(job_id)
        if job is None or job["status"] != "parked":
            raise ValueError(f"{job_id} is not parked; refusing to discard a job nobody chose to give up on")
        self._settle(job_id, {"status": "error", "error": RESTART_INTERRUPTED_MESSAGE})


def resume_at_boot(
    store: JobStore,
    per_job_timeout: Optional[float] = None,
    on_notice: Optional[Callable[[str, str], None]] = None,
) -> list[str]:
    """Run once at process start. Reattaches to every job the store still
    has a recovery descriptor for and finishes watching it on the real,
    independently-running work, then settles and delivers its notice --
    using the same deterministic notice id, so this can never produce a
    second notice for a job a crashed attempt already notified about.

    `on_notice`, same contract as `BlockingHandoff.on_notice`: called
    exactly once per job, only on a genuine (non-duplicate) delivery."""
    resumed = []
    for job in store.pending_jobs():
        recovery = Recovery.from_json(job["recovery_json"])
        outcome = watch_until_done(recovery, timeout=per_job_timeout)
        quiet = job["quiet"]
        store.upsert_job(
            job["id"],
            status=outcome.get("status", "completed"),
            output=outcome.get("output"),
            error=outcome.get("error"),
        )
        if not quiet:
            body = _notice_body(job["id"], outcome)
            delivered = store.deliver_notice(job["id"], body)
            if delivered and on_notice:
                on_notice(job["id"], body)
        resumed.append(job["id"])
    return resumed
