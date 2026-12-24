# blocking-background-handoff

A standalone, dependency-free Python reimplementation of one concrete
mechanism read directly from the real `anomalyco/opencode` source
(`packages/core/src/codemode/job.ts` + `handoff-signal.ts` + `tool.ts`,
MIT) -- not a port of OpenCode's own Effect-based code, which this build
doesn't use at all, but an independent reconstruction of the same real
behavior, verified against the real source line by line before anything
here was written.

Full source analysis: `/notes/opencode-codemode-handoff-analysis.md`.

## The problem

A tool call can take arbitrarily long. Two bad options:

1. Block the whole conversation until it finishes -- the model, and the
   person using it, just wait, possibly forever.
2. Fail it after a timeout -- the work is lost, or the model is tempted to
   poll/retry/re-run it, duplicating work that may still be running.

OpenCode's real `CodeModeJob.execute` takes a third path: block up to a
configurable timeout (2 minutes by default). If the work finishes in
time, return the real result directly. If it doesn't, don't fail --
detach the call into the background, tell the model explicitly not to
poll or re-run it, and deliver the real result later as an asynchronous
notice injected into the session. And if the *process* watching that
background job dies in the meantime (a crash, a restart), the job must
not be silently lost and must never be wrongly reported as "cancelled" --
either a resuming process finishes watching it and delivers the one true
outcome, or, if nobody ever resumes it, it's settled once, honestly, as a
restart interruption.

## What this reproduces, verified against the real source

- **`block(job_id, timeout)`** -- `("finished", outcome)` if the work
  settles within the timeout (no notice is ever produced for this path --
  confirmed in the real source: a call that resolves inside its own
  blocking wait never gets a `notificationID` at all, so it structurally
  cannot produce a notice), or `("backgrounded", message)` with the exact
  real don't-poll wording once it doesn't:

  > Script `<id>` is still running after `<N>` seconds and moved to the
  > background. You'll be notified when it finishes. Don't poll, sleep,
  > or run it again.

