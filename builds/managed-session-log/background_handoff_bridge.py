"""Wires /builds/blocking-background-handoff's notice delivery into this
build's durable session-event log, so a tool call that times out into
the background and finishes later lands in the session's own visible
history as a real event -- not a separate notices table nobody but the
harness that started the call would ever think to read.

Same-day follow-up to the OpenCode codemode analysis
(/notes/opencode-codemode-handoff-analysis.md): `handoff.py` is copied
in unmodified from `blocking-background-handoff` (its own on_notice
hook, added this round specifically to make this wiring possible
without this module reaching into its private `_settle()`), and
`managed_session.py` already belongs to this build.
"""

from __future__ import annotations

from typing import Optional

from handoff import BlockingHandoff, JobStore, resume_at_boot
from managed_session import SessionStore

ASYNC_TOOL_RESULT_KIND = "async_tool_result"


def make_session_backed_handoff(
    job_store: JobStore,
    session_store: SessionStore,
    session_id: str,
) -> BlockingHandoff:
    """A BlockingHandoff whose every real notice (never a quiet one, never
    a duplicate) is also appended to `session_id`'s durable event log, as
    kind `async_tool_result`. A later `get_events()`/`build_context_window()`
    call sees the backgrounded call's real result exactly like any other
    event in that session's history.

    Scoped to one session per handoff, matching this build's own
    single-session-at-a-time convention -- a job store shared across
    several sessions at once would need the session id recorded per job
    rather than fixed here; that's a real, stated scope limit, not
    attempted this round."""

    def on_notice(job_id: str, body: str) -> None:
        session_store.emit_event(
            session_id,
            kind=ASYNC_TOOL_RESULT_KIND,
            payload={"job_id": job_id, "body": body},
        )

    return BlockingHandoff(store=job_store, on_notice=on_notice)


def resume_and_notify_session(
    job_store: JobStore,
    session_store: SessionStore,
    session_id: str,
    per_job_timeout: Optional[float] = None,
) -> list[str]:
    """Boot-time resume (a fresh harness process, the one that started
    the backgrounded call is gone) that ALSO turns every real delivery
    into a durable session event, so the backgrounded job's eventual
    result is visible in the session's own history even though nothing
    that started it survived."""

    def on_notice(job_id: str, body: str) -> None:
        session_store.emit_event(
            session_id,
            kind=ASYNC_TOOL_RESULT_KIND,
            payload={"job_id": job_id, "body": body},
        )

    return resume_at_boot(job_store, per_job_timeout=per_job_timeout, on_notice=on_notice)
