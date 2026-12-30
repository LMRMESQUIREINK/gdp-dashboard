# ZCode `command-inbox.ts` -- analysis

Source: a bare zip upload, `ZCode-main.zip` (sha256
`dd4ec13b9340ebb789248d0e582a6b845576b4f1614ab5f28425861ab3a369b5`),
no accompanying text. 226,592,740 bytes uncompressed, 21,393 files.

## Measured before reading for meaning

- `unzip -l` on the archive, not an assumption about its contents.
  Root-level files: `AGENTS.md`, `CONTEXT.md`, `DESIGN.md`,
  `UI_PLUGIN.md`/`UI_PLUGIN.en.md`, `README.md`/`README.en.md`,
  `LICENSE` (Apache-2.0, confirmed by reading the file directly, not
  the `package.json` field alone), `NOTICE.md`,
  `THIRD-PARTY-NOTICES.md` (3.47MB -- consistent with a large pnpm/
  Electron monorepo bundling many third-party license texts),
  `architecture-policy.yaml` (137KB), `dependency-graph.mmd`,
  `pnpm-workspace.yaml`, `skills-lock.json`, `mise.toml`.
- `package.json`: `name: "zcode"`, `version: "4.2.0"`, `license:
  "Apache-2.0"`, and -- checked directly rather than assumed --
  `repository`/`homepage`/`author`/`description` are all `null`. This
  is a real internal/commercial product captured as a source snapshot,
  not an open-source project with its own public repo page to
  cross-check against.
- `README.md`'s own "更新" (Updates) section lists 14 dated version
  bumps from `2026-9-23` (v3.14.3) through `2026-12-07` (v4.2.0) --
  an actively, frequently shipped product, not an abandoned or
  one-off export.
- `README.md`/`README.en.md` describe ZCode as "an AI coding workspace
  with desktop, browser, and terminal interfaces" -- desktop (Electron),
  web, and a separate `apps/zcode-cli/` Agent CLI and runtime, included
  as a plain directory in the same repo (no git submodule).
- `CONTEXT.md` is a real, dated (2026-07) domain glossary for ZCode's
  own plugin marketplace/store UI, and names `claude-plugins-official`
  explicitly as one marketplace id a user can add among several
  "Personal Source" entries -- i.e. ZCode's own plugin system can
  consume Claude Code's real plugin-marketplace format as one source
  among its own. Not independently verified beyond what this one file
  states; not the subject of this round's build.

## What was read in full, not surveyed

Per this project's established large-codebase discipline
(`morluto/rea`, `bytedance/deer-flow`, `deepseek-ai/deepseek-harness`,
`vercel-labs/zerolang`): rather than survey all 21,393 files, one
concrete, fully-specified, already-tested mechanism was read in full --
`apps/zcode-cli/packages/bootstrap/src/zcode-protocol-v4/
command-inbox.ts` (623 lines) plus its own real test file,
`apps/zcode-cli/packages/bootstrap/tests/command-inbox.test.ts`
(973 lines, 34 named test cases, read by name in full before deciding
what to reproduce).

`AGENTS.md` names the real motivating constraint directly: "已接受的
busy/running 输入由 CLI/runtime `CommandInbox` 串行 admission" (accepted
busy/running input is serially admitted by the CLI/runtime's
`CommandInbox`) -- this is a real, load-bearing piece of ZCode's own
engineering, not an incidental file.

## The mechanism

`CommandInbox` is an idempotent command-admission layer solving a
problem every long-lived agentic CLI with retryable network calls has:
a client can retry a command while the original attempt is still
running, has already finished, or has been evicted from a bounded
idempotency cache -- and a naive design either re-executes a still-
running side effect (duplication) or never bounds its own cache
(unbounded memory growth over a long session).

Three mechanisms, read directly from the real code:

