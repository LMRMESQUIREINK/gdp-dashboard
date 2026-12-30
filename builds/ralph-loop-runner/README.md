# ralph-loop-runner

A real, durable implementation of the "Ralph Wiggum technique" as
described in the pasted article "From Babysitting AI to Orchestrating
Agents: How AI Coding Workflows Evolved from 2025 to 2026"
(levelup.gitconnected.com / Akshat Trivedi), analyzed in
`/notes/ralph-loop-orchestration-workflows-analysis.md`.

## What this is

The article's Type B ("Ralph Loops") describes a six-step workflow: give
the agent a task list, it picks and implements exactly one task, runs
tests, records progress in persistent files/Git, starts the next pass
(often with a fresh context window), and repeats until completion
criteria are met or a stopping condition is reached.

This project already has three real, tested mechanisms that cover every
piece of that loop individually. Rather than build a fourth, separate
implementation of each piece, this build composes them into the one
thing none of them did alone — a literal task-select-one-per-pass driver
with durable, cross-process state:

- **`ralph_loop.py`** — the driver itself. `RalphTaskStore` is a
  SQLite+WAL durable task list (same journaling convention as
  `/builds/agent-checkpoint-layer/`, but a genuinely different shape:
  that build checkpoints one linear workflow's own fixed stages; this
  one holds a *list* of independent tasks and must pick exactly one per
  pass — Huntley's own stated discipline, quoted secondhand in the
  sources checked for this round: "pick the most important item and do
  only one"). `run_until_exhausted()` is the actual loop: select one
  task, run it, repeat until every task is `done` or `blocked`.
- **`gate_floor_checker.py`** — copied in unmodified from
  `/builds/gate-floor-checker/`. Used here to tell "this task needs more
  retries" (`FAIL_IMPROVABLE`) apart from "this exact task will not pass
  no matter how many more times it's retried" (`FAIL_STRUCTURAL`) —
  directly operationalizing the article's own named Type B risk
  ("agents can get stuck repeating failed approaches") with a mechanism
  this project already built and proved, instead of inventing a new one.
- **`test_integrity_guard.py`** — copied in unmodified from
  `/builds/test-integrity-guard/`. Used here to catch a real risk the
  **article itself never names** in its own Type B "What doesn't" list
  (poor specs, wasted tokens, getting stuck, insufficient tests letting
  broken code through — but not an agent passing its own tests by
  weakening them instead of fixing the implementation). `run_iteration()`
  accepts an optional before/after test-file pair and refuses to credit
  a claimed pass as genuine if `same_session_risk()` fires.

## What this is not

Not a reimplementation of Huntley's literal primitive. Per the
sources checked for this round (ghuntley.com itself is blocked from this
sandbox — DNS failure, the same egress-restriction class already
documented throughout this project — so this was checked via multiple
independent secondary sources instead, named in the notes file), the
original "Ralph Wiggum" technique is a bare, unbounded shell loop:
`while :; do cat PROMPT.md | agent; done`, with **no built-in stopping
condition at all**. The explicit "completion criteria met or a stopping
condition reached" framing the article gives as step 6 is a later,
structured addition on top of that primitive (most concretely,
Anthropic's own Claude Code plugin adds a `--completion-promise`/
`--max-iterations` pair) — not part of the original mechanism itself.
This build implements the structured, later version the article
describes, not the bare original, and says so rather than conflating
the two.

Also not built: the actual "implement this task" step. Same as
`orchestration-decision-engine`'s `Router` only ever dispatching to a
caller-registered producer, `run_iteration()`'s
`implement_and_test_fn(task_id) -> bool` is a caller-supplied callable —
what it actually does (call a live coding agent, run a real test suite)
is out of scope for this module and needs a live agent/runtime this
sandbox doesn't have.

## A real bug found and fixed while testing this build's own first draft

Two issues surfaced on the very first test run, not found by reading the
code:

1. `test_integrity_guard.IntegrityReport.is_clean` is a `@property`, not
   a method — the first draft called it as `integrity.is_clean()` and
   crashed with `TypeError: 'bool' object is not callable`.
2. **The real design flaw**: `run_iteration()`'s first draft defaulted
   `max_attempts_before_structural_check` to `1`. `gate_floor_checker`'s
   `never_cleared` is true for *any* case whose recorded trials never
   include a pass — with only one recorded trial and it failed, that is
   always the case, so checking the gate after a single failure
   classifies **every** ordinary retry-needing task as `FAIL_STRUCTURAL`
   immediately, defeating retrying at all. `gate_floor_checker`'s own
   source material states "three trials is few" as an explicit caveat on
   how much a small batch can prove. Fixed by changing the default to
   `3` — the floor the source material itself names before even
   tentatively trusting a structural read, not an arbitrary number — and
   documenting the reasoning directly in `run_iteration()`'s docstring so
   it isn't rediscovered blind later.

## Proven

11/11 tests pass (`test_ralph_loop.py`), including:

- Task selection never returns more than one task per call, and always
  picks the highest-priority pending task.
- A task that can never pass is correctly `BLOCKED` well before any
  `max_passes` safety cap is hit; a task that fails twice then succeeds
  is correctly `DONE`, never `BLOCKED` — the discrimination that proves
  the stuck-loop detector isn't just blocking on any failure at all.
- A claimed pass backed by a softened test is rejected and recorded as a
  genuine failure; an identical claimed pass with an unchanged test is
  not.
- **A real, genuine subprocess crash** (`os._exit(1)`, not a mocked
  exception) right after one attempt is recorded, followed by a
  completely fresh process opening the same database file and resuming
  correctly — the actual proof that progress "lives in the actual
  codebase, task files, test results, and Git history" rather than in
  conversation memory, the same proof method `/builds/agent-checkpoint-
  layer/` already established for its own checkpoint/resume claim.

## Next moves

1. **Same-day** — wire a real coding-agent call (even a scripted
   stand-in, matching this project's established no-live-model-access
   convention) as a concrete `implement_and_test_fn`, demonstrated
   against one of this project's own already-proven toolkits (e.g.
   `prop_firm_sizing.py`) the same way `interface-lift-toolkit` and
   `trading-jarvis` demonstrate their own tools against real code rather
   than toy stand-ins.
2. **Within a week** — a `max_passes` exhaustion report distinguishing
   "ran out of passes with real remaining work" from "every remaining
   task is `blocked`" (right now both just stop the loop; a caller
   inspecting the final state has to work out which happened by hand).
3. **2-3 weeks** — wire `ralph_loop.py` into
   `/builds/subagent-admission-pool/` so a multi-agent swarm (the
   article's own Type C) can run several independent `RalphTaskStore`
   instances concurrently, one per subagent slot, closing the loop
   between this round's Type B build and the admission-control mechanism
   already built from an unrelated DeepSeek Harness source.
