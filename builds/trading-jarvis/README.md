# ♛ Trading Jarvis × Swamp Intelligence — Pro build

A Claude-powered trading assistant: reasoning core (Claude API) + tool-calling
over live market data + signal generation + risk sizing, now with a Swamp
Intelligence reasoning/governance layer that decomposes every objective into
an explicit Task Tree with a hard-enforced human-approval gate before any
risk-bearing step.

Built and corrected across three upload rounds:

- **Round 1**: `data_pipeline.py`, `jarvis_orchestrator.py`, `live_monitor.py`,
  a README, `run_strategy1.py`. `signal_generator.py` and `risk_manager.py`
  were missing entirely — nothing could import.
- **Round 2**: supplied the **actual** `risk_manager.py`, more capable than
  the from-spec version this build had written in its place (genuine
  multi-position portfolio heat, an `r_multiple_target` field, EWM-based ATR).
- **Round 3**: added a new `jarvis_swamp_bridge.py` (governance/routing layer)
  and patched `jarvis_orchestrator.py`/`live_monitor.py`/`data_pipeline.py` —
  but the `swamp_intelligence` module it imports, plus the real
  `signal_generator.py` and `risk_manager.py`, weren't in that first upload.
  A second, mid-turn upload supplied all three directly, plus an HTML
  analysis dashboard from an earlier pass that predates them.

Full writeup, all three rounds: `/notes/trading-jarvis-analysis.md`.

## Files

| File | Role |
|---|---|
| `data_pipeline.py` | EODHD/FMP fetch + local cache; exposes real OHLCV, not just closes |
| `signal_generator.py` | **The actual uploaded file.** RSI-cross + volume-confirmation, single threshold for both entry and exit |
| `risk_manager.py` | **The actual uploaded file**, with one schema-consistency fix (see below) |
| `swamp_intelligence.py` | **The actual uploaded file.** Domain-agnostic Task Tree / Event Packet / governance-guard engine |
| `jarvis_swamp_bridge.py` | **The actual uploaded file**, hardened. Routes a Jarvis objective through Swamp Intelligence, then hands off to the real modules above |
| `positions_store.py` | Local open-positions ledger — the missing wire into `existing_positions` |
| `live_monitor.py` | Polling loop → signal → alert. **Never places an order.** |
| `jarvis_orchestrator.py` | Claude API tool-calling front end — now includes a `swamp_decompose` tool plus the three prop-firm tools below |
| `run_strategy.py` | CLI entry point — one-shot check, `--swamp` reasoning mode, live monitor, NL query, or position tracking |
| `prop_firm_sizing.py`, `prop_firm_position_sizing.py`, `prop_pass_simulator.py` | Copied in from `/builds/prop-firm-sizing/` (same files, unmodified) — TPT funded-account sizing, wired into `jarvis_orchestrator.py` as three separate tools, see below |
| `memory_layer.py`, `persistence.py` | Copied in from `/builds/agent-memory-layer/` (same files, unmodified) — real lifecycle/supersession/persistence mechanics, see below |
| `jarvis_memory.py` | Thin single-trader wrapper giving `jarvis_orchestrator.py` a persistent standing-preference store (`jarvis_memory.sqlite3`) |
| `okf_navigator.py` | Copied in from `/builds/okf-navigator/` (same file, unmodified) — real trust-tier/staleness/link-resolution rules |
| `okf_knowledge/` | 15 real OKF concept files describing this build's own actual module dependency graph (not fictional data — built from grepping this repo's own imports) |
| `jarvis_okf.py` | `check_module_impact` — a fourth tool category for "what depends on X" questions about this codebase itself, see below |
| `jarvis_model_router.py` | Copied-in bandit/failure-classifier mechanics from `/builds/contextual-bandit-router/` (`bandit_router.py`, `failure_classifier.py`, unmodified), adapted for one shared Anthropic key across candidate models — a fifth, model-selection layer under `ask_jarvis()`'s one API call, see below |
| `command_inbox.py` | Copied in unmodified from `/builds/command-inbox/` — idempotent command-admission inbox |
| `jarvis_command_inbox.py` | Wires `command_inbox.py`'s admission in front of `_run_tool()`'s own dispatch, scoped to one `ask_jarvis()` conversation at a time, see below |

## What changed, across all three rounds

