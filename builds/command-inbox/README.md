# command-inbox

A standalone, dependency-free Python reimplementation of one concrete
mechanism read directly from `command-inbox.ts` in **ZCode** -- a real,
large, Apache-2.0-licensed, actively-dated (v4.2.0 as of the upload)
AI coding workbench (desktop app, browser interface, terminal agent
CLI/runtime). ZCode's own `package.json` carries no `repository`/
`homepage` field, so this is a real internal/commercial product
captured as a 226MB, 21,393-file source snapshot, not a project with
its own public marketing page -- not a port of its TypeScript/Promise-
chain implementation, which this build doesn't use at all, but an
independent reconstruction of the same real behavior, verified against
the real source and its own 973-line, 34-test-case test file before
anything here was written.

Full source analysis: `/notes/zcode-command-inbox-analysis.md`.

## The problem

A client can retry a command (network drop, an impatient user) while
the original attempt is still running, has already finished, or has
long since been evicted from a bounded idempotency cache. A naive
command-id-keyed cache has to pick one of two bad outcomes:

1. Treat "I can't find this command" as "never happened" and re-execute
   it -- duplicating a side effect that's still genuinely in flight.
2. Never bound the cache at all -- an unbounded idempotency table grows
   forever across a long-lived session.

## What this reproduces, verified against the real source

- **Three strictly separated fact tiers.** `in_flight` (currently
  executing) and `live_inputs` (accepted but not yet settled) are
  pinned and never subject to eviction; only `settled` is a bounded
  per-session LRU (default 512, matching the real
  `PROTOCOL_V4_LIMITS.idempotencyTablePerSession`). The real source's
  own documented bug this structure exists to prevent: a single flat
  LRU table would, under enough churn, evict an entry that's still
  genuinely running, so a later query reports "unknown" and the client
  retries -- duplicating the side effect. Because eviction logic here
  only ever touches `_settled`, it is structurally impossible for it to
  reach an in-flight or pinned-live entry, regardless of how much
  settled churn happens before or after.

