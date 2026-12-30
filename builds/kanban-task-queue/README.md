# Kanban task queue

A real, durable, concurrency-safe implementation of the task-lifecycle
mechanism described in section 6 ("Work with queues instead of infinite
loops") of "Matt Pocock's Agentic Engineering Workflow"
(vijayasekhardeepak.com), analyzed in
`/notes/matt-pocock-agentic-engineering-workflow-analysis.md`. Built on
direct request as the one deliberately-deferred mechanism from that
round.

## What the article describes, and what it leaves unspecified

The article's own diagram:

```
BACKLOG -> READY -> IN PROGRESS -> REVIEW -> DONE
```

> "Each task moves through a defined process. The agent picks up an
> available task, implements it, and submits the result for review. If
> the implementation fails, the task returns to the appropriate state...
> This also makes parallel execution easier. Multiple agents can work on
> independent tasks without every agent attempting to control the entire
> project... You still need to manage dependencies and avoid conflicting
> changes to shared files."

Three things are named but never made checkable:

1. **Which state a failed review actually returns to.** "The appropriate
   state" is never defined.
2. **How "managing dependencies" is enforced.** Named as something you
   "still need to," with no mechanism.
3. **How two agents claiming from the same pool avoid claiming the same
   task twice.** Named as a benefit ("parallel execution easier"), never
   proven safe.

This build answers all three as code, not prose.

## The three design decisions

- **`review_fail(task_id, return_to)` takes the target explicitly** — one
  of `IN_PROGRESS` (a minor fix, the same agent keeps its claim),
  `READY` (back in the shared pool, claim cleared, any agent can pick it
  up), or `BACKLOG` (needs rescoping, claim cleared). The module never
  guesses which from the failure reason — the caller decides, the same
  "caller supplies what it already knows" discipline as
  `pitch_cost_disclosure_check`'s feature keyword and
  `assessment.AssessmentRequest.gate_declined_scopes` elsewhere in this
  project.
- **Dependencies are a `blocked_by` edge list**, lifted directly from a
  real primary source this project already read in full this session:
  `mattpocock/skills`'s `skills/engineering/to-tickets/SKILL.md` —
  "Break a plan, spec, or conversation into a set of tickets:
  tracer-bullet vertical slices, each declaring the tickets that block
  it." A task leaves `BACKLOG` only once every blocker is `DONE`.
  Completing a task (`review_pass`) automatically rescans and promotes
  any dependent still sitting in `BACKLOG` whose blockers are now all
  satisfied — but being sent back to `BACKLOG` by a failed review never
  auto-bounces back out, even if its blockers are (trivially) still
  satisfied; re-entering the pool after a rescope always needs an
  explicit `promote_ready()` call. Deliberate, stated here rather than
  silently decided.
- **Claiming is one atomic SQLite transaction** (`BEGIN IMMEDIATE`),
  proven safe under real concurrent threads below, not just assumed
  from the code's shape.

## Checked `/builds/` first

`/builds/ralph-loop-runner/` is the nearest existing build and was read
in full before writing anything — it's a single-agent, pick-exactly-
one-task-per-pass driver with its own durable task list, but has no
multi-agent concurrent claiming, no `REVIEW` stage with pass/fail
routing to different states, and no dependency-based promotion. Nothing
else in `/builds/` ("kanban", "backlog", "queue" greps) implements this
specific multi-task, multi-agent lifecycle.

## Proven, not just described

32/32 checks pass, stable across 5 repeated runs, including:

- The full lifecycle, one task at a time: `BACKLOG → READY →
  IN_PROGRESS → REVIEW → DONE`.
- Every invalid transition rejected with a specific typed error
  (`NoReadyTaskError`, `InvalidTransitionError`, `BlockersNotDoneError`,
  `UnknownTaskError`).
- Only the agent that claimed a task may submit it for review — a
  different agent's attempt raises `WrongClaimantError`.
- All three `review_fail` targets, each checked for its real,
  distinct effect: `IN_PROGRESS` keeps the claim, `READY` clears it and
  lets a *different* agent claim the task next, `BACKLOG` clears it and
  does **not** auto-promote — only an explicit `promote_ready()` call
  re-enters the pool.
- A three-level dependency chain (`root → mid → leaf`): finishing `root`
  promotes exactly `mid`, not `leaf`; finishing `mid` then promotes
  exactly `leaf`. Never both at once, never the wrong one.
- **Real concurrency, not a sequential simulation**: 30 real `READY`
  tasks, 8 real `threading.Thread` workers hammering
  `claim_next_ready()` in a tight loop until the pool is empty — every
  task ends up claimed by exactly one agent, zero duplicates, zero
  exceptions, confirmed by directly inspecting the claimed-id set's
  size rather than trusting the loop didn't crash.

## Two real bugs found and fixed on the first test run

1. **A real module bug**: `claim_next_ready()`'s empty-pool path
   manually issued `ROLLBACK` *and then* raised `NoReadyTaskError` from
   inside the same `try` block its own `except Exception: ROLLBACK;
   raise` clause wraps — so the exception handler tried to roll back a
   transaction that had already been rolled back, and SQLite raised a
   plain `OperationalError` instead of the intended typed error,
   masking it completely. Fixed by removing the manual rollback from
   the empty-pool branch, leaving exactly one rollback path (the
   `except` clause) for every failure mode.
2. **A real test-authoring bug, not the module**: the dependency-chain
   test's `finish()` helper unconditionally called `promote_ready()`
   before claiming — but `mid` and `leaf` get auto-promoted to `READY`
   by the *previous* task's `review_pass()` call, so calling
   `promote_ready()` on an already-`READY` task correctly raised
   `InvalidTransitionError`. Fixed the test to only promote when the
   task is still genuinely in `BACKLOG`, matching the real lifecycle
   rather than a wrong assumption about it.

## Wired into a real multi-agent dispatch loop

`dispatch_loop.py` — follows this project's established mocked-
Anthropic-client convention (`/builds/interface-lift-toolkit/
test_agent_loop.py`, every Trading Jarvis dispatch-loop test, same
standing no-live-API-access restriction every build here states): a
`FakeBlock`/`FakeResponse`/`MockAnthropicClient` stand in for the real
SDK's response shapes, and every `tool_use` call is dispatched to a
real function (`write_deliverable()`, a real file write) — never
assumed to have happened. Two loops, matching the two roles the
article's section 6 names:

- `run_worker(queue, agent_id, deliverables_dir, content_fn)` — one
  agent's loop: `claim_next_ready()`, drive a real two-turn tool-
  dispatch exchange (a `tool_use` turn, then an `end_turn`
  confirmation), `submit_for_review()`. Stops cleanly once the READY
  pool is empty (the same `NoReadyTaskError` the core module already
  raises).
- `run_reviewer(queue, deliverables_dir, grade_fn)` — pulls every task
  in REVIEW via the core module's own `list_by_status()`, grades the
  real deliverable file on disk through a caller-supplied `grade_fn`,
  then calls `review_pass()`/`review_fail()` — the loop module never
  decides pass/fail itself.

**20/20 checks pass, stable across 6 repeated runs** (`test_dispatch_loop.py`):

- A single worker driven end-to-end through the real loop, with the
  mocked tool call's write confirmed on disk (not just a return value).
- All three `review_fail` targets exercised *through the loop*, not
  just the raw queue API `test_kanban_queue.py` already covers:
  `IN_PROGRESS` (the same agent fixes and resubmits via `implement_task`
  directly, since the task never returns to the shared READY pool),
  `READY` (a genuinely *different* agent claims and finishes it after
  the reopen), and `BACKLOG` (no worker can claim it again until an
  explicit `promote_ready()` call, confirmed by running a worker against
  the empty pool first and getting `[]` back).
- The original 8-thread/30-task real-concurrency stress test rerun
  *through* `run_worker()` rather than calling `claim_next_ready()`
  directly — confirming the dispatch-loop wrapper doesn't reintroduce a
  race the raw queue API doesn't have: zero exceptions, every task
  implemented exactly once, then reviewed and reaching `DONE`.

No bug found in this round's wiring — every check passed on the first
real run, stated plainly rather than manufactured.

## Deliberately not built

- Conflicting-changes-to-shared-files detection — the article names this
  as a separate concern ("you still need to manage dependencies and
  avoid conflicting changes to shared files"), distinct from task
  ordering, and would need real file-path/diff awareness this module
  has no reason to fake.
- A real reviewer *model call* (the loop's `grade_fn` is the caller's
  own verdict logic, scripted in the test) — this round proves the
  queue and the dispatch plumbing really work together; a live grading
  policy is a separate, larger concern this sandbox's standing
  no-API-access restriction rules out testing live anyway.
- A web UI or CLI for the queue — this is a library module, matching the
  shape of `ralph-loop-runner`'s own `RalphTaskStore`.
