"""Wires /builds/command-inbox's idempotent-admission settle() outcome
into this build's durable session-event log, the same move
background_handoff_bridge.py already made for a different mechanism
(/builds/blocking-background-handoff's BlockingHandoff) -- see
/notes/zcode-command-inbox-analysis.md.

Without this bridge, a command's real final fact lives ONLY in
CommandInbox's in-memory settled/live tiers: if the process holding that
CommandInbox restarts, or a caller just wants "what did this command's
session actually do" as part of ordinary session history, there's
nothing to read. `command_inbox.py` is copied in unmodified from
/builds/command-inbox (its own constructor-level `on_settle` hook, added
this round specifically to make this wiring possible without reaching
into its private locking/recording internals -- the exact same shape as
BlockingHandoff's pre-existing `on_notice` hook).
"""

from __future__ import annotations

from typing import Callable, Optional

from command_inbox import CommandInbox, Decision
from managed_session import SessionStore

COMMAND_SETTLED_KIND = "command_settled"

GLOBAL_SESSION_KEY = "@global"


def make_session_backed_inbox(
    decide: Callable[[str, dict], Decision],
    session_store: SessionStore,
    settled_limit: int = 512,
) -> CommandInbox:
    """A CommandInbox whose every real settle() (never a duplicate-retry
    ack, never a plain reject/noop ack -- only a command that actually
    EXECUTED and then settled) also appends a durable session event, kind
    `command_settled`.

    One CommandInbox instance here serves every session (its own buckets
    already separate them); `session_id=None` commands are logged under
    `GLOBAL_SESSION_KEY` rather than silently dropped, since
    SessionStore.emit_event requires a real session_id string."""

    def on_settle(session_id: Optional[str], command_id: str, final_ack: dict) -> None:
        session_store.emit_event(
            session_id if session_id is not None else GLOBAL_SESSION_KEY,
            kind=COMMAND_SETTLED_KIND,
            payload={"command_id": command_id, "final_ack": final_ack},
        )

    return CommandInbox(decide=decide, settled_limit=settled_limit, on_settle=on_settle)
