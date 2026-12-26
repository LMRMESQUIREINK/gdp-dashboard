"""Tests for kanban_queue.py."""

import os
import sys
import tempfile
import threading

from kanban_queue import (
    BlockersNotDoneError,
    InvalidTransitionError,
    KanbanQueue,
    NoReadyTaskError,
    TaskStatus,
    UnknownTaskError,
    WrongClaimantError,
)

PASSED = 0
FAILED = 0


def check(name, condition):
    global PASSED, FAILED
    if condition:
        PASSED += 1
    else:
        FAILED += 1
        print(f"FAILED: {name}")


def check_raises(name, exc_type, fn):
    try:
        fn()
    except exc_type:
        check(name, True)
    except Exception as exc:  # pragma: no cover - diagnostic
        check(name, False)
        print(f"  (raised {type(exc).__name__} instead of {exc_type.__name__})")
    else:
        check(name, False)
        print("  (did not raise)")


def fresh_queue():
    fd, path = tempfile.mkstemp(suffix=".sqlite3")
    os.close(fd)
    os.unlink(path)  # KanbanQueue creates it fresh
    return KanbanQueue(path), path


# === Basic lifecycle: BACKLOG -> READY -> IN_PROGRESS -> REVIEW -> DONE ===

q, path = fresh_queue()
t1 = q.add_task("Write login endpoint")
check("new task starts in BACKLOG", q.get_task(t1).status is TaskStatus.BACKLOG)

q.promote_ready(t1)
check("promote_ready moves BACKLOG -> READY", q.get_task(t1).status is TaskStatus.READY)

claimed = q.claim_next_ready("agent-A")
check("claim_next_ready returns the right task", claimed.id == t1)
check("claiming moves READY -> IN_PROGRESS", q.get_task(t1).status is TaskStatus.IN_PROGRESS)
check("claiming records claimed_by", q.get_task(t1).claimed_by == "agent-A")

q.submit_for_review(t1, "agent-A")
check("submit_for_review moves IN_PROGRESS -> REVIEW", q.get_task(t1).status is TaskStatus.REVIEW)

promoted = q.review_pass(t1)
check("review_pass moves REVIEW -> DONE", q.get_task(t1).status is TaskStatus.DONE)
check("review_pass clears claimed_by", q.get_task(t1).claimed_by is None)
check("a task with no dependents promotes nothing", promoted == [])
q.close()


# === Invalid transitions are rejected ===

q, path = fresh_queue()
t1 = q.add_task("Some task")
check_raises(
    "cannot claim from an empty READY pool",
    NoReadyTaskError,
    lambda: q.claim_next_ready("agent-A"),
)
check_raises(
    "cannot promote a task that's not in BACKLOG",
    InvalidTransitionError,
    lambda: (q.promote_ready(t1), q.promote_ready(t1)),
)
check_raises(
    "cannot submit for review a task that's still in BACKLOG",
    InvalidTransitionError,
    lambda: q.submit_for_review(t1, "agent-A"),
)
check_raises(
    "operating on an unknown task id raises UnknownTaskError",
    UnknownTaskError,
    lambda: q.get_task("does-not-exist"),
)
q.close()


# === Only the claiming agent may submit for review ===

q, path = fresh_queue()
t1 = q.add_task("Guarded task")
q.promote_ready(t1)
q.claim_next_ready("agent-A")
check_raises(
    "a different agent cannot submit someone else's claimed task",
    WrongClaimantError,
    lambda: q.submit_for_review(t1, "agent-B"),
)
q.close()


# === Dependencies: BACKLOG -> READY only when all blockers are DONE ===

q, path = fresh_queue()
a = q.add_task("Design the schema")
b = q.add_task("Build the API on top of the schema", blocked_by=[a])
check(
    "a task with unfinished blockers stays in BACKLOG",
    q.get_task(b).status is TaskStatus.BACKLOG,
)
check_raises(
    "promote_ready refuses while blockers aren't all DONE",
    BlockersNotDoneError,
    lambda: q.promote_ready(b),
)
# finish the blocker
q.promote_ready(a)
q.claim_next_ready("agent-A")
q.submit_for_review(a, "agent-A")
promoted = q.review_pass(a)
check(
    "completing a blocker auto-promotes the dependent task to READY",
    promoted == [b] and q.get_task(b).status is TaskStatus.READY,
)
q.close()


# === review_fail: the three named return targets ===

q, path = fresh_queue()
# -> IN_PROGRESS: keeps the same claim
t1 = q.add_task("Needs a minor fix")
q.promote_ready(t1)
q.claim_next_ready("agent-A")
q.submit_for_review(t1, "agent-A")
q.review_fail(t1, TaskStatus.IN_PROGRESS)
check(
    "review_fail(IN_PROGRESS) returns the task to in-progress, same claim",
    q.get_task(t1).status is TaskStatus.IN_PROGRESS and q.get_task(t1).claimed_by == "agent-A",
)
q.close()

