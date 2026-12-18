"""A tiny stand-in "harness" process, used only by
`test_managed_session.py` to prove genuine crash recovery across a
real process boundary -- the same discipline
`/builds/agent-checkpoint-layer/`'s own crash test uses: a real
subprocess, killed with `os._exit(1)` right after an event's commit
(exactly what `kill -9` does), with a FRESH process later proving it
can resume correctly using only the durable log.

Each "turn" emits exactly two events (a tool_call, then its
tool_result). `--crash-after N` exits hard immediately after the Nth
event commits. `--resume` uses `wake()` plus the real log to tell a
genuinely completed turn from an INTERRUPTED one: if the last recorded
event is a tool_call with no matching tool_result, that turn's call is
explicitly marked `tool_call_abandoned` (never silently pretended away)
before the turn is redone from scratch -- the same "never silently
retry an ambiguous action as if nothing happened" discipline this
project already applies to execution-outcome tracking elsewhere
(`/builds/policy-control-plane/policy/execution_ledger.py`'s `UNKNOWN`
status), reimplemented standalone here rather than imported.
"""

import argparse
import os
import sys

from managed_session import Hands, SessionStore

EVENTS_PER_TURN = 2


def run(db_path: str, session_id: str, turns: int, crash_after: int | None, resume: bool) -> None:
    store = SessionStore(db_path)
    hands = Hands()
    hands.register("run_step", lambda input: f"ok:{input}")

    start_turn = 0
    if resume:
        store.wake(session_id)  # proves resume works purely off the durable log
        events = store.get_events(session_id)
        if events and events[-1].kind == "tool_call":
            # The last turn's call committed but its result never did --
            # a real interruption, not a completed turn. Mark it rather
            # than silently redoing the turn as if the crash never
            # happened, then redo it for real.
            abandoned_turn = events[-1].payload["turn"]
            store.emit_event(session_id, "tool_call_abandoned", {"turn": abandoned_turn})
            start_turn = abandoned_turn
        else:
            last_completed_turn = events[-1].payload["turn"] if events else -1
            start_turn = last_completed_turn + 1

    emitted = 0
    for turn in range(start_turn, turns):
        store.emit_event(session_id, "tool_call", {"turn": turn, "tool": "run_step", "input": turn})
        emitted += 1
        if crash_after is not None and emitted >= crash_after:
            os._exit(1)  # a real hard crash -- no cleanup, no end_session
        result = hands.execute("run_step", turn)
        store.emit_event(session_id, "tool_result", {"turn": turn, "result": result})
        emitted += 1
        if crash_after is not None and emitted >= crash_after:
            os._exit(1)

    store.end_session(session_id)
    store.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("db_path")
    parser.add_argument("session_id")
    parser.add_argument("--turns", type=int, default=5)
    parser.add_argument("--crash-after", type=int, default=None)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    run(args.db_path, args.session_id, args.turns, args.crash_after, args.resume)
    sys.exit(0)
