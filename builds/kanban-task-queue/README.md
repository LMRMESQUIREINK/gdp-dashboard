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

## Deliberately not built

- Conflicting-changes-to-shared-files detection — the article names this
  as a separate concern ("you still need to manage dependencies and
  avoid conflicting changes to shared files"), distinct from task
  ordering, and would need real file-path/diff awareness this module
  has no reason to fake.
- Wiring this into a real multi-agent dispatch loop (the mocked-Anthropic
  convention this project uses elsewhere) — this round proves the queue
  mechanism itself works under real concurrency; wiring it to an actual
  agent loop is a named next-move, not rushed in alongside the core
  mechanism.
- A web UI or CLI for the queue — this is a library module, matching the
  shape of `ralph-loop-runner`'s own `RalphTaskStore`.