| Problem found | Fix |
|---|---|
| `signal_generator.py` / `risk_manager.py` referenced everywhere, uploaded nowhere in round 1 — the system couldn't import | Both written; later rounds supplied the real files, which replaced the from-spec versions |
| `get_recent_closes()` returned only prices; every caller fabricated high/low/volume — breaking ATR stops and volume confirmation | `get_recent_ohlcv()` returns the real frame `fetch_eod()` already had |
| `jarvis_orchestrator.py` hardcoded a stale `MODEL`, no override — reverted in a fresh round-3 upload that didn't carry this fix forward | Re-applied: defaults to `claude-opus-5`, overridable via `JARVIS_MODEL` |
| A placeholder API key went straight to the network, failing as a confusing remote 401/403 | Fails locally and immediately, before any request |
| `pip install ... --break-system-packages`, no `requirements.txt` | Isolated `.venv` + exact pinned `requirements.txt` |
| `live_monitor.py` could fail every poll forever on a persistent error | Stops after `max_consecutive_errors` (default 5) with a clear message |
| `risk_manager.size_position()`'s zero-risk-distance branch returned a different key set than the normal branch — reappeared unfixed in the round-3 upload of the same file | Both branches normalized to the same keys; the zero-risk message lives in `error` |
| `evaluate_trade()`'s `existing_positions` parameter is genuinely multi-position-capable, but no caller ever passed anything | `positions_store.py` + `run_strategy.py --add-position/--positions/--remove-position`; `check_risk`, `live_monitor`, and the swamp bridge all now pass real recorded positions |
| **(round 3)** `jarvis_swamp_bridge.py`'s self-test of `guard("bypass_approval")` swallowed the result either way — a future regression in the guard would have stayed silent | Now asserts the raise actually happened, matching the file's own pattern for the `step3.approval_required` check |
| **(round 3)** An HTML analysis dashboard flagged "RSI(65) — period or threshold, ambiguous" before `signal_generator.py` was available | Resolved by the real file: `rsi_period=14` and `rsi_threshold=65.0` are separate, unambiguous parameters |

Everything that was already good is untouched: no `execute_order` tool
anywhere in this codebase, text-first (no voice), every signal framed as
"review required" not an instruction, and both the Claude system prompt and
the Swamp Intelligence governance guard refuse to treat a BUY signal as a
trade order. Recording a position is always an explicit, human-typed
command — never inferred from a signal or an "approved" risk check.

## What Swamp Intelligence adds

`swamp_intelligence.py` is a small, domain-agnostic coordination engine:
given an objective, it builds a `TaskTree` of `Task` nodes (step, assigned
agent, priority, risk score, `approval_required`), and can emit each as an
`EventPacket`. `SwampIntelligence.guard()` raises for a fixed table of
prohibited actions (`execute_trade`, `place_order`, `execute_task`,
`bypass_approval`, `bypass_bus`) — the layer's core directive is that it
**thinks, structures, and routes; it never executes.**

`jarvis_swamp_bridge.py` is the trading-specific tenant: it decomposes
"check `<symbol>` for a signal at `<risk_pct>`% risk" into a 4-step tree
(Fetch → Signal → Risk → Human Approval), with `approval_required=True`
hard-coded on both the risk-sizing and approval steps, then hands off to the
real `data_pipeline`/`signal_generator`/`risk_manager` modules — Swamp
Intelligence itself never touches them directly.

Reach it via `run_strategy.py --swamp`, or inside a natural-language
`--ask` query — `jarvis_orchestrator.py`'s system prompt now calls
`swamp_decompose` first, before `check_signal`/`check_risk`, so the same
Task Tree and Event Packets show up in NL answers too.

One honest note, not a bug: `swamp_intelligence.py`'s `ActivationGate`
(meant to decide whether a task is complex enough to warrant this layer at
all) needs a tree's step count as input — so it can only ever be used
*after* a tree already exists, not to decide *whether* to build one.
Nothing currently calls it; `jarvis_orchestrator.py` routes every symbol
check through Swamp Intelligence unconditionally instead.

**Checked against the actual Brain Spec (`01_brain/swamp_intelligence_core.md`)
once its full text became available** — see `/notes/trading-jarvis-analysis.md`,
Addendum 3, for the section-by-section comparison. Headline finding:
`EventPacket`'s fields and `Priority`'s values match the spec exactly, and
one real violation was caught and fixed — step 4's `risk_score` was `0`,
one below the spec's stated `1-100` floor; `Task` now validates that range
instead of just documenting it. `ActivationGate`'s dormancy turns out to be
expected, not a gap: Trading Jarvis only ever decomposes one objective
shape, so there's no complexity variance for it to gate. Several other spec
sections (dynamic approval-from-risk-threshold, dependency enforcement,
agent reassignment, revenue-ranked decision logic) have no corresponding
code — true of the uploaded file already, not a regression here, and
building them out for a single-objective-shape domain would be scope
expansion beyond what's needed, not a bug fix.