1. **Three strictly separated fact tiers** (`inFlight`/`liveInputs`/
   `settled`), with only `settled` subject to a bounded per-session LRU
   (`PROTOCOL_V4_LIMITS.idempotencyTablePerSession`, 512). The real
   source's own comment states the bug this structure fixes directly:
   "旧单表 LRU 会在 >512 条 churn 时淘汰仍在执行/队列里的命令，随后 query
   返回 unknown，重试再次执行" (the old single-table LRU would, under
   >512 entries of churn, evict a command still executing/queued; a
   later query then returns "unknown," and the retry executes it
   again) -- an old-design bug the author is explicitly contrasting
   their own fix against, visible only by reading the comment attached
   to the fix, not just the fix itself.

2. **Content-addressed request identity with an explicit field-
   exclusion mechanism.** `requestIdentity()` hashes `[clientId, type,
   payload]` (object keys sorted for determinism) after stripping
   `HOST_DERIVED_CREATE_SESSION_FIELDS` and two other documented
   carve-outs (a credential-rotation field, a display-title field) from
   the payload first. The real source states its own motivating bug in
   a comment: "项目 roots 在两次重试之间变化时，Host 补入的附加目录随之
   变化（E2E 实测 [] → [新 root]），同一创建请求被判成
   proto.commandConflict" (when a project's roots change between
   retries, the Host-injected additional directories change
   correspondingly -- observed in a real E2E test as `[] → [new
   root]` -- and the same creation request gets misjudged as a
   conflicting one). A legitimate retry whose dispatch-time context
   happens to differ benignly must not be rejected as a different
   request.

3. **A two-level FIFO async gate** (`AsyncGateRegistry`, a chain of JS
   Promises keyed by string). A per-`(session, commandId)` gate
   serializes the admission decision; a separate per-session gate is
   acquired right after and held across the *entire* lifecycle, from
   admission through the caller's own `settle()` call -- the source's
   own comment: "session gate 持有到 settle，因而同 session 不同
   commandId 以 CLI 实际执行 admission 的顺序串行" (the session gate is
   held until settle, so different command ids in the same session are
   serialized in the CLI's actual execution admission order). The key
   gate is deliberately released early, right after the new in-flight
   entry is pinned into the map -- "新命令先 pin，再释放 key gate"
   (pin the new command first, then release the key gate) -- so a
   second caller racing in on the exact same key sees the pinned entry
   immediately rather than a window where it might look unadmitted.

A fourth, smaller but precisely stated distinction: a terminal
`"failed"` fact is never silently overwritten by a `"duplicate"`
status on retry -- "failed 是终态事实，不得被 duplicate 状态覆盖后让
UI/服务误判为可接受" (failed is a terminal fact; it must not be
overwritten by a duplicate status that would let the UI/service
wrongly treat it as acceptable).

## Checked `/builds/` first

Searched for `in-flight`/`idempotent`/`admission` across every real
build's Python source before deciding to build anything. The closest
candidates, and why none of them are this mechanism:

- `policy-control-plane/policy/execution_ledger.py` tracks one action's
  status (`staged`/`confirmed`/`committed`/`failed`/`unknown`) -- a
  single-request lifecycle, not a bounded-vs-pinned three-tier fact
  store serving many concurrent commands with content-addressed
  identity.
- `subagent-admission-pool/admission_pool.py` does per-creator sibling-
  name reservation and a shared capacity pool -- admission control for
  *how many* things may run concurrently, not idempotent re-admission
  of a *retried* request.
- `run-terminal-ledger`/`fingerprinted-ledger-prereg` give idempotent
  terminal-outcome confirmation across racing writers -- close in
  spirit (idempotent, content-addressed) but for a different problem
  (two processes each wrongly believing they won a takeover race), with
  no three-tier pinned-vs-bounded fact separation and no session-level
  execution-order serialization.
- `blocking-background-handoff/handoff.py` is the nearest relative --
  also from reading a real coding-agent harness's source in full, also
  about a call that outlives one request/response cycle -- but it
  solves a different problem (block-then-background a single long-
  running call and deliver its result later), not admission/dedup of
  many retried commands against each other.

