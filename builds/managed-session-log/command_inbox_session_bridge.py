"""Wires /builds/command-inbox's idempotent-admission settle() outcome
into this build's durable session-event log -- the same move
background_handoff_bridge.py already made for a different mechanism
(/builds/blocking-background-handoff's BlockingHandoff) -- see
/notes/zcode-command-inbox-analysis.md.

This now closes the loop both ways, not just the write side:

- `on_settle` (write path) appends every real settle() outcome as a
  durable `command_settled` session event, now including the command's
  own `request_identity` (command_inbox.py's `on_settle` hook widened
  from 3 args to 4 specifically to make this possible -- see that
  module's own docstring).
- `make_fallback_from_session_store` (read path) reads that SAME
  durable log back: given `(bucket, command_id)`, it scans the
  session's `command_settled` events for a match and returns
  `{"ack": ..., "request_identity": ...}` -- a real `CommandInbox`
  `fallback_chain` callback, not a stand-in.

Before this round, the same-day move (write every settle to the
durable log) and the within-a-week move (consult a durable fallback on
an in-memory miss) were each built and tested on their own, but never
actually composed: `test_command_inbox.py`'s own fallback tests used a
synthetic in-memory `dict` as the "durable store," never this build's
real SQLite-backed SessionStore. `make_session_backed_inbox` below
wires BOTH together on one CommandInbox: a command that's genuinely
been evicted from the in-memory settled LRU resolves correctly by
reading back the SAME event this module itself durably wrote when the
command first settled -- a real round trip through SQLite, not two
separately-tested halves taken on faith to compose.

Without any of this, a command's real final fact would live ONLY in
CommandInbox's in-memory settled/live tiers: if the process holding
that CommandInbox restarts, or enough churn evicts the entry, or a
caller just wants "what did this command's session actually do" as
part of ordinary session history, there'd be nothing to read.
`command_inbox.py` is copied in unmodified from /builds/command-inbox.

Deliberate, stated scope limit: `make_fallback_from_session_store`
scans a session's WHOLE event history on every miss (no secondary
index on `command_id` -- `managed_session.py` has none, and adding one
is out of proportion to this move). Fine at this build's scale; a
session with a very long real history would want an index before this
pattern is used for real volume.
"""

from __future__ import annotations

from typing import Callable, Optional

from command_inbox import CommandInbox, Decision
from managed_session import SessionStore

COMMAND_SETTLED_KIND = "command_settled"

GLOBAL_SESSION_KEY = "@global"


def _bucket_to_session_id(bucket: Optional[str]) -> str:
    return bucket if bucket is not None else GLOBAL_SESSION_KEY


def make_fallback_from_session_store(
    session_store: SessionStore,
) -> Callable[[str, str], Optional[dict]]:
    """A real `CommandInbox` `fallback_chain` callback reading this
    build's own durable event log. `bucket` here is CommandInbox's own
    internal bucket string (a real session_id, or its GLOBAL_BUCKET
    constant) -- which is exactly `GLOBAL_SESSION_KEY`'s own value, so
    no translation is needed between the two modules' global-bucket
    conventions."""

    def fallback(bucket: str, command_id: str) -> Optional[dict]:
        for event in session_store.get_events(bucket, kinds=(COMMAND_SETTLED_KIND,)):
            if event.payload.get("command_id") == command_id:
                found = {"ack": event.payload["final_ack"]}
                identity = event.payload.get("request_identity")
                if identity is not None:
                    found["request_identity"] = identity
                return found
        return None

    return fallback


def make_session_backed_inbox(
    decide: Callable[[str, dict], Decision],
    session_store: SessionStore,
    settled_limit: int = 512,
) -> CommandInbox:
    """A CommandInbox whose every real settle() (never a duplicate-retry
    ack, never a plain reject/noop ack -- only a command that actually
    EXECUTED and then settled) also appends a durable session event, kind
    `command_settled`, AND whose own `fallback_chain` reads that same
    durable log back on an in-memory miss -- the real settle-then-
    recover round trip, not two independently-tested halves.

    One CommandInbox instance here serves every session (its own buckets
    already separate them); `session_id=None` commands are logged under
    `GLOBAL_SESSION_KEY` rather than silently dropped, since
    SessionStore.emit_event requires a real session_id string."""

    def on_settle(
        session_id: Optional[str], command_id: str, final_ack: dict, request_identity: Optional[str]
    ) -> None:
        session_store.emit_event(
            _bucket_to_session_id(session_id),
            kind=COMMAND_SETTLED_KIND,
            payload={
                "command_id": command_id,
                "final_ack": final_ack,
                "request_identity": request_identity,
            },
        )

    return CommandInbox(
        decide=decide,
        settled_limit=settled_limit,
        on_settle=on_settle,
        fallback_chain=(make_fallback_from_session_store(session_store),),
    )
