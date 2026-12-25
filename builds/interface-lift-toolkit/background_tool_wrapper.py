"""A generic block-then-background wrapper any `ToolRegistry` tool can
opt into, built on `handoff.py` (copied in unmodified from
/builds/blocking-background-handoff -- see
/notes/opencode-codemode-handoff-analysis.md for the source round).
Lets a legitimately slow `effect="local"` tool avoid blocking the whole
dispatch loop (`toolkit/loop.py`'s `run_agent()`), without needing to
be rewritten as an external subprocess or the dispatch loop itself
needing to know anything changed.

Honest, stated scope limit: `start_in_thread()` backs the job with an
in-process Python thread, not a detached subprocess the way
blocking-background-handoff's own crash tests use. That means this
wrapper correctly implements block-then-background-then-notify within
one process's own lifetime (the case every tool in this toolkit
actually needs -- a real computation that legitimately takes longer
than the caller wants to wait inside one turn), but it does NOT survive
a crash of the process running it the way a real codemode script's
detached subprocess would. Reproducing that property generically for
an arbitrary Python callable would need the callable itself to persist
its own progress externally; nothing in this toolkit's own tools needs
that today, so it isn't built here.
"""

from __future__ import annotations

import json
import os
import threading
import uuid
from pathlib import Path
from typing import Callable

from handoff import BlockingHandoff, JobStore, Recovery
from toolkit.registry import ToolRegistry


def start_in_thread(fn: Callable[..., object], kwargs: dict, done_marker: Path) -> Recovery:
    """A Recovery backed by a background thread in THIS process, rather
    than a detached subprocess. See the module docstring for exactly
    what that does and doesn't guarantee."""
    if done_marker.exists():
        done_marker.unlink()

    def worker():
        try:
            output = fn(**kwargs)
            done_marker.write_text(json.dumps({"status": "completed", "output": output}, default=str))
        except Exception as exc:  # noqa: BLE001 -- the tool's own failure becomes the job's recorded outcome
            done_marker.write_text(json.dumps({"status": "error", "error": str(exc)}))

    threading.Thread(target=worker, daemon=True).start()
    return Recovery(pid=os.getpid(), done_marker=str(done_marker))


def call_with_background_handoff(
    handoff: BlockingHandoff,
    jobs_dir: Path,
    fn: Callable[..., object],
    kwargs: dict,
    timeout_seconds: float,
) -> object:
    """The real call path a wrapped tool's dispatch goes through:
    starts `fn(**kwargs)` in a background thread, blocks up to
    `timeout_seconds`. Returns the real result directly (transparently,
    whatever shape `fn` itself returns) if it finishes in time; returns
    a small status dict carrying the real don't-poll message if it
    doesn't -- the dispatch loop's tool_result for THIS turn is that
    message, never a hang, and the real eventual output is delivered
    later via `handoff`'s own notice mechanism (optionally wired to a
    durable session log via background_handoff_bridge.py, same as any
    other backgrounded call)."""
    job_id = f"job_{fn.__name__}_{uuid.uuid4().hex[:12]}"
    done_marker = jobs_dir / f"{job_id}.done.json"
    recovery = start_in_thread(fn, kwargs, done_marker)
    handoff.start(job_id, recovery)
    kind, result = handoff.block(job_id, timeout_seconds=timeout_seconds)
    if kind == "finished":
        if result.get("status") == "error":
            raise RuntimeError(result.get("error", "tool failed"))
        return result.get("output")
    return {"status": "backgrounded", "job_id": job_id, "message": result}


def register_backgroundable_tool(
    registry: ToolRegistry,
    fn: Callable[..., object],
    handoff: BlockingHandoff,
    jobs_dir: Path,
    timeout_seconds: float,
    effect: str = "local",
) -> None:
    """Registers `fn` under its own name, schema derived from `fn`
    itself (its real type hints/docstring, exactly as `registry.tool()`
    would) -- but the function the registry actually dispatches to is
    the wrapper, not `fn` directly. A model calling this tool, and the
    dispatch loop driving it, see no difference from an ordinary local
    tool except that a call taking longer than `timeout_seconds` comes
    back with the real don't-poll status instead of hanging the turn."""
    schema = registry._schema_for(fn)  # noqa: SLF001 -- same schema derivation every plain registered tool gets

    def wrapper(**kwargs):
        return call_with_background_handoff(handoff, jobs_dir, fn, kwargs, timeout_seconds)

    registry.register_raw(fn.__name__, wrapper, effect, schema)