Nothing in this project's portfolio reproduces this specific
combination. Built `/builds/command-inbox/` -- see that build's own
README for the full mechanism, the deliberate adaptations (a
per-call `exclude_fields` parameter in place of ZCode's own
hardcoded, command-type-specific field set), the real bugs found in
this round's own first-draft TEST SUITE (not the module) -- a
self-induced deadlock from churning the same session a pinned command
was deliberately left open against, and a false conflict from reusing
one command id with differing payloads -- and the full test suite,
including real concurrent `threading.Thread` instances (not simulated
sequentially) for every timing-sensitive property: shared-final-result
waiting, strict per-session FIFO ordering, and full parallelism across
different sessions.

## All three suggested next-moves done in one round, not a subset

Full writeup in `/builds/command-inbox/README.md`'s own "All three next
moves done, not a subset" section. Summary: (1) **same-day** -- a new
`on_settle` constructor-level hook on `CommandInbox` (the same shape as
`blocking-background-handoff`'s own `BlockingHandoff(on_notice=...)`),
wired via a new `command_inbox_session_bridge.py` to
`managed-session-log`'s `SessionStore.emit_event()`, so a command's
real final fact becomes a durable, retrievable session event rather
than living only in this module's in-memory `settled` dict -- 6 new
tests, zero regression on that build's 36 pre-existing ones; (2)
**within a week** -- a real durable-fallback lookup chain
(`fallback_chain`, consulted in fixed priority order on a full
in-memory miss, with fallback hits warmed back into the settled LRU),
so an evicted-from-LRU command resolves correctly from durable storage
instead of reporting "unknown," with recovered `request_identity`
still catching a genuine conflict when the durable store can supply
it, and a real, honestly tested scope limit when it can't -- 8 new
tests (31/31 total, up from 23), with a real deadlock found and fixed
in this round's own first test draft (churned filler commands that
never called `settle()` held the per-session FIFO gate open forever);
(3) **2-3 weeks** -- `admission_backgroundable_tool.py` wires
`CommandInbox` in front of `/builds/interface-lift-toolkit/`'s own
`background_tool_wrapper.py` job ids, using the call's own content hash
as the command id (since `run_agent()` has no separate stable request
id to supply), so a retried tool call reuses an already-admitted job's
id instead of re-running the underlying function -- 15 new checks, all
real `threading.Thread` races for the two cases needing genuine
concurrency, one real bug found and fixed on the first run (a job-id-
generating `decide()` closure that was defined but never actually
passed to the `CommandInbox` constructor), stable across 4 repeated
runs, zero regression across all four of that toolkit's pre-existing
suites. Two new `okf_knowledge/` concept files plus three existing
ones' Consumers sections updated; `/builds/okf-navigator/drift_check.py`
confirmed zero drift across all four of this project's real
`okf_knowledge/` bundles afterward.

## A second round of next-moves, all three done in one round

Three further follow-ups: (1) a combined stability run, (2) closing
the write/read loop between the first round's same-day and within-a-
week moves, (3) wiring the admission layer into a second, genuinely
different dispatch shape.

**Confirmed stability** -- `test_admission_backgroundable_tool.py` and
`test_command_inbox_session_bridge.py` run together (3 combined runs,
plus 3+3 individually) with zero flakes, matching the stability
already observed in the round that shipped them.

