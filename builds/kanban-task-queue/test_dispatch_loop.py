"""Tests for dispatch_loop.py -- proving the Kanban queue works wired into
a real multi-agent tool-dispatch loop, not just called directly the way
test_kanban_queue.py exercises it.
"""

import os
import sys
import tempfile
import threading

from dispatch_loop import run_reviewer, run_worker
from kanban_queue import KanbanQueue, TaskStatus

PASSED = 0
FAILED = 0


def check(name, condition):
    global PASSED, FAILED
    if condition:
        PASSED += 1
    else:
        FAILED += 1
        print(f"FAILED: {name}")


def fresh_queue():
    fd, path = tempfile.mkstemp(suffix=".sqlite3")
    os.close(fd)
    os.unlink(path)
    return KanbanQueue(path), path


def fresh_deliverables_dir():
    return tempfile.mkdtemp(prefix="deliverables-")


# === A single worker, driven through the real dispatch loop, end to end ===

q, qpath = fresh_queue()
d_dir = __import__("pathlib").Path(fresh_deliverables_dir())

t1 = q.add_task("Write login endpoint")
q.promote_ready(t1)

finished = run_worker(q, "agent-A", d_dir, lambda task: f"done: {task.title}")
check("run_worker implements exactly the one ready task", finished == [t1])
check("run_worker leaves the task in REVIEW", q.get_task(t1).status is TaskStatus.REVIEW)
check(
    "the mocked tool_use call really wrote the deliverable to disk",
    (d_dir / f"{t1}.txt").read_text() == "done: Write login endpoint",
)

reviewed = run_reviewer(q, d_dir, lambda content: (True, None))
check("run_reviewer reviews exactly the one REVIEW-stage task", reviewed == [t1])
check("a passing review moves the task to DONE", q.get_task(t1).status is TaskStatus.DONE)


# === The full review_fail routing, exercised through the loop, not the
#     raw queue API test_kanban_queue.py already covers ===

q2, _ = fresh_queue()
d_dir2 = __import__("pathlib").Path(fresh_deliverables_dir())

# Task A: first attempt is bad (wrong content), reviewer fails it back to
# IN_PROGRESS, the SAME agent fixes it and resubmits -- proving a
# review_fail(IN_PROGRESS) round trip inside the loop, not just the raw API.
t_fix = q2.add_task("Add password reset flow")
q2.promote_ready(t_fix)
attempt = {"n": 0}


def flaky_then_correct(task):
    attempt["n"] += 1
    return "WRONG CONTENT" if attempt["n"] == 1 else "done: Add password reset flow"


finished2 = run_worker(q2, "agent-B", d_dir2, flaky_then_correct)
check("agent-B implements the one ready task first", finished2 == [t_fix])


def grade_fix(content):
    if content == "WRONG CONTENT":
        return (False, TaskStatus.IN_PROGRESS)
    return (True, None)


run_reviewer(q2, d_dir2, grade_fix)
check(
    "review_fail(IN_PROGRESS) through the loop keeps the claim",
    q2.get_task(t_fix).status is TaskStatus.IN_PROGRESS
    and q2.get_task(t_fix).claimed_by == "agent-B",
)

# agent-B (the only agent that may act on an IN_PROGRESS task it claimed)
# fixes it directly and resubmits -- claim_next_ready() has nothing to do
# with this path since the task never returned to READY.
from dispatch_loop import implement_task  # noqa: E402

task_obj = q2.get_task(t_fix)
implement_task(q2, task_obj, "agent-B", d_dir2, flaky_then_correct(task_obj))
check(
    "resubmitting after the fix moves it back to REVIEW",
    q2.get_task(t_fix).status is TaskStatus.REVIEW,
)
run_reviewer(q2, d_dir2, grade_fix)
check(
    "the corrected deliverable now passes review and reaches DONE",
    q2.get_task(t_fix).status is TaskStatus.DONE,
)

# Task B: reviewer fails it back to READY -- a DIFFERENT agent must pick
# it up, proving review_fail(READY) genuinely reopens the shared pool.
q3, _ = fresh_queue()
d_dir3 = __import__("pathlib").Path(fresh_deliverables_dir())

