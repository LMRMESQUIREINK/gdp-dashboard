# Agent Result Budget & Delivery

A standalone, dependency-free Python reimplementation of **REA**'s
(`morluto/rea`) "agent result budget" protocol — the mechanism that
decides what happens when a tool's complete result is too big for an
agent's context window, and tells the agent exactly how to get the rest
back. Full analysis: `/notes/rea-agent-budget-analysis.md`.

This is this project's fifth round on REA (previously:
`go-buildinfo-extractor`, the Rust cargo-auditable sibling + Go-toolchain
bug fixes, a full `ruthless-gate` audit, and an analysis-only round on a
third-party review). Confirmed genuinely new via `wc`/version check — the
uploaded zip is version **7.1.0** (2026-12-09), up from the last analyzed
snapshot's 6.9.0/6.10.1 (TS files 6,905 → 9,307, test files 3,735 →
4,730) — real, continued growth, and a real major version (7.0.0→7.1.0)
whose own headline across two releases in a row is the mechanism this
build extracts.

## What was read in full

Per this project's established large-codebase discipline (read one
concrete, fully-specified mechanism rather than survey the whole 11,659-
file repo): `src/domain/agentResultBudget.ts` (307 lines),
`src/domain/budget.ts` (75 lines), `src/server/retainedEvidenceResource.ts`
(314 lines), and `src/server/retainedSummaryDelivery.ts` (46 lines) —
chosen because 7.0.0's and 7.1.0's own changelog "Highlights" sections
both lead with this mechanism ("Large analyses stay usable in agent
sessions" / "Large results fit what the agent can read").

## The three real properties this build reproduces

1. **Two distinct size limits, checked together and reported
   differently.** A result can sit comfortably under a configured BYTE
   budget and still blow past the JS engine's hard UTF-16 string-length
   ceiling (a platform limit no setting fixes) — or the reverse.
   `check_against_limits()` checks both and names which one tripped
   first, matching the real source's own check order (string length
   first). `SizeRefusal.STRING_LENGTH` and `SizeRefusal.RECEIVE_BUFFER`
   are never interchangeable: only the latter is fixed by raising a
   budget.
2. **Never silently truncate.** `agent_budget_delivery()` always produces
   either a complete result or a fully-withheld one with a bounded
   summary and an exact recovery path — reproducing the real source's
   `withheld_summary_too` case (when even the summary itself couldn't be
   retained) as a structurally distinct outcome from the ordinary
   bounded-summary case, with a different note text for each.
3. **Four typed recovery kinds with genuinely different next steps**
   (`RecoveryKind`): `SESSION` and `EVIDENCE_FILE`/`CACHE_FILE` all give
   the agent a page operation pointing at an already-saved record;
   `NOT_RETAINED` — the one case where nothing was saved anywhere — gives
   two different rerun argument sets instead, since there is nothing to
   page. These are structurally different shapes (`next.operation` is
   `None` for `NOT_RETAINED`), not the same field read differently.

## The `Budget` allocator, faithfully ported

`src/domain/budget.ts`'s six real methods — `try_charge`, `charge`,
`charge_over_committing` (always charges, reports the real shortfall),
`charge_evicting` (evicts via an injected callback until there's room, or
refuses if nothing more can be freed), `restore` (releases everything
charged since a checkpoint), `refund` — are all reproduced and tested
directly, including the edge cases the real source itself guards against
(a negative or non-integer amount, an amount that could never fit even
in a fully empty budget).

## A real LRU+size-cap cache built on `charge_evicting`

`RetainedEvidenceCache` is this build's own demonstration — not present
in the real source under this name — that `charge_evicting` really
implements "evict the least-recently-used entries until there's room, or
refuse outright," closest in spirit to the real source's own stated
"cache-file" retention policy ("keeps at most N bytes in total and
removes records unused for 7 days"). Proven directly: a fresh entry
correctly evicts the oldest, untouched entry rather than a more recently
touched one; an entry too large to ever fit even in an empty cache is
refused outright, not evicted into.

## Checked against `/builds/` first

Grepped the whole repo for anything already covering "a tool result too
big for an agent's context budget": `/builds/managed-session-log/` is
about what's IN the model's context across turns (a different axis —
curation over time, not one oversized result); `/builds/
blocking-background-handoff/` is about TIME (a call that doesn't finish
before a timeout), not SIZE; `/builds/command-inbox/` is admission/dedup
of retried commands, a different problem entirely. Confirmed genuinely
new.

## Proof

**66/66 checks pass on the real run.** No bug found in this build's own
first draft, stated plainly rather than manufactured.

## Deliberately not built

- REA's own MCP-protocol wiring (`ResourceTemplate`, the real
  `rea://evidence/{id}` URI scheme) — this build extracts the
  generalizable decision/delivery logic, not a clone of REA's own MCP
  transport.
- The real source's cooperative, generator-based incremental byte
  measurement (yielding mid-measurement so Node's single-threaded event
  loop isn't blocked on a huge payload) — Python has no equivalent need
  here; `MeasuringCache` keeps the one property that generalizes
  (an unchanged, already-measured large value is never re-measured)
  without the cooperative-yielding machinery that exists only to solve a
  Node-specific problem.
- Any of REA's own domain-specific readers (PE/ELF/firmware/.NET/etc.) —
  out of scope for this round, which is about the delivery protocol
  wrapping their results, not the results themselves.