## Prop-firm account tools

Three tools from `/builds/prop-firm-sizing/` are wired into
`jarvis_orchestrator.py` as a fully separate flow from the EODHD/FMP
symbol-trading tools above — the system prompt tells Claude not to mix
the two: no `swamp_decompose`/`check_signal`/`check_risk` for a funded-
account sizing question, and no prop-firm tool for an ordinary symbol
question. Reachable two ways — through Claude (`--ask`) or directly via
CLI flags on `run_strategy.py`, no Anthropic key required for the latter:

- **`prop_firm_size_check`** / **`--prop-size-check`** — static,
  start-of-day check: point-risk at a given contract count, the
  25%-of-max-contracts rule, and an optional stop-room-vs-ADR check.
- **`prop_firm_session_report`** / **`--prop-session`** — the
  trailing-drawdown-aware live session state: the floor follows the
  high-water mark, not the starting balance (a good morning shrinks
  room, it doesn't grow it), plus a SAFE/WARNING/CRITICAL/BREACHED
  status. Use this over the static check whenever the user has given
  today's P&L.
- **`prop_firm_pass_probability`** / **`--prop-pass-prob`** — Monte
  Carlo eval pass probability, requiring the trader's own
  `avg_daily_pnl`/`daily_pnl_std` as input (never estimated by the tool,
  by Claude, or by the CLI).
- **`--prop-compare`** (CLI only — not a Claude tool) — wraps
  `compare_sizing_strategies()`, comparing pass probability across
  several contract sizes at once via one or more
  `--prop-compare-size CONTRACTS:AVG_PNL:PNL_STD` entries. Not exposed
  to Claude: its input is a `{contracts: (avg_pnl, pnl_std)}` dict,
  which fits a CLI's repeated-flag list better than a single-turn NL
  tool call.

The CLI flags reuse `SessionState.report()` and `PassSimulator.report()`
(including `compare_sizing_strategies()`) directly for output — same
formatting, same code path, as the tool functions Claude calls. A bad
`--prop-tier`/`--prop-symbol`/`--prop-compare-size` prints a one-line
plain-English error (valid tiers/symbols listed, or the expected
`CONTRACTS:AVG_PNL:PNL_STD` format) instead of a raw Python traceback.

Full source-document analysis these were built and cross-checked
against: `/notes/prop-firm-sizing-analysis.md`.

## Session memory

Three more tools — `remember_preference`, `recall_preferences`,
`supersede_preference` — wire `/builds/agent-memory-layer/`'s real,
already-tested `MemoryStore`/`SQLiteMemoryStore` into Jarvis as a third,
separate flow from both the symbol-trading and prop-firm tools above. A
trader who says "always size conservatively for NQ" or "I prefer EMA
crossover signals" once has that persist in `jarvis_memory.sqlite3`
across sessions, instead of needing to restate it on every query.

- **`remember_preference`** — stores a new standing preference. Always
  creates a new record; never auto-updates an existing one.
- **`recall_preferences`** — lists every live standing preference, each
  with its `memory_id`, ranked by `score_candidates()` (real min-max-
  normalized recency+importance; relevance is a wash since this module
  never computes embeddings — nothing in `trading-jarvis` calls an
  embedding model).
- **`supersede_preference`** — replaces one *named* prior preference
  (by `memory_id`) with a new one. The old record is marked
  `SUPERSEDED`, never deleted or silently merged.

**Why there's no auto-supersede on topic match.** A new preference never
automatically replaces an existing one just because they look related —
there's no embedding or keyword-matching layer in this codebase to judge
"same topic" honestly, and faking that judgment with a regex would be
exactly the kind of fabricated-intelligence shortcut this project avoids
elsewhere. Instead, `recall_preferences` surfaces every live preference
with its `memory_id`, and the system prompt instructs Claude — which can
actually read and compare the text — to call `supersede_preference`
naming a *specific* `memory_id` when the trader's new statement clearly
updates or contradicts something already on file.

**Single-trader scope, by design.** Every memory is scoped to a fixed
`subject_id`, matching `positions_store.py`'s own stated single-trader
convention exactly — this codebase has no auth or per-user identity
layer, so faking multi-tenancy on top of it would be worse than not
having it.

**What's proven, and what isn't re-proven.** `/builds/agent-memory-layer/`'s
own test suite (57 assertions across `test_memory_layer.py` and
`test_persistence.py`, including a real cross-process restart proof) is
what proves the underlying lifecycle/supersession/persistence mechanics.
This build's own `test_jarvis_memory.py` (16 assertions) proves only
that *this wiring* calls those real functions correctly — including a
real `ask_jarvis()` tool-dispatch-loop round trip against a mocked
Anthropic client (same established convention as every other dispatch-
loop test in this project), confirming a preference the mocked model
asks to remember is actually, durably persisted, not just echoed back by
the mock.

## Codebase impact (OKF navigator)

A fourth, independent tool — `check_module_impact` — wires
`/builds/okf-navigator/`'s real trust-tier/staleness/link-resolution
rules into Jarvis, over `okf_knowledge/`: an OKF-formatted knowledge
bundle (13 concept files) describing **this build's own actual module
dependency graph**. This is for a developer asking "what depends on
`risk_manager.py`" about *this codebase*, never a trading question —
the system prompt tells Claude not to mix the two, same separation
already enforced between the symbol-trading/prop-firm/memory flows
above.

**Not fictional data.** Every concept file's links were written after
directly grepping this repo's own real import statements (see
`/notes/okf-rag-agentic-bundle-analysis.md` Addendum 2 for the full
account) — e.g. `signal-generator.md` really does link to both
`risk-manager.md` (which re-verifies the signal before sizing) and
`jarvis-orchestrator.md` (the `check_signal` tool), because that's
what the actual `import` lines in `risk_manager.py`/
`jarvis_orchestrator.py` show. Every concept honestly reports the
`machine-confirmed` trust tier, never `human-reviewed` — this
session's own grep verified the graph; no human has reviewed it yet,
and the system prompt tells Claude to say so plainly if asked.

