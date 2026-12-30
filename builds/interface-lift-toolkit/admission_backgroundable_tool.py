"""Wires /builds/command-inbox's idempotent-admission inbox IN FRONT OF
background_tool_wrapper.py's own job ids -- the 2-3 weeks follow-up
from /notes/zcode-command-inbox-analysis.md: a RETRIED tool call (the
model/harness calling the exact same tool with the exact same
arguments a second time -- a context-compaction replay, a client-side
retry after a dropped response, a resumed turn) is recognized as a
duplicate of an already-admitted job and reuses its existing job_id,
rather than starting a second redundant background thread that runs
the same side-effecting function a second time.

`command_inbox.py` is copied in unmodified from /builds/command-inbox
(see /notes/zcode-command-inbox-analysis.md). `start_in_thread` is
reused directly from background_tool_wrapper.py -- this module composes
with it rather than duplicating it.

The identity question background_tool_wrapper.py never had to answer:
`toolkit.loop.run_agent()` calls `registry.call(block.name,
**block.input)` with no separate, stable "request id" of its own --
the model's own `tool_use.id` never reaches the registry layer at all.
So there's nothing to treat as CommandInbox's `command_id` except the
call's own content: `command_id = request_identity(DISPATCH_CLIENT_ID,
fn.__name__, kwargs)`, the exact same canonical hash CommandInbox
already uses for conflict detection, now doing double duty as the
lookup key itself. Two calls with identical (tool name, kwargs) always
get the same command_id AND the same identity by construction, so
`_check_conflict` can never fire here -- there is no "different
payload reusing the same id" case to detect when the id IS the
payload's own hash; that's a real, stated difference from ZCode's own
human-chosen command ids, not a gap.

Deliberately scoped to ONE process's own lifetime, matching
background_tool_wrapper.py's own stated scope limit: CommandInbox is
in-memory here, so admission dedup only holds for the life of the
ToolRegistry/CommandInbox pair, not across a process restart (a
restart-surviving version would need CommandInbox's own durable
fallback chain, built the prior round, wired to a durable job index --
left as a named next move, not attempted this round).
"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Callable

from background_tool_wrapper import start_in_thread
from command_inbox import AckOutcome, CommandInbox, ExecuteDecision, request_identity
from handoff import BlockingHandoff
from toolkit.registry import ToolRegistry

DISPATCH_CLIENT_ID = "toolkit-dispatch-loop"


def admission_decide(command_type: str, payload: dict) -> ExecuteDecision:
    """The `decide()` callback a shared CommandInbox for admission-
    wrapped tools must be constructed with (`CommandInbox(admission_decide)`):
    a fresh job_id for every brand-new admission, keyed by the real tool
    name (`command_type`, which `handle()` is always called with as
    `fn.__name__`). Generic across however many different tools share
    one inbox -- it never needs the tool function itself, only its name."""
    job_id = f"job_{command_type}_{uuid.uuid4().hex[:12]}"
    return ExecuteDecision(ack={"job_id": job_id})


def admit_and_run(
    inbox: CommandInbox,
    handoff: BlockingHandoff,
    jobs_dir: Path,
    fn: Callable[..., object],
    kwargs: dict,
    timeout_seconds: float,
) -> object:
    """The real call path an admission-wrapped tool's dispatch goes
    through. A brand-new call starts the background job exactly like
    background_tool_wrapper.py's own `call_with_background_handoff` does;
    a retried duplicate skips `start_in_thread`/`handoff.start()`
    entirely and reuses the EXISTING job_id -- `handoff.block()` on an
    already-resolved job_id is itself idempotent (proven in
    /builds/blocking-background-handoff's own suite: a second notice
    delivery attempt for the same job id is a safe no-op), so blocking
    on a shared job twice from two different callers never double-runs
    `fn` and never double-delivers a notice."""
    command_id = request_identity(DISPATCH_CLIENT_ID, fn.__name__, kwargs)
    outcome = inbox.handle(None, command_id, DISPATCH_CLIENT_ID, fn.__name__, kwargs)

    job_id = outcome.ack["job_id"]
    if not isinstance(outcome, AckOutcome):
        done_marker = jobs_dir / f"{job_id}.done.json"
        recovery = start_in_thread(fn, kwargs, done_marker)
        handoff.start(job_id, recovery)
        outcome.settle({"job_id": job_id})

    kind, result = handoff.block(job_id, timeout_seconds=timeout_seconds)
    if kind == "finished":
        if result.get("status") == "error":
            raise RuntimeError(result.get("error", "tool failed"))
        return result.get("output")
    return {"status": "backgrounded", "job_id": job_id, "message": result}


def register_admitted_backgroundable_tool(
    registry: ToolRegistry,
    fn: Callable[..., object],
    inbox: CommandInbox,
    handoff: BlockingHandoff,
    jobs_dir: Path,
    timeout_seconds: float,
    effect: str = "local",
) -> None:
    """Same registration shape as background_tool_wrapper.py's
    `register_backgroundable_tool` -- schema derived from `fn` itself,
    the model and the dispatch loop see no difference -- but the
    dispatched wrapper now runs every call through CommandInbox
    admission first.

    `inbox` must be a `CommandInbox(admission_decide)` -- this function
    doesn't construct it, since the whole point is that ONE inbox can
    be shared across every admission-wrapped tool registered on this
    registry, so a retry of ANY one of them is caught, not just the one
    `fn` passed to this call."""
    schema = registry._schema_for(fn)  # noqa: SLF001 -- same schema derivation every plain registered tool gets

    def wrapper(**kwargs):
        return admit_and_run(inbox, handoff, jobs_dir, fn, kwargs, timeout_seconds)

    registry.register_raw(fn.__name__, wrapper, effect, schema)
