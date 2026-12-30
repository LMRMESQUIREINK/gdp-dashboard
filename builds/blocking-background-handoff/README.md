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
  signal (`handoff-signal.ts`) is now reproduced in `server_handoff.py`
  (see "All three next moves done" below) -- it was a deliberate cut in
  the original round, not left out forever.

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

`python3 -m unittest test_handoff test_server_handoff -v` -- 28/28
passing (16 in `test_handoff.py`, 12 in `test_server_handoff.py`),
stable across repeated runs, including:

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
  does not, double it;
- the `on_notice` hook firing exactly once on a real background delivery,
  never on a quiet settle, never a second time across a crash+resume
  (`resume_at_boot()`'s own `on_notice` parameter);
- `ServerHandoff`'s TTL expiry/clear/reset, and `start()` refusing a
  brand-new call outright (no job row persisted) while the signal is
  active, succeeding again once it clears or naturally expires.

## All three next moves done, not a subset

**Same-day — wired into `/builds/managed-session-log/`.** A new
`on_notice: Optional[Callable[[str, str], None]] = None` hook on
`BlockingHandoff` and on the module-level `resume_at_boot()` -- called
exactly once per job, only on a genuine (non-duplicate) real notice
delivery, never on a quiet settle. `handoff.py`/`server_handoff.py` are
copied in unmodified alongside `managed_session.py`'s own `SessionStore`;
`background_handoff_bridge.py` wires `on_notice` to
`SessionStore.emit_event(session_id, kind="async_tool_result", ...)`, so
a backgrounded job's eventual real result lands as a real, retrievable
session event -- visible through `get_events()`/`build_context_window()`
exactly like any other event in that session's history, not a separate
notices table nobody but the harness that started the call would think
to read. Proven with a genuine cross-process crash (the same
`crash_harness.py` subprocess pattern, `os._exit(1)`, no cleanup): a
fresh process's `resume_and_notify_session()` reattaches and the real
outcome appears as exactly one session event, with a second resume
proven not to duplicate it. **A real bug found and fixed while
integrating this, not assumed working from the design**: `SessionStore`
had no `check_same_thread=False`/lock, so calling `emit_event()` from
`handoff.py`'s own background watcher thread (a different thread than
the one that opened the store) crashed with
`sqlite3.ProgrammingError` -- the same class of bug this build's own
original round found and fixed in `JobStore`, now found and fixed a
second time in a different store it had to integrate with. Fixed with
the identical pattern (`check_same_thread=False` + a single `RLock`
wrapping every method that touches the connection). 3 new tests in
`test_handoff.py` plus 4 new tests in
`managed-session-log/test_background_handoff_bridge.py`, none
regressed.

**Within a week — `server_handoff.py`.** `ServerHandoff`, ported
directly from the real `handoff-signal.ts` (`begin()`/`clear()`/
`active()`, default TTL 120 seconds, clock injectable for tests, exactly
matching the real source). Wired as an optional `handoff_signal`
parameter on `BlockingHandoff.start()`: while active, `start()` raises
`HandoffRefused` with the real refused-message text and **never
persists a job row at all** -- nothing happened, so nothing needs to be
parked or resumed later, unlike a call already running. The real
source's whole point, locked in with a dedicated test: the refused
message ("run it again after the restart") and the already-backgrounded
message (`DONT_POLL_TEMPLATE`, "don't... run it again") must never say
the same thing, and never do. 12 new tests, all passing on the first
real run.

**2-3 weeks — wired into `/builds/interface-lift-toolkit/`'s tool
registry.** `background_tool_wrapper.py`: `register_backgroundable_tool()`
derives the real schema from the wrapped function itself (unchanged for
the model), but dispatches through `call_with_background_handoff()`,
which runs the real call in a background thread and blocks up to a
caller-set timeout -- a fast call returns its real result transparently;
a slow one returns the real don't-poll status dict for that turn, with
the real eventual output delivered later via the same notice mechanism.
Proven against `toolkit/loop.py`'s real `run_agent()` through a mocked
Anthropic client (this project's standing convention): the dispatch loop
never hangs on a deliberately slow tool, and the model sees the real
backgrounded status for that turn rather than a hang or a stub. **A real
bug found and fixed while integrating this, not assumed working from the
design**: `JobStore.upsert_job()` always assumed `output` was a plain
string (true of every fixture in the original build), but this toolkit's
real tools return dicts -- `sqlite3.ProgrammingError: type 'dict' is not
supported` on the very first real run. Fixed in the shared `handoff.py`
itself (JSON-encode `output` for storage only when it isn't already a
string; a plain string is stored exactly as before, unchanged) rather
than papered over in the wrapper, since any future caller whose tool
returns a non-string output would hit the identical crash. Re-ran every
pre-existing test in all three builds this file is now copied into
(`blocking-background-handoff`, `managed-session-log`,
`interface-lift-toolkit`) after the fix -- zero regression. 11 new
checks in `test_background_tool_wrapper.py`, all passing.

`interface-lift-toolkit`'s `okf_knowledge/` bundle gained three new
concept files (`handoff.md`, `server-handoff.md`,
`background-tool-wrapper.md`); `/builds/okf-navigator/drift_check.py`
caught one real, immediate omission on the first run
(`background_tool_wrapper.py`'s own real import of `toolkit/registry.py`
wasn't yet listed there) -- fixed, then re-confirmed clean across all
four of this project's real `okf_knowledge/` bundles.