```python
jarvis_okf.check_module_impact("risk_manager.py")
# {"module": "risk-manager.md", "max_hops": 2, "report":
#   "Impact report from 'risk-manager.md' (max 2 hop(s)):\n"
#   "  [0] risk-manager.md -- type=Module trust=machine-confirmed lifecycle=fresh\n"
#   "  [1] jarvis-orchestrator.md -- type=Module trust=machine-confirmed lifecycle=fresh (via risk-manager.md)"}
```

`okf_navigator.py` is copied in unmodified — same convention
`memory_layer.py`/`persistence.py` already follow here. `jarvis_okf.py`
resolves either a real filename (`"risk_manager.py"`) or the bundle's
own concept-file name (`"risk-manager.md"`), and an unrecognized module
returns a plain error dict naming all 13 known modules rather than
raising a raw `KeyError`.

**Proven**: `test_jarvis_okf.py` (19/19 assertions) — direct
`check_module_impact()` calls reproducing the real import graph at
different `max_hops` (including a genuinely 1-hop-vs-2-hop distinction:
`persistence.py`'s own real consumer `jarvis_memory.py` is 1 hop,
while `jarvis_orchestrator.py` is a real 2-hop consumer, only appearing
once `max_hops` widens), dispatched-through-`_run_tool()` parity with a
direct call, and the full `ask_jarvis()` mocked-Anthropic dispatch loop
confirming a real `check_module_impact` result (not a stub) reaches the
model. **One real test-assumption bug caught and fixed on the first
run**: a first draft expected `memory_layer.py`'s consumer
`jarvis_memory.py` to be 2 hops away, but the real, grepped import
graph has `jarvis_memory.py` importing directly from *both*
`memory_layer.py` and `persistence.py` — a genuine 1-hop relationship —
so the test's wrong assumption was corrected to match the real graph,
not the other way around.

## Model-level fallback router

`jarvis_model_router.py` wires `/builds/contextual-bandit-router/`'s
real Thompson-sampling reliability scoring (`bandit_router.py`) and
failure-classification dispatch table (`failure_classifier.py`) into
`ask_jarvis()`'s single Anthropic API call. This is a FIFTH,
independent layer — it governs *which model answers*, sitting under all
four tool categories above, not a tool Claude calls itself. Both source
files are copied in unmodified, same convention as every other
cross-build interface here.

**Why this isn't a literal port of freellmapi's own semantics.**
`bandit_router.py`/`failure_classifier.py` were built for a router
spreading requests across *many providers*, each with its *own
multiple API keys*. This build has exactly one provider (Anthropic) and
exactly one shared `ANTHROPIC_API_KEY` across every candidate model —
which collapses some of the real table's distinctions, both stated
plainly in `jarvis_model_router.py`'s own module docstring rather than
silently assumed:

- A failure whose real `skip_scope` is `KEY`, `PLATFORM`, or
  `KEY_ALL_MODELS_ON_PLATFORM_AND_PLATFORM` (401 invalid key, 403
  account suspended, 429 transient, 5xx/timeout/transport) is a failure
  of the *one shared key or platform* — trying a different candidate
  model wouldn't help, so this router re-raises immediately instead of
  falling back, and doesn't penalize the attempted model's own
  reliability score (it wasn't at fault).
- Only `MODEL` and `MODEL_AND_KEY` scoped failures (403 model forbidden,
  429 daily exhausted, context too large, response_format ignored) are
  genuinely model-specific here, since Anthropic can restrict or retire
  one model independently of the others under the same key — **only
  those trigger a real fallback** to the next bandit-ranked candidate.
- Anthropic's SDK gives no structural way to tell "daily quota
  exhausted" from "transient rpm/tpm" apart from the real
  `Retry-After` header's length — this build's own heuristic
  (over 1 hour → daily-exhausted), not something sourced from either
  repo.
- Empty-completion tracking is adapted from per-*key* (the real table's
  scope) to per-*model*, since every candidate shares the one key here
  — a response truncated at `max_tokens` with no usable content is far
  more plausibly the model's own behavior than the key's.
- Ranking uses *only* the reliability axis (a Thompson-sampled Beta
  posterior per model) — no fabricated throughput/TTFB/intelligence-
  tier inputs, since no real telemetry for those axes exists for these
  models in this build.

**Default behavior is unchanged unless opted in.** With
`JARVIS_MODEL_FALLBACKS` unset, the candidate list is exactly `[MODEL]`
— the router always picks that one candidate and, on any classified
failure, has nothing to fall back to, so it re-raises exactly as the
unwrapped call already did. Set `JARVIS_MODEL_FALLBACKS` to a
comma-separated list of additional model ids to get real fallback
behavior. Reliability counts persist across separate process runs (a
small JSON file next to `jarvis_model_router.py`) — but *only* when
there are 2+ candidates to actually rank between; with the default
single-candidate setup, persistence is skipped entirely rather than
writing a file with no behavioral effect, which is exactly the setup
every existing mocked-client test in this project already runs with
(confirmed: running the pre-existing `test_jarvis_memory.py`/
`test_jarvis_okf.py` suites leaves zero stray state file behind).
Model-bench cooldowns and the empty-completion streak tracker stay
in-memory, per-process — a real, stated limitation, not something
carried across separate CLI invocations.

**Proven**: `test_jarvis_model_router.py` (43/43 assertions) — every
real Anthropic SDK exception type mapped through `classify_exception`
(constructed as real `httpx2.Request`/`Response` objects, never a live
call), the `Retry-After`-length heuristic, empty-completion detection,
the KEY/PLATFORM-vs-MODEL/MODEL_AND_KEY fallback distinction proven
both ways (a 429 transient tried on exactly one candidate and
re-raised; a 403 forbidden genuinely falling back to a real second
candidate that succeeds), a fully-benched pool still getting tried
(demote, never fully exclude), state persistence skipped for a single
candidate and real for two, and the full wiring exercised end-to-end
through `ask_jarvis()`'s real dispatch loop with a mocked Anthropic
client (same convention as every other dispatch-loop test here) —
including the case where every candidate is exhausted, which returns a
plain-English message rather than a raw propagated exception, per this
project's non-coder communication rule.

**One real bug found and fixed while writing those tests, not assumed
working from the design**: the first draft of the success path
unconditionally called `EmptyCompletionTracker.record(model_id, key,
False)` right after recording an empty completion as `True` within its
exempt streak — immediately resetting the very streak counter just
incremented, so a model could *never* actually reach 3 consecutive
empty completions regardless of how many it returned. Caught by a
dedicated 3-in-a-row test failing on the real first run (the streak
stayed at 0 after every call); fixed by returning immediately after
accepting an exempt empty completion, without touching the streak
tracker again. A second, separate issue surfaced in this round's own
*tests*, not the module: with both candidates starting from an
identical Beta(1,1) prior, Thompson-sampled ranking is genuinely random
per call, so two early test drafts assumed a fixed candidate order and
flaked roughly half the time — fixed by either forcing a deterministic
rank order via a monkeypatch (for tests about streak/benching logic
specifically) or asserting on *which* candidate was tried, not
assuming a name (for the full `ask_jarvis()` wiring test), confirmed
stable across 5 repeated real runs afterward.

## Standing cross-surface coverage test

`test_surface_coverage.py` + `coverage_map.py` (the latter copied in
unmodified from `/builds/surface-coverage-guard/`, same convention as
`memory_layer.py`/`persistence.py`/`okf_navigator.py` elsewhere in this
build). That build extracted a generalized drift checker from
`vincanger/linkly-api-mcp-cli`'s own test suite — a real source list of
identifiers, a hand-maintained map to a target id or an explained
exclusion, and bidirectional exhaustiveness assertions — and proved it
once, by hand, against this project's own real, already-deliberate
three-way asymmetry across `jarvis_orchestrator.py`'s 3 Claude
prop_firm tools, `prop-firm-mcp-server`'s 5 MCP tools, and
`run_strategy.py`'s 4 CLI action flags (`prop_firm_compare_sizes` is
CLI-only by design; `prop_firm_refresh_compare_sizes` is app-only and
has neither a Claude tool nor a CLI flag).