**Closed the loop between same-day and within-a-week, for real** --
before this round, the write side (every settle logged as a durable
session event) and the read side (a fallback chain consulted on an
in-memory miss) had each been built and tested, but never actually
composed: the within-a-week round's own fallback tests used a
synthetic in-memory `dict` standing in for "durable storage," never
`managed-session-log`'s real SQLite-backed `SessionStore`. Closing
this needed `command_inbox.py`'s own `on_settle` hook widened from 3
args to 4 (`request_identity` added) -- a deliberate, documented
backward-INCOMPATIBLE extension of a hook that shipped just one round
earlier, since without the identity, a fallback-recovered entry can
never catch a genuine conflict, only ever replay a duplicate. The
module's own docstring states this plainly rather than hiding the
break; the one existing caller (`command_inbox_session_bridge.py`'s
`on_settle` closure) was updated to match, and `command-inbox`'s own
31-test suite (which never called `on_settle` with the old 3-arg
shape in any test) stayed green with zero changes needed.
`command_inbox_session_bridge.py`'s `make_session_backed_inbox()` now
wires BOTH the write path (`on_settle` -> `emit_event`) and the read
path (a new `make_fallback_from_session_store()` -> `get_events()`)
onto the SAME `CommandInbox`, so a command genuinely evicted from the
in-memory settled LRU resolves by reading back the SAME durable event
this module itself wrote when the command first settled -- a real
round trip through SQLite. 4 new tests (10/10 total in that file,
46/46 across the whole `managed-session-log` build, up from 36): the
real eviction-then-recovery round trip (confirmed against a bare,
fallback-less `CommandInbox` first, to prove the eviction is genuine
and not assumed); the recovered identity still catching a real
conflict through actual SQLite, not a synthetic dict; and -- the
sharpest proof -- a BRAND NEW `CommandInbox` instance, sharing nothing
but the same `SessionStore` with the one that originally admitted and
settled the command, correctly recovering it purely from durable
storage, the real process-restart case this whole mechanism exists
for. No bug found in this round's composition; everything passed on
the first real run.

**Wired into `/builds/trading-jarvis/`'s own tool-dispatch loop, a
genuinely different dispatch shape than the first round's**
`ToolRegistry` -- trading-jarvis's `_run_tool()` is a plain `if name ==
"...":` chain, so there was no schema-derivation layer to wrap, only
the call site inside `ask_jarvis()`'s loop. A new
`jarvis_command_inbox.py` scopes one `CommandInbox` to one
`ask_jarvis()` conversation at a time (never a module-level global
shared across unrelated conversations, which would wrongly dedupe two
different users' identical legitimate requests against each other). **A
real field-collision risk found by reading `jarvis_memory.
remember_preference()` BEFORE writing any admission code, avoided by
design rather than caught by a failing test afterward**: that tool's
own return dict already carries a `"status"` key (the memory record's
own live/superseded status) -- merging a tool's real result directly
into CommandInbox's top-level ack would let its own duplicate-ack
`"status": "duplicate"` marker silently overwrite the real field on
every retry. Avoided by always nesting the real result under a
dedicated `"cached"` key instead of merging it into the ack at all, so
CommandInbox's own bookkeeping can never collide with any key any
`_run_tool` branch returns, now or later. 11 new tests in
`test_jarvis_command_inbox.py` (96/96 across the whole build, up from
85, zero regression on all four pre-existing suites): a retried
`remember_preference` call (this build's two write-side-effect tools
mint a brand-new random `memory_id` on every call, so a retry without
admission would otherwise create a second record) reuses the exact
same `memory_id`, with its real `"status"` field confirmed untouched;
a DIFFERENT conversation's identical request is deliberately NOT
deduped against the first, proving the scoping is real, not a global
cache; a retried read-only tool returns an identical cached result
harmlessly; and the full mocked-Anthropic dispatch loop, with the
model calling `remember_preference` twice with identical input across
two separate turns of one conversation, produces exactly one real
memory record. No bug found in this round's wiring, stated plainly
rather than manufactured -- the one real risk here was caught by
reading the code first, not by a test failing after the fact. Two new
`okf_knowledge/` concept files added; `/builds/okf-navigator/
drift_check.py` confirmed zero drift across all four of this project's
real `okf_knowledge/` bundles afterward (74 modules total, up from
72).
