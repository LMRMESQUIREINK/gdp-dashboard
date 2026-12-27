# REA v7.1.0 — the agent result budget protocol

Source: a bare zip upload, `rea-main(2).zip` (47.8MB, 11,659 files, no
`node_modules`), no accompanying text — the standard "a bare upload is
itself the instruction" convention. This is `morluto/rea` ("Reverse
Engineer Anything"), a real reverse-engineering MCP server/CLI this
project has analyzed four times before:
`/notes/rea-reverse-engineer-anything-analysis.md` +
`/builds/go-buildinfo-extractor/`, a follow-up extending that build with a
Rust `cargo-auditable` sibling and two real Go-toolchain bug fixes, a full
`ruthless-gate` audit (`/notes/rea-gate-analysis.md` +
`/builds/rea-gate/`), and an analysis-only round reading a third party's
hands-on review (`/notes/rea-vibe-coding-guide-analysis.md`).

## Measured first, per this project's "diff a repeat upload" rule

`package.json` version: **7.1.0**. The last recorded snapshot in this
project's history was 6.9.0 (the `ruthless-gate` round) and 6.10.1
(confirmed via npm in the vibe-coding-guide round). Real, substantial
growth since then, measured directly:

| Metric | 6.9.0 snapshot | This snapshot (7.1.0) |
|---|---|---|
| `.ts` files | 6,905 | 9,307 (+34.8%) |
| `.test.ts` files | 3,735 | 4,730 (+26.6%) |
| Version | 6.9.0 | 7.1.0 (two major bumps) |

`CHANGELOG.md` dates 7.1.0 to **2026-12-09** (18 days before this
analysis) and 7.0.0 to **2026-11-30**. This is not the same snapshot
re-uploaded — a genuinely newer checkout, confirmed by measurement before
reading anything for meaning.

## What's new: the headline theme of two major versions in a row

7.0.0's own "Highlights" section leads with "Large analyses stay usable
in agent sessions. REA can return a compact answer and keep the complete
Evidence available to page, including partial observations from failed
calls." 7.1.0's own "Highlights" continues it: "Large results fit what
the agent can read. PE imports and resources and Debian package
inventories return a summary when the complete result is too large, and
many more views page within their byte budget." Both releases' own
"BREAKING CHANGES" sections are dominated by this mechanism rippling
through dozens of individual tools.

## Read in full, not just from changelog prose

Per this project's established large-codebase discipline (read one
concrete, fully-specified mechanism in full — the same move as
`bytedance/deer-flow`, `deepseek-ai/deepseek-harness`,
`vercel-labs/zerolang`): `src/domain/agentResultBudget.ts` (307 lines),
`src/domain/budget.ts` (75 lines), `src/server/retainedEvidenceResource.ts`
(314 lines), `src/server/retainedSummaryDelivery.ts` (46 lines).

Three real, checkable properties confirmed by reading the actual
TypeScript, not the README:

1. **Two distinct size limits, checked together, reported differently.**
   `retainedEvidenceResource.ts`'s `measureRetainedEvidenceRead()` checks
   a result against BOTH a configured byte budget AND Node's own hard
   UTF-16 string-length ceiling (`NODE_MAX_STRING_LENGTH`) — string
   length checked first. A `"string-length"` refusal gets a materially
   different message ("longer than one MCP response can hold... see
   `nodeStringCeilingRecovery`") from a `"receive-buffer"` refusal
   ("larger than one MCP response on this connection (N bytes)") —
   because only the second is actually fixed by raising a setting.
2. **Four typed recovery kinds** (`AgentBudgetRecovery`:
   `session`/`evidence-file`/`cache-file`/`not-retained`), with
   `not-retained` the only one giving the agent exact rerun argument
   arrays (`rerun.complete`/`rerun.retained`) instead of a page
   operation — since there is genuinely nothing saved anywhere to page.
3. **A generic `Budget` allocator** (`src/domain/budget.ts`) backing all
   of this, with a distinctive `chargeEvicting()` method: charge an
   amount, evicting via an injected callback repeatedly until there's
   room, refusing outright only if the amount could never fit even in a
   fully empty budget. This is the real mechanism behind the stated
   "cache-file" retention policy's "keeps at most N bytes in total and
   removes records unused for 7 days."

Also read: `src/server/retainedSummaryDelivery.ts` (the `preflight`/
`projectEvidence` wiring tying a `detail: "summary"` request parameter to
`requireAnalysisViewRetention()` before a summary is ever produced — so a
caller can't ask for a summary without REA first confirming somewhere
real exists to retain the complete record).

## Checked against `/builds/` before building

Grepped this project's whole portfolio for anything already covering
"a tool result too big for an agent's context budget":
`/builds/managed-session-log/` curates what's IN the model's context
across TURNS (a time-ordered event log), a different axis from one
oversized RESULT; `/builds/blocking-background-handoff/` solves a TIME
problem (a call that doesn't finish before a timeout), not a SIZE
problem; `/builds/command-inbox/` is admission/dedup of retried
commands, unrelated. Confirmed genuinely new — nothing in this project
implements "bound an oversized result, retain it somewhere typed, and
tell the agent exactly how to get the rest."

## Built

`/builds/agent-result-budget-delivery/` — a standalone, dependency-free
Python reimplementation of all three properties above: the dual-limit
sizing check (`check_against_limits`), the generic `Budget` allocator
with all six real methods (including `charge_evicting`), the budget-
source precedence (`current_agent_result_budget`: runtime > setting >
default), the four typed recovery kinds and the structurally distinct
`next`/`rerun` shapes they produce (`agent_budget_delivery`), and a real
LRU+size-cap cache (`RetainedEvidenceCache`) built on `charge_evicting`,
demonstrating it genuinely evicts the least-recently-used entry first
and refuses outright (never evicts into) an entry that could never fit.

**66/66 checks pass on the real run.** No bug found in this build's own
first draft, stated plainly rather than manufactured.

## Deliberately not built this round

- REA's own MCP protocol wiring (the `rea://evidence/{id}` resource
  scheme, `ResourceTemplate`) — the generalizable decision/delivery
  logic was extracted, not REA's own MCP transport.
- The real source's cooperative, generator-based incremental byte
  measurement — a Node-event-loop-specific concern with no Python
  analog worth reproducing; the one generalizable property (an
  unchanged large value is never re-measured twice) is kept via a
  simpler cache.
- Any of REA's own new domain-specific readers added in 7.0.0/7.1.0
  (firmware MMIO decoding, .NET internals, native-toolchain
  identification, the official Hex-Rays IDA MCP integration, raw 8051/
  RISC-V analysis) — each would need real binaries of those specific
  formats/architectures to verify meaningfully, and none of them is the
  theme both major versions actually lead with.
- The `retry_class` taxonomy (7.1.0's structured per-failure retry
  guidance, replacing a boolean `retryable` flag) — a real, well-
  specified, smaller mechanism, left as a named next-move rather than
  built alongside the larger one this round focused on.
