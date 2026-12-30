"""Wires /builds/command-inbox's idempotent admission into
jarvis_orchestrator.py's own `_run_tool()` dispatch -- the 2-3 weeks
follow-up from /notes/zcode-command-inbox-analysis.md, applied to a
genuinely different dispatch shape than /builds/interface-lift-toolkit's
`ToolRegistry`: trading-jarvis dispatches by a plain `if name == "...":`
chain, not a registry, so there's no schema-derivation layer to wrap --
only the call site itself needed wiring.

Scoped to ONE `ask_jarvis()` conversation at a time: call
`new_conversation_inbox()` once per `ask_jarvis()` invocation, never
share one `CommandInbox` globally across separate conversations -- two
different users legitimately asking to check the same symbol at the
same moment must never be treated as duplicates of each other. Within
one conversation, the model repeating an identical tool call (same
name, same input) across tool-dispatch turns -- a retry after a
dropped response, a confused re-ask -- resolves to the cached result
instead of re-running the tool. This matters most for this build's two
write-side-effect tools: `remember_preference`/`supersede_preference`
each mint a brand-new random `memory_id` on every call
(`uuid.uuid4()`), so a retried call would otherwise create a SECOND
memory row for the same logical statement rather than returning the
original.

Real field-collision found by reading `jarvis_memory.remember_preference()`
BEFORE writing any admission code, not caught later by a test: its own
return dict already has a `"status"` key (the memory record's own
`record.status.value`, e.g. `"live"`). CommandInbox's own
`_retry_ack()` convention tacks a `"status": "duplicate"` marker onto
whatever ack it's given -- merging a tool's real result dict directly
as the settled fact would let that marker SILENTLY OVERWRITE the real
memory status on every duplicate retry. Avoided by never merging the
real result into the top-level ack at all: the real result is always
nested under a dedicated `"cached"` key, so CommandInbox's own
bookkeeping (`"status"`, or anything else it might ever add at the top
level) can never collide with any key any `_run_tool` branch returns,
now or in the future.

`command_inbox.py` is copied in unmodified from /builds/command-inbox.
"""

from __future__ import annotations

from typing import Callable

from command_inbox import AckOutcome, CommandInbox, ExecuteDecision, request_identity

DISPATCH_CLIENT_ID = "jarvis-tool-dispatch"


def _always_execute(command_type: str, payload: dict) -> ExecuteDecision:
    return ExecuteDecision(ack={})


def new_conversation_inbox() -> CommandInbox:
    """A fresh, conversation-scoped CommandInbox. Call once per
    `ask_jarvis()` invocation -- never shared across separate
    conversations."""
    return CommandInbox(_always_execute)


def admitted_run_tool(
    inbox: CommandInbox,
    run_tool: Callable[[str, dict], dict],
    name: str,
    tool_input: dict,
) -> dict:
    """Runs `run_tool(name, tool_input)` (jarvis_orchestrator.py's real
    `_run_tool`) through CommandInbox admission. A brand-new call
    executes and settles normally, returning the real result directly;
    a retried duplicate (same name, same input, within the SAME
    conversation-scoped inbox) returns the SAME cached real result
    without calling `run_tool` again."""
    command_id = request_identity(DISPATCH_CLIENT_ID, name, tool_input)
    outcome = inbox.handle(None, command_id, DISPATCH_CLIENT_ID, name, tool_input)
    if isinstance(outcome, AckOutcome):
        return outcome.ack["cached"]
    result = run_tool(name, tool_input)
    outcome.settle({"cached": result})
    return result