This file turns that one-off proof into a standing regression test.
Every real source list is read from the live artifact, not retyped:
the Claude tools come from a real `import jarvis_orchestrator` and its
actual `TOOLS` list; the MCP tools are grepped from `prop-firm-
mcp-server/test_client.py`'s own real `names == {...}` assertion
(the same "read the real source, never retype it" discipline that
assertion's own author used on Linkly's `waspOperationNames()`); the
CLI flags come from a real `run_strategy.py --help` subprocess call,
since that script builds its `argparse` parser inline under
`if __name__ == "__main__"` rather than in an importable function.
A planted-drift check (a renamed tool with a stale map entry) proves
the detector actually fires, not just that it stays quiet on data
already correct. 7/7 checks pass on the real run — if a future round
adds a Claude tool, an MCP tool, or a CLI flag without updating the
hand-maintained map in this file, it will fail here before it ships.

## Idempotent tool-call admission

`jarvis_command_inbox.py` wires `/builds/command-inbox/`'s idempotent
admission in front of `_run_tool()`'s own `if name == "...":` dispatch
— the 2-3 weeks follow-up from `/notes/zcode-command-inbox-analysis.md`,
applied to a genuinely different dispatch shape than
`/builds/interface-lift-toolkit/`'s `ToolRegistry` (the first build this
mechanism was wired into): there's no schema-derivation layer here to
wrap, only the call site inside `ask_jarvis()`'s own loop.
`command_inbox.py` is copied in unmodified.

One `CommandInbox` per `ask_jarvis()` conversation (`new_conversation_
inbox()`, constructed fresh at the top of each call) — never a module-
level global shared across unrelated conversations, since two different
users legitimately asking about the same symbol at the same moment must
never be treated as duplicates of each other. Within one conversation,
the model repeating an identical tool call (same name, same input)
across tool-dispatch turns resolves to the cached result instead of
re-running the tool — most consequential for this build's two write-
side-effect tools, `remember_preference`/`supersede_preference`, each of
which mints a brand-new random `memory_id` on every call: a retried
call without admission would otherwise create a SECOND memory row for
the same logical statement.

**A real field-collision risk found by reading `jarvis_memory.
remember_preference()` before writing any admission code, avoided by
design rather than caught by a failing test afterward**: that tool's
own return dict already carries a `"status"` key (the memory record's
own live/superseded status). CommandInbox's own duplicate-ack
convention tacks a `"status": "duplicate"` marker onto whatever ack it's
given — merging a tool's real result directly into that ack would let
the marker silently overwrite the real field on every retry. Avoided by
always nesting the real result under a dedicated `"cached"` key instead
of merging it into the ack at all, so CommandInbox's own bookkeeping can
never collide with any key any `_run_tool` branch returns, now or
later.

**Proven**: `test_jarvis_command_inbox.py` (11/11 assertions) — a
retried `remember_preference` call reuses the exact same `memory_id`
with its real `"status"` field confirmed untouched; a DIFFERENT
conversation's identical request is deliberately NOT deduped against
the first (proving the scoping is real, not a global cache); a retried
read-only tool (`check_module_impact`) returns an identical cached
result harmlessly; and the full mocked-Anthropic dispatch loop, with
the model calling `remember_preference` twice with identical input
across two separate turns of one conversation, produces exactly one
real memory record. Zero regression across all four pre-existing test
files (96/96 total across the whole build, up from 85). No bug found in
this round's wiring — the one real risk here was caught by reading the
code first.