- **Idempotent, deterministic notice delivery.** `notice_id(job_id)`
  always returns the same string for the same job id -- the same property
  the real `noticeID` has ("the run's own ascending ID... so it sorts
  with the session's messages and a later boot reuses it"). The store
  enforces this with a `UNIQUE` constraint, so a notice written by a
  process that then crashes and a notice written again by whatever
  resumes it collapse onto exactly one row, never two.

- **Three endings kept structurally distinct**, matching the real
  source's own distinction between a caller cancel, a quiet session
  teardown, and a restart interruption -- the real code never reports the
  latter as "cancelled":
  - `cancel(job_id, caller=True)` -- loud: settles `"cancelled"`, one
    notice.
  - `cancel(job_id, caller=False)` -- quiet: settles `"cancelled"`, but
    delivers **no** notice at all (nothing is left listening to be
    woken -- the real source's `closed` check on a torn-down session).
  - `park_for_restart(job_id)` -- neither a cancel nor a completion. The
    real underlying work keeps running (it lives in its own detached
    process); a resuming process is expected to finish watching it and
    report however it actually ends. Reproduces the real `finish()`'s
    behavior: *any* interrupt-only failure of the original blocking call
    -- not just a deliberately signalled restart -- routes through
    `parkSaved`, never straight to a cancelled settlement.
  - `discard_parked(job_id)` -- a parked job whose resume will never
    come is settled once as a restart failure
    (`"Interrupted by server restart."`, the real source's own message),
    never silently left with no outcome, and never mislabelled
    "cancelled". Refuses to run on a job that was never explicitly
    parked -- reproducing the real `discardSaved`'s scope (it only ever
    acts on runs a handoff actually saved), so a plain backgrounded job
    nobody has decided to give up on can only ever be *resumed*, never
    discarded.

- **Genuine crash survival**, not a mocked one: the real work in
  `fixtures/slow_work.py` runs as a detached OS subprocess
  (`start_new_session=True`), independent of whatever started it. A
  separate harness process (`fixtures/crash_harness.py`) starts a job,
  reaches either the "backgrounded" state or an explicit park, then calls
  `os._exit(1)` -- a real crash, no cleanup. `resume_at_boot()` in a
  brand-new process reattaches via the durably-persisted recovery
  descriptor, finishes watching the still-running detached work, and
  delivers exactly one notice with the **true** final outcome.

## What's a deliberate simplification

- OpenCode's real job ships on top of Effect's fiber/scope machinery and
  a full SQLite-backed outbox/session model; this build uses plain
  `threading` + a small SQLite+WAL store (same durability convention as
  this project's `agent-checkpoint-layer`/`run-terminal-ledger`), which
  is enough to prove the same properties without needing Effect at all.
- The real source's codemode scripts can themselves be *resumed* mid-
  execution from a saved snapshot after a restart (`waitSaved`'s
  `RunState` schema). This build's "real work" is a single detached
  subprocess that either finishes or doesn't -- resuming means
  reattaching to watch it, not replaying its internal state. Reproducing
  the snapshot-resume format itself would need the rest of OpenCode's
  codemode REPL, well out of proportion to this one mechanism.
- `ServerHandoff`'s TTL-bounded "refuse new work during a handoff window"
  signal (`handoff-signal.ts`) -- a related but separate concern (whether
  a *new* call should even start during a restart window) -- isn't
  reproduced here; this build is scoped to what happens to work *already
  in flight*.

## Real bug found and fixed while building this, not assumed correct

The first draft's background watcher thread unconditionally settled and
notified on completion, regardless of whether the call had actually timed
out into "backgrounded." Caught by `test_finishes_within_timeout_returns_directly`
failing on its first real run (a notice existed where none should): a
call that resolves within its own blocking wait produced a notice anyway.
Fixed to match the real source's actual control flow -- only the
timed-out-into-background path ever becomes eligible to produce a notice;
the direct-return path settles the job's status with no notice at all,
since nothing is waiting to be woken. A second, smaller issue (SQLite
objects can't cross threads by default) was caught by the very first test
run and fixed with `check_same_thread=False` plus a single `RLock`
serializing all access, including from the watcher thread that detects a
background job's real completion.

## Tests

`python3 -m unittest test_handoff -v` -- 13/13 passing, stable across
repeated runs, including:

- the direct-return path producing zero notices (the regression above);
- the exact don't-poll/sleep/re-run message on timeout;
- one real notice on eventual background completion;
- a quiet teardown producing no notice even as the real work keeps
  running to completion underneath it;
- a loud cancel producing exactly one "cancelled" notice;
- deterministic notice ids and idempotent duplicate-delivery handling;
- `discard_parked` refusing to run on a non-parked job;
- a discarded parked job settling as a restart failure, never "cancelled",
  never silently lost;
- a cancelled job excluded from a later resume scan even with its
  recovery descriptor still on file;
- two genuine, separate-process crash scenarios (raw crash after
  backgrounding; park before ever backgrounding) both correctly resumed
  by a fresh process with the real final outcome, never "cancelled",
  with a second resume call proven to be a safe no-op;
- a narrow-race case where the first process itself manages to deliver
  the notice moments before crashing -- a later resume must not, and
  does not, double it.

## Three suggested next moves

- **Same-day** -- wire `resume_at_boot()` into this project's own
  `/builds/managed-session-log/` as the mechanism that turns a delivered
  notice into a real injected session event (reusing that build's
  `emit_event`/`get_events` convention), so a backgrounded job's eventual
  result actually lands in a session's visible history instead of a
  separate notices table.
- **Within a week** -- a `ServerHandoff`-style TTL-bounded signal (ported
  from `handoff-signal.ts`'s real design, not yet reproduced here) that
  refuses to *start* a brand-new backgroundable call during an active
  restart window, with the real source's own distinct advice for that
  case ("run it again after the restart") kept separate from the
  already-backgrounded case's advice ("don't... run it again").
- **2-3 weeks** -- wire this into `/builds/interface-lift-toolkit/`'s
  tool registry as a generic wrapper any registered tool can opt into
  (`effect="local"` tools that might run long), so a slow tool call in
  that toolkit gets the same block-then-background-then-notify behavior
  instead of either blocking the whole dispatch loop or failing outright.
