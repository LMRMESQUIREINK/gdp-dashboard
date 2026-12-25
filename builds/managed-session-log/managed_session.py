"""A durable, append-only session event log, independently reimplemented
from Anthropic's real "Scaling Managed Agents: Decoupling the brain
from the hands" (anthropic.com/engineering/managed-agents, published
Apr 8, 2026) -- see /notes/scaling-managed-agents-analysis.md for the
source round that verified every primitive name/signature used here
directly against the primary article before this module was written.

The article's own sharpest, most load-bearing idea, reproduced here as
an enforced property rather than left as a design note: "The session
stores what happened. The harness decides what Claude needs to see
next." Concretely:

- `emit_event(session_id, event)` appends one event to a durable,
  monotonically-numbered log. Nothing is ever edited or deleted.
- `get_events(session_id, start=None, end=None)` returns a POSITIONAL
  SLICE of that log (the article's own phrase) -- the harness decides
  which slice to read, the store never decides for it.
- `get_session(session_id)` returns the session's metadata (status,
  the highest sequence number recorded) without forcing a full replay.
- `wake(session_id)` is how a BRAND NEW harness process recovers a
  session a crashed harness was working on: it reads the durable log
  directly, with no dependency on the dead process's own memory.
- `build_context_window(...)` is one concrete "harness decides" policy
  (a tail window) built on top of `get_events()` -- proving the full
  history is never lost even when only a recent slice is sent to the
  model.

The separate "hands" side (`execute`/`provision`) is kept intentionally
thin: a stable two-function interface the harness calls through,
so a sandbox crash surfaces as an ordinary tool-call error the harness
can hand back to the model, never as a harness crash.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


class SessionNotFound(Exception):
    pass


class SandboxExecutionError(Exception):
    """What `execute()` raises when the hands side fails. The harness
    catches this and reports it back to the model as a tool-call
    error -- it must never propagate into a harness crash."""


@dataclass(frozen=True)
class Event:
    seq: int
    session_id: str
    kind: str  # "model_request" | "model_response" | "tool_call" | "tool_result" | ...
    payload: dict
    recorded_at: float


@dataclass(frozen=True)
class SessionMetadata:
    session_id: str
    status: str  # "active" | "ended"
    last_seq: int


@dataclass(frozen=True)
class SessionHandle:
    """What `wake()` returns: enough to resume without ever having
    seen the dead harness's own in-memory state."""

    session_id: str
    last_seq: int

    def events_since_wake(self, store: "SessionStore") -> list[Event]:
        return store.get_events(self.session_id, start=self.last_seq + 1)