## What's deliberately out of scope, and why

**Voice input.** A misheard ticker, size, or direction is a real failure
mode the moment the next step touches money. Add a transcription layer on
top of `jarvis_orchestrator.py`'s text interface once you trust the
pipeline underneath it.

**Live trade execution.** No `execute_order` tool exists anywhere in this
codebase, by design — and Swamp Intelligence's own governance guard would
refuse `execute_trade`/`place_order`/`execute_task` even if one existed.
Every "BUY" the system produces is a suggestion with a computed size, stop,
and 2R target attached — a human decision, not an automated one.

## Setup

**macOS / Linux:**
```bash
chmod +x setup_venv.sh run_jarvis.sh   # once
./setup_venv.sh
export EODHD_API_KEY="your_key_here"
export FMP_API_KEY="your_key_here"
export ANTHROPIC_API_KEY="your_key_here"
```

**Windows:**
```
setup_venv.bat
setx EODHD_API_KEY "your_key_here"
setx FMP_API_KEY "your_key_here"
setx ANTHROPIC_API_KEY "your_key_here"
```
(restart your terminal after `setx` so the new values are picked up)

Optional: `JARVIS_MODEL` to pin a specific Claude model (defaults to
`claude-opus-5`).

## Run it

```bash
./run_jarvis.sh AAPL.US                       # one-shot signal + risk check
./run_jarvis.sh AAPL.US --swamp               # route through Swamp Intelligence first
./run_jarvis.sh AAPL.US --monitor             # live polling monitor (signal-only)
./run_jarvis.sh --ask "Check MSFT for a buy signal at 1% risk"   # Jarvis NL mode (now Swamp-aware)

# Track positions you already took elsewhere, so portfolio heat is real:
./run_jarvis.sh --add-position AAPL.US 100 150.25 145.00
./run_jarvis.sh --positions
./run_jarvis.sh --remove-position AAPL.US

# Prop-firm account tools (TPT) — CLI access to the same three tools
# jarvis_orchestrator.py exposes to Claude, no Anthropic key needed:
./run_jarvis.sh --prop-size-check --prop-tier 50K --prop-contracts 1 --prop-adr 78
./run_jarvis.sh --prop-session --prop-tier 50K --prop-pnl 200 --prop-hwm 51500
./run_jarvis.sh --prop-pass-prob --prop-tier 50K --prop-balance 50800 \
    --prop-hwm 51200 --prop-days 8 --prop-avg-pnl 180 --prop-pnl-std 550
./run_jarvis.sh --prop-compare --prop-tier 50K --prop-balance 50000 --prop-hwm 50000 \
    --prop-days 11 --prop-compare-size 1:90:275 2:165:490 3:230:700 6:400:1400
```
(Windows: `run_jarvis.bat` with the same arguments.)

## Hard rules baked into this build

1. `signal_generator.py` only signals off completed bars — feed it EOD/
   completed-bar data, not an in-progress live tick.
2. `check_risk` / `evaluate_trade` never fires for a symbol without a live
   BUY signal — enforced in code (re-derived independently, not trusted
   from an earlier tool call), and structurally mirrored by
   `approval_required=True` on the risk-sizing step of every Swamp
   Intelligence Task Tree.
3. Portfolio heat over 5% is always flagged, never silently allowed — and
   reflects recorded open positions, not just the trade being checked.
4. No component in this repo can place an order, Swamp Intelligence's own
   governance guard refuses `execute_trade`/`place_order`/`execute_task`
   outright, and no component ever records a position on its own —
   `--add-position` is always a human, typed, after-the-fact command.

## Verification status

Proven in this build environment, without live EODHD/FMP/Anthropic keys
(this sandbox's network policy blocks those domains — see
`/notes/trading-jarvis-analysis.md`):

- Fresh pinned-venv install of `requirements.txt` imports cleanly.
- `swamp_intelligence`'s `TaskTree`/`EventPacket`/`guard()` proven directly
  — correctly raises `GovernanceError` for a prohibited action, correctly
  allows an unlisted one.
- The hardened self-test in `jarvis_swamp_bridge.route_through_bus()`
  proven to actually catch a simulated broken guard, not just demonstrate
  a working one.
- `signal_generator.generate_signals()` produces the real `vol_confirm`
  column and correct BUY/SELL/HOLD via the single-threshold RSI-cross
  design, on synthetic OHLCV.