t_reopen = q3.add_task("Write rate limiter")
q3.promote_ready(t_reopen)
run_worker(q3, "agent-C", d_dir3, lambda task: "incomplete stub")
run_reviewer(q3, d_dir3, lambda content: (False, TaskStatus.READY))
check(
    "review_fail(READY) through the loop clears the claim and reopens it",
    q3.get_task(t_reopen).status is TaskStatus.READY
    and q3.get_task(t_reopen).claimed_by is None,
)
finished3 = run_worker(q3, "agent-D", d_dir3, lambda task: f"done: {task.title}")
check(
    "a DIFFERENT agent claims the reopened task via the real loop",
    finished3 == [t_reopen],
)
run_reviewer(q3, d_dir3, lambda content: (True, None))
check(
    "the reopened, now-correct task reaches DONE under the new agent",
    q3.get_task(t_reopen).status is TaskStatus.DONE,
)

# Task C: reviewer fails it all the way back to BACKLOG -- confirms the
# loop-driven path still needs an explicit promote_ready() before any
# worker can ever claim it again (no silent auto-bounce through the loop
# either).
q4, _ = fresh_queue()
d_dir4 = __import__("pathlib").Path(fresh_deliverables_dir())

t_rescope = q4.add_task("Migrate billing schema")
q4.promote_ready(t_rescope)
run_worker(q4, "agent-E", d_dir4, lambda task: "scope was wrong")
run_reviewer(q4, d_dir4, lambda content: (False, TaskStatus.BACKLOG))
check(
    "review_fail(BACKLOG) through the loop clears the claim",
    q4.get_task(t_rescope).status is TaskStatus.BACKLOG
    and q4.get_task(t_rescope).claimed_by is None,
)
finished_before_promote = run_worker(q4, "agent-F", d_dir4, lambda task: "x")
check(
    "no worker can claim it again until promote_ready() is called",
    finished_before_promote == [],
)
q4.promote_ready(t_rescope)
finished4 = run_worker(q4, "agent-F", d_dir4, lambda task: f"done: {task.title}")
check(
    "after an explicit promote_ready(), the loop claims and finishes it",
    finished4 == [t_rescope],
)


# === Real concurrency, wired through the dispatch loop, not the raw API ===
# Same shape as test_kanban_queue.py's own stress test (8 workers, 30 ready
# tasks), rerun here through run_worker() to prove the loop wrapper doesn't
# reintroduce a race that the raw claim_next_ready() alone doesn't have.

q5, _ = fresh_queue()
d_dir5 = __import__("pathlib").Path(fresh_deliverables_dir())

task_ids = []
for i in range(30):
    tid = q5.add_task(f"Ticket {i}")
    q5.promote_ready(tid)
    task_ids.append(tid)

results = {}
errors = []
lock = threading.Lock()


def worker_thread(agent_id):
    try:
        done = run_worker(q5, agent_id, d_dir5, lambda task: f"done: {task.title}")
        with lock:
            results[agent_id] = done
    except Exception as exc:  # pragma: no cover - diagnostic
        with lock:
            errors.append((agent_id, exc))


threads = [threading.Thread(target=worker_thread, args=(f"agent-{i}",)) for i in range(8)]
for t in threads:
    t.start()
for t in threads:
    t.join()

check("8 real concurrent workers through the dispatch loop raised nothing", errors == [])
all_implemented = [tid for ids in results.values() for tid in ids]
check(
    "every one of the 30 ready tasks was implemented exactly once",
    sorted(all_implemented) == sorted(task_ids) and len(all_implemented) == 30,
)
check(
    "every implemented task is really sitting in REVIEW",
    all(q5.get_task(tid).status is TaskStatus.REVIEW for tid in task_ids),
)

reviewed5 = run_reviewer(q5, d_dir5, lambda content: (True, None))
check("the reviewer passes every one of the 30 tasks", sorted(reviewed5) == sorted(task_ids))
check(
    "all 30 tasks reach DONE after review",
    all(q5.get_task(tid).status is TaskStatus.DONE for tid in task_ids),
)


# === Summary ===

print(f"\n{PASSED} passed, {FAILED} failed")
sys.exit(1 if FAILED else 0)