q, path = fresh_queue()
# -> READY: clears the claim, a different agent can claim it next
t1 = q.add_task("Needs rework by anyone")
q.promote_ready(t1)
q.claim_next_ready("agent-A")
q.submit_for_review(t1, "agent-A")
q.review_fail(t1, TaskStatus.READY)
check(
    "review_fail(READY) clears the claim",
    q.get_task(t1).status is TaskStatus.READY and q.get_task(t1).claimed_by is None,
)
reclaimed = q.claim_next_ready("agent-B")
check("a different agent can claim the requeued task", reclaimed.id == t1 and reclaimed.claimed_by == "agent-B")
q.close()

q, path = fresh_queue()
# -> BACKLOG: clears the claim, does NOT auto-promote even though
# blockers (there are none here) are trivially satisfied -- an explicit
# promote_ready() call is required
t1 = q.add_task("Needs rescoping")
q.promote_ready(t1)
q.claim_next_ready("agent-A")
q.submit_for_review(t1, "agent-A")
q.review_fail(t1, TaskStatus.BACKLOG)
check(
    "review_fail(BACKLOG) sends the task back to backlog, claim cleared",
    q.get_task(t1).status is TaskStatus.BACKLOG and q.get_task(t1).claimed_by is None,
)
check(
    "being sent to BACKLOG does NOT auto-bounce back to READY by itself",
    q.get_task(t1).status is TaskStatus.BACKLOG,
)
q.promote_ready(t1)
check(
    "re-entering the pool after rescoping needs an explicit promote_ready() call",
    q.get_task(t1).status is TaskStatus.READY,
)
q.close()

q, path = fresh_queue()
check_raises(
    "review_fail rejects a target outside the three named states",
    InvalidTransitionError,
    lambda: (
        q.add_task("x"),
        q.review_fail(q.list_by_status(TaskStatus.BACKLOG)[0].id, TaskStatus.DONE),
    ),
)
q.close()


# === Real concurrency: many agents claiming from a shared READY pool ===

q, path = fresh_queue()
NUM_TASKS = 30
task_ids = [q.add_task(f"task-{i}") for i in range(NUM_TASKS)]
for tid in task_ids:
    q.promote_ready(tid)

claimed_lock = threading.Lock()
claimed_ids: list[str] = []
errors: list[Exception] = []


def worker(agent_name: str):
    while True:
        try:
            t = q.claim_next_ready(agent_name)
        except NoReadyTaskError:
            return
        except Exception as exc:  # pragma: no cover - diagnostic
            errors.append(exc)
            return
        with claimed_lock:
            claimed_ids.append(t.id)


threads = [threading.Thread(target=worker, args=(f"agent-{i}",)) for i in range(8)]
for th in threads:
    th.start()
for th in threads:
    th.join()

check("no exceptions raised by concurrent claimers", errors == [])
check(
    "every task was claimed exactly once across 8 real concurrent threads",
    len(claimed_ids) == NUM_TASKS and len(set(claimed_ids)) == NUM_TASKS,
)
check(
    "every task ended up IN_PROGRESS with a real claimant recorded",
    all(
        q.get_task(tid).status is TaskStatus.IN_PROGRESS and q.get_task(tid).claimed_by
        for tid in task_ids
    ),
)
q.close()


# === A deeper dependency chain (three levels) ===

q, path = fresh_queue()
root = q.add_task("root")
mid = q.add_task("mid", blocked_by=[root])
leaf = q.add_task("leaf", blocked_by=[mid])
check(
    "a three-level dependency chain starts with only the root unblocked",
    q.get_task(mid).status is TaskStatus.BACKLOG and q.get_task(leaf).status is TaskStatus.BACKLOG,
)


def finish(task_id: str):
    # `mid` and `leaf` may already have been auto-promoted to READY by an
    # earlier review_pass() call on their own blocker -- only promote
    # here if the task is still sitting in BACKLOG.
    if q.get_task(task_id).status is TaskStatus.BACKLOG:
        q.promote_ready(task_id)
    q.claim_next_ready("solo-agent")
    q.submit_for_review(task_id, "solo-agent")
    return q.review_pass(task_id)


promoted_by_root = finish(root)
check("finishing root promotes mid, but not leaf yet", promoted_by_root == [mid])
check("leaf is still stuck in backlog", q.get_task(leaf).status is TaskStatus.BACKLOG)

promoted_by_mid = finish(mid)
check("finishing mid promotes leaf", promoted_by_mid == [leaf])
check("leaf is now ready", q.get_task(leaf).status is TaskStatus.READY)
q.close()


print(f"\n{PASSED} passed, {FAILED} failed")
sys.exit(1 if FAILED else 0)