- The real `risk_manager.evaluate_trade()` returns a consistent schema on
  both the normal and zero-ATR edge-case branches.
- **Full end-to-end run of `jarvis_swamp_bridge.route_through_bus()`**
  against synthetic data engineered to land a real BUY on the latest bar:
  Task Tree rendered, all 4 Event Packets emitted, real signal computed
  with volume confirmation True, real ATR-sized suggestion (shares, stop,
  2R target, portfolio heat) printed, human-approval step reached.
- `jarvis_orchestrator._run_tool()` proven for all four tools including
  the new `swamp_decompose`, and `check_risk`'s code-level gate proven to
  correctly refuse a non-BUY signal rather than trusting the caller.
- The three prop-firm tools proven directly via `_run_tool()` — including
  the exact "peaked at $51,500 then gave back to $50,200" trailing-DD
  scenario (floor correctly at $49,500, `WARNING` status) and a Monte
  Carlo pass-probability call, both matching the standalone
  `/builds/prop-firm-sizing/` toolkit's own verified output — then proven
  again through the **full `ask_jarvis()` tool-dispatch loop** with a
  mocked Anthropic client: Claude "calls" `prop_firm_session_report`,
  the real computation runs, the JSON result round-trips back through
  `messages`, and the mocked second turn asserts the correct numbers
  arrived before producing a final answer.
- `run_strategy.py --add-position/--positions/--remove-position` and
  `--help` (now showing `--swamp`/`--equity`/`--risk-pct` too) proven
  end-to-end.
- `run_strategy.py --prop-size-check/--prop-session/--prop-pass-prob`
  proven as real subprocess CLI calls (not just direct function calls):
  all three reproduce the standalone `/builds/prop-firm-sizing/`
  toolkit's exact previously-verified numbers, `--help` renders all the
  new flags correctly, missing-required-flag calls produce a clean
  `argparse` error naming exactly what's missing, and an invalid
  `--prop-tier`/`--prop-symbol` — which initially surfaced as a raw
  Python traceback — was caught and fixed to print a one-line
  plain-English error listing the valid values instead.
- `run_strategy.py --prop-compare` proven the same way, including
  reproducing `prop_pass_simulator.py`'s own `__main__` example numbers
  exactly (1.7%/27.1%/49.7%/70.8% pass probability across 1/2/3/6
  contracts) — plus a missing-`--prop-compare-size` `argparse` error and
  two malformed-spec cases (wrong field count, non-numeric field), both
  producing a plain-English message naming the expected
  `CONTRACTS:AVG_PNL:PNL_STD` format rather than a raw parse exception.
- `data_pipeline.fetch_eod()` fails fast and locally on a missing/
  placeholder API key, before any request goes out.
- The three session-memory tools (`remember_preference`,
  `recall_preferences`, `supersede_preference`) proven directly via
  `_run_tool()` against a real, isolated `SQLiteMemoryStore` (16/16
  assertions in `test_jarvis_memory.py`): a stored preference round-
  trips exactly, a second preference gets a genuinely new `memory_id`,
  recall ranks the higher-importance preference first (real
  `score_candidates()` logic, not insertion order), supersede correctly
  removes the old preference from recall and persists the new one, and
  superseding a `memory_id` never actually seen from `recall_preferences`
  raises `KeyError` rather than silently creating a dangling link —
  then proven again through the full `ask_jarvis()` tool-dispatch loop
  with a mocked Anthropic client, confirming a preference the mocked
  model asks to remember is actually, durably persisted via the real
  store, not just echoed back by the mock.
- The fourth tool, `check_module_impact` (19/19 assertions in
  `test_jarvis_okf.py`), proven directly against the real
  `okf_knowledge/` bundle: a real `.py` filename and the bundle's own
  concept-file name both resolve correctly, the real 1-hop-vs-2-hop
  distinction in this codebase's own import graph holds exactly
  (`persistence.py`'s real consumer `jarvis_memory.py` is 1 hop,
  `jarvis_orchestrator.py` a real 2 hops, only surfacing once `max_hops`
  widens), an unrecognized module returns a plain error naming all 13
  known modules rather than raising, and every concept honestly reports
  `machine-confirmed` trust (never `human-reviewed`) — then proven
  again through the full `ask_jarvis()` tool-dispatch loop with a mocked
  Anthropic client.

**Not yet run against live EODHD/FMP/Anthropic APIs from this
environment** — that needs a real API key and a network path this sandbox
doesn't have. Run it on your own machine and it'll have normal internet
access.
