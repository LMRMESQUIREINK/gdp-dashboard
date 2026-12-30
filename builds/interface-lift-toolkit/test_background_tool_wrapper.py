"""
Real tests of background_tool_wrapper.py — proving a legitimately slow
local tool backgrounds instead of hanging the dispatch loop, that a
fast tool is completely unaffected, and that the real eventual output
is actually delivered, not just a plausible-looking status dict. The
two tool functions used here (fast_echo/slow_echo) are genuine Python
functions this test exercises for real (one really sleeps, one
doesn't) — a synthetic stand-in built specifically to exercise the
wrapper's timing behavior, stated plainly rather than claimed to be
one of this toolkit's own production tools.

Run with:
    python3 test_background_tool_wrapper.py
"""
from __future__ import annotations

import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from background_tool_wrapper import register_backgroundable_tool
from handoff import BlockingHandoff, JobStore

from toolkit.loop import run_agent
from toolkit.approval import ApprovalGate
from toolkit.ledger import TaskCounters
from toolkit.registry import ToolRegistry

FAILURES: list[str] = []


def check(label: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {label}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(label)


def fast_echo(message: str) -> dict:
    """Echoes back immediately."""
    return {"echoed": message}


def slow_echo(message: str, seconds: float) -> dict:
    """Sleeps for `seconds` before echoing back -- a genuine stand-in
    for a legitimately slow tool."""
    time.sleep(seconds)
    return {"echoed": message, "slept": seconds}


@dataclass
class FakeBlock:
    type: str
    text: str = ""
    name: str = ""
    input: dict = field(default_factory=dict)
    id: str = "toolu_1"


@dataclass
class FakeResponse:
    stop_reason: str
    content: list


class MockAnthropicClient:
    def __init__(self, scripted_responses: list[FakeResponse]):
        self._responses = list(scripted_responses)
        self.calls: list[dict] = []
        self.messages = self

    def create(self, **kwargs: Any) -> FakeResponse:
        self.calls.append(kwargs)
        return self._responses.pop(0)


def main() -> None:
    tmp = tempfile.TemporaryDirectory()
    jobs_dir = Path(tmp.name)
    job_store = JobStore(str(jobs_dir / "jobs.db"))
    handoff = BlockingHandoff(store=job_store)
    registry = ToolRegistry()
    gate = ApprovalGate()

    register_backgroundable_tool(registry, fast_echo, handoff, jobs_dir, timeout_seconds=2.0)
    register_backgroundable_tool(registry, slow_echo, handoff, jobs_dir, timeout_seconds=0.05)

    print("=== schema is derived from the real function, unchanged by wrapping ===")
    schemas = {s["name"]: s for s in registry.schemas()}
    check("fast_echo schema keeps its real docstring",
          "immediately" in schemas["fast_echo"]["description"])
    check("slow_echo schema keeps its real docstring",
          "stand-in" in schemas["slow_echo"]["description"])
    check("slow_echo schema requires both real params",
          set(schemas["slow_echo"]["input_schema"]["required"]) == {"message", "seconds"})

    print("\n=== a fast tool call returns its real result directly, no backgrounding ===")
    out = registry.call("fast_echo", message="hi")
    check("fast call returns the real echoed dict, not a status wrapper",
          out == {"echoed": "hi"}, detail=str(out))

    print("\n=== a slow tool call backgrounds instead of blocking the caller ===")
    start = time.monotonic()
    out2 = registry.call("slow_echo", message="later", seconds=0.5)
    elapsed = time.monotonic() - start
    check("the call returned near the 0.05s timeout, not after the full 0.5s sleep",
          elapsed < 0.3, detail=f"elapsed={elapsed:.3f}s")
    check("the backgrounded result is the real don't-poll status dict",
          isinstance(out2, dict) and out2.get("status") == "backgrounded"
          and "don't poll" in out2.get("message", "").lower(),
          detail=str(out2))

    print("\n=== the real eventual output is actually delivered, not just plausible ===")
    job_id = out2["job_id"]
    deadline = time.monotonic() + 2.0
    notices = []
    while time.monotonic() < deadline:
        notices = job_store.notices_for(job_id)
        if notices:
            break
        time.sleep(0.02)
    check("exactly one real notice was delivered for the backgrounded job",
          len(notices) == 1, detail=str(notices))
    check("the real notice carries the real slow_echo output, not a stub",
          "'echoed': 'later'" in notices[0]["body"] and "'slept': 0.5" in notices[0]["body"],
          detail=notices[0]["body"] if notices else "none")

    print("\n=== the same behavior holds through the real mocked-Anthropic dispatch loop ===")
    client = MockAnthropicClient([
        FakeResponse(stop_reason="tool_use", content=[
            FakeBlock(type="tool_use", name="slow_echo", input={"message": "via-loop", "seconds": 0.5}, id="toolu_1"),
        ]),
        FakeResponse(stop_reason="end_turn", content=[
            FakeBlock(type="text", text="noted, will check back later"),
        ]),
    ])
    counters = TaskCounters()
    loop_start = time.monotonic()
    answer = run_agent("echo this slowly", client, "claude-opus-5", registry, gate,
                        system="test system prompt", counters=counters)
    loop_elapsed = time.monotonic() - loop_start
    check("run_agent itself never hung waiting on the slow tool",
          loop_elapsed < 0.3, detail=f"elapsed={loop_elapsed:.3f}s")
    check("run_agent's own final answer is the scripted text",
          answer == "noted, will check back later")

    second_call_messages = client.calls[1]["messages"]
    tool_result_msg = next(m for m in second_call_messages if m["role"] == "user" and isinstance(m["content"], list))
    tool_result_content = tool_result_msg["content"][0]["content"]
    check("the model saw the real don't-poll status for this turn, not a hang or a stub",
          "backgrounded" in tool_result_content and "Don't poll" in tool_result_content,
          detail=tool_result_content)

    job_store.close()
    tmp.cleanup()

    print(f"\n{'='*60}")
    if FAILURES:
        print(f"{len(FAILURES)} CHECK(S) FAILED: {FAILURES}")
        sys.exit(1)
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
