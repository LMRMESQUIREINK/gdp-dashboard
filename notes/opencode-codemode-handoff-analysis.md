# Analysis: OpenCode's codemode block/background/handoff mechanism

**Source**: a 135MB zip upload, `opencode-dev.zip`, containing a full
checkout of **OpenCode**, "the open source AI coding agent" -- version
2.6.7, `package.json`'s own `"repository"` field pointing at
`https://github.com/anomalyco/opencode`, MIT licensed. 20,676 files,
317,756,496 bytes uncompressed, a real production monorepo (TypeScript
core/server/CLI/TUI + a Rust desktop app, `packages/desktop/`).

## Measure before reading for meaning

Listed the zip (`unzip -l`) before extracting anything, confirmed no
`node_modules` bloat inflating the file count (one incidental hit only),
and read `package.json`/`README.md` directly out of the archive with
`unzip -p` rather than extracting the whole 317MB tree into the working
repo. Top-level package sizes by file count: `packages/desktop` (5,992),
`services/site` (4,095), `packages/cli-rs` (2,711), `packages/ui` (1,884),
`packages/core` (1,415), `packages/ai` (1,199) -- a real, actively
developed, multi-language codebase, not a toy or a stub.

## Identity, verified via web search rather than assumed from training

Dispatched a research agent to check facts this project's training data
might have stale: `anomalyco/opencode` is confirmed the real, current
repo. OpenCode was originally `sst/opencode` (the SST/Serverless Stack
team); that company rebranded to **Anomaly Innovations, Inc.** (same
founders, Jay V and Frank Wang) and OpenCode moved to the `anomalyco`
GitHub org -- confirmed via OpenCode's own Terms of Service, which name
"ANOMALY INNOVATIONS, INC." as the provider. Star count is real and large
but the exact current figure is unsettled across sources: ~100K in April
2026, growing to ~219,400 stars / ~29,300 forks as of the most recent
figure found (October 2026); no December figure was located, so the
current count is reported as "219K+, plausibly higher," not as an exact
number. "Rune" -- named in this repo's own README ("To build OpenCode
(Rune) from source...") -- is confirmed real: OpenCode's desktop app was
rebuilt from Electron/SolidJS onto a new Rust-based runtime called Rune,
shipped in OpenCode 2.6.0 (~Dec 17, 2026), which lines up exactly with
this zip's own `v2.6.7`. Reputation: genuinely prominent, widely covered
as one of the most-starred open-source AI coding agents of 2026 and
frequently compared directly against Claude Code/Cursor/Aider in
dev-blog coverage -- though superlative framings ("beat Claude Code")
come from blog-tier sources, not an authoritative benchmark, and are
reported here as such rather than repeated as settled fact.

## Why this one mechanism, not a survey of the whole repo

Per this project's established discipline on large real codebases
(`morluto/rea`, `bytedance/deer-flow`, `deepseek-ai/deepseek-harness`),
the useful move on a 20,000-file production monorepo is reading one
concrete, fully-specified, independently verifiable mechanism in full,
not skimming the whole stack. `packages/core/src/codemode/` -- a
directory of job/execution/snapshot/handoff-signal files, sitting
directly on top of a generic `job.ts` service whose real database
migration history includes an `execution_claim_attempts` migration --
was the clearest candidate: a self-contained, precisely engineered
mechanism with real, checkable behavior, distinct from anything already
in this project's `/builds/`.

Read in full, directly from the real source (not summarized from
comments): `packages/core/src/codemode/job.ts` (329 lines),
`handoff-signal.ts` (46 lines), and the relevant sections of
`packages/core/src/codemode/tool.ts` (the `parkSaved`/`savedRun`/
`discardSaved` functions and their surrounding `RunEntry` state machine).

## What the real code does

`CodeModeJob.execute` wraps a tool call's real execution in a job. The
caller blocks on the result up to a timeout (`BLOCK_TIMEOUT = "2
minutes"`, or a caller-supplied `options.timeout`). Two real outcomes:

1. **The work finishes within the timeout.** The call resolves directly
   with the real result -- `restore(Deferred.await(result))`. No
   `notificationID` is ever assigned for this path, which matters: it
   structurally means a call that resolves inside its own blocking wait
   can never produce a notice, confirmed by reading `deliver()`'s and
   `jobs.background()`'s call sites directly rather than assumed.

2. **The timeout elapses first.** The call does *not* fail. It calls
   `jobs.background(id)`, builds an explicit status string --
   `"Script <id> is still running after <waited> and moved to the
   background. You'll be notified when it finishes. Don't poll, sleep, or
   run it again."` -- and returns that as if it were the tool's own
   final result. The real work keeps running. Its eventual outcome is
   delivered later as a **synthetic notice** -- a message injected
   directly into the session's history, built by `notice()` from the
   job's own final status/output/error, via `deliver()`'s
   `synthetic({...})` call.

Three real distinctions, each read directly in the code before being
taken as a claim:

- `noticeID(runID)` is deterministic -- derived purely from the job's own
  run id ("the run's own ascending ID behind `msg_`, so it sorts with the
  session's messages and a later boot reuses it"). This is what makes
  re-delivery across a restart safe rather than duplicative.
- `deliver()`'s own `closed` check: a session whose worker was torn down
  must never have its notice wake anything, handled by checking a
  persisted marker rather than the in-process handle set ("no worker is
  open yet at boot, so the in-process handle set cannot tell a torn-down
  worker from one waiting for this notice").
- `finish()`'s interrupt handling: *any* interrupt-only failure of the
  original (not-yet-backgrounded) call -- not only a deliberately
  signalled restart -- calls `CodeModeTool.parkSaved(id)` before failing
  the local caller with `"Interrupted by server restart."`. This is never
  the same code path as a caller's explicit cancel; an interrupted
  in-flight call is never settled as "cancelled."

`tool.ts`'s `parkSaved`/`discardSaved` (read directly, not inferred):
`parkSaved(runID)` waits on a `release` deferred that only resolves once
a saved run is actually released -- either by a resuming process (success
path: the real outcome is eventually reported) or by `discardSaved`,
which cancels every saved run from a *failed* handoff and releases them
as interrupted, which is what lets the original caller's own `finish()`
settle with "Interrupted by server restart" rather than hang forever.

`handoff-signal.ts`'s `ServerHandoff` adds a related, separate, time-
bounded (`TTL = 120s`) signal: "the server is restarting, so this Code
Mode script was not started. Run it again after the restart." -- a
deliberately *different* instruction from the already-backgrounded case's
"don't... run it again," because the two situations are opposite: one is
work that never started (safe, even encouraged, to retry), the other is
work that's already running somewhere and would be duplicated by a retry.

## What was built, and why it's new

Checked `/builds/` first before building anything. `agent-checkpoint-
layer` durably checkpoints one linear workflow's own fixed stages across
a crash -- not a single long-running tool call that detaches from its own
blocking wait partway through and later reports asynchronously.
`managed-session-log` is a durable append-only event log plus a
context-window-builder -- about what the model sees, not about the
block-then-background transition itself. `run-terminal-ledger` gives
idempotent *terminal-outcome* confirmation across racing writers -- close
in spirit (idempotent delivery) but for a different problem (preventing
two processes from each wrongly believing they won a takeover race), not
for the specific block/timeout/background/restart-park/resume/notice
lifecycle read above. Nothing in this project's portfolio reproduces this
particular mechanism.

Built `/builds/blocking-background-handoff/` -- see that build's own
README for the full mechanism, the deliberate simplifications, the real
bug found and fixed while building it (an unconditional-settle bug in
this build's own first draft, caught by its own first test run, not a
flaw in the real source), and the test suite, including two genuine
separate-process crash scenarios proving the restart-survives and
never-reported-as-cancelled properties for real rather than by
assertion.

## Addendum: all three suggested next moves done, not a subset

**Same-day -- wired into `/builds/managed-session-log/`.** A new
`on_notice` hook on `BlockingHandoff`/`resume_at_boot()` (called exactly
once per job, only on a genuine non-duplicate delivery) is bridged to
`SessionStore.emit_event(kind="async_tool_result")` via a new
`background_handoff_bridge.py`, so a backgrounded tool call's eventual
real result lands as a real, retrievable session event rather than a
separate notices table. Proven with a genuine cross-process crash+resume
(`os._exit(1)`, no cleanup) producing exactly one session event, with a
second resume proven not to duplicate it. **A real bug found while
integrating, not assumed working**: `SessionStore` had no
`check_same_thread=False`/lock, so `emit_event()` called from `handoff.py`'s
own background watcher thread crashed with `sqlite3.ProgrammingError` --
the identical bug class the original round already found and fixed in
`JobStore`, found and fixed a second time in a different store it now
had to integrate with, same fix (`check_same_thread=False` + `RLock`).

**Within a week -- `server_handoff.py`.** `ServerHandoff`, ported
directly from the real `handoff-signal.ts` (`begin()`/`clear()`/
`active()`, default TTL 120 seconds matching the real source). Wired as
an optional `handoff_signal` parameter on `BlockingHandoff.start()`:
while active, a brand-new call is refused outright with the real
refused-message text ("run it again after the restart") and **never
persists a job row at all** -- nothing happened, so nothing needs
parking or resuming, unlike a call already in flight. Locked in with a
dedicated test that the refused message and the already-backgrounded
`DONT_POLL_TEMPLATE` message ("don't... run it again") can never say the
same thing.

**2-3 weeks -- wired into `/builds/interface-lift-toolkit/`'s tool
registry.** `background_tool_wrapper.py`'s `register_backgroundable_tool()`
derives the real schema from the wrapped function (unchanged for the
model) but dispatches through the real block-then-background mechanism:
a fast call returns transparently, a slow one returns the real
don't-poll status for that turn, with the eventual real output delivered
later via the same notice mechanism. Proven end-to-end through
`toolkit/loop.py`'s real `run_agent()` against a mocked Anthropic client
(this project's standing dispatch-loop-testing convention): the loop
never hangs on a deliberately slow tool. **A second real bug found while
integrating, not assumed working**: `JobStore.upsert_job()` always
assumed `output` was a plain string (true of every fixture in the
original build), but this toolkit's real tools return dicts --
`sqlite3.ProgrammingError: type 'dict' is not supported` on the very
first real run. Fixed in the shared `handoff.py` itself (JSON-encode
`output` for storage only when it isn't already a string, leaving the
plain-string case byte-for-byte unchanged) rather than papered over in
the wrapper, since any future caller with a non-string tool output would
hit the identical crash. Every pre-existing test in all three builds
`handoff.py`/`server_handoff.py` are now copied into was re-run after
both fixes -- zero regression throughout.

`interface-lift-toolkit`'s `okf_knowledge/` bundle gained three new
concept files for the copied-in modules; `/builds/okf-navigator/
drift_check.py` caught one real, immediate omission on the first run
(`background_tool_wrapper.py`'s own real import of `toolkit/registry.py`
wasn't yet listed there) -- fixed, then re-confirmed clean across all
four of this project's real `okf_knowledge/` bundles.
