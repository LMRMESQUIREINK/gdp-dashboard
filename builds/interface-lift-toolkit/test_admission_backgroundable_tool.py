"""
Real tests of admission_backgroundable_tool.py — proving a RETRIED
tool call (same tool, same kwargs, called again) is recognized as a
duplicate of an already-admitted job and never re-runs the underlying
function, whether the retry races in while the first call is still
running or arrives after it has already fully completed. Uses genuine
threading.Thread races, not simulated sequentially, for the two cases
that actually need real concurrency to mean anything.

Run with:
    python3 test_admission_backgroundable_tool.py
"""
from __future__ import annotations

import sys
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from admission_backgroundable_tool import admission_decide, register_admitted_backgroundable_tool
from command_inbox import CommandInbox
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


def make_counting_slow_fn(call_log: list, seconds: float):
    def counted_slow(message: str) -> dict:
        call_log.append(message)
        time.sleep(seconds)
        return {"echoed": message, "run_count_so_far": len(call_log)}

    return counted_slow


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

    print("=== a brand-new call executes exactly once, result comes back directly ===")
    job_store = JobStore(str(jobs_dir / "jobs1.db"))
    handoff = BlockingHandoff(store=job_store)
    inbox = CommandInbox(admission_decide)
    registry = ToolRegistry()
    call_log: list = []
    fn = make_counting_slow_fn(call_log, seconds=0.05)
    register_admitted_backgroundable_tool(registry, fn, inbox, handoff, jobs_dir, timeout_seconds=2.0)
    out = registry.call("counted_slow", message="hello")
    check("the real fn ran exactly once", len(call_log) == 1, detail=str(call_log))
    check("the real result came back directly", out == {"echoed": "hello", "run_count_so_far": 1})
    job_store.close()

    print("\n=== a retry racing in WHILE the first call is still running reuses its job_id, "
          "never re-runs fn (real concurrent threads) ===")
    job_store2 = JobStore(str(jobs_dir / "jobs2.db"))
    handoff2 = BlockingHandoff(store=job_store2)
    inbox2 = CommandInbox(admission_decide)
    registry2 = ToolRegistry()
    call_log2: list = []
    fn2 = make_counting_slow_fn(call_log2, seconds=0.3)
    register_admitted_backgroundable_tool(registry2, fn2, inbox2, handoff2, jobs_dir, timeout_seconds=0.02)

    results: list = [None, None]

    def call_a():
        results[0] = registry2.call("counted_slow", message="race")

    def call_b():
        results[1] = registry2.call("counted_slow", message="race")

    t_a = threading.Thread(target=call_a)
    t_a.start()
    time.sleep(0.05)  # let call A's admission (and its short timeout) resolve first
    t_b = threading.Thread(target=call_b)
    t_b.start()
    t_a.join(timeout=5)
    t_b.join(timeout=5)

    check("call A came back backgrounded (real work still running)",
          isinstance(results[0], dict) and results[0].get("status") == "backgrounded", detail=str(results[0]))
    check("call B (the duplicate) ALSO came back backgrounded, same job_id as A, no re-execution",
          isinstance(results[1], dict) and results[1].get("status") == "backgrounded"
          and results[1]["job_id"] == results[0]["job_id"],
          detail=str(results[1]))

    # Wait for the real backgrounded work to actually finish, then confirm
    # it ran exactly ONCE despite two callers hitting the same logical
    # request.
    deadline = time.monotonic() + 3.0
    while time.monotonic() < deadline and len(call_log2) < 1:
        time.sleep(0.02)
    time.sleep(0.1)  # give the real watcher/settle threads a moment past completion
    check("the real fn ran exactly ONCE even though two callers raced on it",
          len(call_log2) == 1, detail=str(call_log2))

    job_id = results[0]["job_id"]
    deadline = time.monotonic() + 3.0
    notices = []
    while time.monotonic() < deadline:
        notices = job_store2.notices_for(job_id)
        if notices:
            break
        time.sleep(0.02)
    check("exactly ONE real notice was delivered for the shared job (no double notification)",
          len(notices) == 1, detail=str(notices))
    job_store2.close()

    print("\n=== a retry AFTER the first call fully completed reuses the resolved job_id, "
          "returns the real cached output, still no re-execution ===")
    job_store3 = JobStore(str(jobs_dir / "jobs3.db"))
    handoff3 = BlockingHandoff(store=job_store3)
    inbox3 = CommandInbox(admission_decide)
    registry3 = ToolRegistry()
    call_log3: list = []
    fn3 = make_counting_slow_fn(call_log3, seconds=0.01)
    register_admitted_backgroundable_tool(registry3, fn3, inbox3, handoff3, jobs_dir, timeout_seconds=2.0)

    first = registry3.call("counted_slow", message="done-already")
    check("the first call finished inline with the real output",
          first == {"echoed": "done-already", "run_count_so_far": 1}, detail=str(first))

    retry = registry3.call("counted_slow", message="done-already")
    check("the retry returns the SAME cached real output, not a fresh one",
          retry == first, detail=str(retry))
    check("fn was never called a second time for the completed retry",
          len(call_log3) == 1, detail=str(call_log3))
    job_store3.close()

    print("\n=== two DIFFERENT tool calls (different kwargs) execute fully in parallel, "
          "the shared admission bucket never serializes real work ===")
    job_store4 = JobStore(str(jobs_dir / "jobs4.db"))
    handoff4 = BlockingHandoff(store=job_store4)
    inbox4 = CommandInbox(admission_decide)
    registry4 = ToolRegistry()
    call_log4: list = []
    fn4 = make_counting_slow_fn(call_log4, seconds=0.2)
    register_admitted_backgroundable_tool(registry4, fn4, inbox4, handoff4, jobs_dir, timeout_seconds=2.0)

    par_results: list = [None, None]

    def call_x():
        par_results[0] = registry4.call("counted_slow", message="x")

    def call_y():
        par_results[1] = registry4.call("counted_slow", message="y")

    start = time.monotonic()
    t_x = threading.Thread(target=call_x)
    t_y = threading.Thread(target=call_y)
    t_x.start()
    t_y.start()
    t_x.join(timeout=5)
    t_y.join(timeout=5)
    elapsed = time.monotonic() - start
    check("two distinct calls ran in parallel (well under 2x the real sleep time), "
          "not serialized by the shared admission bucket",
          elapsed < 0.35, detail=f"elapsed={elapsed:.3f}s")
    check("both distinct calls actually ran (two real fn invocations, different messages)",
          len(call_log4) == 2 and set(call_log4) == {"x", "y"}, detail=str(call_log4))
    job_store4.close()

    print("\n=== the same dedup holds through the real mocked-Anthropic dispatch loop: "
          "the model calling the same tool with the same input twice across two turns "
          "still only runs fn once ===")
    job_store5 = JobStore(str(jobs_dir / "jobs5.db"))
    handoff5 = BlockingHandoff(store=job_store5)
    inbox5 = CommandInbox(admission_decide)
    registry5 = ToolRegistry()
    gate5 = ApprovalGate()
    call_log5: list = []
    fn5 = make_counting_slow_fn(call_log5, seconds=0.01)
    register_admitted_backgroundable_tool(registry5, fn5, inbox5, handoff5, jobs_dir, timeout_seconds=2.0)

    client = MockAnthropicClient([
        FakeResponse(stop_reason="tool_use", content=[
            FakeBlock(type="tool_use", name="counted_slow", input={"message": "via-loop"}, id="toolu_1"),
        ]),
        FakeResponse(stop_reason="tool_use", content=[
            FakeBlock(type="tool_use", name="counted_slow", input={"message": "via-loop"}, id="toolu_2"),
        ]),
        FakeResponse(stop_reason="end_turn", content=[
            FakeBlock(type="text", text="done"),
        ]),
    ])
    counters = TaskCounters()
    answer = run_agent("call the same tool twice", client, "claude-opus-5", registry5, gate5,
                        system="test system prompt", counters=counters)
    check("run_agent's own final answer is the scripted text", answer == "done")
    check("the model repeating the identical tool call across two turns still only ran fn once",
          len(call_log5) == 1, detail=str(call_log5))
    job_store5.close()

    tmp.cleanup()

    print(f"\n{'='*60}")
    if FAILURES:
        print(f"{len(FAILURES)} CHECK(S) FAILED: {FAILURES}")
        sys.exit(1)
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