- **Content-addressed request identity with an explicit field-
  exclusion set**, `request_identity()`. Two calls sharing the same
  `(session, command_id)` key are the *same* request only if a
  canonical SHA-256 hash of `(client_id, command_type, payload)` also
  matches (object keys sorted, so field order never changes the hash)
  -- otherwise it's a real conflict, returned as `status: "rejected"`,
  never silently treated as a retry. The real source's own documented
  bug this fixes: a legitimate retry's payload can differ in fields the
  *host* injects at dispatch time (its own worked example:
  `additionalDirectories` changing between attempts because the
  project's roots changed), which must not count toward the request's
  identity or every genuine retry would look like a conflicting new
  request. The real source hardcodes one fixed field set for one
  specific command type (`createSession`); this build takes
  `exclude_fields` as an explicit, per-call parameter instead, since a
  generic inbox has no fixed notion of which command type that applies
  to -- a deliberate, stated adaptation, not an oversight.

- **A two-level FIFO gate**, `_FIFOGate`, modeled directly on the real
  `AsyncGateRegistry` (there: a chain of JS Promises keyed by string;
  here: a chain of `threading.Event`s, registered under a lock so
  admission order is never ambiguous even under real concurrent
  callers). A per-`(session, command_id)` gate serializes the admission
  *decision*; a separate per-session gate is held across the *whole*
  lifecycle, from admission through `settle()`, so different commands
  within one session execute in strict, real admission order while
  different sessions run fully in parallel, never blocking on each
  other.

- **Duplicate vs. conflict vs. in-flight, kept distinct.** A retry after
  settle replays the cached result as `status: "duplicate"` (no side
  effect re-run) -- except a terminal `"failed"` fact is never
  overwritten by `"duplicate"`, so a caller that only checks for
  `"duplicate"` vs `"accepted"` still sees the real failure. A retry
  *while still running* doesn't get an empty/unknown ack -- it blocks on
  the exact same shared final result every other duplicate call is
  waiting on.

## Real bug found in my own test suite, not the module

The first test draft tried to churn 600 filler commands through the
*same* session as a command it had deliberately left un-settled --
every filler blocked forever on the per-session gate (correctly: the
system's own guarantee is that nothing else in a session executes
until the previous command settles), hanging the whole test run past
its 120-second timeout. Isolated by running each test class separately
with an explicit `timeout`, not by reading the module's code -- fixed
by admitting the "still-running" command *after* 600 commands have
already churned the settled LRU past its 512-entry limit (matching the
real test's own name, "新 in-flight" / a *new* in-flight command),
which both avoids the deadlock and is a stronger proof of the same
property: even with heavy prior churn, a freshly admitted in-flight
command is never at risk. A second test bug (reusing one command id
with different payloads, which is correctly a real conflict, not a
retry) was caught the same way and fixed by using distinct command ids
for churn traffic.

## Tests

`python3 -m unittest test_command_inbox -v` -- 23/23 passing, stable
across 5 repeated runs, including real concurrent `threading.Thread`
instances (not simulated sequentially) for every timing-sensitive
property:

- a duplicate retry after settle replays the cached result, no
  re-execution;
- a conflicting retry (same key, different request identity) is
  rejected, not treated as a duplicate;
- the real documented bug fix: a host-injected field excluded from the
  identity hash lets a legitimate retry succeed instead of conflicting;
- a `"failed"` terminal fact is never overwritten by `"duplicate"`;
- a `noop` decision is remembered and replayed with its original reason
  code; a plain `rejected` decision is not remembered;
- two real concurrent threads calling the same key share exactly one
  final result -- the second genuinely blocks (proven by checking
  `thread.is_alive()` mid-test, not just checking the end result) until
  the first settles;
- `query()` during execution blocks rather than ever reporting
  "unknown" for a command that's still running;
- an in-flight entry admitted after 600+ settled-LRU churns is
  completely unaffected, and a live-input pin survives churn both
  before and after it's pinned;
- the settled LRU evicts its oldest entry past the configured limit,
  and is isolated per session (an evicted command id in one session has
  zero effect on the same id freshly admitted in a different session);
- three real threads in one session execute in strict admission order
  (proven via a deliberately staggered hold time, not just sequence
  numbers);
- `admission_seq` is strictly monotonic and unique across 20 real
  concurrent threads in one session;
- a different session proceeds and settles its own command in well
  under the time the first session's command is deliberately held open
  -- proving sessions are never serialized against each other;
- a failed settle still releases the session gate -- a subsequent
  command in the same session doesn't deadlock behind it;
- `clear_session()` refuses while anything is pinned, succeeds once
  clear.

## What's a deliberate simplification

- ZCode's own revision/log-epoch optimistic-concurrency CAS protocol,
  row-targeting guard, and the host-deferred-fork timing carve-out are
  specific to its own real-time collaborative-editing session protocol
  and aren't generalizable; this module exposes a plain
  `decide(command_type, payload) -> Decision` callback in their place,
  so a caller supplies whatever business-rule guard it needs.
- The real source's persistence fallback chain (transcript -> timeline
  -> child -> discarded -> unknown) for a command evicted from the
  in-memory settled LRU isn't reproduced -- this build has no durable
  backing store at all, by design; a caller that needs eviction to fall
  back to a real durable log should compose this with
  `/builds/managed-session-log/` the same way
  `/builds/blocking-background-handoff/` already does.

## Three suggested next moves

- **Same-day** -- wire `settle()`'s final-ack delivery into
  `/builds/managed-session-log/`'s `SessionStore.emit_event()`, the same
  bridge pattern `/builds/managed-session-log/
  background_handoff_bridge.py` already uses for a different mechanism,
  so a command's real outcome becomes a durable, retrievable session
  event instead of living only in this module's in-memory `settled`
  dict.
- **Within a week** -- a real durable-fallback lookup chain: when a
  command id isn't found in any of the three in-memory tiers, consult
  one or more caller-supplied `lookup(key) -> Optional[dict]` callbacks
  in a fixed priority order (matching the real source's
  transcript/timeline/child/discarded chain), so an evicted-from-LRU
  command can still resolve correctly from durable storage instead of
  returning `None`/"unknown."
- **2-3 weeks** -- wire this into `/builds/interface-lift-toolkit/`'s
  tool registry as the admission layer in front of
  `background_tool_wrapper.py`'s own job ids, so a retried tool call
  (not just a slow one) is recognized as a duplicate of an already-
  running or already-settled call rather than starting a second
  redundant background job for the same logical request.
