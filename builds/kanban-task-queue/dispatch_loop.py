"""Wires KanbanQueue into a real multi-agent tool-dispatch loop.

Follows this project's established mocked-Anthropic-client convention
(/builds/interface-lift-toolkit/test_agent_loop.py, every Trading Jarvis
dispatch-loop test, this project's standing no-live-Anthropic-access
restriction): FakeBlock/FakeResponse/MockAnthropicClient stand in for the
real SDK's response shapes, and every tool_use call is dispatched to a
real function -- never assumed to have happened.

Two loops, matching the two roles the article's section 6 names:

- `run_worker()` -- one agent's loop: claim the next READY task
  (`claim_next_ready()`), drive a real two-turn tool-dispatch exchange
  against a mocked client (a `tool_use` turn calling the real
  `write_deliverable()` function, then an `end_turn` confirmation), then
  `submit_for_review()`. Stops cleanly (returns, raises nothing) once the
  READY pool is empty -- the exact same `NoReadyTaskError` the queue
  module already defines, not a new sentinel.
- `run_reviewer()` -- pulls every task currently in REVIEW
  (`list_by_status()`), asks a caller-supplied `grade_fn` (itself driven
  through a mocked client call) to grade the real deliverable file on
  disk, then calls `review_pass()` or `review_fail()` with the target
  `grade_fn` names -- the module never decides pass/fail itself.

The queue's own `claim_next_ready()`/`submit_for_review()`/
`review_pass()`/`review_fail()` do all of the real state-machine work;
this module only supplies the dispatch plumbing and the one toy "write a
file" tool a worker's `tool_use` call actually executes, so the test can
assert on a real side effect rather than a fake return value.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from kanban_queue import KanbanQueue, NoReadyTaskError, Task, TaskStatus

ReviewVerdict = tuple[bool, "TaskStatus | None"]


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
    """Stands in for `anthropic.Anthropic()`. `.messages.create(...)` pops
    the next scripted response and records every call it was made with,
    same shape as every other mocked client in this project."""

    def __init__(self, scripted_responses: list[FakeResponse]):
        self._responses = list(scripted_responses)
        self.calls: list[dict] = []
        self.messages = self

    def create(self, **kwargs: Any) -> FakeResponse:
        self.calls.append(kwargs)
        if not self._responses:
            raise RuntimeError("mock client ran out of scripted responses")
        return self._responses.pop(0)


# --- the one real tool a worker's tool_use call dispatches to -----------

def write_deliverable(deliverables_dir: Path, task_id: str, content: str) -> str:
    """A real file write -- not a stub that returns success unconditionally."""
    deliverables_dir.mkdir(parents=True, exist_ok=True)
    path = deliverables_dir / f"{task_id}.txt"
    path.write_text(content)
    return str(path)


def read_deliverable(deliverables_dir: Path, task_id: str) -> str | None:
    path = deliverables_dir / f"{task_id}.txt"
    return path.read_text() if path.exists() else None


# --- worker loop ----------------------------------------------------------

def implement_task(
    queue: KanbanQueue,
    task: Task,
    agent_id: str,
    deliverables_dir: Path,
    content: str,
) -> None:
    """Drives one real two-turn tool-dispatch exchange for a single task,
    then submits it for review. The mocked client's `tool_use` call is
    dispatched to the real `write_deliverable()` function and the result
    is read back from disk before the second turn is sent -- the model
    never gets to assert its own success."""
    client = MockAnthropicClient([
        FakeResponse(stop_reason="tool_use", content=[
            FakeBlock(
                type="tool_use", name="write_deliverable",
                input={"task_id": task.id, "content": content},
                id=f"toolu_{task.id}",
            ),
        ]),
        FakeResponse(stop_reason="end_turn", content=[
            FakeBlock(type="text", text=f"Implemented {task.title}"),
        ]),
    ])

    messages: list[dict] = [
        {"role": "user", "content": f"Implement: {task.title}"},
    ]
    response = client.messages.create(model="claude-opus-5-5", messages=messages)

    if response.stop_reason != "tool_use":
        raise RuntimeError(f"expected tool_use, got {response.stop_reason!r}")
    tool_block = next(b for b in response.content if b.type == "tool_use")
    if tool_block.name != "write_deliverable":
        raise RuntimeError(f"unexpected tool call {tool_block.name!r}")

    result_path = write_deliverable(
        deliverables_dir, tool_block.input["task_id"], tool_block.input["content"]
    )
    on_disk = read_deliverable(deliverables_dir, task.id)
    if on_disk != content:
        raise RuntimeError(
            f"deliverable for {task.id!r} did not persist as written"
        )

    messages.append({"role": "assistant", "content": response.content})
    messages.append({
        "role": "user",
        "content": [{
            "type": "tool_result",
            "tool_use_id": tool_block.id,
            "content": result_path,
        }],
    })
    final = client.messages.create(model="claude-opus-5-5", messages=messages)
    if final.stop_reason != "end_turn":
        raise RuntimeError(f"expected end_turn, got {final.stop_reason!r}")

    queue.submit_for_review(task.id, agent_id)


def run_worker(
    queue: KanbanQueue,
    agent_id: str,
    deliverables_dir: Path,
    content_fn: Callable[[Task], str],
) -> list[str]:
    """One agent's loop: claim, implement, submit for review, repeat until
    the READY pool is empty. Returns the ids of every task this agent
    actually implemented -- used by the concurrency test to confirm the
    claims didn't overlap across agents."""
    done: list[str] = []
    while True:
        try:
            task = queue.claim_next_ready(agent_id)
        except NoReadyTaskError:
            return done
        implement_task(queue, task, agent_id, deliverables_dir, content_fn(task))
        done.append(task.id)


# --- reviewer loop ----------------------------------------------------------

def review_task(
    queue: KanbanQueue,
    task_id: str,
    deliverables_dir: Path,
    grade_fn: Callable[[str | None], ReviewVerdict],
) -> None:
    """Asks a mocked reviewer client to grade the real deliverable file on
    disk, then calls `review_pass()`/`review_fail()` accordingly.
    `grade_fn` is the caller's own verdict logic -- this function never
    decides pass/fail itself, it only drives the mocked turn and applies
    whatever `grade_fn` returns."""
    content = read_deliverable(deliverables_dir, task_id)
    client = MockAnthropicClient([
        FakeResponse(stop_reason="end_turn", content=[
            FakeBlock(type="text", text=f"reviewed deliverable for {task_id}"),
        ]),
    ])
    client.messages.create(
        model="claude-opus-5-5",
        messages=[{
            "role": "user",
            "content": f"Review deliverable for {task_id}: {content!r}",
        }],
    )
    passed, fail_target = grade_fn(content)
    if passed:
        queue.review_pass(task_id)
    else:
        if fail_target is None:
            raise RuntimeError("grade_fn returned a fail with no fail_target")
        queue.review_fail(task_id, fail_target)


def run_reviewer(
    queue: KanbanQueue,
    deliverables_dir: Path,
    grade_fn: Callable[[str | None], ReviewVerdict],
) -> list[str]:
    """Reviews every task currently sitting in REVIEW. Returns the ids
    reviewed (pass or fail, both count)."""
    reviewed: list[str] = []
    for task in queue.list_by_status(TaskStatus.REVIEW):
        review_task(queue, task.id, deliverables_dir, grade_fn)
        reviewed.append(task.id)
    return reviewed