class SessionStore:
    """SQLite-backed, write-ahead-log journal mode -- same durability
    convention this project already uses for a stage-based checkpoint
    log (`/builds/agent-checkpoint-layer/`) and a Mandate store
    (`/builds/policy-control-plane/`), applied here to a general,
    open-ended append-only event stream instead of a fixed set of
    named stages."""

    def __init__(self, db_path: str | Path):
        # check_same_thread=False + a lock: a caller may legitimately
        # emit an event from a background thread (e.g. a backgrounded
        # tool call's own completion watcher in
        # background_handoff_bridge.py), not only from the thread that
        # opened this store -- found by actually running that bridge,
        # not assumed safe from the single-threaded tests alone.
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._lock = threading.RLock()
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                session_id TEXT NOT NULL,
                seq INTEGER NOT NULL,
                kind TEXT NOT NULL,
                payload TEXT NOT NULL,
                recorded_at REAL NOT NULL,
                PRIMARY KEY (session_id, seq)
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                status TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def _ensure_session(self, session_id: str) -> None:
        self._conn.execute(
            "INSERT OR IGNORE INTO sessions (session_id, status) VALUES (?, 'active')",
            (session_id,),
        )

    def emit_event(self, session_id: str, kind: str, payload: dict) -> Event:
        """Append one event. Never edits or removes an earlier one."""
        with self._lock:
            self._ensure_session(session_id)
            row = self._conn.execute(
                "SELECT COALESCE(MAX(seq), 0) FROM events WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            seq = row[0] + 1
            recorded_at = time.time()
            self._conn.execute(
                "INSERT INTO events (session_id, seq, kind, payload, recorded_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (session_id, seq, kind, json.dumps(payload), recorded_at),
            )
            self._conn.commit()
            return Event(seq=seq, session_id=session_id, kind=kind, payload=payload, recorded_at=recorded_at)

    def end_session(self, session_id: str) -> None:
        with self._lock:
            self._ensure_session(session_id)
            self._conn.execute(
                "UPDATE sessions SET status = 'ended' WHERE session_id = ?", (session_id,)
            )
            self._conn.commit()

    def get_session(self, session_id: str) -> SessionMetadata:
        with self._lock:
            row = self._conn.execute(
                "SELECT status FROM sessions WHERE session_id = ?", (session_id,)
            ).fetchone()
            if row is None:
                raise SessionNotFound(session_id)
            last_seq_row = self._conn.execute(
                "SELECT COALESCE(MAX(seq), 0) FROM events WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            return SessionMetadata(session_id=session_id, status=row[0], last_seq=last_seq_row[0])

    def get_events(
        self,
        session_id: str,
        start: int | None = None,
        end: int | None = None,
        kinds: tuple[str, ...] | None = None,
    ) -> list[Event]:
        """A POSITIONAL SLICE of the event stream -- the article's own
        term. `start`/`end` are inclusive sequence numbers; omitting
        either leaves that side of the slice open. `kinds` filters by
        event kind without changing sequence numbering, so a filtered
        read still reports each event's true original `seq`."""
        clauses = ["session_id = ?"]
        params: list[Any] = [session_id]
        if start is not None:
            clauses.append("seq >= ?")
            params.append(start)
        if end is not None:
            clauses.append("seq <= ?")
            params.append(end)
        if kinds is not None:
            clauses.append(f"kind IN ({','.join('?' for _ in kinds)})")
            params.extend(kinds)
        with self._lock:
            rows = self._conn.execute(
                f"SELECT seq, kind, payload, recorded_at FROM events "
                f"WHERE {' AND '.join(clauses)} ORDER BY seq ASC",
                params,
            ).fetchall()
        return [
            Event(seq=r[0], session_id=session_id, kind=r[1], payload=json.loads(r[2]), recorded_at=r[3])
            for r in rows
        ]

    def wake(self, session_id: str) -> SessionHandle:
        """How a brand-new harness process recovers a session a
        crashed harness was working on. This reads ONLY the durable
        log -- it has no access to, and makes no assumption about,
        whatever the dead process held in memory."""
        meta = self.get_session(session_id)
        return SessionHandle(session_id=session_id, last_seq=meta.last_seq)


def build_context_window(
    store: SessionStore,
    session_id: str,
    tail: int,
) -> list[Event]:
    """One concrete "the harness decides what Claude needs to see
    next" policy: the last `tail` events. Proves the distinction the
    article draws directly -- this function's OUTPUT can omit older
    events from what gets sent to the model, but the STORE never
    forgets them; `get_events()` can always retrieve them on demand."""
    meta = store.get_session(session_id)
    start = max(1, meta.last_seq - tail + 1)
    return store.get_events(session_id, start=start, end=meta.last_seq)


# --- The "hands" side: a stable, swappable two-function interface. ---


class Hands:
    """A minimal stand-in for a real sandbox/tool execution
    environment. `execute()` failing raises `SandboxExecutionError`,
    which the harness must catch and report back to the model as a
    tool-call error -- never let it crash the harness itself. This
    class holds no credentials; a real tool implementation resolves
    its own credential at call time (this project's existing
    object-capability vault, `/builds/policy-control-plane/
    policy/redaction_vault.py`'s `PIIVault`, already implements that
    isolation pattern and is not duplicated here)."""

    def __init__(self) -> None:
        self._tools: dict[str, Callable[[Any], str]] = {}

    def register(self, name: str, fn: Callable[[Any], str]) -> None:
        self._tools[name] = fn

    def execute(self, name: str, input: Any) -> str:
        if name not in self._tools:
            raise SandboxExecutionError(f"no tool registered under {name!r}")
        try:
            return self._tools[name](input)
        except SandboxExecutionError:
            raise
        except Exception as exc:  # noqa: BLE001 -- deliberately wraps any tool failure
            raise SandboxExecutionError(f"{name} failed: {exc}") from exc

    def provision(self, resources: dict) -> str:
        """Reinitializes a fresh execution environment from a
        standard recipe. Returns an opaque container id the caller
        never needs to interpret."""
        return f"container-{abs(hash(json.dumps(resources, sort_keys=True)))}"
