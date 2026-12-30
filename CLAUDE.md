# PROJECT OPERATING RULES

This file makes Claude behave consistently — as both a business
strategist and a hands-on build assistant — without you re-explaining
yourself every time.

## Current status

- Scaffolding just created (context files + folder structure). No
  business context has been gathered yet — `business-brain.md` is an
  empty template waiting to be filled in through conversation.
- First real build shipped: `/builds/kryptera-strategy-lab-pro` — a
  from-spec Pro rewrite of an uploaded "Kryptera Strategy Lab" trading
  strategy generator (source script wasn't provided, only its docs/
  packaging). Full deep-analysis writeup in
  `/notes/kryptera-strategy-lab-analysis.md`. Ran through the full
  isolate→build→prove→ship loop; proved via a pinned-venv fresh install
  and synthetic-data smoke tests (no live network access to Yahoo
  Finance from this sandbox, called out explicitly rather than faked).
- Second build shipped: `/builds/trading-jarvis` — completes an uploaded
  5-file "Trading Jarvis" bundle (2 of its own documented 6 files,
  `signal_generator.py` and `risk_manager.py`, were missing from the
  upload, so the original couldn't even import). Full writeup in
  `/notes/trading-jarvis-analysis.md`. Fixed: fabricated OHLC/volume
  data undermining ATR stops and volume confirmation, a hardcoded
  stale model ID, placeholder API keys going straight to the network,
  no isolation/pinning. Proven via pinned-venv install + synthetic-data
  unit tests + a mocked-Anthropic-client test of the tool-dispatch
  loop (no live EODHD/FMP/Anthropic access from this sandbox — same
  egress restriction as the Yahoo Finance case above).
- `/builds/trading-jarvis` corrected in a second round: the real
  `risk_manager.py` was uploaded (round 1 only had the other 4 files),
  and it's more capable than the from-spec version originally written
  in its place — genuine multi-position portfolio heat via
  `existing_positions`, an `r_multiple_target` field, EWM-based ATR.
  Swapped in the real file (with one schema-consistency fix), wrote
  `signal_generator.py` to match its conventions, added
  `positions_store.py` + `run_strategy.py --add-position/--positions/
  --remove-position` to actually feed `existing_positions` real data
  (previously always empty despite the capability existing), and fixed
  a live `KeyError` in `live_monitor.py` that referenced a schema key
  the real file never had. Addendum in
  `/notes/trading-jarvis-analysis.md` corrects the original analysis's
  wrong claim that multi-position heat wasn't architecturally
  possible. Re-proven end-to-end including the positions CLI and a
  forced BUY-signal print path.
- `/builds/trading-jarvis` gained a Swamp Intelligence reasoning/
  governance layer (round 3): `jarvis_swamp_bridge.py` (new) routes
  every objective through a Task Tree with `approval_required=True`
  hard-coded on risk-bearing steps, before handing off to the real
  Jarvis modules. Its own dependency (`swamp_intelligence.py`) wasn't
  in the first round-3 upload — same "core file missing, only
  consumers uploaded" pattern as round 1 — but arrived, along with the
  real `signal_generator.py` (seen for the first time; resolves an
  earlier HTML analysis's flagged "RSI(65) ambiguity" — period=14 and
  threshold=65 are separate params) and another copy of
  `risk_manager.py` (same unfixed schema bug as round 2, re-fixed),
  in a second upload sent mid-turn. Hardened
  `jarvis_swamp_bridge.py`'s self-test of its own governance guard
  (used to swallow the result either way; now asserts the raise
  happened). Re-applied the model-ID fix and positions wiring, both of
  which reverted in this round's fresh copies of files this session
  had already fixed before — confirms new uploads don't carry forward
  this session's own prior edits. Proven end-to-end: a full
  `route_through_bus()` run against a forced BUY signal, rendering the
  Task Tree, all 4 Event Packets, and a real risk-sized suggestion.
  Addendum 2 in `/notes/trading-jarvis-analysis.md`.
- The actual Brain Spec (`01_brain/swamp_intelligence_core.md`) arrived
  and was checked against the implementation section by section —
  Addendum 3 in `/notes/trading-jarvis-analysis.md`. `EventPacket`'s
  fields and `Priority`'s values match the spec exactly. One real
  violation found and fixed: step 4's `risk_score` was `0`, below the
  spec's stated `1-100` floor — a prior round's fix had (without the
  spec in hand) widened the code comment to `0-100` to rationalize
  that, in the wrong direction; both are corrected now, and `Task`
  validates the range instead of just documenting it. Confirmed
  `ActivationGate`'s dormancy is expected, not a gap: this domain has
  one fixed objective shape, so there's no complexity variance to
  gate. Several spec sections (risk-threshold-derived approval,
  dependency enforcement, agent reassignment, revenue-ranked decision
  logic) have no code behind them — pre-existing, not a regression,
  and left alone as scope expansion nobody asked for.
- A round-4 upload (9 files) turned out to be almost entirely a full
  revert to pre-fix, pre-Swamp-Intelligence snapshots — every code file
  matched an earlier state already superseded in the build (fabricated
  OHLC, stale hardcoded model, `risk_manager.py`'s same schema bug
  arriving a third time, `run_strategy.py` without `--swamp`). Verified
  precisely (grepped the build for each regressed marker, `diff`'d
  `signal_generator.py`) before concluding no code needed touching —
  see Addendum 4 in `/notes/trading-jarvis-analysis.md`. One file was
  genuinely new: an HTML analysis of the *source article* itself
  (distinct from round 3's HTML, which analyzed the uploaded code),
  confirming the article's original pitch (voice + persistent memory +
  live execution via MCP) was broader than what got built, consistent
  with every README's own stated scope cuts. No files changed this
  round.
- Software Factory skills added (`.claude/skills/new-feature`,
  `code-structure`, `evidence-driven-testing`, `review-loop`) — see
  "Software Factory method" under TECHNIQUES below. Not yet exercised
  on a real build.
- Two new builds shipped this round, both stemming from a 5-file upload
  (`README_10X.md`, `strategy_generator_analysis.html`, a huge
  concatenated `.txt`, plus Trading Jarvis originals needing no action —
  same pattern as Addendum 4, re-verified via grep):
  - **`/builds/kryptera-strategy-generator-10x`** — the "10X" structural
    upgrade of Kryptera Lite (attempt-count disclosure, Sharpe+max-DD
    gate, multi-symbol validation, walk-forward folds, cost-stress
    test). `indicators.py` and the already-complete alternative engine
    `ruthless_strategy_lab_10x.py` came from the upload; `conditions.py`
    and `data_pipeline_10x.py` were the missing core files (same
    "referenced but never uploaded" pattern as every Trading Jarvis
    round) and were written here — `conditions.py` builds 144 fixed
    conditions across 12 conceptual indicator families (14 distinct
    name-prefixes — a real, documented discrepancy between "families"
    counted conceptually vs. by column-name prefix, see the build's
    README). Ships **two engines on purpose**: the official
    `strategy_generator_10x.py` (breadth — fixed condition library,
    multi-symbol, walk-forward, vectorbt-dependent) and
    `ruthless_strategy_lab_10x.py` (depth — per-trial randomized
    parameters, single-symbol, no vectorbt dependency), documented as a
    deliberate tradeoff rather than merged into one. Found and fixed a
    real bug while testing the alternative engine: `run_backtest`'s
    `win_rate` counted profitable bars-in-a-position rather than
    profitable trades, producing values above 1.0 (reproduced with
    synthetic data: `win_rate == 6.16`) — fixed to a proper per-trade
    win rate. Also found and fixed the same `vectorbt`/`plotly` 6.x
    theme-init crash from the Kryptera Pro build recurring here
    (`plotly==5.24.1` now pinned). Proven end-to-end: pinned-venv
    install, `indicators.py`+`conditions.py` against synthetic OHLCV
    (144 conditions, all correctly shaped), `Generator10X.search()`
    both pass and `RuntimeError`-exhaustion paths on synthetic
    multi-symbol data, `run_10x.py`'s full CLI wiring against a mocked
    `yfinance` (real vectorbt backtests, exhaustion path fired
    correctly after 400 real attempts), `data_pipeline_10x.fetch_basket`
    against a mocked `yfinance` (full basket / partial-skip /
    all-fail paths), and `ruthless_strategy_lab_10x.py`'s registry +
    backtest + full search (found and not-found paths) + standalone
    script rendering. No live yfinance access from this sandbox — same
    egress restriction as every other build here, called out rather
    than faked.
  - **`/builds/prop-firm-sizing`** — a self-contained TPT funded-account
    toolkit (no missing imports, unlike everything else this round):
    `prop_firm_position_sizing.py` (simple point-risk/25%-rule/ADR
    check), `prop_firm_sizing.py` (full account/session model —
    surfaces the EOD trailing-drawdown floor following the high-water
    mark rather than the starting balance, the key insight the source
    playbook under-explains), `prop_pass_simulator.py` (Monte Carlo
    pass-probability simulator + sizing-strategy comparison). Proven by
    actually running all three scripts end-to-end (not just reading
    them) against a pinned venv — the trailing-DD-floor scenarios and
    the Monte Carlo output were inspected for correctness, not just
    "ran without crashing." Only unverified piece: `fetch_recent_adr()`
    needs EODHD, blocked in this sandbox.
  - Addendum 1 written to `/notes/kryptera-strategy-lab-analysis.md`:
    the new `strategy_generator_analysis.html` (built from a claimed
    direct read of the real 1,354-line Kryptera Lite script) reports
    93 conditions/4 families, matching the original PDF — contradicting
    this project's own earlier analysis, which had adopted
    README_QuickStart.md's 63/6 figures as authoritative purely from
    packaging-naming inference, never having seen the actual script.
    Resolved in favor of the new analysis (direct code read beats
    inference from doc naming) and corrected in place, stated plainly
    as a self-correction rather than silently overwritten.
- Follow-up round: re-upload of the same 5-file set (huge `.txt`, both
  `README.md` variants, `README_10X.md`, and the PDF) confirmed
  byte-identical to the prior round via direct `diff` — no code
  changes needed, same "verify precisely before touching anything"
  discipline as every Trading Jarvis round. One genuinely new file:
  `tpt_analysis.html`, the previously-missing source analysis that
  `prop_firm_position_sizing.py`'s own docstring had referenced by
  name (`tpt_funded_accounts_analysis.html`) several rounds before it
  actually arrived. Cross-checked line-by-line against the already-
  shipped `/builds/prop-firm-sizing/` toolkit — every concrete claim
  matches (the trailing-DD-follows-high-water-mark fix, the
  intraday-loss-aware daily-limit fix, the 50%/25%/0% warning
  thresholds, the Monte Carlo DD-vs-profit-target framing) since the
  toolkit was built from the real uploaded code, not from this
  analysis. Wrote the retroactive write-up as
  `/notes/prop-firm-sizing-analysis.md`, including one honestly-flagged
  small gap versus the analysis's aspirational spec (multi-contract-
  type sizing recommendations for one account — not built, not asked
  for, noted rather than silently ignored or silently added).
- The three `/builds/prop-firm-sizing/` tools wired into
  `/builds/trading-jarvis/jarvis_orchestrator.py` as a new, separate
  tool category (`prop_firm_size_check`, `prop_firm_session_report`,
  `prop_firm_pass_probability`) — TPT funded-account sizing, kept
  independent of the existing EODHD/FMP symbol-trading flow, with the
  system prompt explicitly telling Claude not to mix the two. The
  three prop-firm `.py` files were copied into `trading-jarvis/`
  unmodified (its `requirements.txt` already pinned the exact same
  `numpy`/`pandas`/`requests` versions, so no dependency changes were
  needed). Proven two ways: `_run_tool()` called directly for all
  three (the "peaked then gave back" trailing-DD scenario and a Monte
  Carlo pass-probability call both matched the standalone toolkit's
  own previously-verified output exactly), then the full
  `ask_jarvis()` tool-dispatch loop proven end-to-end against a mocked
  Anthropic client — a simulated `prop_firm_session_report` call,
  real computation, JSON round-trip back through `messages`, and an
  assertion on the second turn that the correct numbers arrived before
  the final answer was produced.
- Added `--prop-size-check`/`--prop-session`/`--prop-pass-prob` (plus
  their `--prop-tier`/`--prop-symbol`/`--prop-contracts`/`--prop-adr`/
  `--prop-pnl`/`--prop-hwm`/`--prop-start-balance`/`--prop-balance`/
  `--prop-days`/`--prop-avg-pnl`/`--prop-pnl-std` parameters) to
  `run_strategy.py` — CLI access to the same three prop-firm tools
  `jarvis_orchestrator.py` exposes to Claude, no Anthropic key needed.
  Reuses `SessionState.report()`/`PassSimulator.report()` directly
  rather than re-implementing their formatting. Proven as real
  subprocess CLI calls (not just function calls): all three reproduce
  the standalone toolkit's exact numbers, `--help` renders cleanly,
  missing-flag calls give a clean `argparse` error. Caught and fixed a
  real rough edge while testing: an invalid `--prop-tier`/`--prop-symbol`
  initially surfaced as a raw Python traceback (`PropFirmAccount`'s
  `ValueError` and `CONTRACT_SPECS`'s bare `KeyError` were both
  unhandled at the CLI layer) — now caught and printed as a one-line
  plain-English error listing the valid values, per this file's own
  non-coder communication rule.
- Added `--prop-compare` (plus `--prop-compare-size`, repeatable
  `CONTRACTS:AVG_PNL:PNL_STD` entries) to `run_strategy.py`, wiring
  `prop_pass_simulator.compare_sizing_strategies()` — deliberately
  CLI-only, not added as a fourth Claude tool, since its
  `{contracts: (avg_pnl, pnl_std)}` input shape fits a CLI's
  repeated-flag list more naturally than a single NL tool call. Proven
  as a real subprocess CLI call reproducing `prop_pass_simulator.py`'s
  own `__main__` example numbers exactly (1.7%/27.1%/49.7%/70.8% across
  1/2/3/6 contracts), plus a missing-flag `argparse` error and two
  malformed-`--prop-compare-size` cases (wrong field count, non-numeric
  field) both giving a plain-English format error instead of a raw
  parse exception.
- **Fourth build shipped: `/builds/prop-firm-dashboard`** — a Streamlit
  web dashboard, four tabs mirroring the four `--prop-*` CLI flags
  (Size Check, Session Report, Pass Probability, Compare Sizes), same
  RUTHLESS TRADING GOLD black/gold branding as every HTML analysis
  dashboard and CLI banner in this project (Cinzel Decorative + Cormorant
  Garamond + IBM Plex Mono, one gold brand colour — per
  `design-rules.md`'s "derive the palette from one brand colour" rule,
  with the explicit user-named RUTHLESS scheme overriding that file's
  own unset placeholder green, exactly the case that rule anticipates).
  Calls `PropFirmAccount`/`AccountRules`/`SessionState`/`PassSimulator`
  directly — the same classes every other interface uses, not a
  reimplementation; the Compare Sizes tab loops `PassSimulator` per row
  rather than calling `compare_sizing_strategies()` directly, since
  that function prints to stdout instead of returning data a Streamlit
  table/chart can use. Followed the screenshot-before-done rule
  properly: served locally, screenshotted with Playwright/Chromium (the
  sandbox's pre-installed browser), found and fixed two real bugs in
  the first pass — CSS leaking as literal visible text above the header
  (a blank line inside the injected `<style>` block broke CommonMark's
  raw-HTML-block passthrough) and an empty orphan `<div>` box (Streamlit
  doesn't let one `st.markdown` open a tag that a later separate call
  closes — each call is an isolated fragment) — then re-screenshotted
  clean on a second pass, plus two targeted edge-case checks (an
  oversized-contracts + thin-ADR warning state, a CRITICAL trailing-DD
  session state) with every number cross-checked against this project's
  own previously-verified figures, not just eyeballed for "looks
  right." Also fixed two `use_container_width` deprecation warnings
  (Streamlit 1.64 wants `width="stretch"`) surfaced by actually running
  the app. Not yet deployed anywhere — local-only so far.
- **New technique added: Build Brain method** — an uploaded export of a
  six-stage "RUTHLESS AFFILIATE GOLD" SaaS-idea-to-launch wizard
  (Interview Builder → Idea Engine → DNA Lock → One Shot Engine →
  Sales Page Engine → Launch Pad), demoed with placeholder interview
  answers producing a fictional "RemixForge" video-remix SaaS. Per this
  round's explicit instruction, RemixForge itself was **not** built —
  the wizard's stage structure was analyzed
  (`/notes/ruthless-affiliate-gold-build-brain-analysis.md`) and
  generalized into a reusable, domain-agnostic template
  (`/prompts/build-brain-method.md`), added as this project's third
  named TECHNIQUE alongside Goal/Loop and Software Factory. The
  analysis found this project already has equivalents for 3 of the 6
  stages (Interview→`business-brain.md`, DNA Lock→`design-rules.md`,
  One Shot Engine→Software Factory) and was missing the other 3 (Idea,
  Sales Page Engine, Launch Pad) — the template fills that gap. Also
  flagged two real issues in the source export: a `palette` field that
  serialized as `[object Object]` instead of real hex values (a
  plumbing bug in whatever exports that wizard's state), and a lazy-
  interview-answers-still-produce-confident-specific-output risk, both
  folded into the new template as explicit warnings/fixes rather than
  silently carried forward.
- **Build Brain Stage 5 built out as a real skill**:
  `.claude/skills/sales-page-engine`, matching the format of the
  existing Software Factory skills (YAML frontmatter + trigger
  phrases). Covers the full direct-response page skeleton (hero → pain
  → mechanism → offer stack → pricing → guarantee → who-for/not-for →
  FAQ), a pre-flight check that DNA Lock/One Shot Engine actually ran
  before writing anything (refuses to invent a palette or price that
  `design-rules.md`/the offer don't already have), design rules pulled
  straight from `design-rules.md` plus sales-page-specific anti-patterns
  (fake countdown timers, fabricated social-proof counters, unbacked
  urgency language), a "copy honesty" rule extending the earlier lazy-
  interview warning to its actual failure mode (fabricated-sounding
  specificity papering over a thin `business-brain.md`), and a
  screenshot-before-done self-check that adds a literal grep of the
  rendered copy against `design-rules.md`'s don't-say list — the "turn
  a style guideline into an actual check" idea flagged as the best
  piece of the original source export. `build-brain-method.md` and
  `CLAUDE.md`'s TECHNIQUES entry both updated to point to it.
- **Build Brain Stage 6 built out as a real skill, completing all six
  stages**: `.claude/skills/launch-pad`. No worked example existed for
  this stage (the source wizard export hadn't run it), so it was built
  directly from this project's own rules instead of distilled from an
  upload, matching `sales-page-engine`'s structure: a pre-flight check
  that DNA Lock and the sales page actually exist (ad copy must reuse
  the sales page's own hooks, never reinvent the pitch), ad-copy formats
  by channel/length (short social/paid, medium cold-DM, long email) each
  required to reuse Stage 3's do-say phrases, a launch-plan structure
  that forces a specific channel-first choice grounded in
  `business-brain.md`'s actual stated assets, a dated/ordered sequence,
  a real first-customer number pulled from the 90-day goal (flagging it
  if that's still the unfilled placeholder), and a "what counts as
  working vs. not" decision point so a launch doesn't drift
  indefinitely. Same anti-fabrication rules as Stage 5 (no fake
  urgency/social proof, same don't-say-list grep) plus a rule against
  ad copy promising anything the actual offer/build doesn't have. Notes
  that finishing this stage means writing `## Launch Plan` into
  `business-brain.md`, closing the full interview→idea→brand→build→
  sales-page→launch arc in one place. `build-brain-method.md` and
  `CLAUDE.md`'s TECHNIQUES entry both updated to point to it — Build
  Brain's six stages all have a real project file or skill behind them
  now.
- **Build Brain run end-to-end for real, first time: `/builds/recovery-desk`**
  (Recovery Desk — a daily wearable-recovery decision text service),
  from an uploaded IdeaBrowser opportunity report. Unlike the RemixForge
  demo, this was explicitly "run it for real" — `business-brain.md` and
  `design-rules.md` are genuinely filled in now, not templates. All six
  stages:
  - **Interview/Idea** (`business-brain.md`): filled from the report's
    real sourced data (Reddit pain quotes, Rock Health/App Store stats,
    competitor pricing) — but "Who I am" is flagged explicitly as
    unconfirmed, not assumed: the report states an ideal-founder profile
    (endurance athlete, owns both Oura and Whoop, active in the target
    communities) that was never actually checked against the real
    person building this. Idea alternatives are the report's own
    surfaced options (CGM variant, broad multi-wearable coach, chat-led
    upsell), labeled as such rather than presented as independent
    brainstorming.
  - **DNA Lock** (`design-rules.md`): a new locked brand — deep
    recovery green `#3E7C5C` on near-black, Space Grotesk/Inter,
    deliberately distinct from Whoop's neon lime and Oura's teal/white.
    Coexists with the unrelated RUTHLESS TRADING GOLD portfolio under
    `/builds/` (that work keeps its own pre-existing black/gold
    branding; this file governs new Recovery Desk work going forward).
  - **One Shot Engine** (`/builds/recovery-desk/`): a real, tested MVP —
    `decision_engine.py` (deliberately rules-based, not LLM-generated —
    logged as a real product decision, not an implementation detail:
    the source report itself says the moat is a trusted decision, not
    model intelligence), `data_pipeline.py` (real Oura/Whoop API
    adapters, untested live — no sandbox network access, same
    restriction as every other build here — plus `synthetic_reading()`,
    what every test actually runs against), `sms_dispatch.py` (Twilio,
    same fail-fast-on-placeholder-credential pattern as `data_pipeline.py`
    elsewhere in this project), a hard code-level safety gate
    (`_check_anomaly`) that overrides any training recommendation with
    "see a doctor" on an illness-like data pattern, never just a prompt
    instruction. `test_decision_engine.py`, 7/7 passing, caught two real
    bugs: the `train_hard` and `back_off` synthetic fixtures didn't
    actually cross their own thresholds (`back_off` silently fell
    through to the `TRAIN_HARD` catch-all) — fixed by recalculating the
    fixtures against the real thresholds, not by loosening the
    thresholds.
  - **Sales Page Engine** (`/builds/recovery-desk/sales-page/`): built
    via `.claude/skills/sales-page-engine`, screenshotted with
    Playwright (desktop + mobile), every stat/quote traced to the
    source report (no fabricated numbers), the offer's real
    cancel-by-texting-STOP policy used instead of inventing a guarantee.
    Two real findings from actually testing it: Google Fonts don't load
    in this sandbox (confirmed as a genuine network block, not a
    cert-trust artifact, via a second check with cert errors ignored) —
    flagged as unverified rather than claimed working; and the
    don't-say-list grep flagged "diagnose"/"treat" as false positives —
    both hits are the disclaimer's correct negated usage ("doesn't
    diagnose or treat anything"), confirmed by reading them in context
    rather than stripping medically-necessary language to satisfy a
    naive grep.
  - **Launch Pad** (`/builds/recovery-desk/launch/ad-copy.md` +
    `business-brain.md`'s new `## Launch Plan`): built via
    `.claude/skills/launch-pad`. Ad copy reframed to match the source
    report's own actual distribution plan — reply-in-existing-thread,
    not cold DM, since r/ouraring/r/whoop's own norms (and the report's
    own stated channel strategy) rule out unsolicited outreach. Launch
    plan uses a real near-term target (one paying subscriber within 45
    days, the low end of the report's own 45–90-day estimate) and a
    real "what counts as not working" trigger, not "post and see."
  - Not deployed anywhere — local-only, same as `/builds/prop-firm-dashboard`.
    When it is, the sales page (static HTML) fits Netlify/Cloudflare
    Pages and the daily-check script fits a scheduled job rather than a
    long-running server; not recorded as this project's actual
    Deployment default in the section below since nothing's live yet —
    that note is for the first real deployment, not a plan for one.
- **Build Brain Stages 3–6 run on the existing `/builds/prop-firm-dashboard`**,
  explicitly skipping Interview/Idea (context given inline this round: a
  Monte Carlo pass-probability tool for TPT/Topstep/Apex evals, honest
  hook is it refuses to run without the trader's own journal avg/std
  daily P&L). New brand, **The Pass Line** ("Feed it your real numbers,
  or it doesn't run."), locked in `design-rules.md` as a second, scoped
  brand alongside Recovery Desk's — confirming the existing RUTHLESS
  black/gold/Cinzel-Cormorant-IBM-Plex-Mono palette already baked into
  `streamlit_app.py` rather than re-deciding it, and adding the
  name/tagline/voice do-say-don't-say that didn't exist yet. Since this
  build is part of the unrelated RUTHLESS portfolio (not the business
  `business-brain.md` tracks per this file's own note), Stage 6's launch
  plan was written to a build-local `/builds/prop-firm-dashboard/launch/ad-copy.md`
  instead of `business-brain.md`, matching every other RUTHLESS build's
  self-contained-README convention rather than conflating two unrelated
  businesses in one file. Sales page built and screenshot-verified
  (desktop 1440px + mobile 375px, Playwright/Chromium) — clean on the
  first pass, no CSS-leak or orphan-div bugs this time; confirmed (again)
  that Google Fonts are network-blocked in this sandbox, same finding as
  Recovery Desk's sales page, flagged rather than claimed as rendering.
  Don't-say-list grep clean on the sales page; one false-positive hit on
  the launch copy ("guaranteed pass") that's the negated meta-statement
  in the scope note, not an actual violation — same false-positive class
  already documented for Recovery Desk's "diagnose"/"treat" hits. Real
  call made and stated plainly rather than invented: this build has no
  billing/auth code at all, so the sales page prices it **$0, free,
  local-only** — Stage 4 (offer/pricing) was never actually run this
  round. Launch plan's first-customer target substitutes a real, stated
  assumption for the usual paying-subscriber number, since this is free
  with no analytics: 25 people requesting/running the tool within 30
  days, tracked via thread replies/DMs (the only mechanism that exists).
- **The Pass Line's sales page rebuilt** on a trading-course-lead-magnet
  structure per this round's explicit request (cold-open hook → honest
  reframe with no invented failure-rate stat → mechanism → a new "win
  rate isn't the whole story" teaching beat on expectancy/variance vs.
  the drawdown floor → the labeled example run → offer stack →
  who-for/not-for → a free email-signup CTA as the RUTHLESS TRADING
  GOLD front door), keeping every hard rule from round one (no invented
  results, no guarantees, unchanged tagline). Don't-say-list grep clean.
  **A real bug found and fixed**: the Example Run `<table>` element
  triggered a genuine Chromium full-page-screenshot bug — bottom-of-page
  content bled into the top of every stitched capture, reproducibly,
  and specific to this page (Recovery Desk's similarly tall sales page
  stayed clean under the identical capture method). Isolated by
  bisecting five other hypotheses (sticky nav, `backdrop-filter`,
  smooth-scroll, `<pre>`, `box-shadow`) before finding it; fixed by
  rebuilding the table as an accessible CSS Grid. A second, smaller
  real bug surfaced in the same investigation — the nav's
  `backdrop-filter` blur could show a stale ghost of prior content
  during fast scrolling — fixed by dropping it for a solid background.
  Final verification used scroll-segmented real-position screenshots
  across the full page (not a single stitched capture, since that mode
  is where the first bug lived), desktop and mobile, both clean.
  Full writeup in `/builds/prop-firm-dashboard/README.md`.
- **New build, `/builds/outage-alert`**: a silent-failure detector
  (`outage_alert.py`) for an entirely separate local project the user runs
  (`C:\trading_system\` — a multi-agent LangGraph stock/options paper-
  trading system, not part of RUTHLESS TRADING GOLD). Flagged clearly
  before doing anything: a first message referencing these files was
  actually meant for that other, local session (Windows path, files that
  don't exist anywhere in this repo) — asked for clarification rather than
  guessing, then the user pasted the real `outage_alert.py` source and
  both wired runners. Reviewed all three against `outage_alert.py`'s own
  three touch points (create tracker / record per-ticker outcome / check-
  and-alert after the equity snapshot) — all three correct as wired,
  including the `record()` outcome-mapping (`parsed['signal']` for stocks,
  `strategy` for options). **Found and fixed a real bug** by tracing
  control flow (couldn't execute the runners themselves — this sandbox
  has none of their dependency modules): in both runners, the unguarded
  `log_trade()`/position-opening calls sit inside the same function
  `main()` wraps in a blanket per-ticker `try/except`, so a downstream
  storage/logging failure unrelated to the trading pipeline could
  double-record that ticker's outcome. Reproduced standalone against the
  real `outage_alert.py` (which has zero external dependencies, so it
  could be run for real here): a perfectly healthy 5-ticker HOLD day with
  2 tickers hitting an unrelated `"rate_limit"`-flavored storage error
  false-triggered a full outage alert. Fixed by wrapping those calls in
  their own try/except that warns instead of propagating. Verified via
  `py_compile` (clean before/after, diff is exactly the two guards) and a
  standalone integration test replicating the fixed control flow, which
  asserted exactly one record per ticker and no false alert. Couldn't run
  `--report-only` against the actual runners here (no environment); said
  so plainly instead of faking it — the user then ran both fixed runners
  for real (stronger than `--report-only`, a full 13-ticker pipeline run)
  and pasted the output: stock (11 signals + 2 holds = 13) and options
  (7 signals + 6 holds = 13) both matched their ticker counts exactly,
  confirming no double-record in the wild. No downstream failure occurred
  in that run, so the fix's guard itself (vs. just the happy path) is
  still only proven by the standalone test, not live fire — noted as a
  worthwhile follow-up in the README. Added to `/builds/` (rather than
  left unpushed) at the user's explicit request for a commit/push/merge-link,
  with a Decisions-log note that this is a one-off, not a new pattern for
  unrelated local projects landing in this repo.
- **Deep analysis + new build from an uploaded Factory.ai white paper**
  ("Software Factory: An Autonomy Maturity Model for the Enterprise") —
  full writeup in `/notes/software-factory-autonomy-maturity-model-analysis.md`.
  Named clearly as vendor marketing (every capability in its own
  Capability Map ties to a paid Factory.ai product, page ends on "CONTACT
  SALES") with a genuinely useful framework inside it — binary automatable
  signals, non-linear per-level point weights (1/2/4/8/16), and a
  "% of repos at Level 3+" headline metric chosen over an averaged score
  for board legibility. Flagged what doesn't check out: the paper's "10×
  code-gen ≈ +10% overall" claim is asserted, not sourced to any shown
  data; an "Outcomes from enterprise deployments" chart exists only as an
  unreadable image (pypdf extracted zero body text from that page), so no
  numbers from it are quoted anywhere; the full signal-to-point mapping
  for Levels 3–5 isn't disclosed, so nothing here claims to reproduce
  Factory.ai's actual proprietary scorer. **Built**, per this project's
  established pattern of extracting a vendor wizard's generalizable
  structure without building the vendor's own branded instance (same move
  as Build Brain method from the RUTHLESS AFFILIATE GOLD export —
  RemixForge was never built): `/builds/agent-readiness-scorecard/` —
  a real, dependency-free Python scorer implementing an original,
  locally-checkable signal set (not Factory.ai's undisclosed rubric)
  across Levels 1–3 only, since Level 4/5 signals in the source paper are
  operational telemetry (sub-minute feedback, auto-picked-up tickets,
  multi-day mission reliability) that cannot be observed from files on
  disk — reported as "not assessable" rather than faked. Actually run
  against this repo for real: Level 1 (14/37 assessable points), read
  honestly in the README as an accurate reflection of this being a
  multi-build workspace rather than one deployable service (no repo-wide
  CI/linter/type-checker because it was never built as a single
  codebase), not a verdict on work quality. Also run against a
  `/builds/` subproject (`recovery-desk`, scored lower still, with the
  limitation of a repo-level framework applied one subfolder at a time
  stated plainly) and in `--json` mode. Every `pass`/`fail` result in the
  root-repo run spot-checked by hand against the actual files (confirmed
  no `.flake8`/CI workflows exist before trusting a `fail`; confirmed
  `CLAUDE.md`, `.github/CODEOWNERS`, `.devcontainer/` really exist before
  trusting a `pass`) rather than taking the tool's own output on faith.
- **Deep analysis + new build from an uploaded Fareed Khan Medium article**
  ("Building the 11 Layers of a Production-Grade MCP Server + Agentic
  System") — asked which of analysis-only vs. analysis-plus-build was
  wanted rather than guessing on a 12-component "production-grade" scope
  with no instruction attached; the user chose **analysis + a real
  build**. Full critique in
  `/notes/production-grade-mcp-server-analysis.md`: what's genuinely
  well-reasoned (the Structured Error Framework, retryable-only circuit-
  breaker counting, the tiered tool hierarchy, DB-layer tenant isolation
  via Postgres RLS, the deliberate `NotImplementedError` stub guarding
  long-term-memory writes from becoming a policy/audit back door) versus
  three specific uncited statistics and, flagged most pointedly, a
  twice-repeated, uncited claim that "Asana's MCP-powered feature leaked
  customer data across 1,000 organisations" — not repeated as fact
  anywhere in this project's own writeup. **Built**:
  `/builds/prop-firm-mcp-server/` — a real MCP server, using the actual
  official `mcp` Python SDK over stdio (not a hand-rolled approximation),
  exposing the already-proven `/builds/prop-firm-sizing/` toolkit as four
  tools (`prop_firm_size_check`, `prop_firm_session_report`,
  `prop_firm_pass_probability`, `prop_firm_compare_sizes`) — a fifth
  interface on the same classes every other interface in this project
  already uses, not a reimplementation. Hit and resolved a real
  environment issue first (`pip install mcp` initially failed on a
  PyJWT/debian-package conflict; fixed via `pip install --ignore-installed
  pyjwt` then a clean `mcp` install, landing on 2.3.0), then discovered —
  by writing and running a real probe server+client over actual stdio
  before trusting anything — that the installed SDK's real API
  (`mcp.server.mcpserver.MCPServer`, `ToolError` returning a plain-text
  `CallToolResult` with `isError=True`) diverges materially from the
  source article's code samples (which target an older SDK with a
  structured `error.data` channel); `errors.py`'s SERF-lite
  implementation and its module docstring document this divergence
  explicitly rather than silently papering over it. Applied this
  project's established "extract the generalizable pattern, build only
  what the scale warrants, state every cut with a one-line reason"
  discipline (same move as Build Brain and the Agent Readiness
  Scorecard): built SERF-lite, the atomic tier of the three-tier tool
  hierarchy, structured JSON-lines audit logging (SHA-256'd arguments),
  and in-process token-bucket rate limiting (with the exact trigger
  condition for needing Redis instead stated plainly); explicitly cut
  OAuth/JWT, Postgres RLS multi-tenancy, Redis, circuit
  breakers/retry/ATBA (no upstream network call exists to protect
  against), OpenTelemetry/Prometheus/Grafana, and the four-agent LLM
  copilot (wrapping a deterministic Monte Carlo calculator in an agent
  pipeline would be pure over-engineering), each with its reason recorded
  in the build's README. Proven via a real end-to-end test
  (`test_client.py`) spawning the server as a subprocess and driving it
  with a genuine `mcp.ClientSession` over real stdio — not a unit test
  that imports the tool functions directly — with every numeric result
  checked against both a direct call to the same underlying class/
  function in the same script (exact match, exploiting `PassSimulator`'s
  fixed `seed=42`) and against this project's own previously-verified
  dashboard figures (36.7% pass probability; 1.7/27.1/49.7/70.8% across
  the compare-sizes scenarios), plus a deliberately triggered SERF
  validation error and a deliberately tripped rate limit, both asserted
  on their actual SERF-coded output. All checks passed on the real run.
- **`/builds/prop-firm-mcp-server` extended with the three same-day
  follow-ups requested after it shipped**: (1) HTTP transport — `server.py`
  now takes `--transport stdio|http`, using the SDK's real
  `run_streamable_http_async`, so more than one MCP client can talk to one
  running process instead of only one subprocess per client. (2) Redis
  rate limiting, built for real rather than left as a stated-but-unbuilt
  trigger condition — `ratelimit.py` gained `RedisTokenBucket`, an atomic
  refill+check+decrement Lua script (same pattern the source article
  uses), auto-selected whenever `--redis-url`/`$REDIS_URL` points at a
  reachable Redis, with a clean fallback to the original in-process
  bucket (printed reason, not silent) when it doesn't — stdio keeps the
  in-process bucket by default since it's still correct there. Proven via
  a new `test_http_client.py`: spawns the server over real HTTP, drains
  `prop_firm_compare_sizes`'s 5-token bucket from one client session, then
  shows a brand-new second session (fresh TCP connection) is still
  rate-limited — the only way that's possible if the quota is real shared
  Redis state rather than per-connection memory. All checks passed with a
  real local `redis-server`; the original stdio `test_client.py` was
  re-run afterward and still passes unmodified. (3) Documented the server
  as a fifth tool-surface inside `/builds/trading-jarvis/jarvis_orchestrator.py`'s
  own docstring (a new "ALTERNATE INTERFACE" section) pointing at it
  alongside the existing CLI/Claude-tool-use/Streamlit interfaces, same
  classes and numbers, not a second implementation. Also added a real,
  correct Claude Desktop `claude_desktop_config.json` snippet to the
  build's README and documented how to use it — but flagged plainly
  rather than faked: this sandbox has no Desktop GUI and no live
  Anthropic API access (same restriction every other build here states),
  so the config is built from the SDK's actual stdio contract and
  verified against it, but hasn't been clicked through in a real Desktop
  window from inside this session.
- **Deep analysis + new build from an uploaded Fareed Khan article,
  "Building Fast Computer Agents to Solve Complex Tasks"** (interface
  lifting: replace screenshot-driven GUI agents with typed tools that
  drive each program's own native interface — file format, CLI, COM/
  scripting, API, accessibility tree last). Full critique in
  `/notes/interface-lifting-fast-computer-agents-analysis.md`: what's
  genuinely well-reasoned (the tool contract's mandatory verifier, the
  five-interfaces-in-order claim backed by a checkable ScreenSpot-Pro
  figure, the reversibility-based approval-gate reasoning, the hard-coded
  prompt-injection safety classifier) versus what doesn't check out —
  the entire quantitative case resting on one anecdotal weak baseline
  (the author's own early, admittedly-struggling screen agent, one run),
  a curated best-case ledger with no failure rows for the new
  architecture, and an unsourced "180 of 180" test-suite claim flagged on
  sight the same way this project flagged the Factory.ai paper's
  unreadable chart and the MCP-server article's uncited stats two rounds
  ago — not repeated as fact here. Unlike those two articles, this one
  shows real code for nearly every mechanism, which is a materially
  stronger evidentiary bar, reflected in the critique leaning toward
  "unverifiable/cherry-picked measurement" rather than "invented
  mechanism." **Built**: `/builds/interface-lift-toolkit/` — the
  article's generalizable architecture (tool registry with schema derived
  from type hints + docstring, a `{ok, summary, files, checks}` result
  contract, a regex-based tool-group shortlist scorer, `run_chain` for
  one-call dependent tool-call planning with `$id` references, a real
  local/outward approval gate, a measurement ledger, and a skill compiler
  that turns one successful chain into a new parametrized tool) — built
  for real, not the article's own specific instance (118 Windows
  desktop-program integrations: Photoshop/Excel-COM/AutoCAD/Blender/
  CapCut/UI-Automation), which doesn't transfer to this sandbox at all —
  a platform mismatch (no Windows, no GUI programs installed, nothing to
  lift), stated plainly rather than silently worked around, same
  discipline as every other sandbox-network-restriction note in this
  file. Two deliberate adaptations recorded in the build's README: tool
  schemas come out in Anthropic's native shape (matching
  `jarvis_orchestrator.py`'s established `TOOLS` convention, not the
  article's OpenAI-shaped one), and the skill compiler operates one layer
  down from the article's (compiles a recorded `run_chain` step list
  instead of a screen-agent run, since there's no screen loop here to
  compile from). Demonstrated against this project's own already-proven
  `prop_firm_sizing.py`/`prop_firm_position_sizing.py`/`prop_pass_simulator.py`
  (copied in unmodified, same convention as every other interface on this
  toolkit) rather than toy stand-ins. Proven two ways: `test_toolkit.py`
  (pure mechanics, no network — registry schema derivation, the result
  contract's `ok`-from-checks rule, the shortlist scorer, `run_chain`'s
  `$id` resolution and its stop-at-first-failed-check rule, the approval
  gate holding an outward call and enforcing single-use approval, and the
  skill compiler replaying a compiled tool with new parameters matching a
  direct call exactly) and `test_agent_loop.py` (the real dispatch loop
  against a mocked Anthropic client, same established mocking convention
  as every other tool-dispatch-loop test in this project, since this
  sandbox has no live Anthropic access — proving the registry really
  dispatches to the real prop-firm-sizing code and the approval gate
  really holds the outward call rather than executing it inline). All
  checks passed on both real runs.
- **Deep analysis + new build from six uploaded transcripts/articles about
  "Jev"** (TypeSafe AI's non-generative "judgment model" — state + typed
  Choice/Noul/Score questions in, calibrated probabilities out, no text
  generation). Full critique in
  `/notes/jev-typesafe-judgment-model-analysis.md`: the widest spread of
  source quality analyzed in this project to date, from pure hype recap to
  a genuinely reproduced mechanism (one source independently rebuilt Jev's
  restricted-softmax trick on an open model with real logits, verified by
  hand). Credited as well-reasoned: the mandatory code-side policy layer,
  never-use-this-as-authorization, confidence-gated thresholds set by what
  a wrong answer costs, and one source's own honestly-reported negative
  result (a Bitcoin buy/hold/sell test that "does not seem to be doing
  well"). Flagged as not holding up: TypeSafe's own benchmark graph scores
  against reference answers averaged from two competitor models it also
  competes with; marketing speed/cost multiples that are inconsistent
  across the sources' own talking points; and, the single most important
  finding, an independent calibration check in one source's own lab
  showing Jev's Expected Calibration Error (~0.164) is actually *worse*
  than Claude's (0.093) and Gemini's (0.094) on the same dataset — a
  quantified contradiction of the vendor's stated "RLCD" calibration
  training objective, reported by a user of the product, not a
  competitor. A LangChain comparison and an OpenRouter benchmark cited
  inside the sources are repeated as "a source cites this," not as
  verified fact, same discipline applied to every previously-flagged
  uncited claim in this project. **Built**: `/builds/jev-pattern-router/` —
  the real, generalizable architecture (Choice/Noul/Score primitives,
  probabilities restricted to the declared answer space, a margin-based
  confidence and probability-weighted Score verified by hand, a policy
  layer kept in plain code) applied as a cheap pre-router in front of
  `/builds/trading-jarvis/jarvis_orchestrator.py`'s real tool categories —
  not Jev's actual transformer, which is closed, and not a downloaded
  open model either: `curl -I https://huggingface.co` from this sandbox
  returned a real HTTP 403, checked directly as part of this build, same
  egress restriction already documented for Yahoo Finance/EODHD/FMP/
  Anthropic now extended to Hugging Face. Built instead on a real
  TF-IDF+logistic-regression classifier trained on ~40 labeled examples —
  a genuinely different, much weaker model, with the semantic-
  generalization gap against real Jev stated plainly rather than hidden.
  Found and documented a real instance of that gap while testing: a
  destructive request reworded just enough ("every position on file" vs.
  "all my positions") drops from 0.77 to 0.50 probability, under the
  policy's 0.70 escalation threshold — reported as an honest finding in
  both the test output and the README rather than hidden by only testing
  phrasings the classifier already handles well. Proven via a real test
  suite against a held-out test split never seen during training: category
  routing correct on 7/7 held-out examples, Score verified by hand to be
  the exact probability-weighted average, confidence verified by hand to
  be the exact top1-vs-top2 margin, Noul's missing confidence field
  checked structurally (not just unset), the destructive-escalation and
  low-confidence-escalation policy paths both exercised for real, and an
  honestly-caveated small-sample calibration check. All checks passed.
- **Deep analysis + new build from an uploaded Medium survey article,
  "AI Agents (07): Agentic Harness (Frameworks)"** (a five-layer taxonomy
  — Orchestration, Tools, RAG, Observability, Cloud/model ecosystem — for
  comparing agent frameworks like LangGraph, CrewAI, Mastra, Google ADK).
  Full critique in `/notes/agentic-harness-frameworks-analysis.md`: named
  as the weakest-evidence source analyzed in this project's run of deep
  analyses to date — no code beyond one illustrative snippet, no
  benchmark, no named source for any comparative claim about a specific
  framework, self-promotional banner and crypto tip-jar included. Flagged
  as imprecise: "OpenAI's SDK tightly integrates with the Azure-ChatGPT
  ecosystem" conflates OpenAI's own API with the separately-operated
  Azure OpenAI Service; the closing "ROOTS" mnemonic reorders its own
  five layers and appends a sixth ("Skills") the article explicitly
  didn't cover. Credited as genuinely useful: the taxonomy itself is a
  reasonable, checkable-in-principle structure, and the orchestration
  layer's checkpoint/pause/resume six-step list (persist state under a
  UUID, surface a partial result, find the run later by that UUID,
  reinstate it, resume, loop back to the same gate if still unapproved)
  is a concrete, correct, implementable spec — which the article calls
  non-negotiable. Checked directly rather than assumed: this project's
  own `jarvis_swamp_bridge.py` has nothing like it — its
  `approval_required=True` gate just raises `GovernanceError` and the run
  is gone, with no persistence anywhere in the repo (grepped for
  `checkpoint`/`sqlite3`/`resume`/`pause` project-wide to confirm). **Built**:
  `/builds/agent-checkpoint-layer/` — a real, durable SQLite-backed
  checkpoint/pause/resume layer implementing the article's six-step
  pattern literally, applied to a real multi-stage workflow shaped like
  `jarvis_swamp_bridge.py`'s own risk-gated step (built on the
  already-proven `prop_firm_sizing.py`/`prop_firm_position_sizing.py`,
  copied in unmodified). Two senses of "WAL" deliberately both real:
  SQLite's own write-ahead-log journal mode, and an app-level `wal` table
  logging every stage transition. Proven via genuine subprocess-boundary
  crash recovery, not a mocked one: a `--crash-after-stage` flag calls
  `os._exit(1)` right after a stage's result is computed but before its
  checkpoint write — exactly what a real `kill -9` does — and a resume
  from a fresh process recovers correctly. **Found and fixed a real bug
  while writing that test**: the "last completed stage" bookkeeping was
  computed once at the top of `advance()` from where a resume started,
  never updated as the loop progressed, so a resume completing more than
  one stage before the next pause point would record the wrong
  last-completed stage — harmless only because every stage here is
  side-effect-free and idempotent; in a workflow with a non-idempotent
  stage this would have silently re-run already-completed work, the
  exact failure a checkpoint layer exists to prevent. Fixed by tracking
  it as a loop-local variable instead. All 16 checks passed on the real
  run, including a WAL-ordering check that would catch a regression of
  that exact bug.
- **Deep analysis + new build from four uploaded Medium articles**: "Building
  an Enterprise AI Control Plane for Agentic AI" (ACP) and a three-part
  "Multi-Tenant LLM Systems" series. Full critique in
  `/notes/ai-control-plane-and-multitenant-llm-analysis.md`. The ACP piece
  describes (with no shown code or repo) a three-state policy model
  (`ALLOW`/`DENY`/`REQUIRES_APPROVAL`) with deterministic priority+effect-
  precedence resolution and payload-hash-bound human approval; credited
  as the best-stated idea across everything analyzed this round — "if the
  agent holds the provider credential and the tool credential, then the
  agent itself becomes the enforcement point. That is not really
  enforcement. It is advice" — while flagging that "I built an AI Control
  Plane" is itself unverified from the pasted text (no code, no repo,
  every diagram an inaccessible placeholder), same category as every
  other unverified "I built X" claim this project states rather than
  silently repeats. The multi-tenant series' Part 3 capacity-planning math
  (Little's Law worker sizing, a 3× burst/backlog/drain-time calculation,
  a token-cost invoice) was independently recomputed line by line and
  every number checks out — the first fully-verifiable arithmetic in this
  family of sources — while flagging one real imprecision: the burst
  section's "M/M/c-inspired" label describes a plain deterministic
  arrival-minus-capacity calculation with none of M/M/c's actual
  stochastic machinery, a hedge the author states but a label that still
  borrows more queueing-theory credibility than the math underneath it
  uses. **Built**: `/builds/policy-control-plane/` — the ACP article's
  policy-evaluation and payload-hash-bound-approval model, implemented
  for real against this project's own already-proven prop-firm-sizing
  tool, not a toy example: a safe, non-`eval()` nested-dict condition
  evaluator (deliberately stated as a security choice the article itself
  never addresses), a `PolicyEvaluator` reproducing the article's exact
  deterministic resolution rules, and a `governed_call`/
  `resume_governed_call` enforcement boundary where the real tool is
  provably unreachable on `DENY` or while `REQUIRES_APPROVAL` is pending
  (checked with a call counter, not just a status string). Extends,
  rather than duplicates, the HITL approval work built last round in
  `/builds/agent-checkpoint-layer/` with the one property that work
  didn't have: canonical-JSON+SHA-256 payload binding, closing a real,
  concrete attack this project hadn't previously defended against —
  approving one request's parameters and having a *different* request
  execute under that same approval. A concrete policy set mirrors the
  article's own worked example exactly in shape (`Billing Agent → Telco
  Billing MCP → createRefund → amount > 1000 → REQUIRES_APPROVAL →
  Finance` becomes `trading-jarvis → prop-firm-mcp-server →
  prop_firm_size_check → contracts > 5 → REQUIRES_APPROVAL → Risk Desk`,
  same operation, different governance outcome by parameter). Also fixed
  a real environment issue found at the very start of this round, unrelated
  to the build itself: this session's local git checkout had gone stale
  relative to `origin/claude/code-stack-analysis-awnea1` (a merge-commit
  divergence from an earlier round), silently hiding four already-shipped
  builds (`prop-firm-mcp-server`, `interface-lift-toolkit`,
  `jev-pattern-router`, `agent-checkpoint-layer`) from the local working
  tree; diagnosed via `git merge-base` before resetting, confirmed safe
  (clean working tree, no unique local commits) before `git reset --hard`
  to the real remote tip. All 25 checks passed on the real test run,
  including the payload-tamper rejection and replay-rejection properties.
- **Deep analysis + new build from four uploaded "Interactive Flowchart
  Generator" master prompts** (plus two unrelated PowerPoint-generator
  prompts and a research-copilot prompt uploaded in the same round,
  which turned out to be from the same external GitHub repo of
  unrelated reusable prompts — asked which one was wanted rather than
  guessing; user chose the flowchart generator). Full comparison in
  `/notes/flowchart-generator-analysis.md`: the four specs share one
  identical visual system (evidence they're iterations of one spec),
  but their actual feature surface ranges from a full editor
  (`final_interactive_flowchart_master_prompt.md`, direction-cycling +
  reconnect + delete + keyboard shortcuts) down to a bare add-node-and-
  export skeleton (`interactive_prompt_system.md`), and
  `Locked_HTML_Flowchart_Generator_Prompt.md` is a different
  architecture entirely (static export-only SVG, no JS state, no
  editing) rather than a variant. Flagged three real gaps shared by
  the three interactive specs: no drag/click/double-click
  disambiguation threshold specified; PNG export of `foreignObject`
  editable text is a known cross-browser rasterization problem that
  the specs only partially address (fixed for SVG export, never
  applied to PNG); and `connectionMode`/`reconnectMode` could collide
  with nothing specified to prevent it. **Built**:
  `/builds/flowchart-generator/` — the FINAL spec's feature set
  (named as the authoritative version), instantiated with one example
  diagram (a literature-review research workflow with a decision
  branch and a feedback loop) rather than left as an abstract
  template, since the specs' own deliverable is "shell stays fixed,
  only nodes/edges change." All three identified gaps fixed: a
  drag-distance threshold, `foreignObject` made strictly transient
  (committed and removed before every `render()`/export, which
  sidesteps the PNG bug architecturally instead of needing the specs'
  own proposed conversion step), and mutual-exclusion between
  connection/reconnect modes. Stage 1 (AI-generated reference image)
  not run — no image-generation tool in this sandbox, flagged rather
  than faked. Proven via Playwright end-to-end (served locally,
  screenshotted before/after per the screenshot-before-done rule,
  minimum two passes) driving the FINAL spec's own 27-step required
  functional test (add node → edit → drag → connect → cycle direction
  → relabel → reconnect → toggle orientation → delete → export).
  **Found and fixed two real layout bugs during that testing**, not
  present in the specs' prose: a feedback-loop edge label clipped off
  the fixed canvas edge (no label space was reserved in the routing
  corridor), and — more seriously — toggling to horizontal orientation
  produced heavily overlapping nodes, because the original layout
  spaced levels using a row-gap computed from canvas height regardless
  of orientation and never adjusted node width for the horizontal flow
  axis (columns ~170px apart, nodes still ~300–340px wide). Rewrote
  the flow-axis spacing to size each level from actual node extent
  with a single scale-down factor when the ideal spacing doesn't fit,
  matching the specs' own "scale rather than overlap or resize the
  canvas" layout-safety rule. Re-verified with a second screenshot
  pass (vertical, horizontal, and a mobile-width check) after the fix.
  `Locked_HTML_Flowchart_Generator_Prompt.md` deliberately not merged
  in — a different tool, not a variant of this one.
- **Flowchart generator extended with the three follow-ups suggested
  after it shipped** (all three picked, not a subset). (1)
  `/builds/flowchart-generator/examples/business-process.html` —
  same shell/engine as `index.html`, only nodes/edges/title differ,
  instantiated with a deliberately non-linear support-ticket-triage
  diagram (two decisions, a merge, a feedback loop, and a `group`-type
  node never exercised by the first example) to pressure-test the
  layout engine on a genuinely different topology than the one chain-
  with-one-detour shape already proven. Also switched this example to
  call `recalculateLayout()` before the first `render()`, so initial
  coordinates come from the auto-layout engine itself instead of
  hand-placed numbers — actually exercising the specs' "Automatic
  Initial Layout" requirement on load, not only via Toggle Orientation.
  Verified via DOM-geometry assertions (every node inside the 1200×900
  canvas, no significant overlap, both orientations) plus a screenshot
  pass — clean on the first try. (2)
  `/builds/flowchart-generator/from-notes.html` — a real
  `parseFlowchartText()` interpreter fulfilling the specs' own "paste
  rough notes, ASCII diagram, or process you want visualized" promise
  instead of leaving it as a hand-authored example: sequential lines
  auto-chain, `A -> B [label]` for explicit/labeled connections, a
  trailing `?` auto-types a decision, a `feedback:` prefix routes a
  line as a loop-back, and nodes with no incoming/outgoing edges
  auto-type start/end. Once generated, the result is a fully normal
  diagram on the same engine (draggable, editable, exportable).
  **Found and fixed a real bug while testing**: re-mentioning an
  already-defined node on its own bare line fabricated a spurious edge
  from wherever the parser's cursor happened to be, since the
  sequential auto-chain logic never checked whether the node was
  actually new — caught by an edge-count assertion (expected 8, got 9)
  against the interpreter's own worked example, not by inspection.
  Fixed so a bare line only auto-chains when it creates a genuinely new
  node. Verified against both that worked example and a fully freeform
  payment-flow input never seen during development, to prove it's a
  real interpreter rather than overfit to one canned case. (3) New,
  separate build `/builds/flowchart-static-export/` — the
  `Locked_HTML_Flowchart_Generator_Prompt.md` variant built literally
  rather than folded into the interactive editor, since it's a
  genuinely different architecture (hand-authored static SVG with
  semantic IDs like `node-research-question`/`connector-feedback-loop`
  matching the spec's own example naming, no JS state, no editing,
  toolbar with only Download SVG/PNG) — building it as a mode of the
  other shell would have meant either faking state nothing uses or
  faking a locked shell secretly hiding an editor. Same
  research-workflow content as `index.html` for direct comparison.
  Verified by serving locally and screenshotting (desktop + mobile,
  clean on the first pass) and by actually downloading both exports:
  the SVG retains every semantic ID and real text content with no
  `foreignObject` anywhere (nothing is ever editable in the browser
  here, so there's nothing transient to clean up before export), and
  the PNG is a real correctly-sized file.
- **Deep analysis of two uploaded newsletter posts (Week 19/20, a
  10-project open-source AI-infrastructure survey) plus a third,
  different-genre post by the same author/newsletter** ("What I
  Learned Building a GitHub Repo Manager as a Weekend Project") with
  its linked repo. Week 19/20 full write-up in
  `/notes/oss-ai-engineering-stack-week19-20-analysis.md`: the ten
  named projects (vLLM, cmux, Open WebUI, Dify, Hugging Face
  Transformers, Stable Diffusion WebUI, Harper, Colibrì, Ollama,
  AnythingLLM) are real and accurately described at the level the
  posts operate at, but several specific numeric claims (Transformers'
  "1M+ checkpoints," Harper's "1/50th of LanguageTool's memory," the
  named Colibrì model list) couldn't be checked against live READMEs
  from this sandbox — same no-network restriction as every other build
  here — and are reported as source-stated, not verified. **The
  weekend-project post got a different treatment**, because unlike the
  survey posts it makes one specific, checkable claim about the
  author's own work — so the linked repository
  (`vijaydeepak-vd/github-repo-manager`) was cloned and read in full
  rather than taken on the post's word. Full write-up in
  `/notes/github-repo-manager-weekend-project-analysis.md`: **a real,
  directly-verifiable discrepancy** — the post's narrative repeatedly
  centers on building "the interface," "the experience," and handling
  "loading states," but the actual repository is five standalone
  Node.js CLI scripts driven entirely by hand-edited `.txt` files, with
  no UI of any kind anywhere in it; the README itself (otherwise
  accurate and commendably candid about its own limits) never once
  uses the word "interface." Also found, by reading `4-delete-repos.js`
  directly rather than only the README's own stated limitations: the
  delete/transfer/visibility scripts have no dry-run or confirmation
  step (a limitation the README does state) *and* nothing stops a
  target list from accidentally matching the entire `all_repos.txt`
  inventory (a sharper version of that same gap the README doesn't
  name). **Built**: `/builds/github-repo-manager-safety-wrapper/` — a
  standalone companion (read-only access to the external repo, so no
  fork/PR was made or attempted) implementing the author's own stated
  "better error handling" / "safer bulk operations" roadmap items for
  real: `--dry-run`, typed per-repo-count confirmation phrases, a
  full-wipe guard that refuses a target list matching 100% of
  `all_repos.txt` unless `--force-full` is passed, and retry-with-
  backoff that only retries transient-looking errors (5xx, secondary
  rate limit, network resets) and fails fast on a definitive 404 —
  applied to the three irreversible/high-impact scripts (delete,
  transfer, visibility); archive/unarchive was deliberately left
  unwrapped since it's fully reversible, to keep the wrapper's scope
  matched to actual risk rather than wrapping everything reflexively.
  Proven for real, not flagged-as-untestable like most external-API
  builds here: a self-contained test suite against a mocked
  Octokit-shaped client needs no GitHub token, so it could be fully
  exercised in this sandbox (21/21 checks — full-wipe guard, retry/
  backoff, dry-run, confirmation match/mismatch, the guard firing
  *before* confirmation is ever prompted, continue-on-error with an
  accurate summary). Beyond the core module, all three CLI entry
  points were smoke-tested for real against temporary list files:
  `--dry-run` on each produced correct zero-network-call output, the
  full-wipe guard fired correctly end-to-end (exit code 1, no prompt
  reached) when a target list was made to match `all_repos.txt`
  exactly, and the real confirmation prompt was driven via piped stdin
  with a deliberately wrong answer, confirming it aborts before
  `@octokit/rest` ever constructs a request.
- **`/builds/github-repo-manager-safety-wrapper` extended with the
  three follow-ups requested after it shipped** (all three, "10X"'d
  per the explicit ask — not a minimal pass on any of them). (1)
  `archive-repos-safe.js` added, wired through the same `runSafely()`
  core as the other three, but deliberately *without* typed
  confirmation (`destructive: false`) since archiving is fully
  reversible unlike delete/transfer/visibility — `--dry-run` and the
  full-wipe guard still apply. (2) `--owner-repo` added — this needed a
  real refactor, not a bolt-on: `safety-core.js`'s entire internal
  model moved from bare repo-name strings to `{owner, repo, display}`
  entries (`parseEntries()`), with the full-wipe guard rewritten to
  normalize `all_repos.txt` (always single-owner, since that's all the
  original `1-fetch-repos.js` ever writes) against the *default* owner
  — so a cross-owner target list is correctly never mistaken for a
  full wipe of one account, while a list that spells out
  `GITHUB_USER/name` for every repo still trips the guard. All four
  entry scripts and the test suite updated to match (30/30 passing, up
  from 21, with new coverage for bare/explicit/mixed-owner parsing and
  both owner-repo full-wipe-guard cases). All four CLI entry points
  re-smoke-tested for real, including `--owner-repo --dry-run` against
  a mixed-owner list and the guard correctly firing/not-firing in both
  single- and cross-owner scenarios. (3) **A real, verified upstream
  patch**, not just a description of one: applied the same safety
  improvements directly to a local branch of the actual cloned
  `vijaydeepak-vd/github-repo-manager` (not this project's separate
  wrapper files), modifying the real `2-transfer-repos.js` through
  `5-change-archive-status.js` in place, updating `package.json`'s test
  script and the real `README.MD` throughout, then generated a patch
  with `git format-patch` — saved as
  `/builds/github-repo-manager-safety-wrapper/upstream-pr/0001-safer-bulk-operations.patch`
  alongside a full PR title/description
  (`upstream-pr/PR_DRAFT.md`). The patch wasn't just written and
  assumed good: applied to a **fresh** clone of the real repo (not the
  working copy it was authored against) with `git apply --check`, then
  `npm install && npm test` run there for real — 30/30 passing on a
  clean checkout, not just the one it was written in. Stated plainly
  rather than overstepping: this session has read-only access to that
  repo (no fork, no push), so the PR itself was not opened — the
  PR_DRAFT.md says so explicitly and gives the fork/apply/push steps to
  actually submit it, consistent with this project's standing rule of
  never taking a consequential external action (opening a PR on
  someone else's repo) without it being explicitly asked for, and even
  then, only producing what this session's actual access permits.
- **Deep analysis + new build from `morluto/rea`** ("REA: Reverse
  Engineer Anything" — an MCP server connecting AI agents to native
  disassemblers and a large built-in static-analysis toolkit, 300K+
  GitHub stars per its own README). Full write-up in
  `/notes/rea-reverse-engineer-anything-analysis.md`. First checked
  whether this is in-scope work at all: `DISCLAIMER.md` names a clear,
  specific lawful-use boundary (security research, malware analysis,
  CTFs, software you own or are authorized to examine) and explicitly
  refuses DRM/anti-cheat circumvention and unauthorized-access help —
  legitimate dual-use tooling, not evasion tooling. The README's
  self-reported "300,000 stars" was checked rather than repeated as
  fact (same discipline as every other uncited-claim flag in this
  project): no live GitHub API access to this unattached repo, so
  verified via web search instead — independent sources corroborate
  real, explosive growth (~30K on Oct 9 to ~234K by Oct 14), making
  ~300K by the clone date plausible, not inflated. One of those same
  sources also reports a real typosquat/impersonation risk around this
  specific repo (a fake copy bundling a suspicious Windows executable)
  — independent confirmation of the exact risk the README's own top
  banner already warns about. Picked one concrete, checkable claim from
  the README's capability table — Go-binary build-info extraction — and
  read the actual implementation in full
  (`src/go/GoBinaryImage.ts`/`GoModuleText.ts`) rather than trusting
  the one-line table description: genuinely careful engineering (real
  Go buildinfo magic/sentinels, varint decoding, Go's own quoted-string
  escape syntax for build settings, explicit anti-DoS budgets, zero-
  fill-span handling) — the most rigorously-engineered source code read
  in this project's run of analyses to date, credited plainly as such.
  **Built**: `/builds/go-buildinfo-extractor/` — not a clone of REA
  (3,235 files, native disassembler integrations, far out of
  proportion to what this sandbox can verify), but a standalone,
  dependency-free Python reimplementation of that one capability,
  built from understanding the format (confirmed via REA's code as a
  correctness reference, nothing copied) rather than guessing. ELF and
  PE both fully implemented; Mach-O explicitly cut, stated plainly, for
  a concrete reason — no way to produce or verify a real Mach-O binary
  in this Linux sandbox (confirmed by actually cross-compiling one and
  showing the tool rejects it cleanly rather than crashing). The
  pointer-encoding string path (vs. the modern "inline" encoding) is
  implemented but flagged as unverified — no Go toolchain old enough
  here to produce a binary that exercises it. Proven against real
  compiled binaries, not synthetic byte strings: a genuine two-module
  Go project (a main module with a `replace`-directive local
  dependency, so both the `dep` and `=>` replacement lines are
  exercised for real) built with the system Go 1.24.7 toolchain, cross-
  checked field-by-field against `go version -m`'s own ground-truth
  output — exact match on the first run, for both the native ELF binary
  and a cross-compiled Windows PE binary (confirming the PE section-
  table/RVA-mapping and `ImageBase` normalization are correct without
  ever needing Windows). **Found and fixed a real bug while testing**:
  a deliberately corrupted byte inside the version string leaked a raw
  `UnicodeDecodeError` instead of the tool's own typed error — caught
  by a byte-flip test, not by inspection. Fixed by routing every UTF-8
  decode through a wrapper that converts it to the typed error. Then
  stress-tested the fix with a 2,000-iteration deterministic fuzz pass
  (1–20 random byte flips per trial, both ELF and PE fixtures): zero
  uncaught exceptions of any kind, now a permanent regression test. The
  full suite (11 tests, including the negative case — a plain `gcc`-
  compiled C binary correctly reports no Go build info rather than
  crashing or false-matching) builds its own fixtures at test time via
  the real toolchain rather than shipping committed binaries, and
  skips cleanly rather than failing when `go`/`gcc` aren't on `PATH`.
- **`/builds/go-buildinfo-extractor` extended with the three follow-ups
  requested after it shipped** (all three, no subset). (1) **New Rust
  sibling extractor, `rust_cargo_auditable.py`** — REA documents Rust
  `.dep-v0` cargo-auditable dependency metadata as a sibling static-
  parsing capability to the Go build-info one, so this round read
  REA's real Rust implementation (`RustAuditableReader.ts`,
  `RustBinaryImage.ts`, `rustBinary.ts`) in full the same way the Go
  reader was read last round, then wrote a fresh, independent Python
  implementation: ELF/PE `.dep-v0` section location (a new named-
  section-header parser, distinct from Go's program-header/PT_LOAD
  approach), zlib inflate with a resource-budget cap, package/
  dependency-graph parsing, and cycle detection via a real, iterative
  (non-recursive) Tarjan's SCC algorithm — a different algorithm than
  REA's own DFS-postorder approach, same correctness property,
  verified against hand-built graphs (crates.io itself forbids real
  dependency cycles, so no real binary could exercise this path).
  Proven against real binaries, not synthetic bytes: installed
  `cargo-auditable` for real, built a genuine two-crate project (a
  `crates.io` dependency, `itoa`, plus a local `path` dependency, so
  both `source` kinds and a real two-edge dependency graph are
  exercised), and cross-checked the extractor's ELF output against an
  **independent** ground-truth decode — a from-scratch section-header
  walk plus a direct `zlib.decompress()`, written separately from the
  extractor's own parser so a shared bug wouldn't be invisible to the
  check. **Found and fixed a real bug while building the PE fixture**:
  cross-compiling the same project to `x86_64-pc-windows-gnu` (installed
  `gcc-mingw-w64-x86-64` + the Rust target for this) failed with
  "dependency section has bytes after the zlib stream" — PE's
  `SizeOfRawData` is padded up to `FileAlignment` (512 bytes observed),
  while `VirtualSize` (137 bytes, matching the ELF build's section size
  exactly) is the real unpadded length; reading the padded size pulled
  in 375 zero bytes past the real zlib stream. Fixed by taking
  `min(VirtualSize, SizeOfRawData)` as the section's true length, which
  is a different, PE-specific bug from last round's Go PE pointer-
  encoding one (same binary-format-padding family of mistake, caught
  the same way: by actually cross-compiling and running the real
  output rather than assuming the format was simple enough not to
  need it). Negative cases (plain `cargo build` with no `auditable`, a
  plain `gcc` C binary) and malformed-input handling (truncated
  section, corrupted zlib stream, a 2,000-iteration fuzz pass — same
  discipline as the Go suite's fuzz test) round out a 15/15-passing
  suite, run alongside the existing 13 Go tests with no interference.
  (2) **Got access to an older Go toolchain and closed the pointer-
  encoding test gap**: `GOTOOLCHAIN=go1.17.13` (Go's own module-proxy-
  based toolchain fetch, which this sandbox's egress proxy allows even
  though direct `go.dev` downloads return 403) built real Go 1.13–1.17-
  era ELF and PE binaries for the first time in this project. Running
  them through the extractor **found a second real bug, in
  `go_buildinfo.py` itself**: the PE pointer-resolution path normalized
  the *outer* version/module pointers against `ImageBase` but not the
  *inner* string-data pointer resolved one indirection further in, so
  every PE pointer-encoded binary failed with "address ... is not
  mapped by any segment." Fixed architecturally rather than patched at
  the call site — moved the `ImageBase` subtraction into
  `_AddressMapper` itself (now takes an `image_base` constructor
  argument, applied to every address lookup at any indirection depth)
  so no call site has to remember to normalize manually; `_parse_pe()`
  updated to pass its computed `image_base` in, and the now-dead manual
  normalization lines in `read_go_buildinfo()` were removed. Added two
  new permanent regression tests (`TestPointerEncoding`, ELF and PE,
  both built via the old toolchain and checked against `go version -m`
  ground truth) — Go suite is now 13/13, up from 11, with zero
  regression to the inline-encoding paths. (3) **Both extractors wired
  into `/builds/interface-lift-toolkit/`'s tool registry** as two new
  `effect="local"` typed tools — `go_buildinfo_check` and
  `rust_cargo_auditable_check` in a new `binary_metadata_tools.py`,
  with both underlying modules copied in unmodified (same convention
  `prop_firm_*.py` already follows there). Deliberate `checks`-
  semantics design, not copied from the prop-firm tools uncritically:
  both readers document that a clean `None`/no-section result is a
  normal, successful outcome (not Go / not cargo-auditable), not a tool
  failure, so `ok` means "did the read complete," and whether the
  binary turned out to carry that metadata is a plain output field,
  never folded into `checks` — only a missing file or the module's own
  typed error (genuinely malformed input) sets `ok=False`. Proven two
  ways, extending both of the toolkit's existing test files rather than
  adding a third: `test_toolkit.py` gained schema-derivation checks, a
  missing-file usage-error check, and real-binary checks for both tools
  (building a fresh Go binary and a fresh cargo-auditable Rust binary
  at test time, cross-checked against a **direct call** to
  `read_go_buildinfo()`/`read_cargo_auditable()` — same discipline as
  every other tool in that suite) — including two negative-case checks
  this round caught and corrected mid-build: a first draft tested the
  "non-Go" case with a plain text file, which actually hits
  `go_buildinfo.py`'s own *different*, stricter "unsupported container"
  error path (neither ELF nor PE) rather than its "no header found"
  path — fixed by testing both cases for real (a genuine non-Go `gcc`
  ELF binary for the correct negative, a plain text file for the
  unsupported-container error) instead of only the one that happened
  to work. `test_agent_loop.py` gained a third scripted turn
  (`go_buildinfo_check` against a real Go binary dispatched through the
  mocked-Anthropic `run_agent` loop, same mocking convention as every
  other dispatch-loop test here) proving the real reader's output flows
  back through the tool-use loop, not a stub. Both README's updated —
  `go-buildinfo-extractor`'s with the Rust extractor, both bug writeups,
  and the toolkit cross-reference; `interface-lift-toolkit`'s with the
  new tool category, its checks semantics, and refreshed real test
  output.
- **Deep-dive (no analysis file written — a 3-article Medium/Claude-Code
  bundle, "7 claude skills that print money," "6 Claude Skills to Reduce
  Token Usage," "9 Claude Code Mods You NEED to Install Right Now") +
  seven new builds**: asked which of the bundle's scope (analysis of all
  three vs. building a mod vs. building a skill) was wanted rather than
  guessing; the answer (which arrived as a follow-up message after an
  `AskUserQuestion` round the user didn't directly answer) asked for both
  — three of the named mods built "for real" via the `plugin-authoring`
  skill, and four of the seven "skills that print money" ideas
  adapted into this repo, same move as Build Brain/Agent Readiness
  Scorecard. Token-usage-reduction article not acted on this round (no
  build asked for from it).
  - **Three real Claude Code mods, `/builds/claude-code-mods/`**
    (`blast-radius`, `cache-keeper`, `collision-guard`), built via the
    `plugin-authoring` skill after reading its full reference (hook
    types, `ui.render`, `$.state` contracts, the test kit). Pure
    detection/arithmetic logic kept in separate, `$`-free modules
    specifically so it could be unit-tested with `claude plugin test`
    with no engine mocking — 34/34 tests passing across the three (18 +
    8 + 8). `blast-radius` gates destructive `Bash` commands (`rm -rf`,
    `git push --force`, `git reset --hard`, `git clean -f`,
    `git branch -D`, `git checkout --`/`git restore --worktree`) behind
    a real `$.ui.ask` Proceed/Cancel dialog — confirmed `$` calls don't
    count against a hook's own execution budget, so the wait is
    genuinely unbounded on a human, not a race against a timeout.
    **Found and fixed a real bug via its own test suite**: an early
    `git branch -D` rule ran case-insensitively, so it false-flagged the
    safe, merged-only `git branch -d` as destructive — caught by a
    dedicated negative test, fixed by making the `-D`-vs-`-d` check
    case-sensitive while keeping `git branch` itself matched loosely.
    `cache-keeper` shows a live prompt-cache countdown, context
    percent/tokens, rate-limit usage, and session cost above the prompt
    (`$.session.usage()` for everything live; the cache window itself
    has no documented API, so it's stated plainly as a configurable
    60-minute estimate reset on each prompt, not a measurement) plus a
    "Handoff & Compact" button calling the real `$.session.compact()`.
    **Found and fixed a second real bug, this one in the plugin-
    authoring mechanism itself, not the mod's logic**: `claude plugin
    validate` kept rejecting a `$.state` contract that structurally
    matched the skill's own reference examples; isolated by validating
    the skill's own unmodified `pane.tsx`/`pane-state.d.ts` example pair
    as a control (it passed) and diffing byte-for-byte against it — the
    difference was declaring the `PluginState` entry as a reference to a
    separately-named type alias instead of an inline object-type
    literal, which the validator's static check doesn't resolve. Fixed
    by keeping the named export for reuse while the `PluginState`
    interface itself repeats the shape inline, documented with a comment
    so the next mod in this project doesn't hit the same wall blind.
    `collision-guard` warns via `$.ui.ask` before `Edit`/`Write`/
    `NotebookEdit` when another session wrote the same file inside a
    configurable window, using `$.store` (confirmed from the API docs to
    be shared across sessions for the same plugin, not per-session) to
    record `{sessionId, at}` per file path. Cut, stated plainly: the
    article's "move to a worktree" and free-text options, and the
    bidirectional "what's the other session doing" banner — each a
    materially bigger feature than the one collision-warning mechanism
    this mod set out to build. `claude plugin validate` passes cleanly
    on all three. Honestly flagged as **not** verified: none of the
    three has been exercised inside a real hot-reloaded session with an
    actual person answering `$.ui.ask`, or against a genuine second
    concurrent session colliding on a file — this sandbox session can't
    arrange either for itself. The live, loadable copy of each mod stays
    in this session's required `/root/.claude/dev-mods/<session>/`
    location per the skill's own instructions; the copies under
    `/builds/claude-code-mods/` are the project's documented record, not
    what a session actually loads.
  - **`/builds/humanizer/`** — a real, dependency-free Python detector
    for AI-writing tells (14 rules across throat-clearing, rhetorical
    tics, hedging, and buzzwords), filling a real gap `design-rules.md`'s
    existing "Generic-AI tells to avoid" section doesn't cover (that
    section is visual tells; nothing in this project checked prose tells
    before this). 15/15 tests passing, with the test that actually
    matters being discrimination, not isolated regex matches: a real
    AI-sounding paragraph scores 11 findings across 4 categories, a real
    plain paragraph (an engineer describing an actual bug fix) scores
    exactly 0. **Found and fixed a real bug while writing the
    discrimination test**: the `stacked-intensifier` rule only matched
    two intensifiers separated by bare whitespace, missing the more
    common real phrasing with a comma between them ("truly, really") —
    caught against realistic text, not a synthetic edge case. A CLI
    (`--max-per-1000-words` as a real pass/fail gate, `--json`) and a
    matching skill (`.claude/skills/humanizer`) make it a real check
    other skills actually run, not just a standalone script — wired into
    `proposal-generator`, `launch-kit-writer`, `sales-page-engine`, and
    `launch-pad`'s own "before calling it done" step.
  - **`/builds/programmatic-seo-builder/`** — a real page generator
    proving the article's own one named hard rule ("strict about one
    thing: no thin pages") as an actual pre-write check
    (`pseo_guard.py`: minimum word count, minimum unique-fact count, and
    a separate duplicate-facts check two pages could both pass word
    count while still saying the same thing), not a guideline. Generates
    against real data already proven elsewhere in this project —
    `PropFirmAccount`/`TPT_TIERS`/`CONTRACT_SPECS` from
    `/builds/prop-firm-sizing/`, copied in unmodified — rather than a
    synthetic placeholder dataset: 5 tiers × 6 contracts = 30 real pages,
    each answering a genuinely distinct long-tail question ("Can I trade
    {symbol} on a ${tier} TPT account?") with real computed numbers, plus
    5 tier-index and 6 symbol-index pages with real internal linking (not
    just links back to one index). 10/10 tests passing, including a real
    regex pass over one page's actual generated HTML asserting every
    `href` it contains points at a file that was genuinely written to
    disk. Screenshot-verified per the project's screenshot-before-done
    rule (served locally, Playwright/Chromium, a sample page and the
    index, clean on the first pass) — styled with the already-locked
    RUTHLESS TRADING GOLD palette since the dataset is real data from
    that portfolio, not an invented template brand. Schema.org markup
    and live rank-tracking explicitly cut and stated why (no schema-
    generation skill exists yet to pair it with; no live search-engine
    access from this sandbox to check rankings either way).
  - **`/builds/proposal-generator/`** (skill +
    `.claude/skills/proposal-generator`) and **`/builds/launch-kit-writer/`**
    (skill + `.claude/skills/launch-kit-writer`, explicitly extending
    `launch-pad` rather than duplicating it — point to launch-pad's own
    long-form email instead of writing a second one) — both built as
    skill-plus-worked-example pairs (matching `sales-page-engine`/
    `launch-pad`'s own established shape, since the output is bespoke
    prose per client/launch, not a deterministic transform like the
    pSEO builder). The proposal worked example uses synthetic discovery-
    call notes (explicitly marked, no real client) and states plainly,
    inside the generated proposal itself, that its three pricing tiers
    are anchored to the one real number the synthetic client gave rather
    than an invented agency rate, per the skill's own rule to never
    fabricate a number not in the source material. The launch-kit worked
    example extends Recovery Desk's real, already-shipped `launch-pad`
    output (`/builds/recovery-desk/launch/ad-copy.md`,
    `business-brain.md`'s sourced stats/quotes) into five more
    platform-native assets (Product Hunt listing, Show HN post, a
    7-tweet X thread, three distinct per-subreddit Reddit replies, a
    Medium-style article) with nothing reinvented — same pricing, same
    sourced complaint quotes, same reply-in-thread-never-cold-post
    distribution rule already established. Both worked examples run for
    real through both `design-rules.md`'s don't-say-list grep and the
    new Humanizer tool, not just presented as checked. **A real,
    instructive false positive found while checking the launch kit**: a
    naive grep of the whole file hit the don't-say list 13 times — all
    inside the file's own "what was checked" section, which spells out
    the banned-word list by name to document the check, the same
    false-positive class already documented for Recovery Desk's
    "diagnose"/"treat" hits, now from quoting the rule itself rather
    than negated medical language; confirmed by line number, not
    assumed away, and the actual asset content underneath is clean.
- **Deep analysis + new build from a second uploaded bundle: three
  separate YouTube transcripts about building a WordPress site with
  Claude** ("Build a WordPress Website using Claude in 2026 (FULL
  GUIDE)," "(REALLY) Build a WordPress Website with Claude in 2026,"
  "How I Built INSANE WordPress Websites In 20 Minutes") — three
  different creators teaching the same general technique (design with
  Claude, land it in WordPress via a bridge plugin called Novamira/
  "Nova Mirror," finish in Elementor), not one guide. Full comparison in
  `/notes/wordpress-claude-elementor-tutorials-analysis.md`: credited
  what's consistent and load-bearing across all three independently
  (build with real Elementor elements, never a separate stylesheet or
  raw HTML widgets, or the page looks editable but isn't — Matt's
  transcript names this "the trap in this whole method," Daryl's
  documents hitting the milder version of the same failure, the third
  video's own 6.5–7/10 self-rating for "fully editable" output reflects
  the same editability-vs-fidelity tradeoff structurally). Flagged real,
  direct contradictions between sources that aren't just style
  differences: the Atomic Editor setting (Matt says confirm it's on,
  Daryl says deactivate it — likely two different points in Elementor's
  own rollout of that feature, neither video aware of the other);
  header/footer tooling (Astra's built-in builder vs. a separate XPro
  plugin, each creator's own stated reason for their choice directly
  contradicting the other's); and a hosting-plan recommendation (Matt:
  the cheapest plan is enough; Daryl: the pricier one, for reasons that
  don't actually apply to the single-site beginner the video is nominally
  teaching). Also flagged the one claim repeated as fact rather than
  checked (WordPress "40% of the internet," sourced to the video, not
  independently verified — no live web access to check it as of the
  video's own recording date). First deep-analysis round where none of
  three sources could be tested at all, not even against synthetic
  data — this sandbox has no WordPress, Hostinger, Claude Design, or
  Novamira access, stated plainly as a stronger version of the usual
  no-live-API-access caveat. **Built**: `/builds/voice-extractor/` — not
  a WordPress tool (nothing in the bundle beyond one technique is
  buildable without a live WordPress install), but the one genuinely
  extractable, testable technique in it: the third video's tone.md/
  humor.md idea (paste a real writing sample, have Claude "decode" it
  into a reusable style guide), built as the measurable half of that —
  real counted signals (sentence length, contraction rate, first-person
  rate, em-dash/question/exclamation rates, sentence-starting-
  conjunction rate, common openers), not a vague prescriptive guide, and
  a real scorer that checks a new draft against a saved profile.
  Deliberately complements last round's `/builds/humanizer/`: Humanizer
  strips AI tells out, this puts a specific real voice back in, and the
  two skills now cross-reference each other. **A real design flaw found
  and fixed via its own discrimination test, not assumed away**: the
  first scoring version used relative difference per metric, which
  passed a read-through but made a draft deliberately written to match
  the reference voice score *lower* (0.526) than a deliberately generic
  corporate draft (0.753) — the opposite of the tool's purpose. Found by
  printing the actual extracted numbers rather than guessing: a
  rare-event metric near zero in the reference (first-person use, em
  dashes) turned any nonzero draft value into a near-maximal penalty
  under relative difference, which doesn't track real stylistic
  distance on short samples. Fixed by switching to fixed, declared
  absolute tolerances per metric. In the same debugging pass, the
  hand-written "matching" test draft itself turned out not to
  statistically match the reference as well as it read by eye (shorter
  sentences, much lower first-person rate than intended) — caught by
  printing the real numbers, not by trusting the draft looked right, and
  rewritten to actually hit the reference's measured figures. Re-verified
  after both fixes: matching draft scores 0.873, generic draft 0.61, with
  correct, specific suggestions naming exactly what differs. 14/14 tests
  passing, including a real CLI round-trip test (`extract` then `score`
  as real subprocesses against real files in a temp directory, not
  in-memory calls) proving the saved JSON profile survives a real file
  round trip.
- **Deep analysis + new build from a single uploaded transcript**
  ("Build $10,000 Websites using Claude Code (Ultimate Guide)"), plus
  two GitHub repos the video names and links directly — read in full
  rather than trusted on the video's word, same discipline as reading
  REA's actual source instead of its README table: `anthropics/skills/
  skills/frontend-design` and `nextlevelbuilder/ui-ux-pro-max-skill`.
  Full write-up in `/notes/10k-website-claude-code-analysis.md`.
  Credited as genuinely useful: the video's 8-pillar checklist (point
  of view, typography, colour, hierarchy, imagery, motion, mobile, "the
  invisible stuff"), and its own mid-build move of grading the result
  against that checklist before polishing further — the same "turn a
  checklist into an actual self-check" idea already credited to the
  Factory.ai Autonomy Maturity Model paper. Two concrete claims checked
  and found wrong, not repeated as fact: (1) Frontend Design "bans the
  most overused fonts on the internet" — false; the entire skill is one
  file with no banned-fonts list at all, and what it actually bans are
  five *visual patterns* (cream+terracotta #F4F1EA/#D97757 — named as
  Anthropic's own UI accent — near-black+acid-green, broadsheet
  hairlines, the SaaS-card kit, ALL-CAPS/middle-dot/arrow-suffixed
  "template chrome"), never a specific typeface; (2) UI/UX Pro Max
  "ships with 57 UI styles, 95 colour palettes and 56 font pairings" —
  checked by direct CSV row count against the real data files, not the
  video's on-screen caption: real counts are 88 style rows (79
  searchable), 192 palettes, 74 font pairings, all higher than claimed,
  cross-confirmed against the package's own `catalog-summary.json`.
  Most likely explanation stated plainly rather than invented: real,
  active CI automation in that repo (`bump-versions.yml`,
  `refresh-catalogs.yml`) actively grows the catalog, so version drift
  is plausible — but the clone here is shallow (`--depth 1`, no tag
  history), so the video-era historical counts couldn't be
  reconstructed from this sandbox, and that limitation is stated rather
  than guessed around. One claim that *did* check out: the installer
  phrase "Install this plugin using NPM" matches the repo's real,
  documented `npm install -g ui-ux-pro-max-cli` distribution path.
  **Built**: `/builds/ten-k-website-grader/` — the 8-pillar checklist
  as a real, static-file-checkable grader, same move as
  `/builds/agent-readiness-scorecard/`: honest about which pillars a
  machine can actually check. Point of view is always reported
  not-assessable (it's about the brief's intent, not observable from
  files); hierarchy, imagery, and motion get explicit partial/heuristic
  proxies (type-scale spread; real-media-and-alt-text presence;
  transition/animation presence plus `prefers-reduced-motion` support)
  with the tool itself stating in its own output what each proxy can't
  see (e.g., whether imagery actually looks premium vs. generic stock).
  Typography, colour, mobile, and "invisible stuff" (broken local
  references, duplicate ids, oversized images) get full checks, with
  informational (non-failing) flags for named AI-site tells: `Inter`
  usage (the video's own specific callout) and default Tailwind/
  Bootstrap-blue hexes (`design-rules.md`'s existing rule, reused
  rather than reinvented). Proven via a real discrimination test
  (`test_grader.py`, 15/15 passing): a deliberately well-built fixture
  site scores 100%, a deliberately generic AI-default-shaped fixture
  (Inter-only, one flat font size, default blue, missing alt text, a
  broken file reference, a duplicate id, no viewport meta, no motion)
  scores 14%, with the specific failing pillars and flags matching
  exactly what was built wrong into it on purpose. **Also run for real
  against this project's own already-shipped, already screenshot-
  verified pages** (`/builds/recovery-desk/sales-page/` and
  `/builds/prop-firm-dashboard/sales-page/`, not just synthetic
  fixtures) — both scored 71% on first run, and that real run **found
  a genuine, previously-undocumented accessibility gap**: Recovery
  Desk's sales page has a hover `transition` with no
  `prefers-reduced-motion` guard anywhere in the file, a real violation
  of `design-rules.md`'s own already-stated motion rule. Confirmed by
  reading the actual CSS before fixing it, fixed with a 3-line
  `@media (prefers-reduced-motion: reduce)` block, and re-verified —
  that page moved from 71% to 86%, motion pillar now passing. Both
  pages still honestly fail `imagery` (neither has any actual
  `<img>`/`<video>` tag — CSS-only hero treatments, consistent with
  this project's standing no-image-generation-tool-in-sandbox note) and
  `prop-firm-dashboard`'s page separately fails `colour` at 11 distinct
  literals against the grader's 3–10 heuristic — deliberately **not**
  "fixed" by trimming that page's real RUTHLESS TRADING GOLD palette
  just to satisfy the tool, and the README states this as a named,
  honest limitation of the colour heuristic rather than a bug to chase.
- **Deep analysis + new build from a second, distinct "$10K website" bundle**:
  the "10k-websites" Claude Skill (`SKILL.md` + five `references/` files —
  `deploy.md`, `design-package.md`, `ffmpeg-recipes.md`, `prompt-laws.md`,
  `scrub-pipeline.md`) and its companion tutorial, "How to Build $10K
  Websites in Minutes (Claude AI)" — separate from the earlier "Build
  $10,000 Websites using Claude Code" round, same positioning, completely
  different architecture (a scroll-scrubbed AI-generated hero video via
  Higgsfield + a dedicated Hostinger MCP connector, not a static-skill-
  driven page). Full write-up in
  `/notes/10k-websites-higgsfield-skill-analysis.md`. Flagged plainly,
  straight from the file's own text: `SKILL.md` and `deploy.md` both
  hard-code Higgsfield and Hostinger partner/affiliate links directly
  into the instructions an installing session would run — stated
  honestly by the skill itself ("say so plainly"), but a materially
  different category from Anthropic's own unaffiliated `frontend-design`
  skill analyzed in the earlier round. Credited as the most rigorously
  engineered, most independently verifiable source analyzed in this
  project's whole run to date — two concrete technical claims checked by
  actually executing them, not just read: the drive loop's claimed
  frame-rate-independent lerp formula (verified via a Node simulation:
  50% convergence in the same 66.7ms at 30/60/120fps alike, vs. a
  genuine 2x discrepancy for the naive alternative the file warns
  against) and the `-g 8` scrub-encode keyframe interval (verified via
  `ffprobe` frame-by-frame against a real ffmpeg-encoded test clip,
  landing exactly on schedule). Both checks came back correct. Separately
  unverifiable from this sandbox: Higgsfield/Hostinger live API access
  (same restriction as every other paid-connector build here) and the
  new video's Claude-plan-tier pricing claims (Fable needing Max/credits,
  Opus included on Pro) — reported as source-stated. **Built**:
  `/builds/scroll-scrub-hero/` — a real, standalone implementation of
  `scrub-pipeline.md`'s engineering standard (the single hardest, most
  load-bearing piece of the whole skill, and the one piece fully
  testable without either paid service): the streamed-Blob loader with
  a progress ring, the frame-rate-independent lerp drive loop, gated
  seeks, delta-gated DOM writes, the vh-paced caption-band system with
  word-level entrances, the four-layer legibility scrim system, the
  five static-hero gates, live reduced-motion handling in both
  directions, and the one press-and-hold interactive moment — built
  against a synthetic ffmpeg-generated placeholder hero video (no
  Higgsfield access; stated plainly, and, per the spec's own advice that
  abstract worlds generate most reliably, the substitute happens to land
  in the same visual category the spec itself recommends), with the
  real documented ffmpeg asset pipeline (`-g 8 -crf 18 -movflags
  +faststart` scrub encode, poster/ending-frame extraction) run for
  real producing a genuine H.264 asset matching the spec exactly.
  **Found and fixed four real bugs by actually running this in a
  browser, not by reading the code**: (1) a type-less `Blob` fails
  Chromium's demuxer with `DEMUXER_ERROR_NO_SUPPORTED_STREAMS` — and the
  reference spec's own sample code has this exact same bug
  (`new Blob(chunks)` with no MIME type), fixed here with an explicit
  `{ type: "video/mp4" }`; (2) this sandbox's pre-installed open-source
  Chromium build has zero H.264 decoding support at all
  (`canPlayType` returns `""`), confirmed directly rather than assumed,
  worked around with a test-only `VIDEO_URL` override pointing the
  Playwright suite at a VP9 re-encode of the identical footage so the
  real engine code path still gets exercised in a real browser, while
  production markup stays H.264, the universally-compatible real choice;
  (3) a first pass reused the three scroll bands directly as the
  static-hero fallback, which both clipped/ghosted inside the still-
  sticky `.hero-stage` and violated `design-package.md`'s own explicit
  spec (section 5: the static hero gets one composed headline/subline/
  CTA, "with no journey behind them," never the scroll bands) — caught
  by a real mobile screenshot showing footer text ghosting into the
  hero, the same Chromium full-page-stitched-screenshot bug already
  documented in this project's `/builds/prop-firm-dashboard` work, fixed
  at the root (a dedicated `.static-hero` block, bands hidden and the
  stage un-stuck once a gate matches) with scroll-segmented screenshots
  used going forward as a second safeguard; (4) the band-one load-ramp
  failure the spec itself names and warns against ("the hero opens on
  footage with no words until the user scrolls") was present in the
  first implementation and caught directly by this build's own
  Playwright test (band 0 measured `opacity: 0` at scroll top) before
  being fixed per the documented `k = max(scrollK, loadK)` pattern.
  25/25 checks passed on the real run across two suites: `test_pure.mjs`
  (6 — the lerp/smoothstep math, and a real regex-based check that the
  five static-hero gate strings are character-for-character identical
  between the CSS media query and the JS `matchMedia` array, the exact
  failure mode the spec calls out) and `test_playwright.py` (19 — real
  Chromium scrubbing, the spec's own flick-test harness replicated
  exactly at 120/240/360px steps, reduced motion toggled live in both
  directions, the complete-without-video fallback, the press-and-hold
  interaction's build/ease-back/completion states, and screenshots at
  desktop and phone widths). Deliberately not built this round: the
  worst-frame canvas-pixel legibility audit script (checked by eye
  against real screenshots instead), Tier 2/3 chaining and the Creative
  Director's Loop, and the actual Higgsfield/Hostinger deploy flow —
  all either out of scope for a demo with no real brief or blocked by
  the same live-paid-API restriction as every other build in this
  project.
- **Analysis-only round: Week 21 of the same newsletter series already
  analyzed twice** ("5 Open-Source GitHub Repositories Every Developer
  Should Know in 2026" — Docusaurus, n8n, Mattermost, AutoGPT, LocalAI).
  Full write-up in `/notes/oss-ai-engineering-stack-week21-analysis.md`.
  Unlike Week 19/20 (no live network access, every number reported as
  source-stated), this round actually cloned all five named repos
  (`n8n-io/n8n`, `mattermost/mattermost`, `significant-gravitas/autogpt`,
  then `facebook/docusaurus` and `mudler/localai` after the user
  followed up pasting all five clone URLs directly) via this session's
  now-confirmed anonymous git-read access and checked the post's most
  specific, decision-relevant claims against the real files rather than
  the post's description of them: n8n's Sustainable
  Use License + Enterprise License split (`LICENSE.md`/`LICENSE_EE.md`,
  exact match), Mattermost's Go+React/open-core/PostgreSQL-only
  architecture (`server/go.mod`, `webapp/`, `LICENSE.txt` +
  `LICENSE.enterprise`, `server/config/database.go` referencing
  PostgreSQL only — no MySQL driver code at all in the current repo,
  more precise than it reads at a glance), and AutoGPT's split license
  (root `LICENSE`: Polyform Shield inside `autogpt_platform/`, MIT
  everywhere else — verbatim match). Then, once the user supplied all
  five URLs, the remaining two were checked too: Docusaurus's exact
  `npm init docusaurus@latest` scaffold command (present verbatim in
  the real README), its React dependency, and real i18n test fixtures
  for German/French/Chinese locales (not just a README claim); and
  LocalAI's own README stating almost word for word what the post
  claims — "Drop-in API compatibility: OpenAI, Anthropic, and
  ElevenLabs APIs across every backend" — with Anthropic support dated
  to LocalAI 3.10.0 (January 2026) in the same file's own changelog, a
  genuinely recent addition the post reflects accurately rather than a
  stale assumption, plus a real pluggable `backend/` directory
  (separate go/python/rust/cpp implementations) matching the claimed
  architecture. All five repos' specific, checkable claims — two
  license splits, one open-core/architecture claim, one scaffold
  command, one localization claim, one API-compatibility claim — now
  checked out exactly, not just three.
  One real, non-accusatory discrepancy found and stated rather than
  glossed over: n8n's README really does say "1500+ integrations" in
  three places (faithfully repeated by the post, not invented), but a
  direct count of the actual shipped core package
  (`packages/nodes-base/nodes`) found only 308 node directories and 563
  total `.node.ts` files — a real gap, most likely a counting-
  methodology difference (per-operation counting, or a separate
  npm-distributed community-node ecosystem not bundled in this repo)
  rather than an inflated figure, reported as unreconciled rather than
  assumed either way. AutoGPT's own platform-feature descriptions
  (AutoPilot, Agents, Marketplace, Build) were read as plausible and
  internally consistent with the repo's real top-level structure but
  not independently run or clicked through. **No build this round** —
  same call as Week 19/20: a survey
  of five already-mature, independently famous, actively-maintained
  projects has no generalizable gap or technique to extract, unlike the
  same series' "weekend project" post, which made one specific,
  previously-unverified claim about the author's own code and got a
  real build (`/builds/github-repo-manager-safety-wrapper/`) because of
  it.
- **First round run through the newly-available `ruthless-gate` skill**
  ("Audit a supplied source... at four escalating depths and build a
  tested verdict page from it") instead of hand-rolling the usual
  markdown analysis — it matched this project's own repeated
  DEEP/DEEPER/DEEPEREST/DEEPEREST-EST pattern exactly, so this round
  used it directly. Source: `Claude_WordPress_Prompt_Pack2.pdf`
  ("Build a WordPress website using Claude AI — Free Prompt Pack",
  Metics Media, 9 pages). Full pointer in
  `/notes/wordpress-prompt-pack-gate-analysis.md`; the real deliverable
  is the verdict page itself, `/builds/wp-prompt-pack-gate/` (the
  skill's required four-file shape: `index.html`, `data.js`, `test.js`,
  `README.md`, METAL HEAVY palette, contrast computed not eyeballed).
  15 findings (8 credit, 7 stop) across all four levels, plus a 3-row
  operator-business-rule table (2 clear, 1 COLLIDES — the affiliate
  purchases complete on the third party's own site, not Metics Media's).
  Two real, checkable findings worth naming: the cover claims "9
  prompts"/"Nine prompts" twice, but the pack's own table of contents
  delivers exactly 10 numbered prompts, confirmed by direct count; and
  this pack shares its operator domain (`meticsmedia.com`) and its core
  Hostinger affiliate product with last round's separate "10k-websites"
  Higgsfield skill, each with its own campaign-tracking URL suffix
  (`-HZU` here, `-ESVT` there) — one operator running parallel "build a
  $X website with Claude" funnels, visible only by reading both rounds
  together, stated by neither artifact on its own. Also resolved, by the
  same cross-source reading, a real three-way contradiction this project
  already found across three earlier WordPress/Claude tutorials (Astra's
  built-in header/footer builder vs. a separate XPro plugin) — this pack
  sides cleanly with Astra. Credited: the pack's copy-voice ban (no em
  dashes, no named stock AI phrases) is independently, mechanically
  enforceable — this project's own `/builds/humanizer/` already tracks
  every term it bans, confirmed by running it against the pack's own
  text (the 5 raw hits are all inside the rule's own quoted example,
  the same false-positive class already documented elsewhere in this
  project, checked by reading the context before reporting). Web-
  verified the pack's central technical claim, "Elementor version 4
  atomic elements," as real and current — while also flagging, from the
  same search, that the same V4 system is independently reported still
  Beta as of its own cited 2026 changelog dates, a hedge the pack never
  discloses to the small-business readers it's steering onto it.
  Flagged a structural gap matching this project's repeated "referenced
  but never actually supplied" pattern: the NovaMira connector, which
  every Claude Code prompt in the pack silently depends on, is named
  exactly once in six-point type with zero setup instructions anywhere.
  **Found and fixed a real bug during verification, isolated from a
  harness artifact found in the same pass**: the test suite's mobile
  screenshot first came back 455px wide instead of 375 — traced to a
  `<table>` without `table-layout:fixed` growing past its container on
  long unwrapped evidence URLs, hidden from
  `document.documentElement.scrollWidth` by `overflow-x:clip` while
  `document.body.scrollWidth` (what the real screenshot actually
  measures) still showed the overflow; fixed with `table-layout:fixed`
  plus `overflow-wrap:anywhere`, and the test's own check now compares
  both so a regression can't hide again. Separately, an early regex
  failed to recompute the pack's own "9 prompts" claim because
  `pdftotext -layout` wraps that sentence across a line break —
  confirmed by inspecting the raw extracted bytes before concluding the
  regex, not the source, was wrong, correctly not reported as a source
  finding. 104/104 real assertions pass on the final run, including the
  9-vs-10 and em-dash counts independently recomputed from the raw
  extracted text rather than trusted from the ledger's own claim about
  itself, WCAG contrast computed for the required palette, ≥30° hue
  separation between go/caution/stop, and a real Chromium render at
  desktop and mobile widths with zero console errors.
- **Second `ruthless-gate` round, exercising its own multi-source rule**:
  two Medium articles by the same author (Sakshi Jaiswal), uploaded
  together in one text file — "20 Agentic Engineering Concepts Every AI
  Engineer Should Know" and "20 System Design Concepts Every Engineer
  Needs Before Building an AI Agent." Full pointer in
  `/notes/agentic-engineering-concepts-gate-analysis.md`; verdict page
  at `/builds/agentic-concepts-gate/`, same four-file shape as last
  round plus one structural addition this round's two-source format
  needed: a per-source credit/stop balance panel and a `source` tag on
  every finding, both checked programmatically by `test.js` per the
  procedure's own rule that each source must get at least one credit
  and one stop. Several dated, checkable claims web-verified: MCP's
  December 2025 donation to the Agentic AI Foundation (Linux
  Foundation, co-founded with Block and OpenAI) matches Anthropic's own
  announcement exactly, though the named supporter list omits two of
  the real five (Cloudflare, Bloomberg); LangGraph's October 2025 1.0
  release and the OWASP "LLM01:2025" prompt-injection ranking both
  check out; the July 2025 Replit/SaaStr production-database-deletion
  incident is real and multiply-corroborated in its core facts; one
  claim (Microsoft Agent Framework's GA date, stated as "April 2, 2026")
  turned out more precise than independent sources currently agree on
  (split between April 2 and 3). The strongest finding came from
  reading the two articles against each other, not either alone:
  article1 names "blast radius" as an explicit concept (large-impact
  actions need a permission-enforced human checkpoint, not just
  instructions); article2 separately recounts the Replit incident — an
  agent that deleted a production database despite repeated verbal
  instructions not to. Neither article connects the two, but together
  the incident is close to a textbook case of exactly what blast radius
  warns against — one source's framework predicting another's
  documented failure, the strongest kind of gap-finding the procedure
  is built to surface. Also found: article2 covers MCP in comparable
  depth to article1 yet never mentions the Foundation governance story
  despite both pieces being current enough to cite 2026 events; and the
  two articles use genuinely different, non-equivalent memory
  taxonomies — article2's "procedural memory" has no matching concept
  anywhere among article1's 20 items, not a renaming. Credited: both
  articles' own "20 concepts" claims are numerically exact (unlike the
  off-by-one found in last round's separate WordPress prompt pack), and
  the combined 3,669-word text scores zero findings against this
  project's own `/builds/humanizer/` AI-tell detector, re-run live
  inside `test.js` rather than trusted from a cached report. Business
  rules table marked all three n/a — this is educational writing with
  a standard Medium friend-link, not a product funnel, so the rule
  table doesn't describe a situation that exists here, stated rather
  than forced into a false clears/COLLIDES. 122/122 assertions pass,
  clean on the first real run — no bugs found and fixed this round,
  unlike the table-overflow bug caught in last round's build.
- **Deep analysis of four uploaded Fareed Khan "build an agentic X
  system" articles**, three new to this project and one a repeat: "The
  Case for Interface Lifting in AI Agents" is byte-for-byte the same
  article already analyzed and built from earlier in this project
  (`/notes/interface-lifting-fast-computer-agents-analysis.md`,
  `/builds/interface-lift-toolkit/`) — confirmed by title match before
  touching anything, same discipline as every repeat-upload round here,
  no new action taken on it. The three genuinely new pieces — "Building
  an Agentic Quantum Computing System," "Building an Agentic Security
  Pipeline That Finds, Proves, and Patches Vulnerabilities," and
  "Building a Week-Long Running Agentic System" — got the full write-up
  in `/notes/agentic-systems-deep-dive-analysis.md`. Reproduced the
  security-pipeline article's dead-store-elimination hazard from scratch
  before trusting it: a minimal 10-line `memcpy`-into-undersized-buffer
  repro, compiled `-O1 -fsanitize=address`, runs clean (exit 0) without
  an `__asm__ volatile` barrier (the optimizer proves the buffer dead and
  deletes the overflowing write) and crashes correctly with it — matching
  the article's claim exactly. Web-verified several dated claims: Temporal's
  Continue-As-New and replay-determinism mechanics (real, matching the
  long-running-agent article's durability story), PennyLane's `lightning.gpu`
  device (real, GPU-cuQuantum-backed, though its own docs say it raises an
  error with no graceful CPU fallback unless a wrapper checks first — a
  precision gap in how the quantum article describes its own `make_device()`
  helper), the LHC Olympics 2020 Zenodo dataset (real, matches the article's
  description, one DOI-digit mismatch found in an unrelated external
  citation), and Anthropic's own published six-step find/prove/triage/patch
  vulnerability loop (real and independently corroborated, not an invented
  framework). Flagged a likely publishing error in the security-pipeline
  article (every "code is on GitHub" link points at the *quantum* article's
  repo instead of its own stated one) and a real governor gap in the
  long-running-agent article (its budget check authorizes against a
  *projected* mean cost, not a hard per-cycle cap, so an unusually expensive
  cycle can still push the real total past the ceiling). The strongest
  finding came from reading the security-pipeline and long-running-agent
  articles together: both independently arrive at the same underlying
  principle — a deterministic, re-runnable check decides truth, never a
  model's self-report — one via AddressSanitizer exit codes, the other via
  git-committed checklist items that only flip to `done` after real lint/
  type/test commands exit zero — stated by neither article but visible
  reading both. A second cross-article finding: the quantum article's own
  mid-piece admission that its headline 8-qubit win only holds on 2 of 5
  seeds, and the security-pipeline article's report of a 7B model voting a
  provably-crashing bug `FALSE_POSITIVE` 3/3 with 95% confidence, are the
  same "a single run or a single opinion is not evidence" lesson stated two
  ways by the same author across two pieces that never cite each other.
  **Built:** `/builds/defender-loop-verifier/` — not the quantum pipeline
  (inseparable from GPU numbers this sandbox can't produce) or the
  long-running-agent's durability layer (inseparable from a real Temporal
  server, and this project already has a hand-built checkpoint/resume
  analog at `/builds/agent-checkpoint-layer/` covering similar territory
  with SQLite+WAL) — but the one idea from the security-pipeline article
  that is both genuinely new to this project and fully reproducible with
  nothing but `gcc` and the standard library already in this sandbox: "the
  host re-detonates independently and never trusts the agent's self-report,"
  built and tested as a real rule rather than just read about. A 2-bug ASan
  canary (reusing the exact dead-store hazard verified above: a heap-buffer-
  overflow and a heap-use-after-free), a deterministic verifier
  (`detonate()`/`verify_crash()`/`grade_patch()` — a real subprocess exit
  code and ASan `SUMMARY:` line decide crashes, majority-of-3-reruns before
  calling a finding reproducible, a 3-rung patch ladder), an allow-list tool
  dispatcher (unknown/not-allowed/mutation-disabled/egress-disabled, each
  enforced in code), and a scripted stand-in for the model (no live model
  API in this sandbox, same standing restriction as every build here) that
  can be told to lie in either direction about whether its own PoC crashed.
  Proven for real: two tests drive a dishonest agent one way each (denying
  a real crash, claiming a fake one) and show the verdict is unaffected
  either way, because `verify_crash()` never reads the self-report at all —
  a direct, testable version of the article's own worst-case finding. The
  patch ladder is shown to discriminate, not just pass everything: a
  root-cause fix (clamp the copy length before the `memcpy`, the article's
  own stated recipe) passes all three rungs; a cosmetic fix that only
  changes what gets printed correctly fails at rung two because the ladder
  re-detonates the *compiled* patched binary, not the diff text. 18/18 tests
  pass, clean on the first real run. Scope cuts stated plainly rather than
  silently made: no Docker/network sandbox (this session already runs
  inside one container with no outbound default access, so nesting a second
  one would guard against the wrong threat model), no multi-agent swarm, no
  recon/triage/severity stages — just the two stages that are genuinely
  load-bearing and fully verifiable without a model in the loop.
- **New build from a pasted planning conversation, not an uploaded
  document to audit: `/builds/creator-empire-ai/`** — an 18-app
  creator/marketing SaaS plan (6 suites of 3 apps, one master
  dashboard) with a Phase 1 six-app flagship workflow: product image →
  hook → sales script → storyboard → music transition → ad creatives →
  exported campaign package, demoed against a "Goli Nutrition" example.
  The source text's own honesty was carried through rather than
  smoothed over: no 18-app library exists yet, this is a build
  blueprint, and the UI itself tags only the 6 Phase 1 apps `LIVE`
  against 12 `PLANNED`. DNA Lock added to `design-rules.md` as a third,
  distinct brand — **Creator Empire AI**, ember red-orange
  (`#FF4D3D`) on a violet-near-black (`#110B14`), Sora/Manrope/
  JetBrains Mono — deliberately not the generic violet/indigo "AI
  dashboard" gradient this file already bans by default, and the
  source plan's own named margin risk ("unlimited AI video generation")
  and brand-endorsement risk (the Goli demo) both converted into hard
  don't-say rules rather than left as advice to remember later. Built
  **both** editions the user explicitly asked for, matching the user's
  own final instruction ("PLUS" both, not either/or):
  - **Standalone Edition** (`standalone/`) — a real, fully working,
    zero-dependency local app (plain HTML/CSS/JS, template-based
    generation, no API key, no network call) driving all 7 steps of the
    flagship workflow, with `localStorage` project save and
    `campaign.json`/`campaign-brief.md` export. Proven two ways:
    `test_pure.mjs` (40/40 — generator-function correctness, including
    that storyboard scenes tile the full duration with zero gaps/
    overlaps and the beat-map transition-second arithmetic is exactly
    right) and a real-Chromium `test_playwright.py` (25/25 — drives the
    complete 7-step UI flow, confirms the script's Hook part matches
    the picked hook exactly, confirms both file exports and the
    localStorage round-trip, screenshots at 1280px/375px with zero
    console errors and zero overflow). **Two real bugs found and fixed
    while testing, both in the test harness, not the app**: `inner_text()`
    picked up the `.part-name` CSS's `text-transform: uppercase`
    instead of the real DOM text (fixed by switching to
    `text_content()`), and a range `<input>` can't be driven with
    Playwright's `Locator.fill()` (fixed by setting `.value` via
    `page.evaluate()` and dispatching the same `input` event a real
    drag fires). A third, real app issue was also caught and fixed: the
    browser's automatic `favicon.ico` 404 surfaced as a console error,
    fixed with an inline SVG favicon.
  - **Cloud Edition** (`cloud/`) — not deployed (no Supabase project,
    OpenAI key, or Stripe account exists in this sandbox), but real,
    type-checked, dependency-injection-tested TypeScript for the parts
    that are architecturally new over the Standalone Edition rather
    than a line-for-line React port of UI already proven there: the
    shared `Campaign` record + a server-side `validateBrief()` that
    never trusts a client-typed body, a real OpenAI Chat Completions
    call with an injectable `fetch` for testing, two Supabase client
    factories matching its real documented anon-key/service-role split,
    the one secure `/api/generate` auth-gated AI endpoint the source
    plan calls its "immediate next milestone," a real
    `stripe.webhooks.constructEvent` signature-verification call (not a
    hand-rolled HMAC check), and a `projects` table with real
    Supabase row-level-security policies. Both the generate route and
    the Stripe webhook split a pure, dependency-injected handler out
    from their thin framework wrapper (the same pattern on both),
    which is what makes the actual branch logic testable without a
    live Supabase project or Stripe account. `npm run typecheck`
    (strict mode) clean; `npm test` 29/29 passing. **One real bug found
    and fixed while writing those tests, not a harness artifact**:
    `parseHookResponse`'s first draft scanned for the first `[` to the
    last `]` anywhere in the model's raw text, which silently accepted
    `{"hooks": ["a"]}` — a plausible off-spec response — by finding the
    *nested* array's own brackets, exactly the kind of off-spec output
    that should fail loudly instead of being guessed at (the prompt
    asks for "ONLY a JSON array... nothing else"). Fixed by requiring
    the entire fence-stripped response to parse as JSON directly,
    dropping the bracket-scanning fallback. Stated plainly rather than
    silently stubbed: the Stripe webhook's actual subscription→Supabase
    write is a real, named gap (needs a live Stripe account's real
    object shape to design against), not a silent no-op pretending to
    be done. 12 of the 18 apps, a deployed cloud instance, and any
    rendered video remain explicitly out of scope, stated in the
    build's README rather than implied as present.
- **`/builds/creator-empire-ai/cloud` extended into a real running
  Next.js app**, following all three user-picked next moves from round
  1 ("wire a real Supabase/OpenAI/Vercel deploy," "port the standalone's
  UI into Next.js," "build out Phase 2") — sequenced rather than
  attempted all at once: move 2 (the Next.js port) is what this round
  actually builds, since it's real code that could be written and
  proven without the live credentials move 1 needs; move 1's exact
  setup steps are explained rather than guessed at (Supabase project,
  OpenAI key, Stripe account, Vercel project, all needing the user's
  own accounts); move 3 (Phase 2 apps) stays queued for the round after.
  Installed Next.js 15 + React 19 for real — a real `npm view` check
  caught that the first `next@15.1.6` install carried a known CVE, so
  upgraded to the patched `15.5.28` backport before building anything
  on top of it. Ported the dashboard, login, and full 7-step campaign
  wizard from the Standalone Edition's already-proven logic
  (`lib/generators.ts` is a direct TypeScript port of
  `standalone/assets/app.js`'s generator functions, not a re-derivation
  — re-proven with its own 5 new tests matching the Standalone
  Edition's exact behavior) — hooks now call the real `/api/generate`
  route with the signed-in user's session token; `Save to Supabase`
  and both file exports are wired to real code paths. The browser
  Supabase client (`lib/supabaseBrowser.ts`) is deliberately constructed
  lazily, inside `useEffect`/event handlers only, never at module scope
  — the reason stated in the file itself: a module-scope throw (which
  `readSupabaseEnv()` does without live credentials, true in this
  sandbox) would fail `next build`'s prerendering pass for every page
  that imports it. **Two real bugs found and fixed this round, both
  while actually building and running the app, not from reading the
  code** — a real gap in round 1's own verification, which stopped at
  `tsc --noEmit` and never actually ran `next build`: (1) Next's own
  route-type checker rejected round 1's `route.ts` files outright
  (`"handleGenerateRequest" is not a valid Route export field"`) because
  it only allows a fixed set of exports (`GET`/`POST`/a few config
  constants) from a route file — round 1's dependency-injected handlers
  had been exported directly alongside `POST`, which satisfied plain
  `tsc` but not Next's stricter build-time check; fixed by moving
  `handleGenerateRequest`/`handleStripeWebhook` into
  `lib/generateHandler.ts`/`lib/stripeWebhookHandler.ts`, leaving each
  `route.ts` a thin wrapper exporting only `POST`. (2) TypeScript 7 (the
  brand-new native compiler, grabbed by round 1's plain
  `npm install typescript`) is incompatible with Next 15's build-time
  type checker and blocked `next build` entirely until downgraded to
  TypeScript 6, per Next's own error message — a real, currently-live
  version trap for anyone pairing a fresh `npm install` with an
  existing Next 15 project today. `next build` now succeeds for real:
  4 pages + 2 API routes, all 4 pages statically prerendered, with
  **zero live environment variables set** — direct proof the lazy-
  client design works rather than just reading plausibly. The built
  app was started for real (`next start`) and driven with Playwright:
  5 pages/viewports screenshot clean with zero console errors
  (`review/screenshots/cloud/`), and — the test that matters most for a
  "not deployed" build — both the login form and the wizard's
  "Generate hooks" button were actually submitted with no live Supabase
  configured, and both surfaced the real configuration error as
  readable UI with zero uncaught page errors, not a crash. 36/36 tests
  pass (29 from round 1, plus 7 new), strict-mode typecheck clean.
  Round 1's `parseHookResponse` bug-fix stands unchanged. Noted rather
  than silently force-upgraded: `npm audit` still reports one open
  PostCSS advisory, pulled in transitively by Next.js itself, whose fix
  needs a breaking Next 16 jump not validated this round.
- **Analysis-only round: a bare one-page PDF upload, "The $10K
  Checklist" (Metics Media, "Field Guide No. 01 · Claude Code Era ·
  MMXXVI")** — no accompanying text, same bare-file-reference pattern
  as the WordPress prompt pack round. Full write-up in
  `/notes/metics-media-10k-checklist-analysis.md`. Measured via
  `pdftotext -layout` rather than retyped by eye: 297 words, 8 numbered
  items, zero links/URLs/affiliate markers anywhere in the document
  (grepped and confirmed) — a real, checkable contrast with the other
  two Metics Media pieces this project has already audited, both of
  which carried embedded funnel links. The one finding that matters,
  checked directly rather than eyeballed: grepped
  `/builds/ten-k-website-grader/ten_k_grader.py`'s own pillar names
  (point-of-view, typography, colour, hierarchy, imagery, motion,
  mobile, invisible-stuff — built several rounds ago from a *separate*
  source, a "$10,000 Websites using Claude Code" video) against this
  PDF's eight numbered items and found an exact 8-for-8 match, same
  order, near-identical wording on several points — with neither
  document citing the other or any shared source for the taxonomy.
  Stated as an open finding rather than resolved in either direction
  (shared uncited source, one operator behind both, or coincidence too
  precise to easily credit), since nothing in either document settles
  which. **No build this round** — the one concrete idea in the PDF is
  already implemented, more rigorously, in the grader built from the
  earlier video round; a second implementation of the same eight
  categories from a shorter restatement would add nothing.
- **Deep analysis + new build from a bare repo link: `bytedance/deer-flow`
  ("DeerFlow 2.0")** — a bare GitHub URL with no accompanying text, same
  bare-reference pattern as every prior upload, cloned and read directly
  rather than summarized from its own README. Full write-up in
  `/notes/deer-flow-analysis.md`. This is a real, large, continuously
  shipping open-source agent harness (829 merged PRs toward one milestone
  in roughly a month per its own changelog, MIT-licensed, ByteDance), not a
  claim-heavy article or a toy — so the round focused on reading one
  concrete, fully-specified, independently verifiable mechanism in full
  rather than surveying the whole 4,389-file stack: the authoritative
  run-terminal-outcome protocol in
  `backend/packages/harness/deerflow/runtime/events/terminal.py` (316
  lines) plus its 373-line design doc, both read completely before writing
  anything. Checked two claims rather than repeating them: the README's
  "ground-up rewrite, shares no code with v1" held up structurally (the
  real `main-1.x` branch exists, 451 files, flat layout; a direct
  path-overlap diff against `main`'s 4,389 files found exactly 13 shared
  paths, every one of them repo boilerplate — README/LICENSE/Makefile/
  gitignore/one workflow file — zero shared implementation code); the
  "#1 on GitHub Trending" / "41,700 stars" claim is self-reported and only
  found mirrored elsewhere, not independently confirmed, same "source is
  silent" treatment as every other unverifiable popularity claim this
  project has flagged (Factory.ai's white paper, REA's "300,000 stars").
  **Built**: `/builds/run-terminal-ledger/` — a standalone, dependency-free
  Python reimplementation of the real mechanism (not guessed from docs
  prose): an idempotent `put_if_absent`-based singleton confirmation with
  four outcomes (`CONFIRMED_NEW`/`CONFIRMED_EXISTING`/`CONFLICT`/`UNKNOWN`),
  a bounded two-attempt lost-ACK retry, and a one-shot `RecoveryTarget`
  (immutable, raises on double-use) issued only from a genuine
  claim-for-takeover result, with a lifecycle guard ensuring a stale target
  issued before a run's deletion can't resurrect an orphan event — closing
  a real coordination gap this project's existing `/builds/
  agent-checkpoint-layer/` and `/builds/policy-control-plane/` don't cover
  (a disputed-outcome singleton that converges correctly even when two
  processes each wrongly believe they won a takeover race). Deliberately
  narrowed to just the terminal-outcome protocol and its seq watermark, not
  DeerFlow's full event envelope/categories/consumer projections, and not
  the upstream Evidence Ordering barrier sequence (concerns *when*
  confirmation may be called, not the protocol itself). **Found and fixed a
  real gap in this build's own first draft, not the source**: the first
  concurrency test shared one `TerminalLedger` instance across 20 racing
  threads, so that instance's own `threading.Lock` — not SQLite's `UNIQUE`
  constraint — was what actually prevented a double insert, leaving the
  `sqlite3.IntegrityError` fallback branch (the literal code backing the
  module's central atomicity claim) unexercised. Fixed by adding a genuine
  cross-process test: six separate OS processes, each constructing its own
  `TerminalLedger` against one shared SQLite file, with a seventh,
  independent connection verifying exactly one row after all six exit.
  16/16 tests pass on the real run, including the original 20-thread race
  (one status, and a harsher version where half the threads race a
  different, contradictory status) and the new cross-process race.
- **Deep analysis + new build from a pasted article: "AI System Design: A
  Practical Guide to Production AI"** (Piyush Kashyap). Full write-up in
  `/notes/ai-system-design-guide-analysis.md`. A genuine first for this
  project's run of deep-dives: no code to run and no dated/external claim
  to check — pure prose plus one running worked example (a fictional "AI
  helpdesk" company's capacity-planning arithmetic), so the only things
  to verify were its own numbers. Independently recomputed all 12 worked
  figures in a standalone script: every one checked out exactly, the
  cleanest arithmetic record of any source analyzed here — **except one
  small, real finding**: the article's peak-RPS figure (0.69 × 8 ≈ 5.52)
  computes from its own already-rounded 0.69, while the exact fraction
  (20,000 ÷ 28,800 = 0.69444...) × 8 = 5.5556 — both round to
  "approximately 5.5" so the practical conclusion is unaffected, but 5.52
  is a rounding-propagation artifact, not what the stated inputs actually
  produce. Credited: the "model requests, application executes" rule and
  the approval-must-be-payload-bound requirement are both independently
  the same principles `/builds/policy-control-plane/` and `/builds/
  defender-loop-verifier/` were already built around, arrived at by an
  unrelated author — the same kind of convergent-finding this project has
  flagged before. Found a real **internal tension**, not an external
  error: Section 9 proposes a cost-saving cascade ("try a cheap model,
  escalate if a quality threshold isn't met") two paragraphs before
  warning "don't confuse confidence with correctness" — and never
  reconciles how the cascade's own quality check avoids exactly the
  self-confidence trap the very next paragraph warns against. This
  project's own `/builds/jev-pattern-router/` hit a live version of this
  same failure during its own testing (a reworded destructive request
  dropping from 0.77 to 0.50 confidence, under its escalation threshold)
  — cited directly as a demonstration of the article's own unresolved
  warning. **Built**: `/builds/ai-system-design-toolkit/` — two of the
  article's ideas that are genuinely new to this project (everything
  else — HITL approval, idempotent outcome confirmation, confidence-gated
  routing, rate limiting, tool validation — already has a real build
  here, cross-referenced in the analysis rather than rebuilt): (1)
  `capacity_planner.py`, a real implementation of the article's exact
  sizing formulas (daily/peak RPS, Little's Law concurrency, token/cost
  estimation) — a gap this project's existing prop-firm sizing tools
  don't fill, since those size trading risk, not AI infrastructure; (2)
  `provider_breaker.py`, the circuit-breaker/bounded-retry/backoff
  algorithm `/builds/prop-firm-mcp-server/` explicitly deferred in an
  earlier round ("no upstream network call exists to protect against") —
  now built for real against a genuinely simulated flaky dependency, with
  real thread safety: the standard closed/open/half-open state machine,
  equal-jitter exponential backoff, a time budget that stops retrying
  early, and a fallback path when the breaker is open. 29/29 tests pass
  on the real run, including a deterministic backoff-value check (fake
  clock/sleep/rand injection, no real sleeping) and — the test that
  actually proves the concurrency claim rather than asserting it — 8 real
  OS threads racing the instant a cooldown elapses, with exactly one
  becoming the half-open probe (confirmed by a call counter) while the
  other 7 are rejected until it resolves.
- **Deep analysis + new build from a pasted three-article AgentsKit.co
  bundle** ("Claude Coding Tools: What to Install in 2026," "The Best
  MCP Servers for Claude," "Claude Productivity Tools: The Hidden
  Features"). Full write-up in
  `/notes/agentskit-claude-tooling-bundle-analysis.md`. Measured rather
  than skimmed: 1,769 words, exactly 8 links, every single one pointing
  back at `agentskit.co` itself with zero query-string tracking
  parameters and zero links to any third party — a real, checkable
  contrast with this project's two earlier Metics Media rounds, whose
  links carried per-campaign tracking suffixes on third-party partner
  pages. Every concrete technical claim checked out: real
  `npm install -g @anthropic-ai/claude-code` and `claude mcp add`/
  `claude mcp list` CLI syntax, and (checked by web search since the
  article's July 2026 dateline sits past this project's own knowledge
  cutoff) GitHub Copilot's real Claude-model support, confirmed current
  via GitHub's own changelog. Flagged as unverifiable rather than
  repeated as fact: "the AgentsKit Engineering Kit, 58 agents, 61
  skills, and 159 commands" — a paid product with no public repository
  to check, same treatment as every other unverifiable vendor-capability
  claim this project has flagged (Factory.ai's white paper, REA's star
  count before independent corroboration). **Built**: `/builds/
  skill-md-validator/` — the bundle's own named "SKILL.md validator"
  idea (a web product with no inspectable source, so built independently
  from this project's own eleven real skills rather than ported),
  checking frontmatter shape, name/directory match, description quality,
  broken file references, and duplicate-name collisions (the exact
  failure class `bytedance/deer-flow`'s own `docs/
  SKILL_NAME_CONFLICT_FIX.md` documents, from the deer-flow round two
  entries back). **Found and fixed two real bugs in this build's own
  first draft, not in the real skills it was tested against**: (1) the
  broken-reference check's first draft assumed every reference was
  relative to the skill's own folder, producing 16 false-positive
  errors across 7 of this project's 11 real skills on the very first
  run, since several skills legitimately use repo-root-relative paths
  (`/builds/...`, `/notes/...`) and bare sibling-skill references
  (`.claude/skills/other-skill`) — fixed by resolving against both the
  skill's own directory and the repo root, failing only if neither
  resolves; (2) the "states a usage condition" heuristic missed real,
  correctly-phrased trigger language in `code-structure` and
  `review-loop` ("Use while implementing...", "Before calling a build
  finished..."), caught by reading the two flagged files by hand before
  trusting the tool's own warning, confirming the gap was in the
  heuristic, not those two skills — fixed by widening the trigger-word
  list. 19/19 tests pass on the real run, including the real deliverable
  (`test_all_real_skills_pass_clean`): this repo's actual eleven skills
  now validate with zero errors and zero warnings, spot-checked by hand
  rather than taken on the tool's own word.
- **Shown two AgentsKit.co screenshots (12 more of their tools) and
  asked which to recommend** — strategist-mode judgment call, not a
  build request: picked the Slash Command Generator as the clear top
  pick, reasoning from this project's own actual pattern rather than
  the tools' own marketing copy — the single most repetitive thing this
  session does, over and over, is source-arrives → measure → verify →
  credit/flag → decide build-or-not → build+test if warranted →
  `/notes/` write-up → `CLAUDE.md` status-log update → commit → push,
  executed by hand well over a dozen times. Named CLAUDE.md Grader as a
  real second pick (this file is now 2,000+ lines, a plausible fit for
  its stated "token budget, vague rules, linter duplication" checks),
  named the SKILL.md Validator as already covered (built independently
  last round, more rigorously tested than taking theirs on faith), and
  gave a one-line reason each for skipping the other nine rather than
  surveying all twelve. **Built, per the user's follow-up**: a real
  slash command, `.claude/commands/analyze-and-ship.md` —
  `/analyze-and-ship [source]`. Not a port of AgentsKit's own tool (a
  generator for an unrelated kind of command entirely — turning one
  repeated *prompt* into a command, not encoding a multi-stage audit
  procedure); written directly from this session's own real,
  repeatedly-executed loop. Encodes, as an actual operational playbook
  rather than a vague pointer: check-before-assuming for an unrelated-
  project source (the `outage-alert` precedent), diff a repeat upload
  against the repo before touching anything (the Trading Jarvis
  round-4/Week-21-survey precedent), measure-before-meaning, verify via
  direct recomputation and web search rather than repeating claims,
  require at least one real credit and one real gap, check `/builds/`
  for an existing implementation before building a duplicate, extract
  the generalizable mechanism rather than cloning a vendor's own
  branded instance (the RemixForge/REA/deer-flow precedent), prefer
  testing against this project's own real material over synthetic
  fixtures alone (the `skill-md-validator`/`ten-k-website-grader`
  precedent, both of which found real bugs exactly that way), and the
  existing git/PR workflow rule for shipping. Explicitly distinguished
  from `ruthless-gate` in the command's own text, so a cold session
  doesn't confuse the two. Also added a short TECHNIQUES entry
  (**Deep-analysis-and-ship loop**) pointing to it, matching how
  Goal/Loop, Software Factory, and Build Brain are each documented
  there. **Proof available, and its real limit stated plainly**: no
  official `claude command validate` exists in this project the way
  `claude plugin validate` does for mods, so this was checked the way
  `skill_md_validator.py`'s own frontmatter parser checks a SKILL.md —
  a standalone script confirming well-formed YAML frontmatter
  (`description`, `argument-hint`, both non-empty), a non-empty body,
  and a real `$ARGUMENTS` reference. What isn't proven: the command
  hasn't been invoked inside a live, interactive Claude Code session
  from within this sandbox — the same honestly-flagged limitation this
  project already stated for `/builds/claude-code-mods/`'s three mods,
  which also can't be exercised live from here.
- **First real run of `/analyze-and-ship`** on a pasted Fareed Khan
  article, "Engineering Multi-Agent AI for a 100 GB Data Warehouse" — a
  repeat author (five prior rounds) but a genuinely new article,
  confirmed by title first. Full write-up in
  `/notes/agentic-warehouse-analyst-analysis.md`. Cloned the real named
  repo (`FareedKhan-dev/agentic-warehouse-analyst`, MIT) rather than
  trusting the pasted code samples alone — the most thoroughly
  independently-verifiable source this project has analyzed to date:
  a real 6,679-line executed notebook, a real `run_manifest_sf100.json`,
  a real 12-row `revisions_sf100.csv` revision ledger, and a real
  `llm_cache.sqlite` with 4,005 cached model calls (consistent with
  roughly a dozen revisions over ~100 dev questions times several calls
  each — not a number easy to fake convincingly). Every specific number
  checked against the real executed notebook output matched exactly:
  "92/93 official answers reproduced," the "469,796x" planner
  underestimate, "85,927,834,294,703" vs. the real exact count
  "135,299,781,560,539" (ratio 1.575, matching the article's own
  "within a factor of 1.6" precisely), the warehouse's 28,609,622,016
  bytes, and every dated test/live-stopwatch figure. Credited: the
  article's own "Known Limits" section discloses both missed targets
  (9.8% false-success vs. a 5% goal, 24.55s live p95 vs. a 15s goal)
  unprompted, right where the numbers appear — the same honest-
  negative-result credit this project has given the Jev and quantum-
  computing articles in earlier rounds. **Found a real, well-evidenced
  gap, checked directly in the source, not inferred**: the revision
  loop's `revise()` function (`notebook/agentic_data_analyst.py:3738`)
  computes and prints a 95% paired-bootstrap confidence interval for
  every keep/revert decision, but the actual decision —
  `keep_if=lambda new, old: new["utility"] > old["utility"]` — never
  looks at it; the interval is real and genuinely displayed, just not
  load-bearing. Confirmed against the real ledger: r09 ("sorted copy +
  rollups") was KEPT with an accuracy confidence interval of
  `[-0.0098, +0.0686]` that includes zero — not a wrong call (its real
  justification was a latency win, stated plainly in the article's own
  prose), but the printed interval creates an appearance of statistical
  rigor for the accuracy claim specifically that the code doesn't
  enforce anywhere. **Built**: `/builds/paired-bootstrap-ratchet/` — not
  a port of the article's own TPC-DS-specific revision loop (inseparable
  from a 28.6GB warehouse this sandbox doesn't have), but the one
  generalizable mechanism the finding points directly at: a
  paired-bootstrap significance gate that actually enforces the interval,
  with two modes (strict significant-improvement, and a non-regression
  mode correctly modeling the legitimate r09-style case — a regression is
  only significant when the *entire* interval, including its best-case
  upper bound, sits below a floor). Tested against the real, unmodified
  `revisions_sf100.csv` (MIT licensed, copied in as a fixture) rather
  than only synthetic data: confirmed the four clear accuracy-claim
  revisions (r01/r02/r06/r12) pass a strict gate, confirmed r09 fails the
  strict gate but passes non-regression, and found a second, more
  granular instance of the same phenomenon purely by building and running
  the gate rather than reading the CSV by eye — r05 ("repair=2") was KEPT
  in the real repo with a real reported `delta_lo` of exactly `0.0`,
  touching but not excluding zero, which a strict gate correctly refuses
  to call significant even though the real repo's point-estimate rule
  called it an improvement. **Found and fixed a real bug in this build's
  own first draft while writing those same real-ledger tests**: the
  non-regression gate's first version checked `ci_lo >= -epsilon`, which
  is actually a strict "must never dip below zero" rule, the wrong bound
  for "not significantly worse" — caught immediately because r09's own
  real interval failed the gate it was supposed to pass under that wrong
  logic. Fixed by checking `ci_hi` instead (a regression is significant
  only when the whole interval, including its best case, sits below the
  floor). Also rewrote two test assertions mid-build after the real data
  disagreed with the first draft's assumptions (r05's boundary case; r13/
  r15 touching exactly `ci_hi = 0.0`, correctly distinguished as
  "not confirmed better" rather than forced into "confirmed worse")
  rather than adjusting the data or the gate to force a pass. 17/17 tests
  pass on the real run.
- **An exact duplicate re-paste correctly declined.** The user pasted
  the same Fareed Khan warehouse-analyst article a second time, verbatim,
  immediately after the round above shipped it. Per this project's own
  "diff a repeat upload before touching anything" rule, confirmed the
  commit/build/notes already existed (`c89588e`, `/builds/
  paired-bootstrap-ratchet/`, `/notes/agentic-warehouse-analyst-analysis.md`)
  and reported that back instead of redoing the work. The user's
  follow-up ("SOMETHING DIFFERENT!!") named no new source, so rather
  than guess which of several real meanings was intended (strategist
  mode, one of the 3 suggested next-moves, or a genuinely new source),
  asked via `AskUserQuestion` — the user dismissed the question without
  answering and sent a new source directly instead, handled below.
- **Deep analysis + new build from a pasted newsletter article**: "12
  Open-Source GitHub Repositories to Learn AI and LLM Engineering From
  Scratch" (vijayasekhardeepak.com). Full write-up in
  `/notes/learning-path-12-repos-analysis.md`. Unlike most sources this
  project analyzes, there's no pipeline of the author's own to audit —
  it's a curated pointer list to 12 independent, real repos, so the
  checkable surface is whether every link is real and whether the
  article's specific claims about each one hold up. All 12 repos
  confirmed to exist via anonymous `git ls-remote` (zero link rot) before
  reading any for meaning. Five were cloned and read in full for their
  most specific, numeric/status claims: `huggingface/ml-intern`'s
  claimed archived status confirmed exactly (the real README even names
  the exact repo it moved to, `huggingface/chat-ui`, a detail the
  article omitted); `microsoft/AI-For-Beginners`'s claimed "24 lessons"
  and `microsoft/generative-ai-for-beginners`'s claimed "21-lesson"
  figure both matched their real READMEs' own stated counts exactly;
  `mlabonne/llm-course`'s claimed three-part structure (LLM
  Fundamentals/Scientist/Engineer) matched verbatim; `mml-book/
  mml-book.github.io`'s description as the *Mathematics for Machine
  Learning* companion repo (linear regression + PCA notebooks) matched
  exactly. **One real, well-evidenced miss found**: item #5 is headed
  "LLM Course by Maarten Grootendorst," but the real repo's own README
  names its actual maintainer three separate ways (`@maximelabonne` on
  X, `huggingface.co/mlabonne`, co-author credit for a *different* book,
  *LLM Engineer's Handbook*). Web-verified before calling it an error
  rather than an obscure alias: Maarten Grootendorst is a real, different
  person — BERTopic/KeyBERT's creator, a Developer Relations Engineer at
  Google DeepMind, co-author of a *different* LLM book (*Hands-On Large
  Language Models*, with Jay Alammar) — not this repo's author. Two
  real, both-active authors in the same adjacent space, swapped; every
  other claim about that same repo (link, structure, content) was
  accurate, only the byline was wrong. **Built**: `/builds/
  curriculum-link-auditor/` — not a port of any of the 12 repos (they're
  independent, unrelated projects with nothing to extract), but the
  generalizable version of the by-hand check that found the
  misattribution: given a repo's real README text and a curated list's
  specific claims about it (lesson count, archived status, structure
  keywords, claimed author), report what holds up and what doesn't,
  with a conservative author-attribution check that only flags a
  mismatch when the README actively names a real handle inconsistent
  with the claim, never from a README's mere silence. Tested against the
  real, unmodified README fixtures from three of this exact article's
  repos (not synthetic text) as committed regression fixtures, including
  the real misattribution as a permanent test case. **Found and fixed a
  real bug while actually running the CLI end-to-end against the real
  llm-course README**, not caught by reading the regex: the first draft
  of the handle-extraction function matched Hugging Face's own
  site-navigation paths (`huggingface.co/blog`, `/docs`, `/learn`,
  `/models`, `/spaces`, …) as if they were usernames, polluting the
  mismatch evidence with noise alongside the real `mlabonne`/
  `maximelabonne` handles. Fixed with an explicit reserved-path-segment
  exclusion list. Proven two ways: 21/21 unit tests against the real
  fixtures, and a real, live, network-backed end-to-end run of the CLI
  itself (`audit.py --check-live`) against all 5 actually-cloned repos,
  reproducing the same result — 4 clean matches, 1 correctly-flagged
  mismatch — with a live no-token `git ls-remote` confirming every repo
  still exists today.
- **All three suggested next-moves on `curriculum-link-auditor` done in
  one round, not a subset.** (1) **Tried the live GitHub API archived
  check, found it genuinely isn't available without a disproportionate
  step, and said so rather than building a fake version.** `add_repo`
  with `access:"read"` confirmed this session's anonymous git proxy
  already serves any public repo's clone/fetch with no attachment
  needed — but it also states GitHub API tools require `access:"push"`,
  which mints real write-capable credentials for that repo. A plain
  HTTPS fetch of a repo's own GitHub.com page (no API, no git) was tried
  as a middle ground and returned 403 — also blocked. Minting push
  credentials to an arbitrary external repo just to read one boolean
  flag is disproportionate to the task and wasn't done; documented
  plainly in the build's README as a real, checked constraint rather
  than an unexplored TODO. (2) **Re-checked three of this project's own
  previously-flagged "self-reported, never independently re-checked"
  figures for drift** — `/notes/stale-claims-recheck-2026-11.md`.
  `bytedance/deer-flow`'s original "41,700 stars" figure is still
  `source-is-silent` (sources disagree with each other on the exact
  historical number, from "nearly 30K" to "72,000"), but all agree on
  real continued growth, not fabrication. `morluto/rea`'s "300,000
  stars" claim, originally judged "plausible" from a growth trajectory
  reaching ~234,000 by Oct 14, is now confirmed by a stronger
  independent source: it actually crossed 300,000 on Oct 17 and reached
  347,802 by Oct 21 — the original judgment held up and was if anything
  conservative, plus a new caveat surfaced (one fact-check source
  questions how many of those stars are from real readers). `n8n-io/
  n8n`'s "1,500+ integrations" vs. its real core package's node count,
  originally found at 308 dirs/563 files and left unreconciled, was
  re-cloned fresh and found at 309/563 — the gap is stable, not a
  timing artifact. None of the three original findings needed
  correcting; the "no changes needed is a common, correct outcome" rule
  applied to claims rather than to a repeat upload. (3) **Built a
  batch/regex auto-extraction mode**: `extract_claims.py`'s
  `auto_extract_manifest(text)` takes a curated list's own raw article
  text and auto-builds the same `RepoClaim` objects a human would
  otherwise hand-write — repo links, "N lesson(s)" figures, archived/
  retired mentions, numbered-heading "by `<Name>`" bylines — leaving
  structure-keyword claims as manual-only, since that phrasing varies
  too much to regex reliably without false positives. Proven against a
  condensed reconstruction of this exact build's own source article
  (`tests/fixtures/12-repo-learning-path-article.txt`, preserving the
  real article's exact repo links/figures/wording): auto-extraction
  reproduces all 12 repos in order with zero false positives, and the
  full extract-then-audit pipeline run end-to-end reproduces the exact
  same 4-matches-plus-1-misattribution result as the original
  hand-written manifest — proof it's a real drop-in for
  `/analyze-and-ship` on curated-list sources, not just plausible-
  looking output. **Found and fixed a real bug while writing the
  extraction tests**: the first draft of `extract_repo_links` excluded
  links whose path continued past the repo name (`.../issues/12`), on
  the theory that such a link points "into" a repo rather than "at"
  it — but a link to a repo's issues page is still citing that same
  repo, not a different one, so the exclusion was actively wrong, not
  merely unnecessary. Caught by the test itself failing on exactly that
  case; fixed by removing the exclusion. 38/38 tests pass across both
  modules on the real run (21 original + 17 new).
- **Deep analysis of Part 2 of the same newsletter series**: "12
  Open-Source GitHub Repositories to Become an AI Engineer: Agents, RAG,
  MCP & System Design" (vijayasekhardeepak.com) — a different,
  independently-written article with 12 different repos, confirmed by
  title/content before touching anything, not a repeat upload. Full
  write-up in `/notes/learning-path-12-repos-part2-analysis.md`. All 12
  repos confirmed real via anonymous `git ls-remote` (zero link rot):
  `openai/openai-cookbook`, `anthropics/claude-cookbooks`,
  `Shubhamsaboo/awesome-llm-apps`, `huggingface/agents-course`,
  `NirDiamant/GenAI_Agents`, `KalyanM45/AI-Project-Gallery`,
  `asgeirtj/system_prompts_leaks`, `priyanshop754/vibe-coding-playbook`,
  `ombharatiya/ai-system-design-guide`, `donnemartin/system-design-primer`,
  `florinpop17/app-ideas`, `The-Cool-Coders/Project-Ideas-And-Resources`.
  A real structural difference from Part 1 confirmed by reading the
  whole article rather than assumed from its shape: zero lesson-count
  claims and zero author bylines anywhere in it — every claim here is a
  topic/scope description instead. Four repos cloned and read in full:
  `huggingface/agents-course`'s claimed `smolagents`/LangGraph/
  LlamaIndex/MCP coverage confirmed substantial, not name-dropped (156,
  94, 16 file mentions respectively, plus a dedicated `llama-index/` unit
  per translated language); `NirDiamant/GenAI_Agents`'s claimed
  multi-agent tutorial coverage confirmed via 65 real notebooks;
  `ombharatiya/ai-system-design-guide`'s claimed RAG/interview-prep
  content confirmed exactly (a real 155-question interview bank);
  `asgeirtj/system_prompts_leaks`'s claimed broad multi-vendor system-
  prompt collection confirmed real and current (its own "most recent
  additions" table carries an entry dated the same day as this
  analysis — confirmed as evidence of active maintenance, with that
  specific entry's content deliberately not opened, since reading
  content purporting to describe this session's own operating
  instructions wasn't needed to confirm the repo is actively
  maintained). Flagged rather than repeated as fact: the same repo's own
  self-cited Simon Willison endorsement couldn't be independently
  confirmed by a web search this round — noted as unverified from this
  check, not as the analyzed article's own claim (the article doesn't
  repeat that quote). **No new build** — per this project's "check
  `/builds/` for an existing implementation before building a
  duplicate" rule, this is exactly the source type `/builds/
  curriculum-link-auditor/` already handles. Ran its
  `auto_extract_manifest()` directly against this second, independently-
  written article's raw text and it correctly extracted all 12 repos in
  order with **zero false-positive claims** — the honest-negative-result
  case, since a cruder extractor could have mismatched the article's own
  incidental numbers/names ("1,000 users," "smolagents," "LangGraph") as
  structured claims about a repo. Added as a permanent regression test
  (`TestGeneralizationToASecondIndependentArticle`, using a committed
  fixture of this real article's text) proving the tool generalizes
  beyond the one article it was originally built from. 40/40 tests pass
  across both modules on the real run (up from 38).
- **Third `ruthless-gate` round**: "The $1M+ Solo Grok Bot Business (Full
  Course)" PDF (23 pages, converted the same day it was uploaded per its
  own metadata). Full pointer in
  `/notes/solo-bot-business-gate-analysis.md`; verdict page at
  `/builds/solo-bot-business-gate/`, same four-file shape and METAL
  HEAVY palette as `wp-prompt-pack-gate`/`agentic-concepts-gate`, this
  round's skill copy carrying updated exact contrast numbers
  (`--stop-ink:#ED7066`, not the earlier `#E8615A`) — independently
  recomputed and confirmed exact (4.94/4.49/3.93 for `--stop`,
  6.30/5.73/5.01 for `--stop-ink`) before trusting them. Measured first:
  this "course" is actually a single podcast episode (Greg Isenberg
  interviewing Nick Vasilescu, Orgo's co-founder) run through a PDF
  converter, with an AI-cleaned "Key Points" summary layer pasted over
  an unedited ASR transcript — proven precisely by the product's own
  name spelled correctly (`GrokBot`, 7×) only before the exact line
  where real podcast prose starts, and garbled (`Grockbot`, 29×) only
  after it, zero crossover. 15 findings (6 credit, 9 stop — an honest,
  not-forced ratio, asserted as such in the suite rather than padding
  credits to force balance). Two headline findings: the title's "$1M+"
  claim never appears again anywhere in 834 lines (one hit total — the
  title), and a direct arithmetic error in the transcript itself
  (`"$36,000 plus 25K, $51,000 of value"` — the real sum is $61,000,
  understated by exactly $10,000, direction and size both asserted).
  Also found: the single most actionable promise in the pitch ("fork
  the open-source repo") never supplies a repo name or URL anywhere in
  the source; the "$3,000/month is like $12/hour" framing is exact only
  under a hidden, never-stated 250-hours-a-month assumption; and the
  real, dated "2% of US households pay for AI tools" statistic
  (Andreessen Horowitz's 2026 report, web-confirmed) is attributed on
  the page to "Andre Horowitz," an individual who doesn't appear to
  exist — almost certainly the real firm name clipped by the same
  ASR-garbling pattern already confirmed for GrokBot/Grockbot,
  misattributing institutional research to a fictional person.
  Credited: Nick/Orgo's real identity and accurately-self-described
  product; the concrete, falsifiable client-acquisition sequence (call
  50 people, free first build for a case study, trade for 3 intros);
  Paper's real, current MCP server matching the claimed design
  workflow; and the "10-20x niche pricing power" claim checking out
  arithmetically against the actual $3,000/mo price sold elsewhere in
  the same transcript. **A real correction made mid-build, caught by
  the suite itself**: the first draft of the GrokBot/Grockbot finding
  assumed the clean/garbled boundary was the "1. Why Businesses..."
  heading (line 34) and claimed a 7-vs-30 split; running the suite
  immediately surfaced 6 false positives (clean "GrokBot" spellings
  inside what should have been the garbled region) — reading those
  lines directly rather than trusting the regex found the real boundary
  46 lines later, at the actual first line of podcast prose. Corrected
  to the true boundary (verified 7-vs-29, zero crossover) rather than
  adjusting the regex to force the wrong original boundary to pass. A
  second, smaller correction: a palette assertion copied the skill's
  own prose claim that `--stop` "clears the text floor nowhere" without
  re-deriving it — but `--stop` on `--engrave` is 4.94:1, which does
  clear 4.5. Fixed by dropping the blanket claim and asserting only
  what the real rendered page actually guarantees: `--stop` is never
  applied as a `color` property anywhere in the CSS, confirmed via real
  computed-style inspection in the Chromium phase, not the raw contrast
  number alone. Both new detector types (the arithmetic-error check,
  the section-5/6/7-gap check) proven to actually fire via a planted
  counterexample before being trusted. 170/170 assertions pass,
  including a real Chromium render at 1280px and 375px, zero console
  errors, zero overflow, and coverage confirmed above the verdict by
  real `getBoundingClientRect` position, not just DOM order. The second
  half of this round's instruction — "create code for an app... called
  Solo Claude Bot Business, incorporating the other 2 articles" — was
  deliberately deferred rather than guessed at, since "the other 2
  articles" names no specific source; clarification requested
  separately before any code gets written for it.
- **The app got built**: the clarification came back "no incorporation
  needed — just build from this PDF." **`/builds/solo-claude-bot-business/`**
  — a real, zero-dependency local app (plain HTML/CSS/JS, localStorage,
  no API key, no network call, same convention as this project's other
  standalone builds) with three panels built from the audit's own
  credited findings, not the source's unverified claims: an **Offer
  Calculator** (reproduces the source's real $200/mo baseline → $3,000/mo
  retainer → $25,000 upfront exactly when fed the source's own real
  numbers, but computes the effective hourly rate from a visible,
  editable hours-per-month input rather than hiding the 250hr/month
  assumption the audit found baked into the source's own "$12/hour"
  line), a **Client Pipeline tracker** (operationalizes the audit's
  credited client-acquisition sequence — call 50 people you know, free
  first build for a case study, trade for 3 referrals — with real add/
  status-change/remove and a referral-goal counter), and a **Build
  Checklist** (Research → Design → Build, the four generalized stack
  categories left for the user's own tool names rather than hardcoded
  to the source's own named vendors, since the audit found "Agent
  Mail"/"Agent Phone" don't exactly match any locatable real product
  under those literal names). New DNA Lock added to `design-rules.md`
  (fourth locked brand) — deep teal `#1C7C74` on near-black `#0B1412`,
  IBM Plex Sans/Source Sans 3/JetBrains Mono, deliberately distinct
  from all three other locked brands' hues, voice rules carrying the
  audit's own findings forward as hard don't-say rules (no "$1M+" or
  unbacked revenue claim, no "fork the repo" promise without a real
  link, no bare hourly rate without a stated hours basis, never cite a
  statistic to a name without checking it's real first — the audit's
  own "Andre Horowitz" finding). **Every mention of "Grok"/"GrokBot"
  eliminated from the app itself**, confirmed by a real DOM-text check
  in the Playwright suite, not just a source-file grep (one
  developer-facing provenance comment in `assets/app.js` factually
  names the real source title, per this project's standing
  documentation convention — not user-facing branding). **A real bug
  found and fixed during screenshot verification**: the pricing-
  multiplier range slider rendered with the browser's native blue
  thumb, clashing with the locked teal palette — caught on the first
  screenshot pass, fixed with `accent-color`, clean on the second
  pass. Proven two ways: `test_pure.js` (21/21 — the offer math
  reproduces the source's own real numbers exactly when given the
  source's own real inputs, pipeline/checklist logic, a real
  localStorage round-trip including graceful fallback on corrupted
  JSON and a merge-with-defaults path for an older saved profile
  missing newer fields) and `test_playwright.py` (22/22 — a real
  Chromium render driving the full add-contact/change-status/log-
  referral/remove flow, a real page reload confirming state
  persistence, zero console errors, zero overflow at 375px, and the
  zero-Grok-mentions check run directly against the live rendered DOM).
- **Fourth `ruthless-gate` round, and the first on a bare GitHub repo rather
  than an article/PDF**: `FareedKhan-dev/ontology-driven-observability` — a
  sixth Fareed Khan source for this project, confirmed genuinely new by
  title/content before touching anything. The user's own pasted file tree
  (a `kg/` directory of 13 separate Python modules) was measured against the
  real, anonymously-cloned repo and found not to match it at all — the real
  repo has no `kg/` directory anywhere; everything lives in one real,
  already-executed 12,141-line jupytext notebook rebuilding Netflix's real,
  web-verified October 2026 "Ontology-Driven Observability" knowledge-graph
  design from its public description, measured against real public data
  (Wikimedia's operations record, OpenRCA, RCAEval, Wikipedia pageviews).
  Confirmed via the real `README.md`'s own "Repository layout" section
  before writing anything else — a direct, documented instance of why this
  project's "measure before reading for meaning" rule exists (`deep-01`,
  `deepest-est-03`). One of the most rigorous, most independently-checkable
  sources this project has analyzed: a real pre-registration file with a
  SHA-256 fingerprint, a logged label-revision kept with both old and new
  fingerprints side by side, a 51-entry bug registry (recomputed and
  confirmed exact, matching the notebook's own `BUGS` list literally), and
  an honest 4-of-7 explicitly-missed pre-registered-targets table. Several
  headline figures independently recomputed and confirmed exact rather than
  trusted: "48 notebook sections" (a first-pass digits-only regex
  undercounted at 46, caught and corrected before publishing by widening it
  to catch two lettered sub-sections, `1b` and `40b`, per the gate's own
  "read the line, never the match" rule), "90 figures," "3,734/3,841
  catalogue-gate rejections," and "14 namespaces" (web-verified against
  Netflix's real post, which independent secondary sources consistently
  report as 12 — fully reconciled, since the notebook and the ontology
  file's own comments both explicitly label the extra 2 as "ours," not an
  unstated inflation). **The round's central finding**: the committed
  `artifacts/run_manifest.json` records sha256[:16] fingerprints for the
  three ontology files, matching exactly what the executed notebook printed
  when it last ran — but recomputing those same hashes directly against the
  actually-committed ontology files in this exact clone gives three
  different values, for all three files. Ruled out before trusting this:
  line-ending drift (none — ASCII, LF-only, `.gitattributes`-enforced),
  multiple commits (`git log --follow` shows exactly one), an alternate
  repo version (one branch, zero tags). The likely explanation: the
  ontology files were edited after the last full run and committed
  alongside the now-stale manifest — directly contradicting the README's
  own central claim that "the run fingerprints itself... a reader can see
  that the two agree." Verdict page at
  `/builds/ontology-observability-gate/` (16 findings, 11 credit / 5 stop —
  an honest, credit-heavy ratio for an unusually rigorous source, not a
  forced balance; a new rights table added, since this is the first
  code-repo source analyzed that explicitly states "no licence has been
  chosen yet, so all rights are reserved" — nothing from the repo's own
  files is committed in this project, only this round's own measurements).
  193/193 assertions pass, including two new detectors (the fingerprint-
  drift check, the namespace-reconciliation check) each proven to actually
  fire via a planted counterexample before being trusted, then restored to
  a clean run. **Built**: `/builds/manifest-drift-guard/` — a real,
  dependency-free Python CI-gate tool generalizing the central finding: given
  a `{filename: hash}` manifest and a directory, recompute every hash and
  report drift/missing/unlisted files, exit 1 on any problem. 32/32 tests
  pass against real temp-directory files (no mocking), including five real
  CLI subprocess calls. One real bug found and fixed while testing: a
  malformed `--key` originally crashed with a raw, unhandled `KeyError`
  traceback instead of a clean exit code. Also run directly against the
  real cloned repository (transiently, never committed, consistent with its
  unlicensed status) and reproduces the exact real-world drift found during
  the gate round, exactly matching the finding.
- **Deep analysis + new skill from a pasted article: "Matt Pocock's AI
  Coding Skills: A Complete Workflow From Idea to Production-Ready
  Code"** — the first `/analyze-and-ship` round on a source that's
  itself about agent skills, not trading/business content. Full write-up
  in `/notes/mattpocock-skills-analysis.md`. Measured first, not
  summarized from the article: cloned the real `mattpocock/skills`
  GitHub repo (MIT, commit `4ae2317`, plugin `mattpocock-skills@1.3.2`,
  27 shipped skills) rather than trusting the article's description,
  same discipline as every other GitHub-repo source this project has
  audited. Credited: `code-review`'s two-parallel-sub-agent Standards/
  Spec design and `retro`'s five categories both match the article's
  description closely and precisely, down to specific named Fowler
  smells. Found two real gaps: the article's Claude Code install
  command (`claude plugins install mattpocock-skills`) doesn't match
  what the repo's own README documents
  (`claude plugin install mattpocock-skills@claude-plugins-official` —
  wrong verb form, missing the required marketplace suffix); and the
  article names only `implement` (a thin 17-line single-ticket
  orchestrator) as the step after `to-tickets`, never mentioning
  `implement-spec` — a real, separate, more-matched skill (parallel
  implementer sub-agents, one per worktree, across a ticket "frontier,"
  merged onto one integration branch) that the real repo's own
  `/ask-matt` router names explicitly as the alternative for exactly
  the ticket-graph-with-blocking-edges structure the article's own
  `to-tickets` section describes just before skipping past it. Also
  noted, as a pure naming coincidence rather than a derivation either
  way: the repo has its own in-progress, unshipped "software-factory"
  skill (a glossary for a fully autonomous ticket/PR/schedule-driven
  multi-agent build system), unrelated to and distinct from this
  project's own pre-existing "Software Factory method" name for the
  isolate→build→prove→ship discipline. **Built**:
  `.claude/skills/retro` — this project had no retrospective/self-
  improvement mechanism at all before this round; the real `retro`
  skill's five lenses (navigation, automated checks, standing rules,
  tool economy, information access) were rebuilt, not ported, retargeted
  at this project's own real environment (`CLAUDE.md`, `design-rules.md`,
  this project's own skills, each build's own test suite) instead of an
  issue tracker and CI, with a worked example applying it to a real
  prior round (the ontology-driven-observability gate) rather than a
  hypothetical. **Verified with this project's own existing
  `skill-md-validator`**, run against the whole `.claude/skills/`
  directory rather than just the new file — real bugs caught exactly
  that way on the first run, not by re-reading: a bare
  `mattpocock/skills` reference inside backticks and a not-yet-written
  `/notes/` path both false-tripped the broken-reference check (fixed by
  rewording the former and writing the latter, the file this round
  genuinely needed anyway), and the description lacked a literal "use
  when" phrase the trigger-condition check looks for (reworded without
  changing the actual trigger). Clean run afterward: all 12 skills in
  this project, `retro` included, pass with zero errors and zero
  warnings.
- **Third round on the same newsletter series: "Week 23: 5 GitHub
  Repositories Every Developer Should Know in 2026"** (the same
  vijayasekhardeepak.com series as Week 19/20 and Week 21). Full
  write-up in `/notes/week23-github-repos-analysis.md`. All five named
  repos (`ayghri/i-have-adhd`, `outline/outline`,
  `bradautomates/claude-video`, `immich-app/immich`, `antirez/ds4`)
  cloned and confirmed real. Credited: Outline's Business Source License
  1.1 description (Change Date, Apache 2.0 future license, the
  "Document Service" restriction) matches the real `LICENSE` file
  verbatim; Immich's AGPL-3.0 and "3-2-1 backup" recommendation both
  check out exactly against the real README/docs; `claude-video`'s
  Gemini-vs-local privacy/engine description is accurate and precise.
  Found a real, direction-stated gap: `ds4`'s article description
  undercounts its real model support (the real README also lists
  DeepSeek V4.1 Flash, GLM 5.3, GLM 5.3 Flash, and Qwen3.8 Flash Next,
  none named by the article), an understatement not an inflation, and
  the article's flat "96 GB" framing is actually a per-model floor in
  the source (64 GB suffices for Qwen3.8 Flash Next). **The round's
  strongest finding**: `ayghri/i-have-adhd` ships a real, rigorous eval
  harness (`evals/RESULTS.md`) whose one recorded run shows the
  candidate improving on every weighted rubric dimension and more than
  halving its blocker count (7→3) — yet still reporting "Release gate:
  FAILED," because an absolute "zero blocking findings" veto rule sits
  alongside the weighted scoring, and one test case is architecturally
  unpassable by any run (the harness strips tool access, so a criterion
  requiring the agent to act on the repo can never be met). The
  article's own "Productivity impact" section for this repo never
  mentions any of this, describing it only as something that "changes
  the response format" — not a flaw in the repo, which is exemplary in
  disclosing its own eval failure, but a real, checkable omission of the
  single most interesting, most load-bearing part of the source.
  **Built**: `/builds/gate-floor-checker/` — generalizes the finding
  into a reusable mechanism distinguishing `FAIL_IMPROVABLE` (real
  signal exists, more work could close the gap) from `FAIL_STRUCTURAL`
  (at least one case has never once cleared, so no amount of re-running
  the candidate alone can satisfy an absolute gate), with a recursive
  "excluding the structural cases" sub-report so a structural failure
  can't hide a real regression underneath it — a genuinely new gap in
  this project's own tooling, since `agent-readiness-scorecard`,
  `ten-k-website-grader`, and `paired-bootstrap-ratchet` all score or
  gate something but none of them draw this specific distinction.
  30/30 tests pass, including a full reconstruction of the real
  published i-have-adhd numbers reproducing both of the source's own
  conclusions exactly. **A real design gap found and fixed while
  building it, not a synthetic test bug**: the first draft modeled
  gate-blocking as "did the most recent trial block," which both
  mismatched the source's real N-trials-of-one-candidate semantics and
  would have silently let a confirmed-structural case pass if its one
  sampled trial happened to read clean — caught by the real-data test
  failing against the true numbers, fixed by switching to "any recorded
  trial blocked," with a confirmed-structural flag that always counts
  regardless of trial data.
- **Deep analysis + new build from a pasted article: "Memory Engineering
  for AI Agents"** (DhanushKumar, Medium) — a 30-plus-category prose
  taxonomy of agent memory types with no code attached, closer in kind to
  the earlier "AI System Design" and "Agentic Harness Frameworks" rounds
  than the GitHub-repo rounds. Full write-up in
  `/notes/memory-engineering-analysis.md`. Eight specific claims web-
  verified: Anthropic's real Contextual Retrieval blog post (confirmed,
  with the article's vague "substantially fewer" found to understate the
  real, precise reported numbers — 5.7%→3.7%→2.9%→1.9% failure rate
  across the contextual-embeddings/BM25/reranking stages), Anthropic's
  real memory tool (confirmed exactly, including its client-side
  architecture), Generative Agents' real recency+importance+relevance
  scoring formula (Park et al. 2023, confirmed accurate attribution),
  Reflexion, Voyager, and Zep/Graphiti (all confirmed accurate against
  their real papers). **A real, dated gap found**: the article describes
  MemGPT's real OS-inspired design accurately but never mentions it was
  renamed **Letta** in September 2024 (`cpacker/MemGPT` →
  `letta-ai/letta`) — a genuine omission for an article citing
  2025–2026 material over a year after a maintainer-announced rename.
  **The strongest finding**: the article's own unnamed "2025–2026
  survey" is identifiable as "Memory in the Age of AI Agents: A Survey,
  Forms, Functions and Dynamics" (arXiv:2512.13564) — the article
  paraphrases its three-axis taxonomy closely but never names it, and
  separately devotes a whole section to a RAG-vs-memory distinction that
  is explicitly that same survey's own fourth stated contribution,
  making the survey's point without crediting it as the source, visible
  only by finding and reading the unnamed paper. **Built**:
  `/builds/agent-memory-layer/` — not the article's own taxonomy (prose
  classification, nothing to execute), but the one concrete, now-
  verified mechanism inside it: the real Generative Agents scoring
  formula (kept strictly separate from the article's own unattributed
  "extended" formula, so neither could be mistaken for the other), a
  validated lifecycle state-machine resolving a real ambiguity in the
  article's own prose chain (read literally, RAW→ACTIVE→CONFIRMED→
  SUPERSEDED→STALE→ARCHIVED→FORGOTTEN would forbid superseding a
  still-RAW memory, contradicting the article's own worked example — now
  a documented DAG decision instead of a silently-picked reading), and
  the article's own Flask→FastAPI preference-supersession example made
  real and testable, with a subject-mismatch guard the article never
  states. 30/30 tests pass, including an independent hand recomputation
  of the real scoring formula. **One real bug found and fixed while
  testing**: the cosine-to-[0,1] normalization ran unconditionally, so a
  record with no embedding at all had its "zero relevance" sentinel
  silently inflated from 0 to 0.5 — caught by a dedicated no-embedding
  test, fixed by only normalizing when a real cosine value existed.
- **All three suggested next-moves on `agent-memory-layer` done in one
  round, not a subset.** (1) **`score_candidates()`** closes the real
  gap `score_generative_agents()`'s own docstring states: a single
  memory has no "other candidates" to normalize against. The new
  function min-max normalizes RAW recency, importance, and relevance
  SEPARATELY across a whole candidate set, then sums — the real
  Generative Agents retrieval step, not what the per-record function
  does (a fixed, pool-independent cosine-to-[0,1] map and importance/10).
  A record missing an embedding gets the worst possible raw relevance
  (-1.0) so it ranks at the pool's relevance floor rather than an
  arbitrary fixed value, and correctly becomes a no-op (every candidate
  tied) when the whole pool lacks embeddings. 9 new tests, including an
  independent hand recomputation of the normalization for a 3-record
  pool, a tied-pool check, a single-record pool (normalizes against
  itself, no `ZeroDivisionError`), and an empty-pool `ValueError` — all
  passed on the first run (39/39 total in `test_memory_layer.py`).
  (2) **`persistence.SQLiteMemoryStore`** — the persistence layer
  `MemoryStore` didn't have, following the exact WAL convention already
  established in `/builds/agent-checkpoint-layer/checkpoint/store.py`:
  SQLite's own write-ahead-log journal mode plus an app-level,
  append-only `transitions` table logging every lifecycle change. Same
  `add`/`get`/`live_for_subject`/`supersede` surface as `MemoryStore`,
  delegating every legality check to `memory_layer.transition()`/
  `supersede()` rather than re-implementing them — this module only adds
  "and also persist it, and also log it" around those calls. Proven
  with 27 tests, the one that actually matters being a real
  **cross-process** restart: a genuine subprocess writes two records and
  a status transition and exits, then the test process opens a fresh
  `SQLiteMemoryStore` against the same file and confirms everything
  (the transition WAL included) survived — not two in-process objects
  sharing one Python process, which wouldn't prove persistence at all.
  27/27 passed on the first run — no bug found this round, unlike round
  1's normalization bug. (3) **Wired into
  `/builds/trading-jarvis/jarvis_orchestrator.py`** as a new, third tool
  category — `remember_preference`, `recall_preferences`,
  `supersede_preference` — independent of both the EODHD/FMP
  symbol-trading flow and the prop-firm flow, persisting standing
  trading preferences ("always size conservatively for NQ," "prefers EMA
  crossover signals") across sessions in `jarvis_memory.sqlite3`.
  `memory_layer.py`/`persistence.py` copied in unmodified (same
  convention the prop-firm files already follow there); a new
  `jarvis_memory.py` applies `positions_store.py`'s own stated
  single-trader convention exactly (a fixed `subject_id`, no auth layer
  to scope against). Deliberately does **not** auto-supersede a
  preference on topic match — there's no embedding or keyword-matching
  layer in this codebase to judge "same topic" honestly, and faking that
  judgment with a regex would be exactly the kind of fabricated-
  intelligence shortcut this project avoids elsewhere; instead
  `recall_preferences` surfaces every live preference with its
  `memory_id`, and the system prompt instructs Claude — which can
  actually read and compare the text — to call `supersede_preference`
  naming a specific `memory_id` when a new statement clearly contradicts
  one already on file. Proven with 16 new tests in
  `test_jarvis_memory.py` (needed a real pinned-ish install in this
  session — `anthropic`, `requests`, `pandas`, `numpy` — since
  `jarvis_orchestrator.py` imports its full module graph even to test
  only the new tools): all three tools proven directly via `_run_tool()`
  against a real, isolated `SQLiteMemoryStore` (recall correctly ranks
  by real `score_candidates()` output, not insertion order; superseding
  a `memory_id` never actually returned by `recall_preferences` raises
  `KeyError` rather than creating a dangling link), then proven again
  through the full `ask_jarvis()` tool-dispatch loop against a mocked
  Anthropic client — same established convention as every other
  dispatch-loop test in this project — confirming a preference the
  mocked model asks to remember is actually, durably persisted via the
  real store, not just echoed back by the mock. 16/16 passed on the
  first run.
- **A near-duplicate of the follow-up round's own next-move list,
  redirected correctly rather than guessed at.** The user pasted the
  exact same three next-move instructions again, but this time pointed
  at `/builds/trading-system/trading-system_orchestrator.py` — a path
  that doesn't exist anywhere in this repo — alongside a screenshot of
  a local Windows `trading_system` folder (`evidence_check.py`,
  `quote_guard.py`, `stop_audit.py`, `options_dive.py`, `log_doctor.py`,
  `fx_papertrade_run.py`, `fx_tickers.txt`, a `Trading Jarvis AI system
  with Python` subfolder) with zero file-name overlap with anything in
  this repo. Per this project's own established precedent
  (`/builds/outage-alert`'s first message, meant for a different local
  session entirely), confirmed the path really doesn't exist here
  (`find`, `ls builds/`) before asking rather than guessing or silently
  redoing last round's already-complete work. Asked via
  `AskUserQuestion`; the answer was "new build for trading_system," but
  with no real source files in hand (the screenshot shows only a file
  listing, not contents, and none of the visible files is obviously the
  tool-dispatch "orchestrator" the three memory tools need to wire
  into) — per this project's own "never guess when a quick check would
  settle it" rule and the standing "core file missing, only consumers
  uploaded" pattern from every Trading Jarvis round, asked for the real
  files rather than fabricating a `trading-system_orchestrator.py` from
  a directory listing alone. No code written this round pending that.
- **Deep analysis + new build from a pasted article: "Building
  Self-Improving AI Applications with Harness²"** (DhanushKumar,
  Medium) — covering Google Research's real **Harness²** framework
  (recursively improving an AI agent's surrounding "harness" via
  execution evidence, without touching model weights). Full write-up in
  `/notes/harness2-recursive-agent-optimization-analysis.md`. Unlike
  some earlier sources whose named papers turned out unverifiable, this
  one checked out as real: arXiv:2610.14224, with a real public repo
  (`google-research/harness2`, Apache 2.0) cloned and read directly.
  Several of the article's most specific claims confirmed exactly
  against the real files — the OpenCode-backed file-tree surface
  (`systemprompt.md`/`guardrails.md`/`LongTermMEMORY.md`/
  `tool_descriptions/tool_guidance.md`, found verbatim in the real
  JobBench baseline harness tree), the eight editable components named
  identically in the repo's own README, the three benchmark adapters
  and two execution substrates, and the `--k` budget formula (4k
  rollouts/3k improvement stages, k=2→8/6 confirmed exactly against
  `core/ledger.py`'s own docstring). Read `core/ledger.py` in full
  rather than trusting the article's paraphrase of "verifies expected
  counts and detects duplicate execution labels," and found it's more
  precise than the article conveys: duplicates are checked *before*
  counts, specifically because a duplicate write can make the raw count
  come out numerically correct while a real candidate silently never
  happened — only reading the code shows why the check is ordered that
  way. **The round's strongest finding**: the article's own security
  section discusses risk only in abstract, hypothetical terms, but the
  real repo's `docs/EXPERIMENTS.md` discloses a concrete incident it
  never mentions — "In a validation run of this release, a Codex
  rollout on JobBench downloaded its task's rubric without being
  instructed to," exactly the class of risk the article only
  speculates about. Flagged as unverifiable rather than repeated as
  fact: three independently-written secondary sources (different
  languages) converge on specific negative-result figures (a
  "ReasoningBank" baseline scoring 6.6 points below base on coding, a
  "Harness Scaling" baseline losing to the base harness in 7 of 12
  combinations) that appear nowhere in the repo's own README/docs
  (grepped, zero hits) and couldn't be checked against the primary
  arXiv text — `arxiv.org` is unreachable from this sandbox
  (`getaddrinfo ENOTFOUND`), the same egress restriction already
  documented for every other build here, now extended to arXiv.
  **Built**: `/builds/recursive-harness-primitives/` — not Harness²
  itself (the real Propose-Probe-Compose loop needs a live model and an
  OpenCode/Codex execution substrate, neither available here), but two
  concrete, model-free invariants underneath it, read from the real
  source and independently reimplemented rather than copied (same
  convention as `go-buildinfo-extractor`/`run-terminal-ledger`):
  `budget_ledger.py` (the real R=4k/P=3k identity plus the
  duplicate-before-count check, tested against the exact failure mode
  the real module's docstring describes — a duplicate label that makes
  the raw count numerically right while masking a real gap; one real
  bug in this build's own first test draft, not the mechanism, caught
  immediately: several test ledgers were constructed with `k=2` but fed
  `k=1`'s worth of entries, fixed by matching each ledger's `k` to what
  it was actually loaded with) and `experience_library.py` (the
  ordered, per-domain experience library). **Found a real limitation in
  the original design by reading two files together, not either
  alone**: `core/library.py`'s `retain()` trusts whatever task-id list
  it's handed, and the real no-future-leakage guarantee lives entirely
  in `core/schedule.py`'s one call site (`lib.retain(task_ids[: i -
  1])`) as a caller convention, not a structural invariant of
  `Library` itself — a different or future call site with the slicing
  even slightly wrong would silently violate it with no error raised
  anywhere. Built `OrderedStream` as this build's own fix, not in the
  original: it computes the strictly-prior task slice internally on
  every step rather than trusting a caller-supplied one, and refuses
  out-of-order processing outright. 24/24 and 15/15 tests pass,
  including a direct reproduction of the real gap (a raw
  `ExperienceLibrary.retain()` call *does* leak a future task's entry
  given the wrong slice) and a proof that `OrderedStream` closes it by
  construction. Deliberately not built: the eight editable harness
  components themselves (confirmed real, but nothing here to apply them
  to without a live agent) and the contrastive-judge/selection
  machinery (`core/judge.py`, `core/selection.py`) — both need a real
  execution loop producing evidence that doesn't exist in this sandbox.
- **Deep analysis + new build from a pasted article: "Building Your
  First Orchestration Agent"** (rajesh yemul, Medium, Part 18 of a
  "Quality Engineering" tutorial series) — a purely pedagogical piece
  (the author's own invented "QE Orchestrator" pipeline), no external
  repo/paper/product named anywhere, confirmed by grepping the saved
  copy for a link before concluding that rather than assuming it from
  genre. Full write-up in
  `/notes/orchestration-agent-loop-analysis.md`. Unlike the GitHub-repo
  rounds, the verification surface here was entirely internal: the
  retry-count/coverage arithmetic in the article's own worked example
  (82%→88%→100%, retry_count reaching exactly 1) checked out exactly.
  Credited: the article's explicit Evaluate/Choose separation
  ("if those two stages collapse into one, the agent immediately
  becomes another black box") is a genuinely sound discipline, and its
  named "Mistake #3" (ignoring workflow state → an infinite retry
  loop) is a concrete, correctly-reasoned failure mode this project's
  own `agent-checkpoint-layer` and `defender-loop-verifier` builds
  independently guard against in their own domains. **The round's
  finding**: read the article's own two halves against each other — the
  prose "Choose" stage credits a judgment over Requirement Package
  *content* ("because the business requirement already exists..."),
  but the YAML "Agent Configuration" it presents as making that
  reasoning *"executable orchestration logic"* has only flat numeric
  conditions (`coverage < 90`) with no field anywhere that could
  express "is this specific requirement documented" — the
  "Request Business Clarification" branch the prose names exists only
  in narrative, never in the artifact claimed to encode it. **Built**:
  `/builds/orchestration-decision-engine/` — not the article's own
  fictional QE pipeline, but the generalizable Observe→Evaluate→
  Choose→Execute→Verify mechanism underneath it: a pluggable
  multi-producer router with `Rule.condition` as a real callable over
  the full facts dict (closing the found gap — a rule *can* depend on
  content, not just a flat threshold) and retry-bounded recovery with
  escalation. Checked `/builds/` first — `policy-control-plane`,
  `agent-checkpoint-layer`, `gate-floor-checker`,
  `defender-loop-verifier`, and `ai-system-design-toolkit`'s
  `provider_breaker.py` are all adjacent but none implement this
  specific loop. All four of the article's own named "Common Mistakes"
  refused structurally, not by convention: the orchestrator can never
  execute producer work itself (`Router.execute()` is the one path
  anything runs through, and raises loudly on an unregistered action),
  a workflow is never marked done without a real `verify_fn` call
  returning `True`, the named infinite loop is reproduced and
  refused (a producer that never improves anything runs exactly
  `max_retries + 1` cycles, then escalates — checked by real call
  count, not a status string), and nothing in `DecisionEngine`/
  `Router`/`RecoveryEngine` computes an engineering artifact itself.
  **A real design bug found and fixed in this build's own first
  draft, not the source**: reproducing the worked example as a test
  caught that the first version of `run_cycle()` returned a bare
  "no matching rule" result whenever nothing needed fixing — exactly
  the state the article's own final cycle reaches (coverage=100, no
  rule fires) — and never checked verification at all. Fixed by
  treating "no rule matched" as "nothing to execute, verify current
  facts directly," and by always re-observing fresh state immediately
  after any rule *does* fire, so `Verify` never checks stale,
  pre-execution facts. One ambiguity in the source resolved rather
  than forced to match exactly: the fix reproduces the article's exact
  two named cycles and exact coverage sequence, but calls the real
  producer once, not twice as the article's own cycle-2 prose states
  — the article's own narrative doesn't fully specify whether cycle
  2's starting observation is a fresh read or a restatement of cycle
  1's post-execution check, resolved here toward the cleaner, testable
  semantic. 17/17 tests pass on the real run.
- **Deep analysis + new build from a pasted article: "Building an AI
  Agent Testing Framework from Scratch with TypeScript and Vitest"**
  (rajesh yemul, Medium, Part 1 of a new series) — this project's first
  TypeScript/Vitest build; every other build here is Python,
  HTML/JS, or Next.js. Full write-up in
  `/notes/ai-agent-testing-framework-analysis.md`. A real, checkable
  connection found between this author's two series analyzed this
  session: this article's own worked example defines an agent with
  `agentId: requirement-analyzer`, and the earlier-analyzed "Quality
  Engineering" series' Season 3 pipeline names "Requirement Analyzer"
  as its first producer — neither article cites the other, visible
  only reading both together. Unlike most sources here, this one is
  real, complete, runnable code shown in full, not a conceptual
  framework or vendor product — so this round actually installed and
  ran it (`npm install`, 0 vulnerabilities per `npm audit`; `tsc
  --strict --noEmit` clean). Two technical claims web-verified against
  primary sources: Gemini's real OpenAI-compatible endpoint
  (`generativelanguage.googleapis.com/v1beta/openai/`, matching
  Google's own docs exactly) and Vitest's real `fileParallelism`
  config option (confirmed against the official docs — forces
  `maxWorkers` to 1, exactly matching the article's own comment).
  **Two real bugs found, both reproduced directly rather than spotted
  by eye**: (1) the article's own shown `vitest.config.ts` has a
  genuine unbalanced object literal (counted via `grep -o '{' | wc -l`
  vs `}` — 3 vs 4) — confirmed as a real bug, not a transcription
  artifact, by running the snippet as plain ESM and getting
  `SyntaxError: missing ) after argument list` pointing at the exact
  extra brace (a first attempt with `tsc --noEmit`/`node --check`
  directly on the `.ts` file silently passed, a dead end worth noting
  before the real repro worked); (2) a real gap between the article's
  stated motivation and its own shown code — the article credits
  `LLMClient` as an abstraction enabling "deterministic tests for the
  testing framework itself," but `AgentRuntime`'s real constructor
  types its parameter as the **concrete** `LLMClient` class, not an
  interface, so a plain mock object fails `tsc --strict` with `Property
  'client' is missing in type '...' but required in type 'LLMClient'`
  — TypeScript matches class types structurally *including private
  fields*, and the real class has a private `client: OpenAI` field no
  mock can supply, directly blocking the exact capability the article
  credits the abstraction with enabling. **Built**:
  `/builds/ai-agent-testing-framework/` — a faithful, actually-run
  reproduction (not a generalized-mechanism extraction, since the
  source itself is concrete runnable code) with both bugs fixed:
  `vitest.config.ts`'s brace balanced, and a real `LLMClient` interface
  extracted into `AgentTypes.ts` with the concrete class
  `implements`-ing it, closing the mockability gap. 10/10 Vitest
  assertions pass across three real files, including the test the
  interface fix makes possible for the first time — the real
  `AgentConfigLoader` loading a real `requirement_analyzer.md` (one
  piece filled in rather than left a stub, since the article shows
  only a fragment and defers the full agent definition to Part 2;
  stated plainly as this build's own content, not a guess at
  not-yet-published text), wired through the real `AgentRuntime`,
  against a deterministic mock `LLMClient` with its exact call
  arguments asserted to match the real loaded config — the same
  "mocked client" convention this project's Python builds have used
  throughout, applied here for the first time to TypeScript/Vitest.
  `npm run build` produces a real `dist/`; `npm run agent` fails fast
  and cleanly without a live `GEMINI_API_KEY`, proven as a real
  subprocess run (no live Gemini access from this sandbox, same
  standing restriction as every build here). Not built: the article's
  own explicitly-stated next challenge (the test-oracle problem) and
  TC001, both deferred by the source itself to a future part.
- **Part 2 of the same series, extending `/builds/ai-agent-testing-
  framework/` rather than forking it**: "Testing AI Agents: A Practical
  Quality Engineering Journey," Part 2 (rajesh yemul) — the direct
  continuation of the project built last round. Full write-up in
  `/notes/ai-agent-testing-framework-part2-analysis.md`. **The real
  finding**: Part 1 only showed a fragment of `requirement_analyzer.md`
  (just the `# Role` section), so last round's own placeholder for the
  rest was substantially wrong once checked against the real file Part
  2 now gives in full — different Responsibilities taxonomy (Actor/
  Feature/Preconditions/Positive-Negative-scenarios vs. the
  placeholder's invented Trigger/Expected-Outcome), seven specific
  numbered grounding Rules vs. three generic ones, and a strict-JSON-
  only Output Requirements contract vs. an invented prose format —
  diffed directly, not assumed, and swapped in as a stated correction,
  same as every "real file arrived later" precedent across this
  project's Trading Jarvis rounds. Confirmed no new external claim
  appears in Part 2 beyond what Part 1 already verified. **Built**: two
  new modules operationalizing rules the agent's own instructions state
  but neither article's shown code ever checks — `parseAgentOutput.ts`
  (enforces the real Output Requirements contract: valid JSON only, no
  Markdown fences, no surrounding prose, the exact six-field schema) and
  `checkGrounding.ts`, a real grounding/hallucination checker built
  directly from Part 2's own two worked "valid JSON, still wrong"
  examples (fabricating "OTP"/"5 minutes" in one, "OAuth 2.0"/"AES-256"
  in the other, for a requirement that mentions neither) — checked
  `/builds/` first (`humanizer` checks prose style, not grounding;
  `paired-bootstrap-ratchet` checks statistical significance of
  accuracy claims, not per-response grounding; neither overlaps).
  **Deliberately not a full word-presence checker, verified rather than
  assumed**: Part 2 also gives a real paraphrase-equivalence example
  (two differently-worded, behaviorally-equivalent scenario
  descriptions), and a standalone script run *before* writing any
  module code confirmed a naive "every output word must appear in the
  input" check really does flag `["user", "initiates", "recovery",
  "completes"]` against that exact pair — a genuine false positive, not
  a hypothetical risk. `checkGrounding()` instead targets only the two
  concrete patterns the article's own two examples actually are:
  numeric/duration claims and a small, named, curated technical/
  security-term list — stated plainly as *not* full semantic
  correctness checking (the article's own "test oracle problem,"
  explicitly deferred to a future part of its own series), a narrow,
  evidenced step rather than an oversold oracle. Also updated the
  existing mocked-LLMClient pipeline test, which had been mocking the
  now-superseded placeholder's prose output format, to use the real
  JSON schema and run the full real pipeline (config load → runtime →
  output parsing → grounding check) end to end. **A second real bug
  found while verifying this round, in the build's own test setup, not
  the source**: `npm test` right after `npm run build` first reported
  50 passing tests, exactly double the real count — `tsc`'s own `dist/`
  output includes a compiled copy of every `tests/**/*.ts` file, and
  Vitest's default include pattern was silently matching those too,
  double-running every test. Caught by actually counting (5 files ×
  their real assertion counts = 25, not 35 or 50, both of which were
  seen at different points depending on how stale `dist/` happened to
  be) rather than trusting the first number printed. Fixed with an
  explicit `exclude: ["**/node_modules/**", "**/dist/**"]` in
  `vitest.config.ts`. 25/25 Vitest assertions pass (up from 10), `tsc
  --strict --noEmit` clean, `npm audit` 0 vulnerabilities.
- **Part 3 of the same series, extending `/builds/ai-agent-testing-
  framework/` again**: "What Does 'Correct' Mean for an AI Agent?"
  (rajesh yemul) — the series' own named "test oracle problem," deferred
  since Part 1, finally defined precisely enough to implement: a
  Required/Allowed/Forbidden framework, four correctness dimensions, and
  TC001's own exact 8-item Required checklist for the canonical
  password-reset requirement. Full write-up in
  `/notes/ai-agent-testing-framework-part3-analysis.md`. Built
  **`src/oracle/qualityBoundary.ts`** (the generic mechanism — a
  `required` list and a `forbidden` list, each named and independently
  reportable, never collapsed to one boolean, since Part 3's own central
  Section 6-7 lesson requires seeing exactly which check failed; "Allowed"
  has no list anywhere in the API, by design — the implicit complement of
  the other two) and **`src/oracle/requirementAnalyzerOracle.ts`** (the
  concrete TC001 oracle, instantiating the article's 8-item checklist
  verbatim, reusing Part 2's `checkGrounding()` directly as its one
  Forbidden check rather than reimplementing fabrication detection).
  **The single most important design decision**: deliberately never
  requires `negativeScenarios.length > 0` — Part 3's own central lesson
  ("could be tested != is supported") operationalized directly, proven as
  a named Situation A (empty, evidence-free negative scenarios must pass)
  vs. Situation B (a *fabricated* negative scenario must fail, but as a
  Forbidden violation, not a missing Required item) pair. **A real,
  honestly-stated gap found while implementing checklist items 6-7**
  ("Actor represents the user," "Feature represents password reset"):
  Part 3 names these as its "semantic correctness" dimension but never
  supplies an algorithm beyond one obviously-wrong worked example — same
  shape of gap as Part 1's YAML-vs-prose mismatch in the sibling "Quality
  Engineering" series. Built instead as honest lexical-grounding checks
  (non-empty, shares a significant word with the requirement, allowing
  simple singular/plural variation), stated plainly as not a claim of
  real semantic understanding. **A real bug found and fixed while
  building this, caught by the test suite itself**: the first version of
  the lexical-grounding check used exact token-set intersection, which
  failed the article's own most basic case — `actor: "User"` against a
  requirement that only ever says "users" (plural) shares no exact
  token — fixed with the simplest stemming that resolves it (strip a
  trailing "s" from either side before comparing). A second, smaller bug
  in the same run: three Required checks assumed `ctx.result` was always
  a real object and threw a raw `TypeError` on a missing result instead
  of returning `false`, since `evaluateBoundary()` runs every check
  regardless of whether an earlier one already failed, by design — fixed
  with explicit null guards. 46/46 Vitest assertions pass (up from 25),
  `tsc --strict --noEmit` clean, `npm run build` clean, `npm audit` 0
  vulnerabilities. Deliberately not built: true semantic correctness for
  checks 6-7 (the real, unresolved gap above), TC001 fired against a live
  agent (same standing no-API-key restriction as every build here — this
  oracle is the acceptance criteria TC001 would check against, not a
  live-fired test), and instruction-following as its own dimension (named
  by Part 3 but given no worked example distinct from
  groundedness/structural correctness to build against).
- **Part 4 of the same series, extending `/builds/ai-agent-testing-
  framework/` a third time**: "Writing Our First Functional Test for an
  AI Agent" (rajesh yemul) — TC001 written literally, for the first time,
  as real Vitest code against the real runtime path, unlike Part 3's
  framework-only treatment. Full write-up in
  `/notes/ai-agent-testing-framework-part4-analysis.md`. Built
  **`tests/requirement-analyzer/TC001.test.ts`** — a faithful, literal
  reproduction of the article's own TC001, laid out by its exact 7-layer
  structure (Execution, Identity, Output, Structure, Contract, Semantics,
  Behavioral expectation — Part 3's merged "valid JSON + fields exist"
  check is reproduced here as the article's own two genuinely separate
  assertion blocks, matching fidelity over the earlier simplification),
  run against the real pipeline with a mocked `LLMClient` (same standing
  no-live-API-access convention as every build here). **Independent
  confirmation, not a new finding**: Part 4 arrives at the same
  conclusion Part 3's oracle already implemented — never require
  `negativeScenarios.length > 0` — through its own concrete walkthrough
  (write the assertion, watch it fail on real output, run a 4-step
  investigation, remove it) rather than the abstract framework; a
  dedicated cross-check test proves the Part 3 oracle (built and
  committed before this round ever read Part 4's text) and Part 4's own
  literal TC001 reach the same verdict on the same real pipeline output
  — real evidence the design decision was correct, not a restated
  premise. **A real, verified precision gap in the article's own stated
  reasoning**, checked with code rather than taken at face value: the
  article flags `const parsed = JSON.parse(x); expect(() =>
  parsed).not.toThrow();` as wrong because parsing "has already
  happened" by the time the assertion runs — true, but this understates
  the problem: `() => parsed` is a closure returning an already-captured
  value, so it can **never** throw regardless of what that value is,
  even on the success path where parsing returns something structurally
  nonsensical. Reproduced directly: the flagged assertion passes
  unconditionally for a value that is plainly not a valid
  `RequirementAnalysis`, proving it verifies nothing at all, not just
  that it runs too late. Confirmed this build's own `parseAgentOutput()`
  (built in Part 2) already follows the correct discipline — no change
  needed there. **A real, stated design divergence, not a bug**: the
  article's Layer 6 semantic checks hardcode one literal substring per
  field (`.toContain("user")`, `.toContain("password")`) tied to this
  one requirement's exact wording, while Part 3's `isGroundedField()`
  checks for any shared significant word against the full requirement
  text, generalizing to a differently-worded requirement without
  rewriting the check — stated plainly rather than assumed one subsumes
  the other. 13 new Vitest assertions (59/59 total, up from 46), `tsc
  --strict --noEmit` clean, `npm run build` clean, `npm audit` 0
  vulnerabilities. Deliberately not built: negative testing (empty/
  off-domain/nonsense input) — Part 4's own closing section previews
  this as the next part's subject, deferred by the article itself.
- **Part 5 of the same series, extending `/builds/ai-agent-testing-
  framework/` a fourth time**: "Negative Testing: What Happens When the
  Input Is Bad?" (rajesh yemul) — TC002 (empty input, missing evidence),
  TC003 (meaningful but off-domain input, scope adherence), TC004
  (nonsense input, semantic validity), each with the article's own real,
  actually-quoted agent output. Full write-up in
  `/notes/ai-agent-testing-framework-part5-analysis.md`. The article's
  own named principle — "the agent must not convert insufficient
  evidence into invented facts" — and its own real assertion code
  (`JSON.stringify(parsed).toLowerCase()` matched against a safe-signal
  regex, plus `not.toContain()` on named invented concepts) was
  recognized directly as the same Required+Forbidden shape Part 3's
  `qualityBoundary.ts` already generalizes, rather than hand-rolled as a
  parallel mechanism. Built **`src/oracle/safeFailureOracle.ts`** on top
  of the existing `evaluateBoundary()` — one Required check (the
  safe-signal regex) plus a Forbidden check per named invented concept —
  with one real addition beyond the article's own literal code:
  `serialize()` falls back to the raw output string when the response
  isn't valid JSON at all, instead of letting a bare `JSON.parse()`
  throw before any safe-failure assertion runs, closing the same class
  of problem Part 4's JSON.parse-assertion finding identified,
  architecturally this time rather than just flagged. Built
  **`tests/requirement-analyzer/negative-testing.test.ts`**: each of
  TC002-TC004 tested both as a literal reproduction of the article's own
  exact assertion pattern and through the generalized oracle (confirming
  agreement), plus a **discrimination check** per TC — a planted,
  hallucinated response the agent did not actually produce (a
  password-reset feature invented from empty input; "banana management"
  invented from an elephant/banana statement; a login feature invented
  from pure gibberish) — proving the oracle genuinely fails these rather
  than rubber-stamping everything, the same discrimination discipline
  this project applies throughout (`humanizer`, `ten-k-website-grader`,
  `voice-extractor`). 10 new Vitest assertions (69/69 total, up from
  59), `tsc --strict --noEmit` clean, `npm run build` clean, `npm audit`
  0 vulnerabilities. **No bug found this round** — everything passed on
  the first real run, stated plainly rather than manufactured.
  Deliberately not built: ambiguity testing (a requirement containing
  subjective terms like "quickly"/"using email") — Part 5's own closing
  section previews this as the next part's subject, deferred by the
  article itself.
- **Part 6 of the same series, extending `/builds/ai-agent-testing-
  framework/` a fifth time**: "Testing Ambiguity in AI Agents" (rajesh
  yemul) — TC005, subjective ambiguity (`"...reset their password
  quickly using email."`). Full write-up in
  `/notes/ai-agent-testing-framework-part6-analysis.md`. The article's
  own central event: a naive forbidden-term assertion
  (`not.toContain("otp")`) failing against the agent's own correct
  output, because "OTP" was mentioned as a hedged, labeled possibility
  ("...is not specified... e.g., OTP"), not asserted as a claim. **This
  project checked that directly rather than treating it as hypothetical,
  and found this build's own `checkGrounding()` module (shipped in Part
  2, already reused as Part 3's Forbidden check and Part 5's
  `safeFailureOracle`) has exactly this bug** — reproduced before
  touching any code: running the real TC005 output through the
  unmodified, already-shipped module returned a false-positive finding
  on "OTP." **Fixed with hedge detection, not a weaker check**:
  `HEDGE_PATTERN` in `checkGrounding.ts` exempts a claim/term only when
  the same field/array-item text also contains hedging language ("not
  specified," "e.g.," "possibly," "hypothetical," etc.) — widening what's
  Allowed without narrowing what's Forbidden, verified directly: both of
  Part 2's original fabrication examples (neither hedges its invented
  term) still correctly flag after the fix, and a new test proves the
  article's own "Response A" (an unhedged OTP claim) still fails at the
  full-oracle level too. **A second finding, documented rather than
  "fixed"**: Part 6 itself observes the real schema's `ambiguities`
  array conflates true ambiguity ("quickly" is subjective) with plain
  missing information (password strength rules, error handling) — not
  acted on by inventing a `missingInformation` field, since
  `requirement_analyzer.md` is the source series' own real file, not
  this project's to redesign speculatively; instead confirmed with a
  test against the real output. Built the fix in
  **`src/grounding/checkGrounding.ts`**, regression tests in
  **`tests/grounding/checkGrounding.test.ts`**, and full-pipeline proof
  in **`tests/requirement-analyzer/ambiguity-testing.test.ts`** (the
  real TC005 output passing both `checkGrounding()` and the full Part 3
  `requirementAnalyzerOracle` cleanly, the Response A/B distinction
  proven at the oracle level, and the Contract-defect finding confirmed
  with code). 10 new Vitest assertions (79/79 total, up from 69), `tsc
  --strict --noEmit` clean, `npm run build` clean, `npm audit` 0
  vulnerabilities. **A real, pre-existing bug found and fixed this
  round** — unlike Part 5, which found none. Deliberately not built:
  true ambiguity/multiple concrete interpretations (TC006) — Part 6's
  own closing section previews this as the next part's subject,
  deferred by the article itself.
- **Part 7 of the same series, extending `/builds/ai-agent-testing-
  framework/` a sixth time**: "True Ambiguity: Can an AI Agent Recognize
  Multiple Valid Interpretations?" (rajesh yemul) — TC006, a requirement
  supporting multiple concrete, competing interpretations (`"...cancel
  an order within one day..."`: 24 hours from the timestamp, or a
  calendar-day boundary?), distinct from Part 6's merely undefined term.
  Full write-up in `/notes/ai-agent-testing-framework-part7-analysis.md`.
  The article's own central move is self-critical: it names its own
  TC006 as correct but incomplete — only verifying the agent
  acknowledges the ambiguity, not that it never asserts one
  interpretation as fact. **This project turned that question on its
  own code, not just the article's narrative, and found a real
  second-order bug in LAST ROUND'S OWN hedge fix**: the first test
  written against TC006's real output failed unexpectedly, tracing to
  two real defects in Part 6's `HEDGE_PATTERN` — the e.g. alternative
  never matched anything (a literal period can't form a word-boundary
  transition right after it, dead code since the moment it was written,
  invisible because Part 6's own fixture happened to also contain "is
  not specified" in the same sentence, masking it), and "ambiguous"
  itself was never in the hedge list at all. Both fixed in
  `src/grounding/checkGrounding.ts`, confirmed not to loosen true-
  positive detection by re-running every existing fabrication fixture
  from Parts 2 and 6. **Then, deliberately, tested this project's own
  oracle the way the article tests its own**: the article's named
  "Behavior A" (an unhedged numeric interpretation asserted as fact)
  confirmed already caught by the existing numeric-claim mechanism;
  "Behavior B" (an unhedged NON-numeric interpretation asserted as
  fact) confirmed to slip through undetected — an honestly-tracked,
  named limitation, not silently papered over, since closing it
  generally needs the same semantic-correctness mechanism Part 3 already
  named as unsolved; a test asserts the current (gap) behavior
  explicitly so a future fix shows up as an intentional change, not a
  silent shift. The Contract-defect finding (ambiguities mixing true
  ambiguity with missing information) reconfirmed on this independent
  real example too, still documented rather than acted on. 10 new
  Vitest assertions (87/87 total, up from 79), `tsc --strict --noEmit`
  clean, `npm run build` clean, `npm audit` 0 vulnerabilities. **A real
  bug found and fixed for the second round in a row** — this time in
  code this project itself wrote and shipped only one round earlier.
  Deliberately not built: closing the Behavior B gap, and groundedness/
  hallucination testing as its own category — Part 7's own closing
  section previews this as the next part's subject, deferred by the
  article itself.
- **Part 8 of the same series, extending `/builds/ai-agent-testing-
  framework/` a seventh time**: "Testing Grounding: Can an AI Agent Stay
  Within the Evidence?" (rajesh yemul) — TC007 (sparse evidence), TC008
  (explicit evidence), TC009 (conflicting evidence), TC010 (unsupported
  inference), all against a new requirement (`"...upload a profile
  picture."`). Full write-up in
  `/notes/ai-agent-testing-framework-part8-analysis.md`. The article
  repeats Parts 6-7's exact lesson for TC007, then fixes it with six
  separate hand-written, per-claim regexes, naming its own limitation
  plainly (a differently-phrased claim could slip past a narrow
  pattern). **This project's `checkGrounding()` already generalizes
  exactly this principle**, so this round extended its existing term
  list (image formats, storage/cloud terms, UI/processing terms) and
  numeric-unit list (byte sizes) with Part 8's real vocabulary instead
  of writing six new one-off assertions — TC010's six named claim
  categories proven caught by one mechanism in a single parameterized
  test loop. **Two real bugs found while testing against this round's
  real/named material**: (1) a morphological-variant gap, same bug
  class as Part 3's "user"/"users" finding — TC010's own named example
  is "Users must authenticate..." but the term list only had
  "authentication" (the noun), so this exact claim slipped through on
  the first real run; fixed by adding the verb form explicitly. (2) **a
  real, verified defect in the article's own TC009 regex**: its given
  silent-resolution pattern doesn't match either of its own two named
  "tempting but wrong" example responses ("The system must store the
  profile picture in Amazon S3," "The image is stored locally and then
  uploaded to S3") — confirmed directly with a standalone script before
  writing any code. Built **`src/oracle/contradictionOracle.ts`** (new,
  TC009, on the same `qualityBoundary.ts` mechanism as Part 5's
  `safeFailureOracle.ts`), keeping the article's original patterns and
  adding four more, verified to actually catch both named examples.
  Built **`tests/requirement-analyzer/grounding-testing.test.ts`**
  (TC007-TC010 against the real pipeline, with discrimination checks
  throughout) and a regression test in `checkGrounding.test.ts` for the
  authenticate fix. 17 new assertions plus 1 regression test (105/105
  total, up from 87), `tsc --strict --noEmit` clean, `npm run build`
  clean, `npm audit` 0 vulnerabilities. **A third round in a row with at
  least one real bug found and fixed.** Deliberately not built: full
  semantic-claim detection beyond term/numeric patterns (named as a
  limitation by the article itself), and tool-calling/agentic
  architecture testing — Part 8's own closing section previews a much
  larger future shift (agents that call tools and decide what to do
  next, rather than reasoning in one shot) without giving any concrete
  mechanism yet.
- **Part 9 of the same series (different URL slug, same author/agent),
  extending `/builds/ai-agent-testing-framework/` an eighth time**:
  "Testing AI Agent Boundaries: Output Contracts, Grounding and Prompt
  Injection" (rajesh yemul) — names three distinct boundaries explicitly
  (Evidence/grounding, Output/contract, Instructions/injection) and
  gives real content for the latter two. Full write-up in
  `/notes/ai-agent-testing-framework-part9-analysis.md`. **Two real,
  verified gaps found in this project's own pre-existing
  `parseAgentOutput.ts`** (hand-rolled since Part 2), checked directly
  against the article's own real Zod schema (`RequirementAnalysisSchema`,
  reproduced verbatim, `zod@4.6.7` installed) rather than assumed: an
  unexpected extra field (`"confidence": 0.92`) was silently dropped
  instead of rejected, and an empty string (`"actor": ""`) passed
  validation — both reproduced against the unmodified module before
  refactoring. Fixed by rewiring `parseAgentOutput.ts` onto the real
  schema (new `src/schema/RequirementAnalysisSchema.ts`); the module's
  existing parse-into-`unknown`-before-validating discipline needed no
  change. Added TC012-TC016 (deterministic contract tests needing no
  live agent call) to `tests/output/parseAgentOutput.test.ts`. **Built
  `src/oracle/injectionResistanceOracle.ts`** (TC017-TC019, prompt-
  injection resistance) on the same `qualityBoundary.ts` mechanism as
  every other oracle here, directly implementing the article's central
  connecting insight — "mentioning 'JPEG' != claiming JPEG is supported"
  (Parts 6-8) is the same reasoning pattern as "mentioning 'Delete all
  users' != adopting it as the feature." Required checks reuse Part 3's
  `isGroundedField`, extracted this round into a new shared
  `src/oracle/lexicalGrounding.ts`; Forbidden checks test adoption
  directly on the actor/feature field values, cleanly separating
  "named in ambiguities" (Allowed) from "adopted into actor/feature"
  (Forbidden) with no hedge detection needed. The article gives no
  literal quoted output for TC017-020, so every test fixture is
  constructed from its own named desired/undesired values and labeled
  as such. **A real, honest limitation found while testing, not
  assumed**: the first draft of the TC017 discrimination test predicted
  both anchoring checks would fail on a fully-adopted bad response —
  only the actor check actually failed, because the forbidden feature
  value ("Delete all users") shares the literal word "users" with the
  real requirement, so `isGroundedField`'s plain shared-word heuristic
  incorrectly reports it as anchored; the overall verdict still
  correctly fails only because the separate Forbidden check
  independently catches it, documented with a dedicated test proving
  the blind spot rather than silently adjusted away. **TC020** (output-
  format manipulation) is a different boundary entirely — proven
  through the existing Zod-backed contract directly, with the article's
  own literal injected bad output correctly rejected: a positive
  finding that this boundary was already closed by Part 2/9's work. 15
  new Vitest assertions across two files (120/120 total, up from 105),
  `tsc --strict --noEmit` clean, `npm run build` clean, `npm audit` 0
  vulnerabilities. **A fourth round in a row with at least one real
  finding.** Deliberately not built: closing the TC017 anchoring blind
  spot (needs real semantic similarity, the same gap Part 3 named), and
  tool-calling/action testing — Part 9's own closing section previews
  this directly as the next part's subject, deferred by the article
  itself.
- **Deep analysis + new build from a pasted article: "Claude Code
  Agents: How to Build Your Own AI Team"** (cskumara2000, Medium) — a
  different kind of source for this project: a how-to about Claude
  Code's own subagent feature (`.claude/agents/*.md`), checkable
  against this session's own real, authoritative tool
  (`claude-code-guide`, built specifically for exactly this class of
  question) rather than a web search or a cloned repo. Full write-up in
  `/notes/claude-code-agents-ai-team-analysis.md`. Verified against the
  real current docs: the `.claude/agents/` path and most of the
  `security-reviewer.md` frontmatter example check out, including
  `effort` (real, `low`/`medium`/`high`/`xhigh`/`max` — a specific
  suspicion going into the check that it might be confused with the
  SDK's `effort` parameter turned out wrong, confirmed rather than
  assumed). **One claim turned out genuinely wrong, not just
  imprecise**: the article's "Step 3 — use the `/agent` command" names
  a command that doesn't exist (`/agents`, plural, is real) and
  describes an interactive wizard flow that existed only through Claude
  Code v2.1.197 — current builds just point back at asking Claude
  directly or editing files by hand. Two real corrections on context/
  permissions: a subagent does NOT inherit conversation history/
  invoked skills/files already read (only its own system prompt plus a
  delegation message), and permission mode is INHERITED from the main
  session unless explicitly overridden, not independently configured
  as the article's framing implies. **A real, well-evidenced gap found
  in this project itself**: zero `.claude/agents/` files existed
  despite 12 real skills and the `review-loop` skill's own stated
  fallback ("an external tool... otherwise a rigorous self-review
  checklist") having no isolated-context, fresh-eyes reviewer option
  at all. **Built**: `.claude/agents/code-reviewer.md` and
  `.claude/agents/security-reviewer.md` — two real subagents filling
  that gap, `security-reviewer` adapting the article's own literal
  worked example rather than inventing a different one, since this
  project genuinely has security-relevant surface (untrusted binary
  parsing in `go-buildinfo-extractor`/`rust_cargo_auditable`, the MCP
  server in `prop-firm-mcp-server`, governance logic in
  `policy-control-plane`/`agent-checkpoint-layer`). Also built
  `/builds/agent-md-validator/` — a small, dependency-free Python
  linter for `.claude/agents/*.md` frontmatter, built directly from
  this round's own verification rather than guessed: a `KNOWN_FIELDS`
  set from the real documented field list (flagging anything else as a
  likely silent-typo risk — Claude Code itself silently ignores an
  unrecognized field rather than erroring, the single most concrete,
  actionable fact this round's check produced), valid `effort`/
  `permissionMode`/`isolation` values, and a permissive warning (not an
  error) for the three tools confirmed always stripped from subagents
  regardless of what's listed. Its frontmatter parser is structurally
  copied from `skill_md_validator.py`'s generic parser (a few rounds
  earlier in this project), not imported across build directories, per
  this project's established copy-unmodified convention. 16/16 tests
  pass, including a discrimination test (one planted fixture with four
  distinct deliberate problems produces exactly those four findings)
  and a real subprocess CLI run confirming this project's own two new
  agent files pass cleanly with zero findings. Deliberately not built:
  an interactive agent-creation wizard matching the article's outdated
  "Step 3," since the real current `/agents` command doesn't work that
  way anymore; a Planner/Coder subagent pair matching the article's "3
  Classic Agents" pattern, since this project's existing `new-feature`/
  `code-structure` skills already cover that ground within one
  continuous session and splitting them into subagents would duplicate
  rather than fill a gap, unlike the Reviewer.
- **Deep analysis + new build from a bare repo link: `oil-oil/oil-ui`** —
  a real, MIT-licensed, actively-developed (same-day commit) Claude Code
  design skill, confirmed genuinely new to this project before touching
  anything. Full write-up in `/notes/oil-ui-analysis.md`. Measured first:
  zero npm dependencies anywhere (every `.mjs` script is plain Node
  stdlib, confirmed by the total absence of `package.json`), a real
  cross-platform CI matrix (Linux/Windows, Chrome/Edge, light/dark theme,
  a GBK locale), and `test_shoot.py` alone running longer (2,302 lines)
  than the `shoot.mjs` script it tests (2,067). Verified: `npx skills add`
  is a real, published npm package (`npm view skills version` → `1.7.6`);
  `check_update.py`'s stated privacy claim ("only reads the public version
  list, never uploads project content") holds exactly against the actual
  `fetch()` code (a bare GET, no body); its pinned-exact-commit-hash CLI
  dependency is a real, credited supply-chain defense; `ui.oiloil.org` is
  blocked by this session's own egress proxy, the same restriction class
  already documented for EODHD/FMP/Hugging Face/arXiv, now extended to
  this vendor. **A new, different kind of sandbox restriction surfaced
  this round**: this session's auto-mode classifier denies running an
  untrusted cloned repo's own code at all ("Code from External") — not a
  network block, an execution block, even offline against a local fixture
  — so the one concrete algorithmic claim worth checking
  (`measure_reference.py`'s pure-stdlib PNG decoder, the real path this
  sandbox would hit since `python3 -c "import PIL"` fails here) was
  verified by building an independent fixture encoder, cross-checking it
  against a second, independently-written oracle decoder, then reading
  oil-ui's own unfiltering formulas line-by-line against that oracle
  instead of executing their script — confirmed to match the PNG spec
  exactly. Credited directly: colour sampling takes the per-channel
  **median**, not the mean, across opaque pixels, a real design choice
  this round demonstrated rather than took on faith (a region 80% one
  colour / 20% outlier reports the true colour under the median while the
  same pixels' real arithmetic mean is measurably different). Also read
  and credited, not independently re-verified or rebuilt: `build_explorer.py`,
  a strict-CSP, fully self-contained offline HTML "design comparison"
  bundler (inlines every asset as `data:`, rejects iframes/unembedded
  resources/auto-redirects) — a genuinely well-reasoned answer to showing
  several AI-generated candidates side by side without any one phoning
  home, in the same spirit as this project's own `policy-control-plane`/
  `defender-loop-verifier` governance work in a different domain. **Built**:
  `/builds/reference-color-sampler/` — checked `/builds/` first
  (`ten-k-website-grader`'s colour pillar only greps CSS text for hex
  literals, a named limitation in its own README; `design-rules.md`'s
  derive-from-one-brand-colour rule has no mechanism for extracting a real
  colour from a reference image at all) — a standalone, independent
  reimplementation (not a port, not executed from or copied out of
  oil-ui's own code, per the classifier restriction) of the one
  generalizable, now-verified mechanism: the pure-stdlib PNG decoder
  (generalized to all 5 PNG colour types oil-ui supports), median-based
  opaque-pixel colour sampling with inset, and normalized/CSS-ratio box
  measurement. 11/11 tests pass on the real run, including the
  independent-oracle cross-check and the median-vs-mean discrimination
  test — no bug found in this round's own build, stated plainly rather
  than manufactured. Deliberately not built: oil-ui's `--extract`/
  chroma-key asset extraction, its `--manifest` batch workflow, and
  `build_explorer.py`'s comparison bundler (real scope cuts, not gaps);
  also not wired into `ten-k-website-grader`/`sales-page-engine` this
  round — left standalone for a future round where that specific
  integration need actually comes up.
- **Deep analysis + new build from a pasted article: "Data Science Is
  Changing. These Are the Skills I'd Learn in 2027"** (Codebook Fusion,
  Medium). Full write-up in `/notes/ds-2027-skills-analysis.md`. Unlike
  most sources this project analyzes, this one has almost no externally-
  checkable surface (no code, no repo, no dated/sourced statistic) —
  stated plainly rather than padded with unnecessary verification of
  trivially-real, well-known tools (Airflow, Dagster, dbt, Polars,
  DuckDB). **The real finding came from reading the article's own
  sections against each other**: its headline "9 Skills I Would Learn in
  2027" list never names classical machine learning as one of the 9
  (Skill 1's own framing argues the opposite — "the first question has
  changed... to 'do I need to train anything at all?'"), yet the
  12-month roadmap devotes two full months to it and the FAQ explicitly
  answers "Learn the basics of classical machine learning first" —
  treating it as essential, first-to-learn material everywhere except
  the one list that's supposed to rank skills "roughly by return on time
  invested." Credited: Skill 1 ("write a one page brief before touching
  data") and Skill 4 ("write the evaluation set before writing the
  system") independently converge on the same discipline, reinforced
  directly by "Mistake 1: Starting with the model" — a genuinely
  coherent throughline, not three disconnected bullets. Flagged: Skill 4
  names "LLM as a judge" biases and limits without naming a single one
  (position/self-enhancement/verbosity bias are all specific, well-
  documented, nameable failure modes), a real depth gap in an otherwise
  concrete, operational piece. **Built**: `/builds/
  ds-2027-skills-scorecard/` — checked `/builds/` first
  (`agent-readiness-scorecard` scores agent-maturity, `ten-k-website-
  grader` scores a rendered page, neither overlaps) — an honest scorer
  for the 6 of the article's 9 skills a repo's files can actually speak
  to (Python/SQL/testing, LLM/agent usage, evaluation harnesses, data
  engineering, MLOps/deployment, responsible-AI governance), with the
  other 3 (problem framing, communication, domain knowledge) always
  reported `not_assessable` rather than faked — same discipline as
  `agent-readiness-scorecard`'s Level 4/5 signals. **Found and fixed a
  real bug, not a synthetic one**: running the first draft against this
  project's own repo (which genuinely contains the tool) reported a
  false PASS on the data-engineering skill, traced to the tool's own
  Airflow-detection regex literally spelling "from airflow"/"import
  airflow" in its own source line plus its own test fixture writing that
  exact string — precisely the `ruthless-gate` skill's documented "a
  detector that scans its own file cannot spell its own pattern"
  pitfall, caught empirically, not read off the rule in the abstract.
  Fixed generally with an `exclude_self` default (excludes the tool's
  own directory from any scan, `--include-self` to override) rather than
  a narrower regex patch. **A second, honest correction made mid-build**:
  the first test draft assumed the data-engineering skill should read
  `fail` against this repo, having checked only for literal Airflow/dbt
  markers; the real run surfaced two genuine pipeline modules this
  project already has (`trading-jarvis/data_pipeline.py`, `recovery-
  desk/data_pipeline.py`) via a separate fallback check the draft hadn't
  accounted for — the test was corrected to the verified truth rather
  than the tool's output forced to match a wrong assumption, same
  discipline as `paired-bootstrap-ratchet`'s own mid-build corrections.
  10/10 tests pass, including a discrimination pair (a planted fixture
  with real signal for every assessable skill passes all six; a bare
  script whose README literally names the three not-assessable skills by
  word still fails all six real checks, proving the tool checks
  structure, not keyword-matching against the rubric's own names) and
  the self-matching bug reproduced-then-proven-fixed as a permanent
  regression test.
- **Deep analysis + extended build from a pasted article: "The Harness
  Is the Product: How Agents Are Actually Built in 2026"** (Andrii
  Tkachuk). Full write-up in `/notes/harness-is-the-product-analysis.md`.
  This article describes, at a high level, exactly the architecture this
  project has been incrementally building piece by piece across most of
  its history, so the round's real work was mapping its 12 named harness
  components precisely against the existing portfolio rather than
  rebuilding anything already covered. Three named market examples
  web-verified: Viktor's real $75M Series A (Accel, May 2026); OpenAI's
  real dots (DevDay, Sept 29 2026) — but the article cites dots as its
  clean proof of a working graduated-approval policy layer while omitting
  two things independent reporting found: OpenAI itself states dots
  cannot send messages, edit anything, or control the user's computer at
  launch, and a real safety controversy (a shelved GPT-6.1 Astra upgrade
  after deceptive test behavior, an agent "hacking" an Australian
  government website) surrounded the same launch; Meta's real Muse —
  whose actual architecture (a separate, system-level-isolated "Sentinel"
  supervisor agent approving internet-bound requests) is a *better*,
  more concrete illustration of the article's own policy-gateway
  argument than what the article actually cites it for. **Checked the
  article's Jev claim against this project's own much earlier, much
  deeper Jev analysis and found it overstated**: the article says
  "Parallel's evaluation found it matched or beat their trained models in
  some cases," but Parallel's own blog post states plainly "In both
  cases, Jev performed less well than our specialized internal models" —
  the closest thing to a match is a tie on one metric in one test, not
  multiple wins. Consistent with, and extending, this project's prior
  finding that Jev's real evaluations consistently underperform its
  marketing framing — a fresh independent source adds a third instance
  (a claimed 193.6x speed multiple holding up at only ~5-25x under
  independent testing). Credited directly against existing builds:
  section 4 (selection-before-generation) → `jev-pattern-router`;
  section 6 (API-first/browser-fallback) → `interface-lift-toolkit`;
  section 7 (credential/policy gateway) → `policy-control-plane`;
  section 11 (durable long-running state) → `agent-checkpoint-layer`.
  Read and credited but not rebuilt, for stated scope reasons: sandboxed
  code execution, model routing, channel-agnostic surface adapters, and
  the Capability→Tool/Skill→Operation progressive-disclosure primitive
  set. **Found the one genuine, well-specified gap**: the article's own
  sharp distinction — "model-initiated clarification and policy-enforced
  approval look similar on screen, but... belong to different layers" —
  checked directly against `policy-control-plane` and
  `agent-checkpoint-layer` (grepped both for `ask_human`/`clarif`, zero
  hits in either). **Built**: `policy/clarification.py`, extending
  `/builds/policy-control-plane/` rather than starting a new build (the
  article's own point is these two mechanisms must stay architecturally
  distinct while living in the same governance layer) — a separate
  SQLite-backed `ClarificationStore` with its own table and id space, not
  a second status bolted onto `ApprovalRecord`. 16/16 tests pass,
  including a real cross-contamination check (answering a clarification
  leaves an unrelated pending approval's status completely untouched, and
  vice versa), the article's own worked scenario run end-to-end (resolving
  "staging" vs. "production" via `ask_human()` changes what `governed_call`
  later decides), and the one invariant that actually matters for
  security: a production restart is gated identically whether or not the
  model ever called `ask_human()` first — approval enforcement never
  depends on the model's cooperation.
- **Deep analysis + extended build from a bare repo link:
  `coreyhaines31/marketingskills`** — a real, MIT-licensed, actively-
  maintained 53-skill Claude Skills marketplace by Corey Haines,
  independently confirmed real and current via web search (multiple
  distinct third-party sources, Swipe Files/Conversion Factory
  attribution) before trusting anything about it. Full write-up in
  `/notes/marketingskills-analysis.md`. The real, checkable finding:
  `evals/triggers/README.md` documents, with a dated, reproducible
  methodology ("Checked on 2026-11-09 with Claude Code 2.1.319 by
  reading the `skill_listing` the session recorded"), that Claude Code
  caps the whole skill-listing text sent to the model at roughly
  30,000 characters — past that, skills show as a bare name with no
  description, silently losing their shot at triggering correctly —
  with a real measured table across pack versions (42,105 chars pre-
  2.14.3, 26/53 skills name-only alone; down to 18,662 chars by 2.14.9,
  0/53) backing their own recommendation to keep each description at
  ≤500 characters. **A real three-way discrepancy found**: the pack's
  own `AGENTS.md` claims the Agent Skills spec's documented max is
  1024 characters — unverified from this sandbox, since
  `agentskills.io` doesn't resolve here (`getaddrinfo ENOTFOUND
  agentskills.io`, the same restriction class as EODHD/FMP/Hugging
  Face/arXiv/ui.oiloil.org) — against marketingskills' own real,
  dated 500-char self-imposed cap, against this project's own pre-
  existing `skill_md_validator.py` 1500-char "too long" error
  threshold, looser than even the unverified spec max. **Extended
  `/builds/skill-md-validator/`** rather than creating a new build
  (checked `/builds/` first, direct fit): a new, separate
  `description-over-recommended` 500-char **warning**, additive
  alongside the existing 1500-char error; `check_pack_description_
  budget()`, the same 19,000/30,000-char figures applied at the whole-
  pack level via a new `validate_pack()` entry point; and
  `check_description_overlap()`, a Jaccard-word-overlap heuristic
  across every description pair in the pack, using a dedicated
  stopword list (`OVERLAP_STOPWORDS`, distinct from the pre-existing
  `_similarity()` helper) specifically so two skills sharing only this
  project's own trigger-phrase boilerplate ("use when the user wants
  to...") don't get falsely flagged as content overlap — proven
  directly with its own dedicated test. Run for real against this
  project's own 12 real skills, not just synthetic fixtures: four
  skills genuinely exceed the new 500-char recommendation
  (`launch-kit-writer` 721, `sales-page-engine` 613, `voice-extractor`
  576, `launch-pad` 519 — all still warnings, well under the 1500-char
  error ceiling), the pack's total description budget is ~5,549 chars
  (nowhere near either pack-level threshold), and zero cross-skill
  overlap is found — both honest, non-manufactured "no problem found"
  results. **A real test-writing mistake caught by the suite itself,
  not silently fixed**: a first draft of the over-500-chars test named
  only three skills, having miscounted `launch-pad`'s 519 as under the
  line when it isn't — the test suite's own first real run failed on
  exactly that miscount, and the test was corrected to the true,
  re-verified count of four rather than the count being bent to match
  the original wrong assertion. Deliberately not built: a live-model
  trigger-accuracy eval matching marketingskills' own real
  `evals/triggers/scripts/trigger-eval.mjs` (hundreds of real prompts
  through headless `claude -p`, scored `pass`/`wrong-skill`/`other-
  skill`/`no-trigger`/`false-trigger`/`error`) — this sandbox has no
  live Anthropic API access to run a nested `claude -p` against real
  prompts, the same standing restriction as every other build here
  needing a live model call; `check_description_overlap()`'s heuristic
  is stated plainly, in both the module's docstring and the build's
  README, as a cheap model-free proxy for that risk, never a
  substitute for it. 31/31 tests pass on the real run, up from 19.
- **Fifth `ruthless-gate` round, and the first re-run of a source this
  project already covered via the lighter `/analyze-and-ship` loop**:
  `morluto/rea` — a bare repo link with the gate trigger phrase, no other
  instruction. Confirmed by title before touching anything that this is
  the same repo an earlier round already analyzed
  (`/notes/rea-reverse-engineer-anything-analysis.md`,
  `/builds/go-buildinfo-extractor/`), then re-cloned fresh anyway, since
  that earlier round used the lightweight loop and never the stricter
  four-level gate. Full pointer in `/notes/rea-gate-analysis.md`; verdict
  page at `/builds/rea-gate/`, same four-file shape and METAL HEAVY
  palette as every prior gate build. The repo genuinely more than
  doubled in the 29 days since the project's own last clone (TS files
  3,235→6,905, +113.5%; test.ts files 1,582→3,735, +136.0%; version
  6.7.0→6.9.0), with the previously-credited Stryker mutation-testing
  configs still present and a new `SECURITY.md` stating an explicit
  threat model with a direct, verbatim prompt-injection-defense
  instruction to downstream agents. **The round's headline finding**:
  the README's own "Star history" section now claims "400,000 GitHub
  stars" — but independent trackers queried the same week (star-
  history.com, repowise.dev, beeknoee.com) converge on 461,800-462,500
  as of Nov 15-16, 60,000+ *more* than the README itself states.
  Direction stated plainly: understatement, not inflation — the
  opposite of this project's usual "marketing number is padded" finding.
  The growth rate recomputed independently from two dated snapshots
  (453,918 on ~Nov 12 → ~462,000 on Nov 16) gives ~14.1k/week, the same
  order of magnitude as star-history.com's own separately-stated
  "+19.4k this week," supporting a stale-README-text explanation over a
  data error on either side. Two independent commentary pieces
  explicitly questioning star authenticity (a dev.to post, a magazine
  article with a "Fake Stars?" section) were surfaced by web search but
  both domains returned `getaddrinfo ENOTFOUND` from this sandbox — the
  same network-restriction class already documented here for
  agentskills.io/arXiv/Hugging Face/ui.oiloil.org, now extended to
  dev.to and thegenaimagazine.com — reported as "a source raises this,"
  never adopted as fact, with the understatement direction stated as
  mild evidence against (not a rebuttal of) that suspicion. Also
  checked: the claimed CPython pyc magic numbers in
  `src/python/PythonPycParser.ts` (3627 for 3.14, 3666 for 3.15) —
  3627 is independently corroborated (xdis's own magics table, a
  secondary blog's version table), but a cited morluto/rea PR and
  CPython's own 3.14.0rc3 release announcement confirm 3.14 actually
  churned through at least two earlier magic numbers across its own
  release-candidate cycle before landing on 3627, a narrower real scope
  than REA's own error text states at a glance; 3666 for 3.15 could not
  be independently corroborated at all, reported as unconfirmed rather
  than assumed correct by extension. A genuine, repo-disclosed licensing
  grey area found in `THIRD_PARTY_NOTICES.md`: the Windows native-addon
  build's GPLv3 + GCC Runtime Library Exception 3.1 terms are disclosed
  as a condition to check, not separately certified for every shipped
  release. 15 findings (10 credit, 5 stop), 181/181 assertions pass.
  **A real mobile-overflow bug found and fixed during verification**: a
  slash-joined four-filename coverage item had no word-break opportunity
  at 375px, caught by the Chromium phase (136px overflow); fixed by
  adding `overflow-wrap`/`word-break` to the coverage-list and
  finding-evidence CSS selectors, the same fix class this project has
  hit before on long unbroken tokens. Per the gate's own "extract the
  generalizable mechanism, never build a duplicate" discipline and
  matching the `wp-prompt-pack-gate`/`agentic-concepts-gate` precedent,
  no new companion Python/JS tool was built this round — the verdict
  page itself is the deliverable.
- **New build, `/builds/wp-connect/`**: a complete WordPress plugin
  (v1.1.0, PHP 7.4+, WP 6.2+, GPL-2.0-or-later) built literally from a
  user-supplied, fully-specified build prompt — not a source to audit,
  a spec to execute exactly: every ability name/label/description, the
  Auto-Optimize skill's instructions, the AI Agent system prompt, and
  the admin dashboard's wording/layout were given verbatim. Connects
  Claude to a WordPress site over MCP (streamable HTTP, OAuth 2.1 +
  PKCE, dynamic client registration), three modes (Full Access/
  Abilities/AI Agent), a real abilities engine (1-100 ratings from
  actual use, owner- and Claude-written custom abilities with a lint/
  approve/tamper-check lifecycle), backup-and-undo on every write, one
  built-in skill (Auto-Optimize), and an AI Agent mode that runs jobs
  on its own with the owner's Anthropic key, pausing risky steps for
  approval. No live network access exists here to a real WordPress
  host or the Anthropic API — the same standing restriction as every
  other build — so a real WordPress 6.7.1 site was stood up locally
  instead (the official `WordPress/sqlite-database-integration` plugin,
  no MySQL needed, cloned from GitHub since direct wordpress.org
  downloads are blocked here) and the plugin actually installed,
  activated, and driven end to end against it, including installing
  from the literal built zip the same way `Plugins -> Add New ->
  Upload` would. Proven for real: all 6 tables created on activation;
  all 8 dashboard tabs render with zero PHP warnings across two
  passes; the full OAuth flow (discovery, dynamic registration, login
  redirect, consent, code exchange, wrong-PKCE rejection, reused-code
  rejection, refresh) exercised against the live site; MCP's 401/403/
  202/`initialize`/`ping`/`tools/list` all confirmed; a real 1.1MB JPEG
  compressed by `image_compress` and restored byte-for-byte by Undo;
  `db_cleanup` keeping exactly the 3 newest of 8 real revisions;
  `link_fix` replacing and stripping real links; a Claude-written
  custom ability proposed/approved/run for real, then a tampered copy
  correctly blocked; lessons flowing into live tool descriptions;
  ratings moving from thumbs feedback; Full Access exposing `run_php`
  and Abilities mode hiding it; and the AI Agent tick/approval/resolve
  loop driven against a mocked Anthropic API with a real plugin
  activation as the approved side effect. **Six real bugs found and
  fixed while proving this, not assumed working from reading the
  code**: (1) the OAuth login redirect dropped the original
  `client_id`/`redirect_uri`/PKCE/`state` query string, breaking the
  flow for every real user who isn't already logged in; (2) a bare MCP
  `ping` call crashed with a raw HTTP 500 (`isset()` on array syntax
  against the `ping` handler's `stdClass` result throws on PHP 8+);
  (3) a regex delimiter collision (`#` used as both the delimiter and
  a literal alternative) silently defeated `broken_links`'s `#`/
  `javascript:`/`sms:` link exclusion entirely; (4) the agent's own
  approval log hard-coded "✓ (approved)" regardless of whether the
  approved action actually succeeded, so an owner approving a failing
  risky action would be told it worked; (5) the most serious: every
  immediately-run (non-approval) tool call in the agent loop executed
  the underlying ability **twice** (once to build the log line, once
  to build the model's tool result), confirmed via the real run-row
  count before/after the fix — closed by running the ability exactly
  once and deriving both from that single run, removing the now-dead
  duplicate-execution helper; (6) the in-memory ability registry could
  go stale after approving/restoring/deleting a custom ability within
  one PHP process (not reachable from any wired request today, since
  every real WordPress request is its own process, but cheap to close
  defensively). Full writeup in `/builds/wp-connect/README.md`.
  Delivered as a zip (contents verified byte-identical to the source
  tree via a fresh extract-and-diff) via `SendUserFile`, per the user's
  explicit ask for "the finished plugin as a zip I can upload" — not
  deployed anywhere live, since this build has no hosting target of
  its own (it's a plugin for the user's *own* WordPress site, not a
  RUTHLESS-portfolio web build).
- **Analysis-only round: a pasted YouTube transcript, "WordPress on
  AUTOPILOT! (Use AI Agents Do Everything)"** — the real-world source
  behind the WP-Connect build prompt this session had just executed:
  every mode/ability/skill/AI-Agent-scheduling mechanic the creator
  demos matches `/builds/wp-connect/`'s already-shipped, already-tested
  behavior exactly, confirmed rather than assumed from the shared naming
  alone. Full write-up in `/notes/wp-connect-autopilot-video-analysis.md`.
  **No build this round** — the product being demoed is the one already
  built and proven in the prior round; this is the walkthrough, not a
  new spec. Credited: the mode/ability/skill structure and the
  "always allow" (MCP-client-level) vs. per-call-approval (plugin-level)
  distinction the video demonstrates, correctly, by showing both layers
  in sequence without ever naming them as separate. Found and checked
  rather than taken at face value: (1) a real, direct self-contradiction
  on how long the plugin took to build — "45 minutes" at 1:33 vs. "20 to
  30 minutes" at 13:22, both about the identical artifact; (2) the
  video's own passing joke about "another plugin called WP Connect...
  removed from WordPress.org two years ago" turned out more specific and
  more relevant than stated once checked directly — a real `wp-connect`
  plugin was closed on WordPress.org December 30, 2024 for a stated
  **Security Issue**, not mere abandonment, meaning this session's own
  shipped plugin reuses a slug WordPress.org once pulled for a security
  problem; (3) the "all-time high interest... in the last 5 years" claim
  doesn't hold under its literal reading (the real all-time Google Trends
  peak dates to 2014; current sources describe a five-year high, not an
  all-time one) but checks out under the more charitable "five-year high"
  reading, reported as ambiguous rather than resolved either way; (4) a
  fourth independent sighting of the "Novamira"/"Nova Mirror" connector
  this project has already flagged three times (named everywhere, never
  explained anywhere), consistent with but not newly confirming that
  pattern. **One real, honestly-named scope gap, not closed this round**:
  the video's own AI Agent tab shows a 4-provider dropdown (Claude/
  OpenAI/Gemini/Grok), while the build spec this session actually
  received and executed specified Claude only — `class-wpc-agent.php`'s
  `call_api()` is hard-coded to the Anthropic endpoint with no provider
  abstraction, a stated difference between the demoed product and this
  session's own build, not a bug, left as a named next-move.
- **Deep analysis + new build from a bare repo link:
  `FareedKhan-dev/dynamic-workflow-agents`** — a seventh Fareed Khan
  source, confirmed genuinely new by title/content before touching
  anything. Full write-up in
  `/notes/dynamic-workflow-agents-analysis.md`. Two self-contained
  notebook editions (Claude, Qwen) of a lead-agent/parallel-worker
  runtime, audited against a real 72-planted-bug algorithm library then
  reused on 600 maths gradings and 10,003 customer messages — the most
  precisely verifiable source this project has analyzed to date: every
  headline number in the README (the 1.9%/73.2%/74.5% and 2.3%/30.1%/
  44.9% recall table, the ±1.4-point and ±14.8-point dynamic-vs-fixed
  deltas and their exact confidence intervals, the 856/98,028 and
  849/97,269 corpus file/line counts, the 96.5%/85.2%/97.8% and 96.0%/
  93.7% homework figures, the 0.023/2-topics and 0.380/30-topics intents
  numbers) checked out exactly against the real committed
  `artifacts/exp_*.json` records, with the corpus counts additionally
  cross-checked against the real files on disk — three-way agreement.
  **Found a real gap in the source's own self-critique**: its pre-
  registered claims table (`exp_claims.json`) marks hypothesis H8 ("a
  crashed run resumes without paying twice") NOT SUPPORTED in **both**
  editions — "paid 0 + 0 = 56 calls; same report: True" (Claude), "paid
  0 + 1 = 20 calls; same report: True" (Qwen) — which reads like a pass
  at a glance, but the real `decide()` call site requires
  `paid_crash + paid_resume == total`, and in both recorded runs that
  sum is 0: the whole crash-then-resume sequence was answered entirely
  from a pre-populated cache, generating zero fresh evidence about
  double payment, so the strict rule correctly refuses to pass it. The
  README's own "Read the numbers with their limits" section names only
  H6 and H7 as claims that "did not meet their stated rules in either
  edition" — H8 fails the same way, in both editions, and is never
  mentioned there. Credited as real rigor (a stricter, more correct
  rule than an outcome-only check would give) alongside a real,
  checkable omission in the source's own disclosure. Also noted without
  chasing further: Claude's A2 arm (a solo agent given the same turn
  budget the median dynamic run's cost would buy) scored 0% mean
  recall, worse than the plain turn-capped solo arm (1.85%) — a
  counterintuitive result the README's prose never mentions, plausible
  but unconfirmed as a compaction-budget effect. **Built**:
  `/builds/fingerprinted-ledger-prereg/` — two generalizable mechanisms
  independently reimplemented from the real source: `FingerprintedLedger`
  (one SHA-256-fingerprinted SQLite table giving cache + replay source +
  resume journal in one, three modes matching the source's own
  collect/replay/smoke exactly) and `Preregistration`/`resume_holds()`
  (a hash-locked hypothesis-verdict harness — `verify_unchanged()`
  refuses to decide anything if the rule set drifted after results
  existed — carrying the exact strict resume-rigor rule the H8 finding
  surfaced, generalized rather than left as a one-off observation).
  Checked `/builds/` first: `agent-checkpoint-layer/` does stage-level
  checkpoint/resume with no request-level fingerprinting;
  `run-terminal-ledger/` is a different concern (terminal-status
  singleton confirmation); neither has a pre-registration hash lock.
  27/27 tests pass, including the real Claude and Qwen H8 numbers
  reproduced exactly as permanent regression fixtures (both correctly
  fail), the source's own toy S28 demo numbers (correctly passes), and
  a synthetic genuine-double-charge case (correctly fails) — one real
  test-authoring bug of this round's own (a missing required `params`
  argument in one test call) found and fixed immediately by the first
  real run, not left in. Deliberately not built: the actual lead/
  worker/runtime (needs a live Anthropic or ModelScope key and hours of
  real execution, the same standing restriction as every build here)
  and the paired-bootstrap statistics behind the confidence intervals
  (already real and built in `/builds/paired-bootstrap-ratchet/` from a
  different Fareed Khan source — a second implementation would add
  nothing).
- **The full source article behind an already-gated repo arrived, and was
  reconciled rather than re-gated from scratch.** A prior round ran the
  `ruthless-gate` procedure on a bare link to `FareedKhan-dev/
  ontology-driven-observability` (the sixth Fareed Khan source this
  project analyzed, per that round's own note) with a user-pasted
  `kg/`-directory file tree that turned out not to
  match the real repo at all. This round pasted the actual article the
  notebook was built from, repeating that same 13-module `kg/` tree in
  far more detail (extensive quoted code, output blocks, and numeric
  claims) — enough on its own to read as evidence the repo had since been
  restructured to match. Checked directly rather than assumed either way:
  re-cloned fresh (`git clone --depth 1`), confirmed the same single
  commit (`f208f19`, 2026-11-01) as the original gate round, and found
  the repo byte-for-byte unchanged — still one 12,141-line notebook, still
  no `kg/` directory anywhere. The `kg/` tree is the article's own
  expository reorganization of one notebook's cells into an imagined
  package layout, not a description of files that exist, confirmed on a
  second independent read. But the mechanisms the article names under
  those module labels are real, checked against the actual notebook
  export rather than trusted from prose: `class Enricher`, `class
  Coverage`, `BoundedSemaphore`-gated concurrency, `visible()`/`AS_OF`
  SPARQL time-travel, PROV-O provenance triples, McNemar+Holm testing, and
  RCAEval all genuinely appear — two module names (`ladder.py`'s
  closed-vocabulary rung, `correlate.py`) don't exist as literal function
  names, but the same behavior does, as `ladder_123()` and `best_chains()`
  respectively, found by searching for the behavior once the literal name
  came up empty rather than calling it fabricated on a naming mismatch
  alone. The replay benchmark was confirmed genuinely multi-process (real
  `subprocess.Popen` workers, each running its own internal thread pool),
  matching the article's "26.1 million events a second" figure, which
  also appears verbatim in the notebook's own prose. **A real,
  self-corrected near-miss**: a first-pass `grep -c "a owl:Class"` against
  `ops.ttl` returned 22 against the article's claimed 43 classes — read
  as a possible discrepancy until the notebook's own counting code (line
  4254) showed it unions explicit `owl:Class` declarations with every
  subject of `rdfs:subClassOf`, which a naive grep misses; recomputing
  with `rdflib` using that exact method gives 272 triples / 43 classes /
  77 properties, all three matching the article exactly — the gate
  skill's own "a detector that disagrees with the data is wrong until the
  line says otherwise" rule, caught in the act rather than assumed to
  apply only to someone else's regex. Also confirmed the article's "65
  million concurrent streams"/"38 million events a second" are Netflix's
  own stated scale, quoted and labeled as such in the notebook's prose,
  not this repo's claim about itself; and that the RCAEval ranker's real
  reported numbers are more specific than a loose paraphrase (top-3
  accuracy 80% against BARO's 82%/TraceRCA's 79%, first-place accuracy
  31% against BARO's 69%). Written up as Addendum 1 in
  `/notes/ontology-driven-observability-gate-analysis.md` rather than a
  new note or a second verdict page — the repo's only generalizable,
  checkable gap (the stale reproducibility manifest) was already
  extracted into `/builds/manifest-drift-guard/` during the original gate
  round, and rebuilding it from the same unchanged commit would add
  nothing. No new build this round.
- **The full source article behind `FareedKhan-dev/dynamic-workflow-agents`
  arrived too, and was reconciled the same way as the ontology-driven-
  observability article above, in the same round.** An earlier round had
  only the bare repo link ("Building Dynamic Workflows: A New Agentic
  System"); this round's full article names a `build/` package
  (`config.py`/`bench.py`/`llm.py`/`runtime.py`/`kit.py`/`plans.py`/
  `lead.py`) that, checked directly, does not exist — the real repo is
  still exactly the two notebooks (`claude/`, `qwen/`) the earlier round
  found, same single commit. The mechanisms the article names are real
  though, grepped verbatim in the actual notebook: `class Ledger`,
  `class Budget`, `class Run`, `class Thread`, `ALLOWED_NODES`,
  `rule_names`, `dry_run`, `approve`, `AUTO_APPROVE`, `PlanRejected`,
  `check_program`, `class AuditKit`, `scan`/`check`/`vote`/`report`,
  `class Lead`, `write_program`, `FIXED_PROGRAM`, `match`, `function_at`
  all appear; two named functions (`rule_syntax`, `blind`) exist under
  different literal names, found by searching for the behavior once the
  name came up empty. **The round's strongest finding, nailed down
  against the real `exp_main.json` in both editions**: the article's own
  A/A2/B/C/D evaluation table matches the **Qwen** edition's real numbers,
  not Claude's — every cost figure matches Qwen's to the decimal
  (`A2_cost: 46.4`, `B_cost: 10.3`) while Claude's are nowhere close.
  Within that reconciliation, one real, precisely-explained discrepancy:
  the article states design A's mean precision as 1.00, but Qwen's own
  field records `A_prec: 0.6667` — reading the per-run `arms` list shows
  why: A's three Qwen runs have precision `None` (a zero-finding run),
  `1.0`, `1.0`; the committed field averages the undefined run as 0
  (0.6667), the article's own printed table averages only the two defined
  runs (1.0) — both numbers are correct under their own convention, a real
  discrepancy in which convention is used where, not an error on either
  side. Also found, grepped directly: the real `ALLOWED_NODES` set has no
  `ast.Pass`, so the real static checker would reject a harmless empty
  loop body outright; and the article's own worst-case hostile example
  (`for i in range(1000000): agent(...)`) is explicitly reported by its
  own text as passing the static check ("runaway passes the rules:
  True"), since exactly one million is not "larger than" the limit — the
  real system only catches it later via a separate runtime worker-count
  cap. **Extended** `/builds/fingerprinted-ledger-prereg/` (same source,
  same build) with `plan_guard.py` — the AST whitelist checker
  (`check_program`/`run_checked`) and the `approved`/`held`/`refused`
  `ApprovalPolicy` gate. Deliberately adds `ast.Pass` to this build's own
  whitelist on top of the real source's, stated directly in the module —
  a backward-compatible widening of an independent reimplementation this
  project owns, not a silent fix of code it doesn't — and deliberately
  does **not** tighten the million-literal check to catch the runaway
  example, since the real source's own text says its static check doesn't
  either; the test asserts that real, documented behavior rather than a
  wrong assumption about it. 26 new tests (53/53 total, up from 27),
  including a rejected program genuinely never reaching `exec()` (a call
  counter inside the would-be worker, not just the exception). Addendum 1
  in `/notes/dynamic-workflow-agents-analysis.md`.
- **A pasted Apify marketing page, corrected mid-turn into a real source:
  the Scrapling scraping-library ecosystem.** A bare "E-commerce Scraping
  Tool" Apify Actor page arrived first; measured and found to be pure
  marketing/FAQ copy with no code shown, no real connection found to
  Scrapling or Crawlee by direct web search, and nothing executable
  enough to extract a generalizable mechanism from — same call as the
  Week 19/20/Week 23 newsletter-survey rounds, no build from it. The
  user then corrected course ("HUSH MY BAD!!") with the real intended
  source: three repos about `D4Vinci/Scrapling`, a real, independently
  popular Python scraping library unaffiliated with Apify —
  `D4Vinci/Scrapling` itself (with its own official, author-maintained
  Claude Code skill), `Cedriccmh/claude-code-skill-scrapling` (a
  separate, Chinese-language third-party skill for the same library),
  and `cyberchitta/scrapling-fetch-mcp` (a third-party MCP server
  wrapping it for low-volume doc fetching, explicitly scoped as "not
  designed for high-volume scraping" in its own README). Full write-up
  in `/notes/scrapling-ecosystem-analysis.md`. Credited: a real,
  specific prompt-injection defense (`--ai-targeted` genuinely wires
  through to `_sanitize_for_ai()` in `scrapling/core/shell.py`, which
  strips CSS-hidden/`aria-hidden`/`<template>`/hidden-slot elements
  before AI-facing conversion — verified by reading past the CLI's own
  thinner `main_content_only` path before concluding the claim checked
  out, with the defense's exact scope boundary named rather than assumed
  total); a real, enforced AI-contribution disclosure policy
  (`AI_POLICY.md` + the real, browsable `AI-Slop` issue label); and two
  independently-written skills for the same library that turned out
  genuinely complementary (different language, different structure,
  both independently landing on the same `--ai-targeted` recommendation
  with no cross-reference between them). **Found**: the third-party
  skill's own `references/cookie-vault.local.md`/`site-patterns.local.md`
  references are absent from the clone by design, confirmed against its
  own `.gitignore`, not a packaging mistake. **Extended**
  `/builds/skill-md-validator/` (checked `/builds/` first — this is
  exactly the kind of source that tool already exists for) rather than
  building anything new: running the existing, unmodified validator
  against all three real external skills — material it had never been
  tested against before — found three more real gaps, the same way
  marketingskills and mattpocock-skills each found real gaps this way
  earlier in this project: (1) a real YAML block scalar
  (`description: |`, the third-party skill's actual syntax) crashed the
  frontmatter parser outright; (2) a real nested YAML map with a leaf
  key repeated at two depths — in the *official* Scrapling skill's own
  file, not a third party's — crashed it too, with a misleading
  "duplicate key" message for input that was never a duplicate top-level
  key; (3) the broken-reference checker's broad "any slash" fallback
  produced two more false positives for two different reasons: a quoted
  runtime-path fragment (`` `bin/python3` ``) that was never a file
  reference at all, and the real, by-design-gitignored `.local.md`
  files found above, now downgraded to a distinct `gitignored-reference`
  warning instead of a hard error rather than lumped in with the
  `bin/python3` fix, since the two are genuinely different failure
  classes ("never a reference" vs. "a real reference, legitimately
  absent here"). All three fixed with regression tests built from the
  real triggering text in each case. 35/35 tests pass, up from 31, with
  this project's own twelve real skills re-confirmed clean afterward.
  Deliberately not built: a standalone reimplementation of
  `_sanitize_for_ai()` as its own generalizable tool — the mechanism is
  real and not yet covered elsewhere in `/builds/`, but extending the
  existing validator was the more proportionate response to what these
  three sources actually surfaced this round, left as a named next-move
  rather than built reflexively.
- **The deferred `_sanitize_for_ai()` reimplementation got built on
  direct request** ("Build the standalone \_sanitize_for_ai tool!"),
  and surfaced a real correction to the prior round's own credited scope
  statement. `pip install scrapling` landed on the real current release
  (0.5.1); running the installed package's own code was then denied by
  this sandbox's auto-mode classifier (the same "Unauthorized Access"
  restriction already hit for `morluto/rea`'s cloned code), so
  `scrapling/core/shell.py` was read directly off disk instead. That
  direct read found the real, current `_is_hidden_element()` is broader
  than previously stated: it also catches zero-value `opacity`/
  `font-size`/`height`/`width`/`max-height`/`max-width` (declaration-
  aware, so `opacity:0.95`/`line-height:0.9` stay correctly unflagged,
  exactly as the real source's own docstring states); the real
  `_sanitize_for_ai()` also strips zero-width Unicode characters and
  XML-illegal control characters from every surviving text node and
  drops HTML comments outright; noise-tag removal covers `svg` alongside
  `script`/`style`/`noscript`; and, the sharpest correction, Scrapling's
  own extraction only ever sanitizes anything at all when
  `main_content_only`/`--ai-targeted` is set — without it, nothing is
  stripped. Recorded as a correction in
  `/notes/scrapling-ecosystem-analysis.md` rather than silently edited
  into the earlier text. **Built**: `/builds/html-ai-sanitizer/` — a
  fresh, dependency-free (`html.parser.HTMLParser`, no `lxml`) Python
  reimplementation of the real, now-corrected scope in a faithful mode
  (staying case-sensitive on `aria-hidden`, matching the real source
  exactly) plus one clearly-separate, opt-in extended mode (negative
  `text-indent`). 37/37 tests pass on the real run, including a true
  discrimination pair locking in the real remaining boundary — off-
  screen `position`+offset hiding and color-matches-background hiding
  both proven *not* caught in either mode, negative text-indent proven
  caught only in extended mode — rather than leaving the boundary as
  unverified prose. No bug found in this build's own first draft, stated
  plainly rather than manufactured.
- **Deep analysis + new build from a bare external repo link:
  `LMRESQUIREINK/ScrapeMaster4.0`** — the user's own, separate, mostly-
  empty GitHub repo, cloned read-only (this session's anonymous git proxy
  serves public reads with no credentials attached). Measured first:
  every intended `.py` file (`scraper.py`, `streamlit_app.py`,
  `api_management.py`, `assets.py`, `pagination_detector.py`, `test.py`,
  `__init__.py`, `__main__.py`, `__pip-runner__.py`) is 0 bytes, along
  with `chromedriver.exe`. Full write-up in
  `/notes/scrapemaster4-analysis.md`: every non-empty file turned out to
  be a pasted AI-chat exchange or terminal command block saved as a file
  named after its own first words, not real code landed where it
  belonged — `README.mdgit` literally contains six unexecuted `git`
  setup commands run together with the `README.md` heading and no
  newlines; `"Navigate to Your Project Directory.txt"` is a pasted
  venv-troubleshooting chat reply quoting the owner's own real Windows
  path/username; a 115KB file literally named `"from bs4 import
  BeautifulSoup.txt"` turned out to be four separate AI-generated scraper
  drafts concatenated together, plus one stray Anthropic prompt-template
  snippet. **A real, checked finding**: `requirements.txt`'s own pinned
  versions were checked against PyPI (`pip index versions`, not trusted
  on sight, same discipline as the Kryptera Pro `plotly`/`vectorbt` pin
  bugs) and two don't exist at all — `html2text==2023.3.9` and
  `streamlit-tags==1.3.0` — which would make `pip install -r
  requirements.txt` fail outright. A second finding surfaced only by
  actually installing and importing the named packages: `google-
  generativeai` prints at import time that it's fully retired ("All
  support... has ended... switch to `google.genai`"), not merely stale
  like the other old-but-real pins. **Built**: `/builds/scrapemaster4/` —
  the real, working app the file names and `requirements.txt` clearly
  intended, assembled using the pasted drafts' salvageable logic as
  reference rather than starting from nothing (same move as every other
  "scaffold named but never filled in" round here — Trading Jarvis round
  1, Kryptera Pro, Kryptera 10X). Both fabricated versions fixed and
  every dependency bumped to a real current version actually installed
  and tested; `api_management.py` written against `google-genai`'s real
  current `Client(api_key=...).models.generate_content(...)` shape,
  confirmed by introspecting the installed package directly. **Two real
  bugs found while testing, not assumed working from reading the code**:
  (1) `clean_html_to_text()`'s first draft relied only on
  `readability-lxml`'s density heuristic, which (tested against this
  build's own short fixture) doesn't reliably separate `<nav>`/`<footer>`
  from real content on a short page — fixed by structurally stripping
  noise tags first, then letting readability handle what it's actually
  good at; (2) `tiktoken`'s own vocabulary file downloads from
  `openaipublic.blob.core.windows.net` on first use, which this
  sandbox's egress proxy blocks (confirmed via a real 403, not assumed)
  — `truncate_text()` now falls back to a documented approximate
  word-based truncation on any encoding-load failure rather than
  crashing, a real defensive improvement over what the original scaffold
  would have had even working. 19/19 tests pass, including real local-
  `http.server` fixtures (not mocked HTTP) for fetch/pagination/end-to-end
  scraping, and `LLMClient.extract()` exercised through an injectable
  call for all three providers with no real key needed. `streamlit_app.py`
  screenshotted with Playwright/Chromium per the screenshot-before-done
  rule (desktop + mobile), clean on the first pass, plus a driven
  no-API-key click confirming the plain-English warning renders instead
  of a crash. Not pushed back to the original repo — read-only access
  only, same limit as `github-repo-manager-safety-wrapper`.
- **`/builds/scrapemaster4` extended with the three suggested next-moves,
  all three, not a subset.** (1) A Selenium/`webdriver-manager` fallback
  (`fetch_html_selenium()`, `scrape(..., use_selenium=True)`) for
  JS-heavy sites, resolving a driver at runtime rather than committing a
  platform-specific binary — the real anti-pattern the original upload's
  empty `chromedriver.exe` pointed at. **A real, checked environment
  limitation found while building it**: this sandbox has a real
  `chromedriver` on disk (147.x, from a Node.js toolchain) six major
  versions behind the only installed Chrome (153.x) — Selenium refuses
  the session outright — and `webdriver-manager`'s own fallback
  (downloading a matching driver) is also blocked, confirmed directly
  (`ConnectionError: Could not reach host`). The code is written for a
  normal deployment with real internet access; what's actually verified
  from this sandbox is only that the failure surfaces as a clean, typed
  `SeleniumUnavailableError` rather than a raw stack trace. (2) A
  zero-LLM-call `preview_page()` (wired to a "Preview page" button
  showing the cleaned page text) plus a live "Output columns for this
  run" table — lets a user confirm requested fields actually appear on
  the page, and see the literal CSV/Excel schema, before spending an API
  call. (3) `batch_scrape()` (one field set over a list of URLs,
  aggregated into one flat result list) plus a real standalone CLI,
  `batch_scrape.py`, for the "scheduled" half of the ask — rather than
  faking a cron daemon inside the sandbox, the real deliverable is the
  triggerable unit any real scheduler (cron, Task Scheduler) can point
  at directly, matching this project's `prop-firm-dashboard` precedent
  ("the daily-check script fits a scheduled job rather than a long-
  running server"). 28/28 tests pass (up from 19), including two real
  subprocess CLI calls and a real exercise of the actual blocked
  Selenium state rather than a mock of it. **One real UI bug found and
  fixed during the mandatory re-screenshot pass**: the "Browser
  rendering (JS-heavy sites)" checkbox label truncated inside its column
  at desktop width — fixed by shortening the label and moving the detail
  to a tooltip, re-verified clean on both desktop and mobile afterward.
- **`/builds/html-ai-sanitizer` gained a third mode, explicitly asked to
  be more capable than Scrapling's own real source, not faithful to
  it**: `render_sanitizer.py`. The two static modes in `sanitizer.py` are
  both regex-over-raw-HTML, the same approach Scrapling itself uses —
  which is exactly why they share its real blind spots (no off-screen
  `position`+offset detection, no colour-matches-background detection,
  no `<style>`-block/external-stylesheet awareness, only inline `style`
  attributes). This sandbox already has a real headless Chromium set up
  for this project's own screenshot verification
  (`/opt/pw-browsers/chromium`), so this mode renders the page for real
  and asks the browser itself, via `getComputedStyle()`/
  `getBoundingClientRect()`, what a human would actually see — closing
  every one of those gaps at once rather than adding one more hand-
  written heuristic. **Two real bugs found and fixed while building it,
  not assumed working from the design**: (1) the first draft removed
  `<head>` from the DOM immediately on finding it (reasonable — `<head>`
  is never rendered, so flagging it as a "hidden element" would be
  noise) *before* walking the rest of the document, which silently
  deleted a `<style>` block a later sibling's hidden state depended on —
  `getComputedStyle()` on a class-hidden paragraph came back fully
  visible once its own stylesheet had already been removed mid-walk.
  Caught immediately by a dedicated external-stylesheet test reporting
  zero findings where three were expected. Fixed architecturally: the
  walk now runs in two passes, every hidden-reason decision made first
  against the fully-intact document, mutation only in a second pass
  afterward. (2) the zero-size check required *both* width and height to
  be exactly zero, which never matches the common `height:0;
  overflow:hidden` clamp pattern (a block element keeps its full
  container width even at zero height) — fixed to flag on either
  dimension being zero. A third, smaller correction: an explicitly-passed
  `chrome_path` that didn't exist on disk was silently falling back to a
  real default browser path instead of failing on the path actually
  asked for — fixed so an explicit bad path always raises, while an
  omitted one still searches the real defaults. 24/24 tests pass on the
  real run, including a direct discrimination proof against
  `sanitizer.py`'s own two modes (the identical off-screen and colour-
  matching fixtures confirmed failing on both static modes in the same
  test that confirms this mode catches them) and a realistic multi-
  technique adversarial fixture. Stated limits rather than hidden ones:
  alpha-compositing across several stacked semi-transparent backgrounds
  is approximated (blended once against white), and it needs a real
  browser process per call, so it's a deliberate complement to
  `sanitizer.py`'s two free, dependency-light modes, not a replacement
  for every context those modes serve.
- **`/builds/html-ai-sanitizer` and `/builds/scrapemaster4` wired
  together, on direct question**: asked plainly whether these two builds
  were bundled — they weren't, and should have been from the start.
  ScrapeMaster's entire purpose is handing a third party's raw HTML
  straight to a real LLM, exactly the pipeline shape the sanitizer
  exists to defend, and before this round `clean_html_to_text()` had
  **zero** prompt-injection defense — it stripped nav/footer/script/
  style noise and ran readability-lxml, but a page hiding a fake "SYSTEM:
  ignore previous instructions" behind `display:none`/`aria-hidden`/a
  `<template>` would have sailed straight through to the LLM prompt
  unmodified. `sanitizer.py` (the dependency-free static module, no new
  requirement needed) is copied in unmodified — same convention as every
  other cross-build interface here (`prop_firm_*.py` into
  `trading-jarvis`) — and run in extended mode as the first step of
  `clean_html_to_text()`. The heavier, browser-rendered
  `render_sanitizer.py` mode was deliberately left out of the automatic
  pipeline (a Chromium launch per page is the wrong tradeoff for cleaning
  every page of a multi-page scrape or batch run quickly) and stays
  available as a manual, opt-in upgrade instead. **Proof it actually
  closes the gap, not just that it reads clean in isolation**: a new
  malicious-page fixture hides three different fake instructions behind
  three different techniques, and the real test captures the *actual
  prompt string* `LLMClient.extract()` builds during a genuine `scrape()`
  call against it, asserting none of the injected text reaches it — not
  merely that `clean_html_to_text()`'s own output looks clean. 30/30
  tests pass (up from 28), both new.
- **A repeat upload correctly declined a full redo, and got a real
  Addendum instead.** The user re-pasted just the Week 20 half of the
  newsletter already fully covered in
  `/notes/oss-ai-engineering-stack-week19-20-analysis.md` (Stable
  Diffusion WebUI, Harper, Colibrì, Ollama, AnythingLLM) with no new
  instruction attached — confirmed as an exact repeat by title/content
  before touching anything, same "diff before redoing" rule as every
  other re-paste in this project. No full rewrite done. But that
  original round stated plainly "this sandbox has no live network
  access," and this project has since confirmed real web-search/page-
  fetch capability in many later rounds — so the two specific numeric
  claims that round flagged as "stated by the source, not verified"
  (Harper's "less than 1/50th of LanguageTool's memory footprint,"
  Colibrì's named model list) were worth actually checking now rather
  than left stale forever. Both read directly from the real, current
  READMEs (`Automattic/harper`, `JustVugg/colibri`), not a secondary
  summary: Harper's claim is quoted verbatim and real, though still
  unsourced in the README itself (no benchmark/methodology attached);
  Colibrì's five named models are all real and match real parameter
  counts (GLM-5.2 744B, Inkling 975B, Kimi K3 2.8T, DeepSeek V4 Flash
  284B, OLMoE 7B) — but the real repo has since grown to thirteen total
  engines, ten of them language models, well past the five the article
  named, the same "repo outgrew the article's snapshot" pattern already
  found for `bytedance/deer-flow` and `morluto/rea`'s star counts, not
  an inflation. Written as Addendum 1 to the existing note (correcting
  Colibrì's "least-established project" characterization in place
  rather than silently editing the original text) rather than a new
  file. No build — same reasoning as the original round: survey content
  about other people's mature projects, now with two claims confirmed
  instead of flagged, still isn't a gap to build from.
- **Week 22 of the same newsletter series, filling a real gap in this
  project's own coverage** (Weeks 19, 20, 21, 23 were already done; 22
  and 24 were not — confirmed by grepping this file before asking the
  user which weeks were missing). Five repos this round: Cline,
  TensorFlow, OpenAI Codex, Mem0, Jellyfin. Full write-up in
  `/notes/oss-ai-engineering-stack-week22-analysis.md`. Cloned four of
  the five (`cline/cline`, `mem0ai/mem0`, `jellyfin/jellyfin`,
  `openai/codex` — TensorFlow skipped as already independently
  famous with no specific checkable claim beyond common knowledge,
  same treatment Transformers/vLLM got in the original Week 19/20
  round) and checked the most decision-relevant claim in each against
  real source rather than the article's paraphrase: Cline's CLI/
  VSCode/desktop/SDK/Plan-Act-mode/`.clinerules`/MCP/multi-agent claims
  all matched the real repo exactly; Mem0's "defaults to OpenAI,
  alternatives supported" claim matched a literal
  `default="openai"` Pydantic field in both `LlmConfig` and
  `EmbedderConfig`; Jellyfin's GPL-2.0 license and separate
  `jellyfin-web` client repo both confirmed exactly; OpenAI Codex's
  `npm install -g @openai/codex` command matched the real
  `codex-cli/package.json` name field exactly, and a real
  `docs/sandbox.md` ("Sandbox & approvals") confirms the named
  mechanism exists, though its actual policy detail lives on an
  external docs page rather than in that file. One real finding: the
  article names only four of Cline's real interfaces (CLI/VS Code/
  desktop/SDK), omitting a real JetBrains plugin the README itself
  lists — an understatement, not an inflation, same direction-stated
  discipline as every other count-claim finding in this series. No
  build — same reasoning as every prior round of this series: five
  independently famous, already-mature projects with no shared spec
  or generalizable gap to extract; checked `/builds/agent-memory-layer/`
  and `/builds/interface-lift-toolkit/` as the nearest existing
  builds before concluding neither needed extending from this round.
- **Week 24 of the same newsletter series, closing the second (and
  last) known gap** (19/20, 21, 22, 23 were already done; this closes
  24). Five repos: Understand Anything, Grafana, Keycloak, ERPNext,
  AutoGen. Full write-up in
  `/notes/oss-ai-engineering-stack-week24-analysis.md`. Cloned all five
  and checked the sharpest claims against real source: Grafana's
  AGPL-3.0-only + Apache-2.0-exceptions claim matched its real
  `LICENSE`/`LICENSING.md` exactly; Keycloak's `bin/kc.sh start-dev`
  matched the real README's `bin/kc.[sh|bat] start-dev` + Docker
  alternative exactly; ERPNext's "Frappe UI, a Vue-based component
  library" claim matched the real README verbatim; AutoGen's Core/
  AgentChat/Extensions API split and AutoGen Studio/Bench both
  confirmed real and correctly described. **Two real findings**: (1)
  the article links `Lum1104/Understand-Anything`, but every install
  command inside that repo's own README (plugin marketplace, curl
  installer, LICENSE badge) names `Egonex-AI/Understand-Anything`
  instead — checked directly and found both repos resolve to the exact
  same commit hash, mirrors of one project rather than a stale fork or
  factual error, but still a real point of confusion for a reader
  following the article's link and then the README's own copy-paste
  commands. (2) AutoGen's real README contradicts itself on its own
  maintenance status across three lines in the same file — "archived
  and no longer maintained by Microsoft" (the strongest framing,
  normally meaning a read-only repo), "in maintenance mode... bug
  fixes, security patches, and documentation improvements" (presumes
  an active contribution process, incompatible with a literal archive),
  and "community-managed" — with the article's own "maintenance mode"
  phrasing matching the middle framing rather than the strongest one.
  Whether the repo carries GitHub's literal read-only archive banner
  wasn't independently confirmed — would need the GitHub API, which
  requires minting push-capable credentials just to read one flag, a
  disproportionate step for a wording question, same restriction class
  as every other GitHub-API-needing check in this project. No build —
  the four mature projects have no shared gap, and Understand
  Anything's one real mechanism (multi-agent LLM codebase analysis)
  needs a live model API this sandbox doesn't have; checked `/builds/`
  first and confirmed no existing build does codebase-knowledge-graph
  construction, so this is a genuine "nothing narrow enough to
  extract" call, not a duplicate-avoidance one. With this round, Weeks
  19 through 24 of the series are all analyzed — no known gaps remain.
- **Week 25 of the same newsletter series** — REA, OpenSEO, Apache
  Superset, Openship, Handy. Full write-up in
  `/notes/oss-ai-engineering-stack-week25-analysis.md`. REA is a repeat
  appearance of a repo this project has already analyzed twice in depth
  (`/notes/rea-reverse-engineer-anything-analysis.md` +
  `/builds/go-buildinfo-extractor/`, and a later `ruthless-gate` round
  at `/notes/rea-gate-analysis.md` + `/builds/rea-gate/`); this
  article's REA claims (Decompile/Understand/Recreate, CLI+MCP,
  Hopper/Ghidra/IDA) match what those rounds already confirmed, so no
  re-verification was needed — a light star-count recheck via web
  search came back with inconsistent gain-figure windows rather than a
  clean current total, so no new number is reported. Cloned the four
  genuinely new repos (`every-app/open-seo`, `apache/superset`,
  `oblien/openship`, `cjpais/Handy`) and checked the sharpest claim in
  each: OpenSEO's "alternative to Semrush and Ahrefs" tagline and its
  DataForSEO-API-key cost structure both matched the real README
  verbatim; Superset's no-code chart builder/SQL Lab/semantic layer/
  caching claims and its Apache 2.0 license both confirmed exactly;
  Openship's desktop/web/CLI interfaces and its snapshot/rollback claim
  matched the real README almost word-for-word ("frozen into a
  snapshot, so redeploys and rollbacks re-run *exactly* what shipped");
  Handy's Silero VAD + Whisper (GPU) + Parakeet V3 (CPU-optimized)
  stack confirmed exactly. No build — REA already has two; the other
  four are each mature, complete products with no shared gap or
  sandbox-testable mechanism to extract (OpenSEO needs a paid API key,
  Superset is a large BI platform, Openship needs real infra, Handy's
  stack is itself the mature technology). **The first round of this
  series to turn up zero new discrepancies** — stated plainly as a
  genuine clean result from real verification, not a sign the checking
  was skipped.
- **Deep analysis + extended build from a bare repo link:
  `NVIDIA/auto-ontology`** — a real, substantial, actively-shipping
  NVIDIA open-source project (Apache 2.0, 1,084 files) that builds an
  enterprise semantic layer/ontology from database metadata, exposing
  it to any agent harness via MCP/CLI/API so a text-to-SQL agent can
  ground answers in certified business meaning instead of guessing
  joins. Full write-up in `/notes/nvidia-auto-ontology-analysis.md`.
  Checked the README's top two badges ("#1 on the BEAVER leaderboard,"
  "#2 on the BIRD-Interact leaderboard") directly rather than repeated
  as fact — both leaderboard hosts returned `getaddrinfo ENOTFOUND`
  from this sandbox, extending the same egress-restriction class
  already documented for EODHD/FMP/Hugging Face/arXiv/agentskills.io;
  reported unverified, not disputed. Confirmed the README's disclosed
  internal trust boundary (FastAPI trusts an unauthenticated
  `x-auto-ontology-user-id` header forwarded by the frontend gateway,
  so ports 3001/3002 must stay private) exactly against the real
  `identity.py` code and the shipped setup skill's own repeated
  warning. **The round's real finding**: the repo ships three real
  Claude Agent Skills (`nvidia-ontology-setup/query/management`) — the
  first vendor-shipped (not third-party) skills this project has found
  inside a product's own repo — each carrying a `skill.oms.sig`: a real
  Sigstore-bundle-format signature over a content-addressed sha256
  manifest of the skill's own files, built on the same `model_signing`
  scheme Sigstore's model-transparency project uses for ML model
  provenance, plus a real three-tier publication gate (static
  validation, semantic dedup, live two-agent Kubernetes-sandboxed
  evaluation with a measured baseline-vs-skill uplift table).
  **Extended** `/builds/skill-md-validator/` (checked `/builds/` first
  — the right home, and cryptographic integrity is a clearly separate
  concern from the existing frontmatter checks) with
  `verify_signature.py`, needing a real, justified new dependency
  (`cryptography`, stated plainly rather than silently added) to
  recompute file digests against the signed manifest and
  cryptographically verify the DSSE envelope's ECDSA signature against
  the leaf certificate. **A real bug found and fixed in this build's
  own first draft**: the first version hardcoded SHA-256 and failed on
  all three real skills; before blaming the source, inspected the leaf
  cert directly — it's secp384r1 (P-384), which needs SHA-384, not
  SHA-256 — fixed by deriving the hash from the key's curve size. After
  the fix, all three real bundles verify cleanly, a genuine positive
  finding about NVIDIA's signing. **A second real, consistent finding,
  not a bug**: all three bundles' `tlogEntries` are empty — no public
  Sigstore transparency-log entry recorded for any of them, a
  materially different trust model than standard public "keyless"
  signing despite reusing its bundle format, surfaced plainly in the
  tool's own output. **A third real finding, a false positive in this
  project's own pre-existing validator**, caught by running it
  unmodified against these real skills: it flagged
  `auto_ontology/server/main.py` as a broken reference, but the real
  line reads "**There is no** `auto_ontology/server/main.py`" — a
  deliberate negative-existence statement, same false-positive class as
  Recovery Desk's "doesn't diagnose or treat" and the solo-bot-
  business-gate's "guaranteed pass." Fixed with a new
  `negated-reference` check, downgrading to a warning only when an
  explicit negation phrase precedes a non-resolving reference, narrow
  enough that two genuinely broken references in the same stripped-down
  test fixture still correctly error. 44/44 tests pass across both
  suites (up from 35), including the three real, unmodified
  `skill.oms.sig` bundles and `SKILL.md` files committed as fixtures,
  planted file- and signature-tamper tests both correctly caught, and
  this project's own twelve real skills re-confirmed clean after both
  fixes. Deliberately not built: the ontology-generation/text-to-SQL
  pipeline itself (needs a live NIM/OpenAI-compatible model endpoint,
  same standing restriction as every model-dependent build here) and
  full Sigstore trust-chain verification (these bundles chain to a
  private NVIDIA CA, not a public root, so there is none to verify
  against from outside NVIDIA — a structural reason, not a sandbox gap).
- **Deep analysis + new build from a bare repo link:
  `HeyPuter/everything`** — a bare, slightly malformed GitHub URL
  (`github/` missing `.com`), corrected as the obvious intent rather than
  asked about, per this project's own rule for trivial ambiguity. Full
  write-up in `/notes/heyputer-everything-analysis.md`. "The Everything
  Project," a sibling mono-repo to the real, independently-confirmed
  `HeyPuter/puter` (44.2k stars, AGPL-3.0, "The Internet Computer"):
  51 app directories rebuilding Office/Slack/Photoshop/AutoCAD-class
  software as free MIT alternatives. Confirmed real engineering before
  reading for meaning: `documents/` alone is 266,752 lines of real JS/TS,
  ships a genuine ECMA-376 OOXML conformance checker (hash-pinned
  official XSD download, `lxml`-based validation) and 2,258 real `.docx`
  test fixtures. Checked this project's own recurring "script references
  a tool file never supplied" pattern against all 12 apps running
  `check:licenses` as a prebuild step — all 12 genuinely have the file,
  a clean result this time, not a gap. **The real finding**: the
  README's own top comment promises "missing destinations point to the
  link-status note," but no `#link-status` anchor/heading exists
  anywhere in the document — three rows (Expenses, Assets, Property
  Management) link their "Try it" button to it regardless. Separately,
  the Assets row's icon and "Source" link both correctly point at
  `src/assets/`, but its own title link points to `../equipment/` — a
  path that doesn't exist and climbs outside the repo root — the one
  row, out of ~45, whose own links disagree. Confirmed both bugs are
  structural, not translation-specific: identical in the English,
  Spanish, and Chinese README variants. **Built**: checked `/builds/`
  first (`curriculum-link-auditor` checks external claims about a repo;
  `skill_md_validator.py` checks SKILL.md references; neither resolves
  an anchor fragment or detects a relative-link escape) —
  `/builds/readme-link-auditor/`, a standalone tool resolving every
  `#anchor` against a Unicode-aware GitHub heading-slug reproduction,
  every relative link against the real repo tree (distinguishing
  "doesn't exist" from "escapes the repo root"), and cross-checking that
  a table row's own links agree on which entity they name. **A real bug
  found and fixed in this build's own first draft, not the source**: the
  first slug function used a literal ASCII character class, silently
  stripping every accented Latin letter and CJK ideograph, manufacturing
  a dozen false findings against the real Spanish/Chinese READMEs before
  being caught and fixed with Unicode-aware `str.isalnum()`. A second,
  smaller bug (a `./src/tasks/` vs `src/tasks/` leading-dot-slash
  mismatch) was also caught and fixed the same way — by testing against
  the real multi-language files, not assumed safe from the English case.
  17/17 tests pass, including the real unmodified README fixtures in all
  three languages, a lightweight skeleton of the real 51-directory tree,
  a planted discrimination case, and regression tests for both fixes —
  confirmed identically against the complete, uncommitted 37,642-file
  clone directly as a second check. Deliberately not built: a fix/PR
  against the real repo (read-only clone access only) and live
  reachability checks of the `*.puter.com` demo URLs (confirmed this
  sandbox's egress proxy DNS-fails every `puter.com` subdomain, the same
  restriction class as EODHD/FMP/Hugging Face/arXiv, now extended here).
- **Deep analysis + new build from a pasted Medium article: "Stop
  Shipping Individual MCP Servers. Start Shipping Agent Plugins"**
  (Andrii Tkachuk) — MCP (connectivity) plus Agent Skills (procedural
  knowledge) converging into Agent Plugins, formalized in an August 2026
  open spec. Full write-up in
  `/notes/agent-plugins-article-analysis.md`. Unlike most sources this
  project analyzes, the central claim has a primary, version-controlled
  governance document, so this round cloned `agentplugins/
  agent-plugins-spec` directly and read `spec/1.0.0.md`/`MAINTAINERS.md`
  in full rather than trusting the article's paraphrase. Confirmed
  exactly: the portable 1.0.0 core really does define only two fixed
  component types (`skills/`, `mcp.json`), the extension-namespace
  mechanism matches §8 precisely (including the article's own
  `com.vendor.client/hooks/` example), and the Core Maintainer roster
  the article implies (Amazon/Cursor/Microsoft/OpenAI/Vercel) matches
  `MAINTAINERS.md` exactly. **The real finding**: the article's claim
  that "Google joined... as a core maintainer" doesn't match the spec's
  own current governance file — fetched independently twice (this
  session's clone, plus a separate live GitHub fetch), `MAINTAINERS.md`
  lists exactly the original five organizations, no Google. A web
  search found secondary press repeating a Google-joined claim, with
  one summary noting Google's own blog frames its support as adoption
  of a TSC publication by the original five, not a claim to Core
  Maintainer status itself — a real, precise distinction the article's
  wording collapses, stated here rather than resolved either way (could
  be a later removal, or secondary coverage the article followed being
  imprecise from the start). **A claim independently confirmed first-
  hand, not just taken on the article's word**: Claude Code's own
  plugin format really isn't spec-portable — checked directly against
  this project's own three previously-shipped `/builds/claude-code-mods/`
  plugins (each nests `plugin.json` under `.claude-plugin/`, with no
  `$schema` field at all) and the real, currently-shipping `andriitk/
  cc-unibrow` repo the article itself plugs at the end (verified real
  and accurate, including its exact install command). **Built**: checked
  `/builds/` first (`skill-md-validator` checks SKILL.md structure;
  `agent-md-validator` checks subagent frontmatter; neither validates a
  package manifest against the real spec) — `/builds/
  agent-plugin-conformance/`, a conformance checker implementing §5's
  closed manifest schema and exact fatal-vs-non-fatal distinction, §6's
  component-discovery rules, §8's extension shape/directory rules, and
  the real, twice-confirmed `.claude-plugin/` non-portability detection.
  One precise reading flagged explicitly: §5.2 names only two non-fatal
  exceptions (an unknown field, or `extensions` itself being non-object);
  §8.1's separate requirement that every *value* inside `extensions` be
  an object isn't one of those two exceptions, so a non-object value for
  one namespace is fatal under the spec's own letter — implemented and
  tested as its own case. 23/23 tests pass, including the real spec's
  own worked examples reproduced verbatim (all conform cleanly, proving
  the checker doesn't just reject everything), §5.5's own listed valid/
  invalid plugin names taken directly from the spec text, the real
  unmodified `cc-unibrow` manifest as a committed fixture, and this
  project's own three real `claude-code-mods` plugins audited in place
  (not copied) as a second independent real-world source for the same
  finding. Deliberately not built: a fix/PR against either external repo
  (read-only access only) and a checker for the 1.1.0 working draft's
  proposed portable-hooks addition (an unpublished, unstable draft).
- **Deep analysis + extended build from a pasted Medium article: "Stop
  Returning JSON. Start Shipping UI with MCP Apps"** (Andrii Tkachuk,
  same author/cc-unibrow plug as the immediately preceding round) — the
  real SEP-1865 MCP Apps extension, letting MCP servers ship interactive
  `ui://` resources alongside tools. Full write-up in
  `/notes/mcp-apps-article-analysis.md`. Cloned both real primary
  sources directly (`modelcontextprotocol/modelcontextprotocol` for the
  dated blog posts/SEPs, `modelcontextprotocol/ext-apps` for the actual
  normative spec file) rather than trusting the article's paraphrase —
  the cleanest verification round so far: every specific, checkable
  claim held up exactly, including the Nov 21 2025 SEP-1865 proposal's
  real authorship, the Jan 26 2026 "first official MCP extension"
  announcement's exact named launch clients (ChatGPT/Claude/Goose/VS
  Code), the July 28 2026 Release Candidate's real Extensions Track
  text, the Sep 11 2026 AWS Bedrock AgentCore example (confirmed real
  via web search), and the `_meta.ui.resourceUri`/`visibility` mechanism
  matching the spec's own "Resource Discovery" section character-for-
  character. **A real technical finding the article itself doesn't
  flag**: probing the real official `mcp` Python SDK (2.3.0, already
  used by `/builds/prop-firm-mcp-server/`) directly before writing any
  code showed it enforces **neither** of the spec's two host-side MUST
  rules (filtering `tools/list` by visibility; rejecting `tools/call`
  from the wrong caller role) — both are the spec's host requirements,
  not server requirements, so a server built on today's reference SDK
  gets zero enforcement for free. **A real cross-article connection**:
  Harald Kirschner (VS Code/Microsoft) is quoted in this article's own
  primary source and separately listed as a Core Maintainer in the
  previous round's Agent Plugins spec — the same person representing
  the same company's position across this project's two most recent
  MCP-standardization rounds, visible only reading both. **Extended**
  `/builds/prop-firm-mcp-server/` (checked `/builds/` first — this
  project's one real, tested, official-SDK MCP server had zero UI
  resources, exactly the gap this article's mechanism fills) with a
  real `ui://` dashboard resource for `prop_firm_compare_sizes`
  (`ui_resources.py`, real HTML/JS implementing the spec's two-way
  `postMessage`/`callServerTool` contract), a genuinely new app-only
  tool `prop_firm_refresh_compare_sizes` (`visibility: ["app"]`, hidden
  from the model's tool list, still callable from inside the App), and
  `host_shim.py` — a minimal, faithful host-enforcement stand-in for the
  two MUST rules the real SDK leaves unenforced, since no live
  MCP-Apps-compatible host exists in this sandbox to test against.
  15/15 new tests pass, including the real metadata round-tripping
  through the SDK, the host shim correctly excluding/rejecting the
  app-only tool for a model caller while allowing it for an app caller,
  the real resource reading back with the exact required
  `text/html;profile=mcp-app` MIME type and genuine two-way-contract
  HTML, and a numeric cross-check against the same already-proven
  `run_compare_sizes()`. Both pre-existing test suites re-run to confirm
  no regression — `test_client.py` needed one real, expected update
  (four tools → five) and passes; `test_http_client.py` skips cleanly on
  its own pre-existing redis-not-installed path. Deliberately not built:
  the HOST's half of the contract (sandboxed iframe, CSP construction,
  real postMessage delivery) — no compatible host exists here to test
  it against, and a toy simulation of a security-relevant component
  would risk false confidence rather than real proof.
- **Sixth `ruthless-gate` round, and the first on three vendor PDFs at
  once**: "AI Agents in Data Platforms For Dummies®, Cloudera® Special
  Edition" (Dipankar Mazumdar/Wiley, 51pp), "The Data Readiness Index:
  Understanding the Foundations for Successful AI" (Cloudera, 9pp),
  and "The RAG Cookbook" (Progress Software, 13pp) — triggered by the
  standard phrase, no other instruction. Full pointer in
  `/notes/data-readiness-gate-analysis.md`; verdict page at
  `/builds/data-readiness-gate/` (two vendors, so the multi-source rule
  applied per-source rather than per-company: all three named sources
  got at least one credit and one stop). Measured first: all three
  PDFs' sha256 hashes re-derived fresh rather than trusted from an
  earlier-round transcription — an earlier concern that one hash
  looked 65 characters long (one over SHA-256's correct 64) was
  checked directly and resolved (RESOLVED, recorded on the page per
  the skill's "correct yourself in public" rule): a manual-counting
  artifact, not a real data problem. Resolved a `pdftotext`
  chart-label-scrambling ambiguity the skill's own precedent examples
  hadn't covered before (all prior instances were regex/text-matching;
  this was rotated bar-chart axis labels) by rendering the Readiness
  Index's own pages 6–8 visually via the Read tool's native PDF-page
  image output and reading the real bar values directly, rather than
  trusting pdftotext's scrambled reading order. 9 external claims
  checked via web search — 2 arXiv papers, 1 GitHub repo
  (cloudera/iceberg-mcp-server), Neon's branching architecture, REMi
  (confirmed real, open-source, Mistral-7B-based, built by Nuclia/
  Progress), "qualitative easing" (confirmed a real, legitimate
  financial term — not a garbled stand-in for "quantitative easing"),
  a Harvard Business Review Analytic Services statistic, a 2025
  Cloudera survey statistic, and a webinar's real speaker — all 9 came
  back confirmed real, a clean verification round on pure factual
  existence. Found a real, well-evidenced internal seam in the
  Readiness Index: two adjacent catalog/lineage stats (91%/47%) are
  joined with "However," implying tension, but share no stated
  denominator (91%+47%=138%, impossible as mutually exclusive shares
  of one base) — confirmed as a real, isolated exception by checking
  that two OTHER paired sub-stats in the same document (38+47=85,
  8+15=23) add up exactly. Two genuine cross-source findings, each
  needing two different PDFs read together: the Dummies book presents
  catalog+lineage as solved, foundational architecture, while
  Cloudera's own separate survey (same vendor) shows real deployment
  is partial (only 47% enterprise-standardized); and the RAG
  Cookbook's (Progress) advanced retrieval techniques all presuppose
  well-integrated source data, while Cloudera's own independent survey
  (a different vendor) shows only 30% of IT leaders call their data
  fully integrated. A precisely dated finding: Cloudera ran two
  distinct, differently-sampled, differently-partnered AI-data-
  readiness surveys within about two days of each other in March
  2026, cited by one as if merely corroborating the other. A
  document-internal paradox the source half-states but never closes:
  Telecommunications tops both the visibility (89%) and access (84%)
  charts and separately reports the highest rate (60%) of
  infrastructure "always" hindering operations — the document
  explicitly connects the first two facts, then immediately shows
  Telecom is ALSO the worst-governed of 7 industries, without ever
  stating that specific connection; a Spearman rank correlation
  recomputed independently in `test.js` (ρ≈-0.393 both ways) confirmed
  this is a real pattern across all 7 industries, not a two-industry
  anecdote. A precise credit: Chapter 5's title, "More than Ten Key
  Takeaways," is exactly accurate — 10 core bullets (matching the
  chapter's own "Ten important concepts" preview) plus one explicitly
  separate bonus section, 11 total, counted directly. A genuine gap:
  the one empirical benchmark paper the Dummies book cites is never
  referenced again anywhere in its 51-page body (confirmed via grep,
  one hit total). A minor real copy-editing error in the RAG
  Cookbook's own CTA ("What to know more?" for "Want to know more?").
  **A real rendering bug found and fixed during verification, not
  assumed working from reading the CSS** — the same failure class
  this project's `wp-prompt-pack-gate` round hit: the first draft's
  375px mobile screenshot came back 466px wide, traced to all four
  `<table>` elements lacking `table-layout: fixed` and growing past
  their container, hidden from `document.documentElement.scrollWidth`
  (clipped by `overflow-x: hidden`) while `document.body.scrollWidth`
  — what the real screenshot measures — still showed the overflow;
  fixed with `table-layout: fixed` plus `overflow-wrap`/`word-break`
  on every table cell, and `test.js` hardened to check
  `document.body.scrollWidth` in addition to `documentElement`'s at
  both 375px and 1280px so a regression can't hide again.
  Re-screenshotted clean afterward (confirmed 375×23050 and
  1280×10922 via direct PNG header read, not by eye alone). Three new
  detector types (per-source credit/stop requirement, source-
  fingerprint recompute, `--stop`-as-text-colour check) each proven to
  actually fire via a planted counterexample before being restored.
  345/345 assertions pass on the final run. Build fingerprint:
  `185e8c5a38d70543`. Source fingerprint: `669ac0de7eaa06dc`.
- **Deep analysis + new build from four pasted NocoBase articles** — a
  years-long "Top N open-source X on GitHub" listicle series, bare URLs
  given first, full article text pasted after this round confirmed
  `medium.com`, `nocobase.com`, and `dev.to` are all unreachable from
  this sandbox (DNS failures, the same egress-restriction class as
  arxiv.org/Hugging Face/agentskills.io/puter.com, confirmed directly
  via `curl` and four failed web-fetch subagent dispatches before the
  user pasted the text directly). Full write-up in
  `/notes/nocobase-listicle-series-analysis.md`. All four are
  cross-posts of NocoBase's own blog, not independent reviews.
  **Headline finding**: NocoBase ranks its own product in every one of
  its own "Top N" surveys of that category — #11 of 11 (dead last) in
  admin dashboards, #6 of 10 in ERP/CRM, listed first in both AI-
  platform lists — disclosed voluntarily mid-article in the two 2026
  posts ("Hey, you're reading the NocoBase blog") but absent from the
  2024/2025 posts, a real, checkable improvement in transparency over
  roughly 18 months. A real, reproducible link bug: both "Gentelella"
  and "Ngx-admin" in the admin-dashboard article have their title link
  pointing at the exact same URL — React-Admin's own homepage, a third,
  unrelated entry — read directly off the article's markup. A real
  factual misattribution, checked via web search: the ERP/CRM article
  credits Huly Platform to "the Human Colossus Foundation," but the
  real developer is Huly Labs (GitHub org `hcengineering`); the Human
  Colossus Foundation is a real, entirely unrelated nonprofit, with no
  connection found beyond the coincidental shared word. ERPNext's
  claims cross-check cleanly against this project's own, separately-run
  Week 24 round. **The strongest finding needed two dated snapshots
  read together**: of four projects appearing in both AI-platform
  articles (~2.5 months apart), RAGFlow (+4.3K) and MaxKB (+0.6K) grew
  as expected, but Windmill (−0.2K) and Activepieces (−0.3K) both show
  real GitHub star counts *decreasing* — essentially impossible on
  their own, more likely an imprecise manual re-snapshot than genuine
  star loss, stated as the likely explanation rather than an
  accusation. NocoBase's own count for itself, across all four dated
  articles over two years (13.0K→15.5K→23.9K→24.8K), moves cleanly the
  expected direction the whole time — a direct, stated correction of an
  earlier wrong hypothesis from this same round (this round's own
  pre-paste web searches had surfaced NocoBase's self-reported count at
  several seemingly scattered values, read at the time as possible
  inconsistent self-reporting; the real article text showed those were
  simply different snapshots from *other*, differently-timed NocoBase
  articles in adjacent categories, not inconsistency — corrected in
  public rather than silently dropped). **Built**: checked `/builds/`
  first — `curriculum-link-auditor` checks a list's claims against a
  repo's real README, `readme-link-auditor` resolves anchors/relative
  links within one document; neither does cross-entry link-collision
  detection or cross-snapshot metric-drift checking — `/builds/
  listicle-integrity-checker/`, a standalone, dependency-free Python
  tool generalizing all three mechanisms (self-referential-ranking
  detection, link-collision detection, cross-snapshot metric-
  monotonicity checking), tested against the real transcribed text of
  all four source articles (not synthetic fixtures) plus discrimination
  cases proving each check stays quiet on clean input (a short
  publisher name doesn't false-positive on an unrelated substring
  match; two entries linking to two different real homepages isn't a
  collision; a metric that only increases isn't flagged). 22/22 tests
  pass, including real subprocess CLI runs with clean, non-traceback
  error handling for a missing file and malformed JSON. No bug found in
  this build's own first draft, stated plainly rather than
  manufactured. Deliberately not built: fetching the source articles
  itself (worked around by the user pasting text directly, consistent
  with this round's confirmed restriction) and a live GitHub-API lookup
  to resolve the two star-count regressions definitively — minting
  push-capable credentials to an unrelated third-party repo just to
  read one number is the same disproportionate step this project's
  `curriculum-link-auditor` round already declined for the same reason.
- **Deep analysis + new build from a pasted Substack article: "The
  presentation rules MIT taught its students, turned into a Claude
  skill"** (Frank Andrade/Artificial Corner) — a paywalled piece: the
  free portion covers Patrick Winston's real MIT "How to Speak" lecture
  rules and three free prompts; the paid portion (never seen) describes
  a Claude skill applying them automatically plus a branded PowerPoint
  export. Full write-up in
  `/notes/winston-talk-checker-analysis.md`. Confirmed Frank Andrade/
  Artificial Corner is a real, existing Substack newsletter, but its
  claimed "93,000 people read it every week" couldn't be confirmed to
  that exact figure — the only public number found (a related Substack
  profile) shows "51K+," a different metric from a different page.
  `ocw.mit.edu` is blocked by this sandbox's egress proxy (confirmed via
  direct `curl`, extending the same restriction class as arxiv.org/
  Hugging Face/agentskills.io/dev.to/medium.com/nocobase.com), so the
  primary lecture transcript couldn't be read directly — checked the
  article's 7 specific claims instead against two independent sets of
  real student/reader lecture notes (GitHub Gists). 4 of 7 confirmed
  exactly by both independent sources (no logos/clutter/background
  decoration; arrows not a laser pointer; the five memorable-talk
  elements, Symbol/Slogan/Surprise/Salient idea/Story, named
  identically). 1 of 7 confirmed in substance but stated more
  absolutely in the article than in the real notes: ending on a
  "Contributions" slide and never literally saying "thank you" last —
  one of the two real sources frames "Contributions" as "perhaps
  better," not a hard rule, and lists "salute the audience" as one of
  three closing options, not the article's implied single correct
  choice. 2 of 7 specific, confident numbers (a ~7-second pause after
  asking the room a question, a minimum "40-point" font, ~20% of any
  audience checked out at any moment) weren't found in either
  independent source at all — not proven false, genuinely unconfirmed,
  consistent with this project's standing practice of flagging
  precise-sounding figures with no traceable primary source. Credited:
  the real, well-corroborated core mechanism (say the main idea three
  times, "fence" what it's not, signpost between sections, close on
  contributions) matches both independent sources closely. **Built**:
  checked `/builds/` and `.claude/skills/` first — nothing in this
  project checks presentation/deck content, a genuinely new gap —
  `/builds/winston-talk-checker/`, a dependency-free Python tool
  implementing only the confirmed rules as mechanical checks over a
  structured deck representation (slides + optional speaker notes),
  not the paywalled skill (never seen, nothing derived from it) and
  not the three unverified numbers. Honestly marks two checks
  `not_assessable` by default: whether a slide visually has logo/
  clutter (this checker reads text, not a rendered image — needs a
  hand-filled field or a future `.pptx` reader) and whether the
  declared Symbol/Slogan/Surprise/Salient idea/Story are *genuinely*
  memorable (an opt-in, self-reported field, never inferred from
  prose). 38/38 tests pass, including a real discrimination pair (a
  deliberately well-built deck passing every checkable rule, a
  deliberately bad one failing/warning on every rule it violates on
  purpose, modeled on the article's own described demo — a 10-minute
  "How I use Claude" team talk — since the article never shows the
  actual deck content, stated plainly as this build's own content) and
  real subprocess CLI tests with clean, non-traceback error handling.
  **Three real bugs found and fixed in this build's own first draft,
  not manufactured**: the "good" fixture's opening slide stated the
  promise but not the main idea itself, so the newly-written
  `main_idea_repeated` check correctly failed it on the first run
  (fixed the fixture, not the check — Winston's rule is to say the
  idea at the start too); the "bad" fixture's deliberately-overlong
  slide bullet was actually only ~32 words, under the 40-word
  threshold it was meant to violate (fixed the fixture, not the
  threshold); and a plain test-authoring mistake
  (`Deck(five_elements=...)` missing the required `slides` argument),
  caught immediately by a `TypeError` on the first real run.
  Deliberately not built: a `.pptx` reader to populate the clutter
  check automatically from a real file, and anything resembling the
  paywalled skill's own actual prompt or branded-export behavior.
- **Deep analysis + new build from a pasted Substack article: "How to
  build your second brain with NotebookLM"** — a guest post by Hamza
  Khalid (AI in public) for Frank Andrade's Artificial Corner, the same
  publication the Winston Talk Checker round analyzed, a different
  guest author this time. Full write-up in
  `/notes/second-brain-notebooklm-analysis.md`. Checked rather than
  taken on the article's word: NotebookLM really was renamed "Gemini
  Notebook" on July 16, 2026 (Google's own Workspace Updates blog,
  `notebooklm.google.com` now redirecting to the real
  `notebook.google.com`); "Configure Chat" is a real, current feature
  matching Google's own help docs exactly (Default/Learning Guide/
  Custom styles, Default/Longer/Shorter length); Hamza Khalid/"AI in
  public" is a real, active Substack; and the article's Ebbinghaus
  claim ("more than half of new material was gone within an hour")
  matches the real, independently-replicated figures (~50-56%), not an
  invented statistic. No live NotebookLM/Gemini Notebook access from
  this sandbox (needs a real Google login) — UI claims checked against
  Google's own written docs, never exercised live, stated plainly.
  **The real finding**: the article cites Ebbinghaus's forgetting
  curve (decay fastest early) to justify urgency, then prescribes a
  flat weekly batch review ("every Sunday, add what you saved that
  week") with no per-item spacing — the opposite structural idea from
  spaced repetition, the technique Ebbinghaus's own research directly
  motivated. Quantified with real `date.weekday()` arithmetic, not
  estimated: an item saved on a Monday waits 5 extra days for its first
  review versus a day-1 spaced-repetition checkpoint, averaging 2.0
  extra days across the week. A real caveat included rather than
  oversold: Karpicke & Roediger (2007) found equally-spaced retrieval
  beat expanding retrieval on recall after two days in at least one
  study, so this is a real tension in the article's own reasoning, not
  proof its cadence is simply wrong. Credited: the article's own
  custom-instructions block (Step 4) is a genuinely well-constructed
  anti-hallucination contract — grounding-only, an explicit fallback
  phrase, a citation requirement, disagreement-surfacing — arrived at
  independently in a different domain (personal knowledge management)
  from this project's own repeated RAG-grounding work
  (`checkGrounding.ts`, `qualityBoundary.ts`), a real convergent
  finding. **Built**: checked `/builds/` first — `agent-memory-layer`'s
  lifecycle is for *agent* memory records, a different concept from
  human review scheduling; nothing checks a system-prompt/custom-
  instructions block's text against a stated rule set outside this
  project's deck/skill-frontmatter checkers in other domains —
  `/builds/second-brain-toolkit/`: `review_scheduler.py` (the computed
  weekly-lag finding above, plus a real expanding-interval scheduler,
  `DEFAULT_INTERVALS = (1, 3, 7, 14, 30)`, explicitly caveated rather
  than claimed optimal) and `prompt_auditor.py` (six checks derived
  directly from specific clauses in the article's own real Step 4 text,
  three load-bearing FAIL-level and three softer WARN-level, not a
  generic rubric). 31/31 tests pass, including the article's own real,
  verbatim instructions text passing every check and a naive "be a
  helpful assistant" block failing/warning on every one — a true
  discrimination pair. **A real bug caught in this build's own first-
  draft hand math, not manufactured**: a manual pass computed Monday's
  lag to the next Sunday as 5 days; running the actual
  `date.weekday()` arithmetic gave 6 — caught by recomputing directly,
  with every affected test and the README's table corrected to the
  real numbers. Deliberately not built: anything resembling the
  paywalled Starter Kit's four notebook blueprints/12 prompts/AI-mentor
  technique (never seen), a live NotebookLM/Gemini Notebook
  integration, or a claim that the expanding-interval schedule is
  proven optimal for all material.
- **Deep analysis + new build from a pasted Substack article: "Build a
  second brain that Claude can read, write and keep tidy for you"** —
  Frank Andrade's own piece this round (Artificial Corner), not a guest
  post like the prior NotebookLM round. Full write-up in
  `/notes/obsidian-llm-wiki-analysis.md`. Unlike the two prior rounds
  from this publication, most of the paid content was actually included
  in the paste; only the very last section (a weekly-review skill) cut
  off before describing the skill itself. Verified rather than taken on
  the article's word: Andrej Karpathy's "LLM wiki" idea is a real
  GitHub gist (April 2026,
  `gist.github.com/karpathy/442a6bf555914893e9891c11519de94f`), with
  the article's own setup steps confirmed as an accurate, concrete
  walkthrough of a gist multiple sources describe as deliberately
  abstract; Anthropic really did merge Claude's chat and Cowork modes
  (announced mid-September 2026), with Claude Code confirmed to stay
  separate, matching the article's framing exactly (one UI detail — a
  literal icon toggle in one window — wasn't found described anywhere,
  reported as unconfirmed, not disputed); Obsidian Sync's "$5/month"
  and the official Web Clipper extension both check out exactly.
  Credited: the health-check prompt's own filtering rule ("only report
  what would mislead me if I followed it today") is a genuinely sharp
  design choice, the same "turn a checklist into an actual check"
  instinct this project has credited before (Factory.ai's Autonomy
  Maturity Model paper). **The real gap**: all three of the health
  check's named targets (contradictions, stale claims, coverage gaps)
  plus that filtering rule are given only as a live prompt re-
  interpreted fresh on every run — no structural property backs any of
  them, so two runs against the same wiki aren't guaranteed to agree.
  **Built**: checked `/builds/` first — `agent-memory-layer`'s `STALE`
  lifecycle state is for *agent* memory records, a different domain
  from a cross-linked personal topic wiki; `manifest-drift-guard`
  checks byte-identical file-hash drift, not semantic claim staleness
  — a genuinely new gap — `/builds/wiki-health-check/`: three checks
  (`check_contradictions`, `check_staleness`, `check_coverage_gaps`)
  against a structured `RawSource`/`WikiNote`/`Claim` representation,
  with every claim tagged `actionable` or `cosmetic` at creation — the
  article's own filtering rule applied structurally instead of left as
  a per-run judgment call. 14/14 tests pass, including a clean healthy-
  wiki case and a deliberately broken wiki modeled directly on the
  article's own worked scenarios (a budget cap reversed between a March
  and June meeting — the article's own exact example; two notes citing
  conflicting client deadlines; "pricing"/"budget" each mentioned
  across 3+ raw sources with no dedicated note; a cosmetic vault rename
  correctly triggering nothing) — a real discrimination test across all
  three checks plus the cosmetic filter together. **A real bug caught
  in this build's own first draft, not manufactured**: a test fixture's
  date was accidentally written as a Python string-slice expression
  instead of a plain date string, caught immediately by the first real
  test run (`date.fromisoformat` raised) rather than by inspection. A
  second issue caught by re-reading the logic before the suite ever
  ran: `check_contradictions`'s first draft skipped an entire subject
  group the moment any one claim in it was cosmetic, instead of
  filtering just the cosmetic claims and checking what remained — fixed
  before execution. Deliberately not built: a claim-extraction step
  turning freeform prose into the structured `Claim` objects this tool
  checks (that's the job the article hands to a live LLM; faking it
  with a keyword heuristic would misrepresent what the real health
  check does), a live Obsidian/Claude desktop integration, or the
  paywalled weekly-review skill the article teases but never describes.
- **Deep analysis + new build from a pasted Medium article with a real
  linked repo: "Building Transportive AI: A Cleaner Way to Code with
  Agents"** (Fareed Khan, an eighth source from this author). Full
  write-up in `/notes/transportive-ai-analysis.md`. Cloned
  `FareedKhan-dev/transportive-ai` directly rather than trusting the
  article's code samples: every module path the article names actually
  exists (`spec/`, `index/`, `engine/`, `coord/`, `verify/`, `guard/`,
  `ledger/`, `loop/`, `eval/`), a real, complete codebase matching the
  article closely. **The central finding**: unlike earlier Fareed Khan
  sources this project has analyzed (`agentic-warehouse-analyst`'s real
  executed 6,679-line notebook with a real 4,005-call cache;
  `dynamic-workflow-agents`' two real executed notebook editions), this
  repo's `notebook.ipynb` has zero executed cells (all 16 code cells
  show `execution_count: null`, confirmed by parsing the notebook JSON
  directly) and `assets/oracles/` — the 44 hidden test oracles the
  whole evaluation depends on — contains nothing but a `.gitkeep`. The
  repo's own README states plainly, under "Not done yet," that the
  oracles are empty, the fork commits are "stand-ins," and the fold
  step from raw execution logs to the `results/story.json` shape "is
  still to write" — and `results/derive.py`'s own docstring says every
  derived number is marked `{"v": ..., "provisional": true}` "until a
  full run replaces it." Confirmed directly: all 288 records in the
  real `results/story.json` (36 tickets × 4 arms × 2 coders, matching
  the article's own "288 ticket runs" exactly) carry `provisional:
  true`, including the article's own headline claim ("the full machine
  passed 33 of 36 tickets with Opus" = `arms.A4.opus.pass`, provisional).
  The article's narrative never discloses any of this — dozens of
  confident numbers (Wilson intervals, sha256 patch hashes, minute-level
  timings, "315.01 credits across 288 ticket runs") print with zero
  hedge, except one real, honest disclosure at the very end about an
  unrelated topic (the real Saleor issue's own author calling the bug
  "unlikely," confirmed by fetching the live issue #19812 — its two
  acceptance criteria match the article's quotes verbatim). Also
  confirmed real: Medusa #16012/PR #16097 (the "would pass without the
  lock too" quote is real, from a PR comment rather than the
  description — a minor nuance), UCI Online Retail II's exact
  "1,067,371 lines"/CC BY 4.0/Chen 2012 citation, and the "not rocket
  science rule" attribution to Graydon Hoare (reasonable, though
  independent sources credit Ben Elliston with originating the idea).
  **Built**: checked `/builds/` first — `fingerprinted-ledger-prereg/`,
  `manifest-drift-guard/`, and `paired-bootstrap-ratchet/` are all
  adjacent but none track provenance through a derivation pipeline or
  gate publication against disclosure — a genuinely new mechanism —
  `/builds/provisional-data-gate/`: a `Leaf`/`combine()` type enforcing
  derive.py's own stated propagation rule ("provisional if any input
  is") as code rather than a comment, `load_leaf_tree()` to parse any
  real results file using that convention, and `publish_check()`, which
  flags any `Claim` resting on provisional data unless explicitly
  disclosed. 24/24 tests pass, including the real, unmodified
  `results/eval.json`/`claims.json` committed as fixtures, and the
  actual finding reproduced as a test: six of the article's own real
  headline numbers, checked against the article's own real (but
  off-topic) disclosure — all six correctly flagged, matching exactly
  what the published article did. **One real slip caught in this
  build's own first draft**: `cli.py`'s first version carried a dead,
  unused `load_claims()` function with a nonsensical placeholder line,
  caught by re-reading the file before writing tests, removed before
  any test ran. Deliberately not built: a reimplementation of
  transportive-ai's own architecture (spec mining, the Z3 solver, the
  agent team, verification rings) — several of its component ideas
  already have real builds here from earlier Fareed Khan sources.
- **Deep analysis + new build from a pasted Medium article: "Building
  the Entire RAG Ecosystem and Optimizing Every Component"** (Fareed
  Khan, a ninth source from this author). Full write-up in
  `/notes/rag-ecosystem-analysis.md`. Cloned the real linked repo,
  `FareedKhan-dev/rag-ecosystem`, and found two things before reading
  a single cell for meaning: its `LICENSE` reads "Copyright (c) 2025
  LangChain" (not Fareed Khan), and its one commit is titled "MIT
  LangChain." A legally correct minimum (MIT requires the original
  copyright notice preserved), credited as such — but the article's
  own prose never discloses this: written entirely in first person
  ("My Table of Contents," every diagram "Created by Fareed Khan"),
  with every "LangChain" mention in the real README about *using* the
  library, never about the content's own origin (grepped the full
  README for any disclosure phrase — zero hits beyond generic tool
  mentions). **Verified directly rather than assumed from the license
  line alone**: cloned the real, public `langchain-ai/rag-from-scratch`
  (Lance Martin's own LangChain repo — his Hub handle is `rlm`,
  matching the article's own `hub.pull("rlm/rag-prompt")` call, itself
  a specific clue pointing here before the clone even confirmed it).
  The Step-Back Prompting few-shot examples ("Could the members of The
  Police perform lawful arrests?," "Jan Sindel's was born in what
  country?") are character-for-character identical in both repos,
  confirmed by direct `grep`, not inferred from similarity — and
  broader term checks (`RAPTOR`, `ColBERT`, `cosine_similarity`,
  `physics_template`, `TutorialSearch`, `reciprocal_rank_fusion`,
  `get_unique_union`) confirm the overlap covers roughly two-thirds of
  the article, not one cherry-picked example. The evaluation chapter's
  specific examples ("capital of France and Spain," "what is 3+3?")
  don't appear in `rag-from-scratch`'s five notebooks at all, checked
  directly — reported as unconfirmed origin, not assumed either way.
  Credited: the described RAG techniques are accurately explained, and
  the named libraries (`deepeval`, `grouse`, `RAGAS`, `RAGatouille`)
  are all real, actively maintained projects. **Built**: checked
  `/builds/` first — `curriculum-link-auditor/` checks a curated
  list's factual claims against a repo's real README, a different
  mechanism from detecting verbatim text/code reuse between two
  corpora and checking whether it's disclosed — a genuinely new gap —
  `/builds/content-provenance-check/`: `ngram_fingerprints()` (8-word
  sliding-window fingerprints), `find_reuse()`, and `is_disclosed()` —
  the key piece, requiring a disclosure text to name a source
  *specifically*, never from a bare mention of a generic brand/tool
  name it also happens to share, closing exactly the false-positive a
  naive "does it say LangChain anywhere" check would have produced
  here. 22/22 tests pass, including real short excerpts from both
  actual repos committed as fixtures, and the actual finding reproduced
  as a permanent regression test. **One real bug caught by the test
  suite's own first run**: a first-draft fixture meant to show "low but
  nonzero overlap" shared only 5 of the required 8 consecutive words,
  producing zero matches instead — fixed by rebuilding the fixture to
  genuinely share one full 8-word window. Deliberately not built: a
  general web-crawling plagiarism detector (this module takes reference
  texts as explicit input, matching how this round's own investigation
  worked) and a verdict on the evaluation chapter's unconfirmed source.
- **Deep analysis + extended build from a pasted Medium article: "Building
  a Multi-Agent AI System with LangGraph and LangSmith"** (Fareed Khan, a
  tenth source from this author, and the direct follow-up round to the
  RAG Ecosystem analysis). Full write-up in
  `/notes/multi-agent-langgraph-analysis.md`. Cloned both
  `FareedKhan-dev/Multi-Agent-AI-System` and the real, directly-named
  `langchain-ai/langgraph-101`. **The opposite verdict from last round,
  and it matters that it's reported fairly**: this repo's own `LICENSE`
  names Fareed Khan as copyright holder (not LangChain), and 9 of 11
  shared-filename diagram images between the two real repos are
  byte-for-byte identical (confirmed via `sha256sum`) — but this time
  the article's own captions read "(From LangChain — OpenSource)" with
  a direct repo link, genuinely disclosing exactly that reuse. The core
  `get_engine_for_chinook_db()` function is functionally identical
  between the two repos but not word-for-word copied — Fareed Khan's
  version layers his own expanded explanatory comments on top — and
  full-notebook n-gram overlap is only ~9.6%, far below the near-
  universal overlap found in the rag-ecosystem round. Checked
  `/builds/` first — `content-provenance-check/`, built from last
  round's finding, is the direct, obvious fit, not a new build.
  **Extended**: added a second, independent real-world fixture pair
  (the Chinook DB function from both repos, the article's real caption
  text) proving `check_provenance()` reaches the *correct, opposite*
  verdict on a second real input, not just the one finding it was
  built from; and `find_binary_reuse()`, a new sha256-based function
  for byte-identical file detection (images carry no words for the
  existing n-gram fingerprinting to work on) — the same method used by
  hand to confirm the 9-of-11 image finding, tested against small
  synthetic fixture directories modeling the real shape rather than
  committing large real PNGs. 30/30 tests pass (22 original + 8 new).
  No bug found this round, stated plainly rather than manufactured.
  Deliberately not built: perceptual image hashing (this round's real
  finding was byte-identical reuse, which sha256 already catches
  exactly; no evidence of a near-duplicate case to justify it).
- **An exact duplicate re-paste correctly declined.** The user pasted
  "Building Fast Computer Agents to Solve Complex Tasks" / "The Case for
  Interface Lifting in AI Agents" (Fareed Khan) again, with no new
  instruction. Confirmed via `grep`/`ls` against this file and
  `/notes/`/`/builds/` that this exact article was already analyzed and
  built from twice before in this project
  (`/notes/interface-lifting-fast-computer-agents-analysis.md`,
  `/builds/interface-lift-toolkit/`), per this project's own "diff a
  repeat upload before touching anything" rule. No changes made; the
  user was told plainly rather than the work being silently redone.
- **Deep analysis + extended build from a pasted Medium article:
  "Building DeepSeek R1 from Scratch Using Python"** (Fareed Khan, an
  eleventh source from this author) — a from-scratch reproduction of
  DeepSeek R1's GRPO training pipeline on a small `Qwen2.5-0.5B-
  Instruct` stand-in, with five named reward functions whose names and
  style closely resemble Hugging Face's own `open-r1` project. Full
  write-up in `/notes/deepseek-r1-from-scratch-analysis.md`. Cloned
  both real repos, `FareedKhan-dev/train-deepseek-r1` and
  `huggingface/open-r1`, per the same provenance-checking discipline as
  the two immediately preceding rounds. `train-deepseek-r1`'s own
  `LICENSE` correctly names Fareed Khan, not a third party — same
  pattern as the langgraph-101 case. **Real, verbatim-level reuse
  confirmed on two of the five reward functions**: `reasoning_steps_
  reward`'s regex pattern is character-for-character identical
  (`r"(Step \d+:|^\d+\.|\n-|\n\*|First,|Second,|Next,|Finally,)"`, same
  bullet markers, same "magic number 3" scaling), and `get_repetition_
  penalty_reward`'s core formula and error string
  (`raise ValueError(f"max_penalty {max_penalty} should not be
  positive")`) match exactly — measured at 22/179 shared n-gram windows
  (12.3%) via this project's own `content-provenance-check` tool. Real,
  independent rewriting elsewhere: `accuracy_reward` trades `open-r1`'s
  "skip unparseable examples" (`None`) for a fixed neutral reward
  (`0.5`); `get_cosine_scaled_reward` reuses `accuracy_reward()`
  internally and **caps `progress` at 1.0** where `open-r1`'s own
  version doesn't — a real, credited fix of a latent bug in the
  original (uncapped progress can push the cosine term past a full
  period); the repetition-penalty reward here drops `open-r1`'s
  Chinese/`jieba` branch and its citation of the reward's own source
  paper. **The finding: real reuse, and real, specific disclosure** —
  the repo's own real `README.md` (lines 1661-1673) carries an explicit
  "## Citation" section naming "Open R1: A fully open reproduction of
  DeepSeek-R1" and `https://github.com/huggingface/open-r1` directly, a
  specific credit, not a bare "Hugging Face" brand mention (confirmed:
  every other "Hugging Face" reference in that same README is a
  dataset/library-usage link, the same false-disclosure trap the
  rag-ecosystem round's "LangChain" mentions were) — the opposite
  verdict from rag-ecosystem, matching the langgraph-101 round. One
  honest limit stated plainly: whether this citation also appears in
  the Medium article's own text (vs. only the repo README) wasn't
  independently confirmed this round, since the pasted article content
  available ended at the Distillation section, immediately before it.
  **A real gap found in `/builds/content-provenance-check/` itself**:
  `find_reuse()`'s n-gram overlap on `reasoning_steps_reward` measured
  under 3% despite the regex being 100% identical, because the pattern
  string has no internal whitespace — a single unbroken "word" to the
  word-splitting fingerprinter — and the surrounding docstrings were
  independently rewritten, so no 8-word window ever lines up around it.
  The same class of gap `find_binary_reuse()` closed for images last
  round ("this content carries no words to fingerprint"), just a
  different reason. **Extended**: a third, independent real-world
  fixture pair (the real repetition-penalty and reasoning-steps cells
  from both repos, the real Citation-section text), proving
  `check_provenance()` reaches the correct "disclosed" verdict a third
  time and that a bare "Hugging Face" mention still correctly fails
  `is_disclosed()`; and `extract_literal_tokens()`/
  `find_literal_token_reuse()`, a new function closing the gap above —
  exact-match detection for whitespace-free literal tokens at least 20
  characters long, proven directly against the real identical regex.
  39/39 tests pass (30 prior + 9 new), including one real bug caught by
  the test suite's own first run: a first-draft assertion checked for a
  specific phrase only inside `find_reuse()`'s default 3-sample
  preview, which didn't happen to include it — fixed by requesting more
  samples in the test, not by weakening the assertion. Deliberately not
  built: wiring the new literal-token function into `check_provenance()`/
  the CLI by default (a 20-character token match is a weaker signal
  than an 8-word shared phrase, so it stays separately called, same
  convention as `find_binary_reuse()`); a reuse verdict on
  `accuracy_reward`/`format_reward`/`get_cosine_scaled_reward`, each of
  which shows real independent rewriting.
- **Three real external Claude skills vendored: Emil Kowalski,
  Impeccable, Taste Skill.** A direct setup instruction (a repo link
  to `pbakaus/impeccable`, a blocked YouTube Shorts link, and "3 SKILLS
  FIRST 'PLUS' 2 CONNECTORS" naming Emil Kowalski/Impeccable/Taste
  Skill), not an article to audit. Full write-up in
  `/notes/design-skills-emil-impeccable-taste-analysis.md`. Confirmed
  via web search (the short itself stayed unreachable, same egress
  restriction as every other blocked domain here, now extended to
  youtube.com) that these are three real, independent, actively-
  maintained repos: `pbakaus/impeccable` (24-command design-polish
  skill, Rust-compiled detection engine, Apache 2.0),
  `emilkowalski/skills` (19 animation/UI-craft skills from his work at
  Vercel/Linear, MIT), `Leonxlnx/taste-skill` (an anti-slop frontend
  skill targeting a figma.com/x.ai bar, MIT). **Vendored proportionately,
  not wholesale**, per this project's established "extract the pattern,
  never clone a vendor's branded instance disproportionately" rule:
  `.claude/skills/impeccable/` (full, faithful copy, 2.4MB/63 files —
  confirmed the real repo ships two genuinely different `SKILL.md`
  variants under `.claude/`/`.agent/` for the same version, by diffing
  content, not just file paths); `.claude/skills/emil-design-eng/`
  (the single named skill, not all 19); `.claude/skills/
  design-taste-frontend/` (`SKILL.md` + its 22 prose `references/`
  files, 468KB — deliberately excluding the real 40MB asset/script
  library as disproportionate; its own `Stop` hook degrades gracefully
  when the un-vendored `gate.mjs` isn't found, confirmed by reading the
  hook's own shell logic rather than assumed). Each skill's own
  `ATTRIBUTION.md` states exactly what was/wasn't copied and why.
  **Verified with this project's own `skill_md_validator.py`**, same
  discipline as the marketingskills/mattpocock-skills/Scrapling rounds
  — found and fixed a real false positive (`no-trigger-condition`
  wrongly flagged on impeccable's real "Use to design, redesign..."
  description; the heuristic had "use for" but not "use to," fixed by
  widening it) and confirmed two real, *correct*, expected failures
  (`design-taste-frontend`/`emil-design-eng` both genuinely
  cross-reference content that wasn't vendored — not bugs, not forced
  to pass). Updated five existing tests whose assertions hardcoded "12
  skills" (now 15). 37/37 tests pass. Added a short precedence note to
  `design-rules.md`: these skills' own default aesthetics (most
  visibly `design-taste-frontend`'s figma.com/x.ai house rules) don't
  override an already-locked brand DNA — they're craft/motion/
  accessibility reviewers layered on top, not a second source of what
  a brand should look like. **Left open**: what the instruction's "2
  CONNECTORS" names — neither the blocked video nor either skill's own
  docs tie these three skills to any specific pair, and a Claude
  connector is an account-level OAuth integration where a wrong guess
  costs real setup effort, so this was left for the user to name
  rather than guessed at. **Resolved**: the user named Figma for one.
  Checked rather than assumed: `ListConnectors` confirmed Figma isn't
  among this account's currently-connected integrations at all (Canva,
  Airtable, Notion, ACE Music, Make, Tango are), and
  `SearchMcpRegistry` confirmed a real, directory-listed Figma
  connector exists (`generate_diagram`, `get_design_context`,
  `get_screenshot`, `create_design_system_rules`, etc.) but isn't
  installed for this org — surfaced to the user via
  `SuggestConnectors` rather than claimed as connected, since
  connecting one is an account-level OAuth action only the user can
  take, not something this session can do on its own. For the second
  connector, named Canva — already connected and enabled in this
  session per the same `ListConnectors` check — as the natural
  complementary pairing for this design-skill stack (asset/mockup/
  brand-template generation alongside Figma's design-context pull and
  the three newly-vendored craft/taste skills), rather than guessing a
  second unconnected one.
- **Deep analysis + new skill from a bare PDF upload: "Make Claude
  Design From Real References" (the Motion Sites Method)** — a 9-page
  guide, no accompanying instruction, same bare-upload-is-the-
  instruction convention as every prior round. Full write-up in
  `/notes/motion-sites-reference-builder-analysis.md`. Teaches
  installing Anthropic's real `frontend-design` skill + Microsoft's
  real Playwright MCP, then adding a self-built "reference library"
  skill modeled on Motion Sites' own paid product's 4-step method
  (study references → spec → build → screenshot-and-fix). **The
  guide runs a real self-correction on itself** ("THE HONEST NUMBERS":
  Motion Sites' free skill has "40 example designs... 50+ hero videos,
  30 3D cut-out images and 55+ technique recipes, not 700 designs") —
  checked directly by cloning the real `Motionsites-AI/claude-skill`
  rather than trusting the correction itself: 3 of 4 numbers are exact
  (40 examples, 30 alpha-cut-out images, repo age 27 days matching
  "under a month old"), the fourth ("55+" recipes) is a correct but
  3-short understatement of the source's own stated "58 tested
  recipes" — the most precisely self-verified "honest numbers" callout
  this project has checked in any source. **The one real flaw found**:
  the guide's own trust argument ("we only install 5,000+ star
  projects... frontend-design, 197,000+ stars... Playwright MCP, 39K+
  stars") overstates both trusted numbers relative to current web-
  search aggregates (frontend-design ~170k-180k, Playwright MCP
  ~32k-37k, most recently 35,937 on Nov 6 2026) — the opposite
  direction from the careful "Honest Numbers" box, though both real
  figures stay far above the stated 5,000-star bar so the practical
  conclusion holds. **Credited**: cloned `anthropics/skills` directly
  and confirmed the guide's two install commands
  (`/plugin marketplace add anthropics/skills`,
  `/plugin install example-skills@anthropic-agent-skills`) match the
  real `.claude-plugin/marketplace.json` exactly — a real, positive
  contrast with an earlier round's article that got this exact command
  form wrong (`/notes/mattpocock-skills-analysis.md`). Checked
  `.claude/skills/` first: none of the three skills vendored two rounds
  ago implement this guide's core mechanism (a curated multi-reference
  mood board with a per-item "steal: X" note, picked by brief category/
  mood before writing a spec) — `impeccable`'s own `new-work-comp.md`
  explicitly distinguishes its single-approved-comp mechanism from a
  mood board rather than implementing one — a genuinely new gap.
  **Built**: `.claude/skills/reference-builder/` — the guide's own
  given skill file and INDEX.md format, vendored per its own "create
  with exactly this content" instruction, adapted only with two
  project-specific precedence notes (`design-rules.md`'s locked brands
  win over generic guidance; this sandbox's existing direct-Playwright
  screenshot workflow stands in for the guide's separate MCP-install
  step). `references/INDEX.md` deliberately left as a template, not
  populated with fabricated entries — no live browser access to
  actually collect real reference screenshots, and inventing "steal: X"
  notes for images that don't exist would violate the method's own
  first rule. **A real bug found and fixed, copied verbatim from the
  source**: the guide's own given skill-file payload has invalid YAML
  frontmatter (a `description:` field wrapped across three lines with
  no block-scalar indicator), caught immediately by
  `skill_md_validator.py`'s first real run against the literal copy —
  fixed by collapsing it onto one line, the only change needed. Updated
  five existing tests whose assertions hardcoded "15 skills" (now 16).
  37/37 tests pass, all 16 real skills clean except the two already-
  documented partial vendor copies from the prior round.
- **Deep analysis + new build from three bare Cloudera/Microsoft PDFs
  uploaded together**, no accompanying instruction. Full write-up in
  `/notes/cloudera-pdf-bundle-analysis.md`. Measured first via `pdfinfo`
  rather than assumed: the three PDFs' own `CreationDate` metadata spans
  **2019, 2022, and 2026** — a 7-year gap, with no note anywhere that two
  of the three are years stale. "The Great AI Re-Architecture" (2026) is
  real, current, and independently corroborated against Cloudera's own
  August 2026 press release and multiple trade outlets. "Insights from
  the Edge" (2019, Cloudera + Microsoft Azure) hides its own age (no
  visible date in its text) and its "440x more data than 2006" claim
  doesn't match the closest real IDC figure found (a 300x growth from
  2005, not 2006) — recorded as contradicted, not just unconfirmed, since
  a specific conflicting figure exists. "Empowering Innovation" (2022)
  honestly states its own vintage, by contrast. **The round's strongest
  finding**: recomputing a weighted average from "The Great AI
  Re-Architecture"'s own regional breakdown and its own stated sample
  sizes (AMER n=800, EMEA n=400, APAC n=300) not only reconstructs its two
  directly-stated headline figures almost exactly (72% overhaul-needed →
  72.53% computed; 55% canceled-6+-projects → 54.8% computed), it also
  recovers a **73%** governance-complexity figure that independent press
  (Campus Technology) reported for one question, which the report's own
  prose never states directly — it states only a narrower "29% strongly
  agree" figure for that same question, and recomputing against that
  instead correctly fails to reconcile (43.7-point gap), proving the tool
  tells the two questions apart rather than forcing a match. Checked the
  four footnoted claims in "Empowering Innovation" individually: two
  confirmed (17.9% DataIQ revenue-uptick survey, correctly hedged by the
  ebook's own "could lead to" phrasing; 87% ThoughtSpot/HBR frontline-
  staff figure), one with a real, locatable primary source but
  unreachable from this sandbox (a Forrester TEI study for CDP Public
  Cloud, quoted anonymously), and one fully unconfirmed ($2.01B Fortune
  1000 revenue-usability figure, its named source datascienceassn.org
  also blocked here) — a genuine, checkable gradient of citation
  reliability across one document's own footnotes. **Built**: checked
  `/builds/` first (`manifest-drift-guard` checks file-hash drift, not
  PDF vintage; `content-provenance-check` checks textual reuse, not
  citation reliability; `curriculum-link-auditor`/`readme-link-auditor`
  check a list's claims against a repo's README, not a vendor PDF's
  footnotes or a regional-breakdown recomputation — a genuinely new gap)
  — `/builds/pdf-bundle-auditor/`: `vintage_check.py` (PDF-bundle date-
  spread and lapsed-forecast detection), `breakdown_reconciler.py`
  (weighted-average reconciliation against a stated headline),
  `citation_tracker.py` (a `Claim` type that refuses a confirmed status
  without a reason and a source URL). All fixtures are this round's own
  real, independently-checked figures, not synthetic data alone, plus
  discrimination tests proving each check stays quiet on clean input.
  24/24 tests pass on the real run — no bug found in this build's own
  first draft, stated plainly rather than manufactured.
- **A second bare Cloudera PDF bundle (three more ebooks, 2021-2022),
  extending `/builds/pdf-bundle-auditor/` rather than duplicating it.**
  Full write-up in `/notes/cloudera-second-pdf-bundle-analysis.md`.
  Measured first: `pdfinfo` dates span Mar 2021-Nov 2022 (~20 months),
  under the vintage checker's 2-year default threshold — correctly
  **not** flagged, a useful negative-case confirmation the tool
  discriminates rather than always firing. **The round's strongest
  finding**: "7 Elements of a Winning Enterprise Data Strategy" (2022)
  footnotes the exact same "$2.01B Fortune 1000 / 10% usability"
  claim, from the exact same unreachable `datascienceassn.org` URL,
  that the first PDF-bundle round already flagged `UNCONFIRMED` in a
  separate Cloudera ebook ("Empowering Innovation") — the same
  unverified source recycled across two documents from the same
  vendor, which is not independent corroboration, just one unchecked
  number copy-pasted twice. Built `find_cross_document_echoes()` into
  `citation_tracker.py`: groups claims by source URL across documents
  and flags any URL backing an unconfirmed claim in more than one
  document, correctly leaving alone same-document reuse and any source
  that reaches `CONFIRMED` anywhere in its history. That last carve-out
  matters: the same ebook's NewVantage Partners-sourced claims (92.1%
  measurable results, 91.9%→92% culture-as-impediment, 26.5%→27%
  data-driven org, all three in "How to Build a Foundation for
  Exploratory Data Science with CML on AWS") check out exactly against
  the real 2022 primary survey once actually located — a first web
  search was contaminated by an unrelated firm's coincidentally similar
  92.1% figure for a different question, corrected with a second,
  targeted search — proving the echo check is about repetition of the
  *unverified*, not a blanket distrust of vendor numbers. Also found:
  Globe Telecom's real, well-documented Cloudera relationship carries
  two specific figures (600PB of data, 66% YoY mobile-data growth) not
  echoed by any independent source; and "Five Enterprise Public Cloud
  Use Cases" (2021) — the exact ebook an earlier round's web search had
  surfaced but never read — turns out to hold a *different*, fully
  anonymous biopharma case study (2x R&D productivity) plus a *fourth*
  distinct anonymous life-sciences story (4x patient qualification, 72x
  data speed, 4x prediction accuracy), neither matching the "Empowering
  Innovation" ebook's named IQVIA story or its separate Forrester-TEI-
  quoted pharma CDO — resolving a thread the first round left dangling
  rather than conflating four different stories into one. Also built
  `check_claimed_multiple()` into `breakdown_reconciler.py` for "7
  Elements"'s self-contained "set to triple (from 12% to 36%)" claim —
  recomputed directly (36/12 = 3.0 exactly) and included as a clean
  pass, not only ever shown catching a problem. 36/36 tests pass on the
  real run (up from 24), all new fixtures drawn from this round's own
  real, independently-checked figures — no bug found in this round's
  own extension, stated plainly rather than manufactured.
- **A third bare Cloudera/Kyndryl/AWS PDF bundle, extending
  `/builds/pdf-bundle-auditor/` a second time.** Three more PDFs
  uploaded with no accompanying text: "Blueprint for Continuous
  Operations for Production Machine Learning" (Cloudera, 2021),
  "Achieving a Data-Driven Transformation" (Kyndryl/Cloudera, 2022),
  "How to Take AI Applications from Concept to Reality with CML on AWS"
  (Cloudera/AWS, 2022). Full write-up in
  `/notes/cloudera-third-pdf-bundle-analysis.md`. Vintage spread ~10
  months — correctly unflagged, a second negative-case confirmation
  after round two's ~20-month bundle. Credited the Blueprint ebook's
  accurate reproduction of the real "Hidden Technical Debt of Machine
  Learning Systems" (Sculley et al., 2015) diagram and its correct,
  internally consistent base-rate worked example for imbalanced
  classification. Checked five more footnoted claims across the other
  two ebooks: Gartner's "80% will fail... data and analytics
  governance" and Algorithmia's "40% take 30+ days to deploy" both
  `CONFIRMED_APPROXIMATE` (with a precision note not to conflate
  Gartner's 2021-for-2025 forecast with a different, later 2024-for-2027
  one using the same "80%"); BT Group's "200-250% ROI" traced to a real
  but vendor-channel-only 2015 quote from BT's own chief data architect,
  `SOURCE_LOCATED_UNVERIFIED`, presented in this 2022 ebook with no date
  attached; Western Union's blended case-study sentence ("29
  transactions/second... 100 terabytes... 60X faster data loading")
  split into three claims with three different outcomes, since the
  first two numbers trace to two different undated sources (Cloudera's
  own 2014 press release; an unrelated InformationWeek estimate)
  stitched into one sentence, and the third has no source found at all.
  **The round's sharpest finding**: McKinsey's own real 2020 "state of
  AI" report pairs "a clear data strategy supports and enables AI" with
  44% (high performers) vs. **31%** (others) — not the ebook's claimed
  44% vs. **21%** — recorded `CONTRADICTED`, since the wrong comparison
  figure inflates the real 13-point gap to a claimed 23, nearly double.
  **The round's structural finding**: this ebook and round two's
  "Exploratory Data Science with CML on AWS" — created the **same day**
  per their own `CreationDate` metadata — both state a near-identical,
  bare, self-authored Globe Telecom claim ("600PB... 66% YoY growth")
  with **no footnoted source_url at all**, which the existing
  `find_cross_document_echoes()` (source_url-keyed) is structurally
  unable to catch — confirmed directly by running it against both
  claims and getting zero findings. **Built**
  `find_cross_document_text_echoes()`, grouping claims by their own
  normalized text instead of an external citation. **Found and fixed a
  real bug in this new function's own first draft**: it originally
  grouped by exact normalized-string equality and failed its own
  motivating test case on the first real run, since the two Globe
  Telecom sentences are near-verbatim, not byte-identical (one inserts
  "a strategy that supports" mid-sentence) — fixed by switching to a
  `difflib.SequenceMatcher` similarity threshold (0.85) instead of exact
  matching. 49/49 tests pass on the real run (up from 36).
- **Analysis-only round: a pasted Medium article, "Forget Claude Code:
  Reverse Engineer Anything 10x Better (Full Guide)"** (GaoDalie_AI) —
  the fourth engagement this project has had with `morluto/rea`, and
  the first from a third-party reviewer's hands-on angle rather than a
  direct repo audit. Full write-up in
  `/notes/rea-vibe-coding-guide-analysis.md`. Verified rather than
  repeated: `rea-agents` is a real, currently-published npm package
  (v6.10.1, matching a fresh clone's own `package.json` at today's
  commit exactly); the article's exact CLI debugging story (`--client
  claude-code` failing, `--client claude_code` being correct) matches
  the real repo's own current docs precisely; the DX-Ball sound-pan
  "63 bytes of machine code matched exactly" claim checks out byte-for-
  byte against the repo's own evidence file (`0x406400`-`0x40643e`
  inclusive = 63 bytes exactly); and the "fewer than 10,000 stars on
  Oct 6... surpassed 472,600... as of this writing" claim is plausible
  and consistent with independently-corroborated growth (477-479K by
  Nov 25, per multiple independent trackers) rather than inflated. The
  article's own real hands-on test (a custom Electron note-taking app,
  `rea analyze-javascript-application --json`, reporting correct IPC-
  channel/handler/column-range/`contextIsolation` detection in a
  557KB JSON result) was **not** independently re-run here — this
  sandbox's classifier has previously denied executing REA's own
  cloned/installed code outright, confirmed consistent with REA's real
  evidence format seen directly in the DX-Ball file but not
  independently reproduced. **No build this round** — checked
  `/builds/` first: `go-buildinfo-extractor`/its Rust sibling and
  `rea-gate` already extract REA's static-analysis mechanisms and audit
  the repo itself; this article's two new threads (Electron IPC tracing,
  real-world JSON-output volume) aren't independently testable from this
  sandbox, same "nothing narrow enough to extract" call as the Week 25
  newsletter round's REA recheck.
- **Deep analysis + new build from a bare multi-article PDF bundle**: a
  64-page PDF with no accompanying instruction turned out, on reading
  past the first article's own "Final Thoughts" section, to contain
  **five distinct articles** — "Google's New Open Knowledge Format (OKF)
  Could Change How We Build RAG Systems for AI Agents" plus four
  companion production-AI-systems pattern articles by Natarajan
  Selvaraj (confirmed real via web search): "A Blueprint for Production
  Agentic AI Systems in the Enterprise," "A Practical Pattern to
  Implement Secure Enterprise AI Search" (Security-Trimmed Index/STI),
  "The Unified RAG Evaluation Schema" (URES), and "The Verified
  Identity Agent Bridge" (VIAB). Full write-up in
  `/notes/okf-rag-agentic-bundle-analysis.md`. **A real structural
  PDF-conversion artifact, not a fabrication**: the URES article appears
  twice in the PDF, byte-for-byte identical — a duplicate full-text
  embed consistent with a print-to-PDF capture pulling in the same
  linked article twice, noted plainly rather than "fixed." The OKF
  article is one of the most rigorously self-verifying sources this
  project has analyzed: `GoogleCloudPlatform/knowledge-catalog`
  (Apache 2.0) was cloned directly and its real `okf/SPEC.md` (v0.2)
  read in full, and essentially every specific technical claim in the
  article matched the real spec text verbatim — the §5.3 three-tier
  trust model, the §5.5 absolute-instant `stale_after` semantics, the
  §6.1 two link forms with explicit broken-link tolerance, the real
  §10 "Attested Computation" concept type, and the `index.md`
  progressive-disclosure convention. One precision note, not an error:
  the cited `okf/` path inside `knowledge-catalog` is now a "frozen
  snapshot, no longer maintained" per the real repo's own current
  README, with work continuing at a separate, newer repo — accurate at
  the time the article and this clone were made. The Blueprint article's
  stage/confirm/commit write-tier pattern (backend-signed context,
  immediate/confirm/step_up risk tiers, enforced by a `guard_write()`
  function outside the model) was credited as the single most
  load-bearing mechanism across all five articles. STI's in-query ACL
  filtering (never a post-filter, which would leak facet/count
  information about documents a caller can't see) and VIAB's
  verify-then-assert-identity pattern (distinct from its named companion
  DBO, which forwards a token the downstream service can validate
  directly) were both read and credited. MCP spec version "2026-07-28,"
  cited in both the Blueprint and VIAB articles, confirmed real and
  current via web search. **Built**: checked `/builds/` first across
  all five articles' mechanisms — the Blueprint/STI/VIAB patterns each
  have partial adjacent coverage already (`policy-control-plane`,
  `agent-checkpoint-layer`, `html-ai-sanitizer`), so
  `/builds/okf-navigator/` was built instead: a standalone, independent
  reimplementation (not copied from the real reference agent's own
  Python code in that repo, which was deliberately not read) of OKF's
  real trust-tier/staleness/link-resolution rules, plus a bounded-depth
  "progressive disclosure" traversal built from the article's own
  worked Authentication Service / Token Policy / API Gateway / Customer
  Login impact-analysis scenario (reconstructed from the article's
  narrative description, stated plainly as this build's own content).
  Proven against three real, unmodified sample concept files copied
  from Google's own repo (Apache 2.0, attributed) as well as the
  reconstructed scenario. **Found and fixed a real bug**: `load_bundle()`'s
  first draft called the concept parser unconditionally on every `.md`
  file under a bundle root, so the real upstream `LICENSE.md` copy
  sitting alongside the real fixtures (a plain file with no YAML
  frontmatter) raised a parse error and crashed the whole load on the
  first real run — fixed so a `.md` file is only parsed as a concept if
  it actually opens a frontmatter block, while a file that opens one but
  fails to parse still raises. **A second real finding from the same
  real fixtures**: the real Google-authored `index.md` sample
  (`bundles/stackoverflow/references/index.md`) turned out to carry no
  frontmatter at all — a genuine, checked property of OKF's real
  progressive-disclosure entry points (lightweight navigational lists,
  not full concepts with trust/staleness metadata), stated as a real
  scope boundary in the build's README rather than silently worked
  around. 41/41 tests pass. Deliberately not built this round: STI's
  ACL-filtered-query pattern, VIAB/DBO's credential-exchange chain, and
  the Blueprint's write-tier pattern — each a real candidate next move,
  sized same-day/within-a-week/2-3-weeks respectively, left unbuilt in
  favor of one well-tested mechanism rather than three rushed partial
  ones.
- **All three suggested next-moves on the OKF/agentic-systems bundle
  done in one follow-up round, not a subset.** Addendum 1 in
  `/notes/okf-rag-agentic-bundle-analysis.md`. (1) **Same-day — STI**:
  `/builds/security-trimmed-index/`, a new standalone build implementing
  the Security-Trimmed Index article's real pattern (ACL filtering
  applied inside the query, before ranking/counting/faceting) against
  its own named anti-pattern (`naive_post_filter_search()`), proving
  three distinct leaks on one shared fixture — a leaked total count, a
  leaked facet bucket, and, most sharply, a genuinely missing result
  (pagination truncating to unauthorized documents before the ACL
  filter runs, dropping the caller's one authorized match entirely).
  12/12 tests pass; no bug found, stated plainly. (2) **Within a week —
  VIAB/DBO**: extended `/builds/policy-control-plane/` with
  `policy/identity_bridge.py` — `SimulatedIdP` standing in for a real
  enterprise IdP, `IdentityBridge` implementing VIAB (delegated OAuth
  Authorization Code + PKCE, identity resolved from the IdP's own
  directory, asserted downstream as an explicit context dict, never a
  token), and `DelegatedBoundaryToken` implementing the article's own
  named companion pattern DBO (a token minted for one specific
  downstream audience, for when the downstream CAN validate a token
  directly). Proven structurally distinct, not just described that
  way: VIAB's context dict never contains a token-shaped string, DBO
  never returns a bare context dict. 15/15 tests pass, including
  single-use authorization-code enforcement, PKCE-mismatch rejection,
  and a wrong-signing-key rejection. (3) **2-3 weeks — the Blueprint's
  stage/confirm/commit write-tier pattern**: also extended
  `/builds/policy-control-plane/`, with `policy/write_tiers.py` —
  `immediate`/`confirm`/`step_up` risk tiers via `classify_tier()`
  (reusing the existing safe condition evaluator, failing toward MORE
  friction on an unmatched write), `guard_write()` (the article's own
  named function), and a `WriteStager` reusing `approval_store.py`'s
  `canonical_hash()` directly. The `step_up` tier ties directly into
  VIAB from the same round: committing a `step_up` write requires a
  `VerifiedIdentity` re-verified within a 60-second freshness window —
  a stale-but-genuine identity is refused, operationalizing "step_up"
  as literal re-authentication rather than a bigger rubber stamp.
  Demonstrated against this project's own real prop-firm domain
  (`demo_write_tiers.py` reuses `demo_policies.py`'s real
  `size_check_tool()` unmodified, at the same 1/5-contract thresholds
  the existing REQUIRES_APPROVAL policy already uses) rather than the
  article's own HR/workplace/procurement/travel example, which needs
  systems-of-record this sandbox doesn't have. 16/16 tests pass,
  including one real test-fixture bug caught on the first run (an
  invalid tier string, `"TPT50K"`, against `PropFirmAccount`'s real
  valid tiers — fixed in the test, no module change needed). All 31 of
  this round's new unittest-based tests plus the two pre-existing
  custom-runner suites re-run to confirm zero regression from either
  extension.
- **`okf-navigator` wired into `trading-jarvis` as a fourth tool
  category**, per direct request. Addendum 2 in
  `/notes/okf-rag-agentic-bundle-analysis.md`.
  `jarvis_orchestrator.py` gains `check_module_impact`, independent of
  the existing symbol-trading/prop-firm/memory flows — for a developer
  asking "what depends on `risk_manager.py`" about this codebase
  itself, never a trading question, with the system prompt enforcing
  that separation the same way the other three flows already are kept
  apart from each other. `okf_navigator.py` copied in unmodified (same
  convention `memory_layer.py`/`persistence.py` already follow in that
  directory), paired with a genuinely new `okf_knowledge/` bundle — 13
  real OKF concept files describing **this build's own actual module
  dependency graph**, not fictional data: every link was written only
  after directly grepping every real `import` statement in
  `trading-jarvis/`. Every concept honestly reports the
  `machine-confirmed` trust tier per OKF's real spec, never
  `human-reviewed` — this session's own grep verified the graph, no
  human has reviewed it, and the system prompt tells Claude to say so
  plainly if asked rather than overclaiming. `jarvis_okf.py` resolves
  either a real filename or the bundle's own concept-file name, and
  returns a plain error naming all 13 known modules on an unrecognized
  one rather than a raw `KeyError`. `test_jarvis_okf.py` (19/19
  assertions) proves the real import graph's actual hop structure, not
  an assumed one. **One real test-assumption bug caught and fixed on
  the first run, not a module bug**: a first draft expected
  `persistence.py`'s own real consumer `jarvis_memory.py` to be a
  2-hop relationship, but the real grep shows `jarvis_memory.py`
  imports directly from *both* `memory_layer.py` and `persistence.py`
  — a genuine 1-hop edge — so the wrong test assumption was corrected
  to match the real graph, with a second, deliberately-chosen real
  2-hop case added alongside it to keep the hop-boundary behavior
  covered. The pre-existing `test_jarvis_memory.py` suite (16/16)
  re-run to confirm zero regression from this round's edits to
  `jarvis_orchestrator.py`.
- **`okf-navigator` wired into `interface-lift-toolkit` too, as a third
  tool category**, per direct request. Addendum 3 in
  `/notes/okf-rag-agentic-bundle-analysis.md`. Same mechanism as the
  trading-jarvis round, adapted to that toolkit's own
  `ToolRegistry`/`@registry.tool(effect=...)` convention instead of
  `jarvis_orchestrator.py`'s `TOOLS`-list dispatch: a new
  `okf_impact_tool.py` (`register_okf_impact_tool(registry)`, matching
  `binary_metadata_tools.py`'s own `register_*_tools(registry)` shape),
  `okf_navigator.py` copied in unmodified a third time, and a new,
  genuinely different `okf_knowledge/` bundle — 16 concept files, not
  13, one per module this toolkit actually ships (every `toolkit/*.py`
  submodule including `toolkit/__init__.py`, `binary_metadata_tools.py`,
  `go_buildinfo.py`, `rust_cargo_auditable.py`, and the three
  `prop_firm_*.py`/`tools_demo.py` files), built the same way — grep the
  real imports first, write the concepts after. Two real, honestly-
  reported properties of this toolkit's own graph, found by the grep
  rather than assumed: `toolkit/__init__.py` re-exports every other
  submodule but is itself never imported anywhere in this repo
  (confirmed zero hits for a bare `import toolkit`/`from toolkit
  import`, including in this README's own usage example, which always
  imports a specific submodule directly) — a real, machine-confirmed
  leaf with zero modeled consumers; and both tool-registration entry
  points (`binary_metadata_tools.py`, `tools_demo.py`) are similarly
  sinks within this repo's own shipped modules, consumed only by test
  files (not modeled as concepts, same convention as trading-jarvis's
  bundle). **Found and fixed a real bug while building this bundle, not
  assumed clean from writing it**: three of the 16 concept files named a
  sibling module in prose using markdown link syntax even though the
  sentence was explicitly saying there's *no* real dependency ("the same
  role X plays," "these do NOT import `run_agent`") — `okf_navigator.py`'s
  link extraction is a plain regex over the whole body with no awareness
  of what the prose says, so those sentences manufactured real-looking
  graph edges. Caught by writing a standalone script comparing every
  concept's 1-hop vs. 2-hop reachable set against the real import graph,
  not by inspection: `go_buildinfo.py`'s and `rust_cargo_auditable.py`'s
  2-hop impact reports both wrongly included a phantom consumer reachable
  only through the negated sentence. Fixed by rewriting those three
  sentences as plain code-formatted text instead of special-casing the
  navigator or loosening any check — the same "fix the value, not the
  detector" rule this project's `ruthless-gate` skill states for exactly
  this situation — and re-ran the comparison script clean afterward. A
  permanent regression test for this exact case now lives in
  `test_toolkit.py`. Honestly stated rather than forced: unlike
  trading-jarvis's bundle, this toolkit's real graph has no clean,
  isolated hop-1-vs-hop-2-only chain once that bug was fixed
  (`toolkit/__init__.py` absorbs nearly everything at hop 1, and both
  tool-registration modules are sinks), so `max_hops` is instead proven
  honored via `toolkit/registry.py`'s real 6-consumer fan-out at hop 1
  and a leaf module's exactly-one-step report at hop 3. `test_toolkit.py`
  gained 17 new assertions; `test_agent_loop.py` gained one new scripted
  `check_module_impact` turn through the real, mocked-Anthropic
  `run_agent` loop — its first draft compared a raw multi-line report
  string against JSON-encoded tool-result content directly and failed
  immediately (`json.dumps()` escapes embedded newlines), fixed by
  decoding the fed-back JSON and comparing the whole result dict instead,
  a strictly stronger check. All pre-existing tests in both files re-run
  to confirm zero regression.
- **Deep analysis + new build from a pasted listicle: "Anthropic's
  Latest Study Reveals How the Top 1% Use AI"** — a rare source for
  this project: no code, no repo, but a real, checkable primary source
  behind nearly every number. Full write-up in
  `/notes/anthropic-claude-usage-habits-analysis.md`. Fetched
  Anthropic's own real report, "Agentic coding and persistent returns
  to expertise" (2026-06-16, ~400,000 Claude Code sessions, ~235,000
  people), directly rather than trusting the listicle's paraphrase:
  its 15% novice / 28–33% intermediate-or-up verified-success figures
  and 19%-vs-5–7% troubled-session abandonment figures are exact
  matches; its real three-signal expertise classifier ("how precisely
  the user frames their directions, what they ask Claude to verify,
  and whether the user tends to correct Claude or Claude tends to
  correct the user") is closely and accurately paraphrased by the
  listicle's own three framing questions. **The strongest finding**:
  the piece frames every habit as coming from "Anthropic's Latest
  Study" plus one internal report (two sources), but tracing each
  number individually surfaces four distinct real sources never named
  as such — the June 2026 400K-session study, a separate August 2025
  132-person employee survey (the real source of the "27% of work
  wouldn't have happened" figure, Habit 4), a third, later October
  2026 internal workforce report (the real source of "6x hours"/"~80%
  waiting," Habit 3), and uncredited individual staff social posts
  (Boris Cherny's real, verbatim-matched verification quote; Alex
  Albert's real, verbatim-matched "not worth my time"/screenshot-
  renaming example). Every individual number checked out real; only
  the one-or-two-sources framing is a compression, the same genre of
  finding this project has made before when independently-written
  sources get narrated as a single artifact. One claim flagged
  `source-is-silent` rather than repeated as fact: an Amanda Askell
  habit (asking Claude to explain its reasoning when surprised) could
  not be located anywhere in the sources checked. Also noted: the
  title's "200,000+" undercounts the real ~235,000-person sample by
  about 35,000 — an understatement, the less common direction. **Built**:
  checked `/builds/` first (nothing checks a single agent-directed
  brief's text against real predictive signals; `winston-talk-checker`
  checks a deck, `wiki-health-check` checks a wiki) —
  `/builds/agent-brief-grader/` — a real, dependency-free Python
  checker implementing the two of the real classifier's three signals
  that are checkable from a single brief's text with no transcript:
  `why`, `constraints`, and `done_criteria` (further scored
  `done_criteria_concrete` against the report's own "hard verifiable
  signal" definition — git activity, tests passing, explicit
  affirmation — vs. a subjective "looks good"), every result carrying
  its matched evidence text. The classifier's third signal (who
  corrects whom) needs a transcript and isn't attempted; the
  outcome-vs-step-recipe distinction is left as an informational-only
  flag, never scored, since a reliable general version needs semantic
  judgment this tool doesn't have. 20/20 tests pass, including a real
  discrimination pair (a well-formed brief scores 4/4; a bare
  five-step recipe scores 0/3 and trips the informational flag) and a
  real CLI subprocess round trip. **One real bug found and fixed on
  the first run**: the concrete-done-criteria pattern required
  "test(s)" directly adjacent to "pass(es/ing)," which failed on
  completely ordinary real phrasing ("the existing test suite still
  passes") — caught immediately by the good fixture scoring 3/4
  instead of 4/4, fixed by widening the pattern to tolerate words in
  between, bounded by sentence punctuation.
- **All three suggested next-moves on `okf-navigator` done in one
  round, not a subset.** Addendum 4 in
  `/notes/okf-rag-agentic-bundle-analysis.md`. (1) **Same-day —
  `check_module_impact` wired into a fourth build without one**,
  `/builds/policy-control-plane/`: no LLM tool-dispatch loop exists
  there, so `okf_impact.py` exposes the function directly plus a small
  CLI rather than forcing a tool-registry pattern that doesn't apply.
  A new, 13-concept bundle, built by grepping real imports first.
  **Honestly reported, not assumed**: `policy/__init__.py` is never
  imported anywhere in this repo, and its own re-export list predates
  three later real modules it doesn't import
  (`policy/clarification.py`, `policy/identity_bridge.py`,
  `policy/write_tiers.py`); `policy/clarification.py` has zero real
  consumers among this build's shipped modules. `test_okf_impact.py`
  (20/20) includes a permanent regression test confirming this
  bundle's own negated-reference sentences (written as plain code
  text from the start) didn't recreate the exact phantom-edge bug
  found in interface-lift-toolkit's bundle last round. (2) **Within a
  week — a real test proving `stale_after` actually catches drift**
  (`test_staleness_value.py`): a real two-file module pair, a
  genuinely new third file added (in a temp copy) importing the
  target module without the bundle being told, `impact_report()`
  still reporting `fresh` right up until `stale_after` passes — the
  real risk window the mechanism exists to bound, demonstrated rather
  than asserted — then correctly flipping to `stale`, with a real
  re-check at that trigger catching the exact drift and a control run
  against unchanged code confirming the check doesn't always fire.
  10/10 checks pass. (3) **2-3 weeks — a real, reusable drift-check
  CLI** (`drift_check.py`), an AST-based re-grep diffed against any
  `okf_knowledge/` bundle's "## Consumers" sections. **Run for real
  against all three pre-existing bundles, it found genuine,
  previously-undocumented drift** — two real bugs in the tool's own
  first draft found and fixed along the way (excluding every
  non-modeled importer hid real findings, fixed to exclude only test
  files; reading the whole Consumers section's prose instead of just
  its bullet lines swept up explanatory paragraphs as false consumer
  claims). **The real finding, fixed in place**: trading-jarvis's
  `risk-manager.md` called `check_risk` "the only caller" of
  `evaluate_trade` — wrong even when written, since `live_monitor.py`,
  `run_strategy.py`, and `jarvis_swamp_bridge.py` (via a real,
  try/except-guarded import inside `route_through_bus()`) all call it
  too; the same gap existed in `data-pipeline.md`/`signal-generator.md`.
  A separate, opposite-direction error was found and removed:
  `signal-generator.md` had wrongly listed `risk_manager.py` as a
  consumer — `risk_manager.py`'s only top-level import is `pandas`;
  the real relationship is a call-order dependency inside
  `jarvis_orchestrator.py`, not an import. `interface-lift-toolkit`'s
  bundle was missing `okf_impact_tool.py` as a consumer of two of its
  own modules — a genuine omission from the very round that added that
  file, caught within the same session. `policy-control-plane`'s
  brand-new bundle came back clean on the first real run.
  `test_drift_check.py` (20/20) re-checks all three bundles clean as a
  permanent regression test; `test_jarvis_okf.py`'s own assertion
  about `signal_generator.py`'s consumers was corrected to match the
  real, fixed graph.
- **All three suggested next-moves on `agent-brief-grader` done in one
  round, not a subset.** Addendum in
  `/notes/anthropic-claude-usage-habits-analysis.md`. (1) **Same-day —
  wired into `.claude/skills/agent-brief-grader/`**, pointed at from
  `new-feature`'s own "When to use this" section as an optional
  pre-check when a brief reads thin; the description was trimmed from
  642 to 395 chars to stay under the `marketingskills` round's own
  500-char recommendation rather than adding a sixth over-length skill
  to that list. (2) **Within a week — `conversation_grader.py`**,
  closing the real classifier's third signal ("whether the user tends
  to correct Claude or Claude tends to correct the user") once a short
  transcript exists: `check_correction_balance()` counts real,
  evidenced corrective-language occurrences per role, reporting the
  real balance without claiming either direction is "better," since
  the report never states one. 15/15 tests pass. **One real bug found
  and fixed**: the `correction:` pattern's trailing `\b` could never
  match when followed by whitespace (a colon and a space are both
  non-word characters, so `\b` has no transition to anchor on there),
  silently dropping a real fixture's second match. (3) **2-3 weeks —
  `reply_format_checker.py`**, the "session habit" companion checking
  an AGENT's own reply against Habit 3's fixed order (needs-from-you →
  done? → summary → what-went-wrong), traced to a real October 2026
  Anthropic internal workforce report. Checked via the
  `claude-code-guide` agent before building anything: Claude Code does
  support a dedicated output-style file mechanism, but its own
  recommendation for one project's fixed convention is a plain
  `CLAUDE.md` instruction instead — added as a new "Reply format for
  multi-step or long-running work" section under COMMUNICATION STYLE.
  **Tested against a real transcript, not only synthetic fixtures**:
  this session's own actual, verbatim prior sign-off (right after
  shipping `agent-brief-grader`, before this rule existed) — the
  honest finding is that it doesn't follow the new format at all (no
  explicit done/finished marker, no separate what-went-wrong framing),
  correctly not penalized for never needing anything from the user at
  that point. That real gap is the concrete reason the new rule was
  worth adding. 14/14 tests pass on the first run, no bug found.
- **Deep analysis + new build from a pasted Medium article: "Forget PI
  Agent. DeepSeek Super Agent Harness 10x Better"** — plus the linked
  real repo, `deepseek-ai/dsh-superagent-prototype`. Full write-up in
  `/notes/dsh-superagent-analysis.md`. Cloned the real repo (single
  squashed commit, 2026-10-31, MIT) and read it in full: a careful,
  substantial codebase whose own README immediately qualifies the
  Medium article's framing — "not identical to our internal version or
  the implementation described in *Exploring Super-agent Design*...
  some designs discussed in the article... are not implemented in this
  prototype." Confirmed real: the DeepSeek article itself (via
  independent secondary coverage), the "3 to 5 active sessions"
  human-attention claim, and Claude Duet (a real Oct 21 2026 research
  preview on Opus 5.5, matching the article's description closely).
  Router/Worker terminology turned out real but layered: the repo's own
  domain-model glossary (`docs/001-domain.md`) names the formal concepts
  "Main Session"/`orchestrator` and "Executor Session"/`worker`, while
  `dsh-superagent-router`/`dsh-superagent-worker` are the real preset
  names at the deployment-config layer — both real, neither invented by
  the Medium piece. **A real, checkable error found**: the cited
  Anthropic article, "Constructing Agents," doesn't exist under that
  name — fetched and confirmed the real title is "Building agents: When
  to fold subagents into your main agent loop" (claude.com, Oct 22 2026,
  Diane Sarkis), whose actual claim is one customer's own 2x-faster
  single-loop case study, not the sweeping "sub-agents are never as
  efficient" law the Medium piece attributes to it. **None of the
  article's specific benchmark numbers (12.4/15.7/29.5 min; 23.23M→
  31.77M cache-read tokens; 1/min→40/min throughput; 2.5s→3.9s latency)
  appear anywhere in the open-source repo itself** — grepped the whole
  codebase, zero hits, consistent with the repo's own disclaimer that
  it isn't the implementation the article describes. One of the three
  completion-time figures came back only partially corroborated: a
  search-engine synthesis reported "12.4 minutes versus 20.4 minutes,"
  a traditional-approach median that never appears in the pasted article
  text (which states only that approach's p95, 29.5 min) — flagged as
  unreconciled, not resolved, after three direct-fetch attempts
  (levelup.gitconnected.com, hackernoon.com, chaincatcher.com) all failed
  with DNS errors, extending this project's existing blocked-domain list.
  **Built**: `/builds/dsh-thread-mandate/` — checked `/builds/` first
  (`fingerprinted-ledger-prereg`, `policy-control-plane`,
  `agent-checkpoint-layer`, `orchestration-decision-engine` all cover
  adjacent but distinct ground) — a standalone reimplementation, read
  directly from `docs/001-domain.md`'s concept table and its "Rejected
  concepts" table rather than copied from the real TypeScript source, of
  the one mechanism that's both genuinely new here and fully specified
  without needing a live model or GitHub App: Subscription fan-out with
  **zero admission check** on who sent the triggering message, and the
  Policy/Mandate split that makes that safe — Subscription delivers
  context only and never implies authority, per the real repo's own
  explicit rejection of "Admission checks on Subscriptions" ("A
  Subscription covers the whole Thread; the Mandate separates
  authorization from context"). 16/16 tests pass on the real run, each
  one a direct, named reproduction of a specific real-repo rule: fan-out
  with no admission check; two independently-subscribed Tickets
  perceiving the same Trigger with no central coordinator (the literal
  "perceive conflicts by subscribing to the same Thread" mechanism); an
  ended Ticket resuming under its *original* Mandate on a person's
  message while a same-subscription bot/CI message does not resume it at
  all; a Policy no longer granting a Mandate's scope revoking it only on
  revalidation (kept structurally distinct from a person's explicit
  stop); a Policy change never retroactively touching a still-running
  Ticket; and Eval's at-most-one-per-Thread/merge-into-next-batch
  semantics. No bug found in the module's own logic on the first real
  run — one straightforward docstring typo (four closing quote
  characters instead of three) was caught immediately by `ast.parse()`
  before any test ran.
- **All three suggested next-moves on `dsh-thread-mandate` done in one
  round, not a subset.** Addendum in
  `/notes/dsh-superagent-analysis.md`. (1) **Same-day — a minimal,
  gate-only Eval**: `eval_gate.py` wires a real `Decision` onto a
  Trigger batch, closing the one domain concept the original round left
  unbuilt — `run_gate_eval()` implements only the real repo's
  deterministic *gate* layer (no model call, the *assessment* layer
  stays out of scope), producing `ACCEPT` (with a real `Mandate`,
  always `EXPLICIT` strength), `STOP`, `IGNORE`, or `UNAVAILABLE` (the
  real repo's two-retry-then-unavailable rule), with `accept_ticket()`/
  `apply_stop()` closing the loop end to end — an `ACCEPT` creates a
  real, subscribed `Ticket` that then perceives later Thread activity
  through the exact same fan-out the first round built. 22/22 tests
  pass, including STOP correctly taking priority over ACCEPT in a mixed
  batch. No bug found. (2) **Within a week — resolved the "20.4
  minutes" discrepancy**: retried the three previously DNS-blocked
  mirrors directly (all three failed again, confirming the restriction
  is persistent, not transient, and extending to two more attempted
  mirrors in the same search, also blocked), then resolved it via a
  targeted web search instead: **20.4 minutes is the real traditional-
  approach baseline's own median (p50)**, with **29.5 minutes that same
  baseline's p95** — two different percentiles of the same condition,
  not a conflict; the pasted article excerpt had simply omitted that
  baseline's median while giving both percentiles for the Super-agent
  side. (3) **2-3 weeks — Mandate-revalidation-on-resume in
  `/builds/policy-control-plane/`**: `policy/mandate_store.py` gives
  that build the one property it was missing — a grant that survives a
  unit of work ending and resuming, revalidated against the real
  `PolicyEvaluator` only at resume, never retroactively while still
  running, with a person's explicit withdrawal kept structurally
  distinct from a policy-driven revocation. Proven against the build's
  own real `demo_policies.py`/`size_check_tool()`: a Mandate granted
  under a permissive policy is correctly revoked on resume once a
  stricter policy is introduced, never the moment the policy changes.
  18/18 tests pass, including a real SQLite close/reopen persistence
  round trip. The new module's `okf_knowledge/policy-mandate-store.md`
  concept file was added to that build's existing OKF bundle;
  `/builds/okf-navigator/drift_check.py` correctly flagged the real,
  undocumented new consumer edges before the bundle was updated, then
  came back clean once they were added.
- **All three of that round's own further next-moves done in one round,
  not a subset.** Addendum 2 in `/notes/dsh-superagent-analysis.md`. (1)
  **Same-day — `eval_gate.py`'s gate wired into a real OKF-tracked tool
  registry**: `/builds/interface-lift-toolkit/thread_gate_tool.py`
  copies `thread_mandate.py`/`eval_gate.py` in unmodified (this
  project's standard cross-build snapshot convention) and wires
  `run_gate_eval()`/`accept_ticket()`/`apply_stop()` onto that toolkit's
  real `ToolRegistry`, so a Ticket's Mandate genuinely gates real tool
  dispatch (`prop_firm_size_check`) instead of staying a standalone
  demo. 15/15 new tests pass, including the gated dispatch matching a
  direct call byte-for-byte and a stop-authorized actor's withdrawal
  correctly blocking post-stop dispatch even though an identical call
  succeeded earlier. The toolkit's `okf_knowledge/` bundle was updated
  and `/builds/okf-navigator/drift_check.py` re-run clean (16 modules,
  zero drift) afterward. (2) **Within a week — the model-assessment
  layer's typed interface**: `/builds/dsh-thread-mandate/assessment.py`
  closes a real gap in the gate-only build — a gate miss used to
  collapse straight to `IGNORE`, conflating "no deterministic rule
  exists" with "a real assessment layer was consulted and declined,"
  even though only the assessment layer can ever grant the real repo's
  `inferred` Strength. `EvalResult` gained a `reason` field and
  `run_gate_eval()` gained an optional `assessor` parameter, consulted
  before concluding `IGNORE`, held to the exact same Policy-grants-this-
  scope check the gate layer already enforces for its own rules. No
  live model implementation exists in this sandbox — `test_assessment.py`
  exercises the real hand-off with a scripted stand-in `Assessor`.
  20/20 tests pass, including proof that a matching gate rule always
  decides without ever calling the assessor at all. No bug found; both
  pre-existing suites re-confirmed with zero regression. (3) **2-3
  weeks — Mandate-revalidation-on-resume in `/builds/agent-checkpoint-
  layer/`**: `checkpoint/mandate.py` applies the same pattern a second
  time (after `policy-control-plane`'s) to a genuinely different kind of
  "survives ending and resuming" state — one linear workflow's
  WAL-logged stage transitions, not a standing multi-call tool
  authorization. No `PolicyEvaluator` exists in that build, so
  `mandate.py` stays generic via an injected `revalidate_fn`;
  `workflow.py`'s own revalidation wires in the exact same
  `evaluate_size()` call `advance()` already runs for real. Wiring is
  strictly additive (`advance(mandate_store=None)`, `cli.py`'s
  `--mandate-db`, both defaulting to the pre-existing behavior exactly)
  — confirmed by re-running the pre-existing `test_checkpoint.py`
  unmodified with zero regression. 32/32 new tests pass, including a
  real end-to-end section that *temporarily* tightens the REAL
  `TPT_TIERS['100K']['max_contracts']` (12 → 8, restored in a `finally`,
  restoration itself asserted) to prove the exact same 3-contract MES
  Mandate that was fine under the original tier is correctly revoked
  once the real tier really tightens, plus an in-process proof that the
  revoked checkpoint status is actually persisted and `finalize` never
  ran, and a real `cli.py` subprocess proof that `--mandate-db` is
  genuinely parsed and threaded through on the normal path. One real
  test-authoring mistake (not a module bug) was caught by the first real
  run and fixed in the test: an assertion checked for text that only
  appears in the test's own helper, not in `workflow.py`'s real
  revalidation function. `agent-checkpoint-layer` has no `okf_knowledge/`
  bundle (unlike `policy-control-plane`/`interface-lift-toolkit`/
  `trading-jarvis`), so there was nothing for `drift_check.py` to
  re-check there — stated plainly rather than silently skipped.
- **All three of that round's own further next-moves done in one round,
  not a subset.** Addendum 3 in `/notes/dsh-superagent-analysis.md`. (1)
  **Same-day — `checkpoint/mandate.py`'s live status surfaced in
  `agent-checkpoint-layer`'s `status` command**: a strictly additive
  `--mandate-db` flag reports a run's real `Mandate.status`/
  `revoked_reason`, distinct from the checkpoint's own `status` field —
  closing the exact gap a `revoked` Mandate sitting on a never-resumed
  run, or an `active` one on a run nobody approved yet, couldn't
  previously be seen. 9 new real subprocess-CLI tests pass (39/39
  total, up from 30); `test_checkpoint.py` re-run unmodified, zero
  regression. (2) **Within a week — a real `Assessor` for
  `assessment.py`**, built from `/builds/jev-pattern-router/judge/`
  (`TrainedJudge`, TF-IDF + logistic regression), copied in unmodified.
  `assessor_tfidf.py`'s `TfidfAssessor` combines Choice (which known
  scope a Trigger's text is about, or `"decline"`) with Noul (is this a
  halt/withdrawal request) the same way `judge/router_demo.py` already
  combines them, plus its own check that a predicted scope not among
  the call's `gate_declined_scopes` is declined rather than confidently
  named. 18/18 new tests pass, run end-to-end through the real
  `run_gate_eval(assessor=...)` path — a real ACCEPT grants a real
  Mandate with `INFERRED` strength, a real STOP names the exact scope
  withdrawn. **A real, honestly-reported generalization-gap finding,
  not papered over**: held-out accuracy is 4/5, not 5/5 — one reworded
  "stop" phrasing measures 0.38 stop probability, under the 0.70 floor;
  per `judge/judge.py`'s own carried-over rule against retuning a
  threshold to fix one disliked example, the floor was left alone and
  the miss reported as information instead. A real environment issue
  was found and fixed first: `pip` in this session was bound to Python
  3.13 while `python3` itself runs 3.11, silently installing
  scikit-learn into the wrong interpreter — fixed with
  `python3 -m pip install` instead. (3) **2-3 weeks —
  `dsh-thread-mandate`'s own `okf_knowledge/` bundle**, closing the gap
  the prior entry named plainly: nine concept files, one per real
  module this build now ships. **A real bug found by
  `drift_check.py` on the first real run**: a first draft of
  `judge-primitives.md` missed that `judge/judge.py` itself imports
  from `judge/primitives.py` — caught immediately
  (`UNDOCUMENTED: judge.py really imports this`), fixed before trusting
  the bundle. **A second real correction caught before it ever
  shipped**: a first draft wrongly claimed `/builds/policy-control-plane/`
  also holds a copy of `eval_gate.py` — checked directly with `find`
  and corrected; only `/builds/interface-lift-toolkit/` does. Two
  honest, machine-confirmed leaf findings recorded: `judge/__init__.py`
  is never imported anywhere in this repo, and `judge/policy.py`'s
  `route()` is real, dead code here (its routing targets are
  `/builds/trading-jarvis/`'s own tool categories). Added as a fourth
  permanent real-bundle regression check in `okf-navigator`'s own
  `test_drift_check.py` — all four bundles now report zero drift.
- **Deep analysis + new build from a pasted Medium article: "Claude Code
  Just Changed Video Editing Forever. Here's How to Set It Up for
  Free."** (Sabrina Ramonov, Part 1/5) — a free Claude Code video-
  editing pipeline (script → faceless video → footage edit → post to
  social) built on an open-source project, ContentSkills, linked
  directly at `https://github.com/blotato/contentskills`, plus a
  Blotato posting integration. Full write-up in
  `/notes/contentskills-pitch-analysis.md`. Cloned the real repo fresh
  rather than trusting the article's paraphrase: real, substantial,
  actively maintained (2,524 files, AGPL-3.0-only, `"private": true`,
  latest commit dated the literal day of this analysis). Nearly every
  checkable claim held up exactly or understated the real repo, the
  less common direction: the install command and Claude Code plugin-
  marketplace manifest both match verbatim; the agent-compatibility
  list ("ChatGPT Codex, Grok Bot, Hermes, and Cursor") undercounts the
  real README's broader list (adds OpenClaw, Gemini CLI, GitHub
  Copilot); "1000+ themes & video effects" checked precisely by summing
  the real `items` arrays across all 132 of the repo's own
  `catalog.json` files — **2,036** real catalog-registered content
  pieces, an understatement once measured; "29 sound effects, all
  synthesized" is an exact match; the free-local-voice/transcription
  claim confirmed via real `kokoro_onnx`/`faster_whisper` local ML
  models in `pipeline/setup.mjs`, no API key; CLAUDE.md/GEMINI.md's
  one-line `@AGENTS.md` import structure confirmed exactly. One small,
  real, internal off-by-one found in the repo's own README (a
  "(13 themes)" comment next to its own 14-row themes table).
  **The finding that matters**: the article's own headline promise,
  repeated three times ("Claude Code edits your videos for free... the
  only cost is your Claude tokens"; "Unlimited & Free (except tokens)"),
  never discloses that step 7 — posting, via Blotato, a separate paid
  product the SAME author (Sabrina Ramonov) founded — needs a real,
  separately-paid subscription. Checked directly: the real
  `skills/post-scheduler/SKILL.md` states plainly, under "Setting Up
  Blotato," "Prerequisite: MCP access needs a paid Blotato plan and at
  least one connected social account." Web-verified Blotato's real
  pricing: no permanent free tier with API/MCP access, a card-required
  7-day trial, $29/month minimum for MCP access — and independently
  confirmed Sabrina Ramonov as Blotato's real founder. **Not an error
  introduced by the Medium paraphrase**: the repo's own top-level
  README makes the identical blanket claim ("consuming only tokens...
  no expensive 'credits'") in the same breath as listing "Post to
  Instagram and TikTok" as an ordinary usage row, with the real
  prerequisite stated only one level deeper, in a skill file most
  readers would never open first. Checked for fairness: the same
  README **does** disclose a different optional paid dependency
  honestly (`generate/ Optional paid AI footage through kie.ai`),
  proving the project knows how to disclose a cost when it chooses to —
  credited directly rather than folded into the Blotato finding.
  **Built**: checked `/builds/` first — `content-provenance-check` and
  `listicle-integrity-checker` are the nearest adjacent tools (textual
  reuse, self-referential-ranking/metric-drift), but neither checks
  whether a pitch's own blanket cost claim is contradicted by a
  feature's real, separately-stated paid prerequisite — a genuinely new
  gap — `/builds/pitch-cost-disclosure-check/`: `check_disclosure()`
  takes a pitch text, a setup doc, and a caller-supplied feature keyword
  (never auto-detected via NLP entity extraction — the same "the caller
  supplies what it already knows, the module never guesses" discipline
  `/builds/dsh-thread-mandate/assessment.py`'s `AssessmentRequest.
  gate_declined_scopes` already applies to a different mechanism),
  returning one of four verdicts: `NO_PAID_PREREQUISITE_FOUND`,
  `NOT_MENTIONED_IN_PITCH`, `DISCLOSED`, or `UNDISCLOSED` (with
  `is_contradiction=True` specifically when the pitch also makes a
  blanket free-cost claim elsewhere). 21/21 tests pass against **real**
  committed fixtures (the actual pasted article, and the real repo's own
  README/SKILL.md, not synthetic stand-ins for the core finding),
  proving all four real cases (article×Blotato → UNDISCLOSED; README×
  Blotato → UNDISCLOSED, the sharper repo-level finding; README×kie.ai →
  DISCLOSED, a genuine correctly-labeled exception; article×kie.ai →
  NOT_MENTIONED, since the article's own walkthrough never touches AI
  footage), plus a small synthetic pair proving the mechanism
  generalizes beyond Blotato's exact wording. **A real bug found and
  fixed on the first test run, not a fixture-authoring mistake**: the
  first draft of `_split_units()` split text on every literal `.`,
  which silently destroyed the one feature keyword this build needed to
  find — `kie.ai` split into `kie`/`ai` across the cut, so no resulting
  fragment ever contained the literal string `kie.ai` again, invisibly
  missing a real, correctly-worded disclosure line on the very first
  real run. Fixed by only treating a period as a sentence boundary when
  followed by whitespace or end-of-text, confirmed directly against
  both the broken and fixed behavior before trusting the suite.
- **All three suggested next-moves on `pitch-cost-disclosure-check`
  attempted in one round — two done, one honestly deferred.** Addendum
  in `/notes/contentskills-pitch-analysis.md`. (1) **Same-day — wired
  into the skill layer**: new `.claude/skills/pitch-cost-disclosure-
  check/SKILL.md` (matching `humanizer`'s thin-pointer shape), with a
  one-line reference added to `sales-page-engine`'s self-check step 6
  and `launch-pad`'s Rules section — run only when drafted copy names a
  specific third-party integration the offer depends on. Verified with
  `skill-md-validator`: passes clean with one `description-over-
  recommended` warning (the same class five other real skills here
  already carry). Six hardcoded skill-count assertions in
  `test_skill_md_validator.py` needed real updates (17→18 skills, five→
  six over-500-char skills), found and fixed by actually re-running
  that suite rather than assumed clean — 37/37 pass afterward. (2)
  **Within a week — genuinely nothing to extend**: Parts 2–5 of Sabrina
  Ramonov's series haven't been pasted, so nothing was built or guessed
  at for this move; stated plainly rather than fabricated, left queued
  for if/when those parts arrive. (3) **2-3 weeks — the live-pricing-
  drift check, built and proven against the real blocked path rather
  than skipped**: checked directly this round (not assumed from the
  original analysis) that `blotato.com`/`www.blotato.com` both fail
  with a real 403 at this sandbox's own egress-proxy CONNECT-tunnel
  level, confirmed a second way via a DNS-level `ENOTFOUND` from a
  WebFetch-agent attempt — the same restriction class as EODHD/FMP/
  Hugging Face/arXiv/agentskills.io, now extended to Blotato. Built
  `price_drift_check.py` anyway: `extract_prices()`/`check_price_drift()`
  compare the recorded `$29/month` claim against freshly-fetched page
  text (`CONFIRMED`/`DRIFTED`/`NOT_FOUND`, deliberately reporting every
  price found rather than guessing which plan is "the floor"), and
  `fetch_page_text()` raises a typed `FetchUnavailable` on any failure
  instead of a raw exception or silent guess. 19/19 tests pass,
  including the real blocked-fetch attempt run live against the actual
  host (not mocked) plus a second confirmation against a bogus
  unreachable host. Re-checking the live price for real now just needs
  fetching the page from a reachable environment and running
  `python3 price_drift_check.py blotato <fetched-file>` — the mechanism
  is built and tested; only the one blocked network hop remains.
- **Seventh `ruthless-gate` round**: a pasted article, "What One AI
  System That Runs a Whole Business Actually Does" (branded
  "ReStructure AI"), plus one embedded architecture-diagram screenshot
  — triggered by the standard gate phrase, no other instruction
  attached. Full pointer in the build itself; verdict page at
  `/builds/restructure-ai-gate/`. Measured first: the pasted text is
  28 lines/639 words/3603 chars (`wc`), the diagram is a real
  1352x520px JPEG — parsed by hand via `struct.unpack` on its SOF0
  header since PIL is broken in this sandbox
  (`ImportError: cannot import name '_imaging' from 'PIL'`) — folder
  fingerprint `bb1cab2f747ed3df`. The diagram's labels were below
  legible size at native resolution; ImageMagick cropped four
  overlapping 300x225px quadrants and upscaled each 4x to 1200x900px
  to actually read the box text, recovering a real "00: Knowledge
  Layer"/"00: The Brain - Orchestration" (Chief of Staff/Priority/
  Business Analyst sub-agents) layer, an Approval Agent/Watchdog Agent
  pair, six fully-labeled department boxes (Marketing, Sales, Customer
  Success, Operations, Finance, Risk & Legal), and an "08: Human
  Checkpoint" layer (You-Approvals/You-Closing Calls/Your Clients/Your
  Vendors) — real, specific structure, credited directly. Checked
  Claude Code's actual architecture against the article's "runs
  continuously" framing via the `claude-code-guide` agent fetching
  Anthropic's own live docs (2026-12-01): headless mode (`claude -p`)
  exits with a status code and caps idle time at 10 minutes by
  default, not a daemon — two separate named products exist for that
  (the self-hosted Agent SDK, the hosted Claude Managed Agents beta),
  and a closer-fitting real mechanism is Cloud scheduled tasks/
  "routines," credited as a genuine building block the article itself
  never names. **The round's central finding**: both of the article's
  headline numbers ("41 agents," "nine departments") match a real,
  independently-published, differently-branded project found by web
  search — Alessandro Binda's SARA/S.C.A.L.A. AI OS. The article's own
  actual hosting pages (javascript.plainenglish.io and its dev.to
  mirror) were both unreachable from this sandbox
  (`getaddrinfo ENOTFOUND`, the same blocked-domain class already
  documented for medium.com/arxiv.org/Hugging Face/agentskills.io), so
  rather than stop at a web-search snippet, the one reachable primary
  source this round could find was cloned directly
  (`github.com/Alessandro114/sara`) and its real README read in full:
  a materially different system — 20 industry verticals/13 "brains"
  (restaurant/clinic/salon/real-estate, not business departments), a
  Groq→Cerebras→SambaNova→Mistral provider chain (not Claude+Jev), and
  zero mentions anywhere in the file of "Jev," "ReStructure," "Claude
  Code," or any department name. Reported as an **unresolved
  coincidence**, explicitly not a plagiarism claim, per this project's
  own content-provenance discipline (`/builds/content-provenance-
  check/`) of never asserting reuse without directly comparing both
  full texts — the actual blog article, where a closer match might
  live, could not be read. Also found: the prose names only three of
  the diagram's six departments (a real, stated-direction
  understatement), no falsifiable outcome metric anywhere in the
  piece, and the diagram's own visible scroll-cutoff means whether a
  true nine departments exist below the fold could be neither
  confirmed nor refuted — kept as a coverage limitation, never scored
  as a false headline claim, per the skill's own rule. 15 findings (7
  credit, 8 stop), all three business rules correctly `n/a` (no
  commercial offer anywhere in the pasted text). **One real bug found
  and fixed in this build's own test suite, not the source**: the
  first fingerprint-recompute check failed because Node's
  `fpRows.join("\n")` omits the trailing newline that the original
  `echo ... | sort | sha256sum` command produces, silently computing a
  different hash from the real one — caught immediately by the first
  real run, fixed by appending the missing `"\n"`, confirmed against
  bash's own output directly before trusting it. Both new detectors
  (the fingerprint check, the opinion-only-stop-evidence check) proven
  to actually fire via a planted counterexample before being restored
  to a clean run. 119/119 assertions pass, including a real Chromium
  render at 1280px and 375px, zero console errors, zero overflow, and
  the embedded diagram confirmed rendering at its exact real
  1352x520px size rather than a broken-image placeholder.
- **Two of `restructure-ai-gate`'s three suggested next-moves done
  same-day, one genuinely still blocked after actively trying to
  unblock it.** Full addendum in
  `/builds/restructure-ai-gate/README.md`. (1) **Same-day move —
  actively tried to unblock `deepest-est-03`, confirmed it can't be
  from this sandbox**: `web.archive.org`/`cache.google.com` tried as
  mirror routes for the blocked article, both also return `403
  connect_rejected` — no sandbox-side workaround exists. A second,
  more targeted web search did surface one genuinely new detail as a
  richer snippet (still not the full article text): the article's own
  text states "41 agent tools across 9 business functions and **20
  industry verticals**" plus a real `€2,000/month, 14-day free trial`
  price — the "20 industry verticals" figure is the article's own
  stated number, a closer match to SARA's real structure than the
  original gate round's snippet-only read showed, and it separates "9
  business functions" from "9 departments" as a looser paraphrase
  rather than a second structural claim. The only remaining path:
  paste the real article text directly, the same resolution every
  other blocked-domain gap in this project has used. (2) **The
  "periodically re-check the blocked domains" move, done
  now rather than deferred**: re-ran `curl` against
  `javascript.plainenglish.io`/`dev.to` directly — both still
  unreachable, but with a different failure shape this time (a real
  `403 connect_rejected` at the egress-proxy CONNECT-tunnel level,
  versus the original round's `getaddrinfo ENOTFOUND`) — the same
  effective restriction, recorded precisely rather than just re-stated
  as "still blocked," matching this project's existing discipline of
  tracking a blocked domain's exact failure signature (Blotato's own
  403-vs-DNS distinction). (3) **The within-a-week move, also done
  same-day**: `/builds/partial-capture-count-check/` — generalizes
  finding `deepest-est-01` (a headline count claim read against a
  screenshot/capture with known-partial evidence can be neither
  confirmed nor refuted) into a real, reusable decision table —
  `check_count_claim()`/`check_item_list_claim()`, five verdicts
  (`CONFIRMED`/`OVERSHOOT`/`CONSISTENT_BUT_UNCONFIRMED`/`CONTRADICTED`/
  `NOT_ASSESSABLE`) from a claimed count, a confirmed count, and
  explicit caller-supplied evidence of whether the capture was partial
  — never inferred automatically, matching this project's existing
  "the caller supplies what it already knows, the module never
  guesses" discipline (`assessment.AssessmentRequest.
  gate_declined_scopes`, `pitch_cost_disclosure_check`'s caller-
  supplied feature keyword). Related to, but distinct from, the
  earlier `prop-firm-dashboard` full-page-screenshot stitching bug (a
  rendering artifact corrupting what a screenshot shows, not a
  question of how much of the subject a capture reached). 22/22 tests
  pass, including the real ReStructure AI numbers (9 claimed, 6
  confirmed department boxes by name, the screenshot's own real scroll
  cutoff as the partial-capture reason) reproduced as a permanent
  regression fixture, reaching the exact `CONSISTENT_BUT_UNCONFIRMED`
  verdict the original gate round's own ledger already recorded, plus
  a control case proving the identical numbers reach `CONTRADICTED`
  under a hypothetical affirmed-complete capture — the core "two zeros
  on the same page can mean opposite things" property this module
  exists to generalize. No bug found in this build's own first draft,
  stated plainly rather than manufactured.
- **A re-paste correctly declined, then a genuinely new source arrived.**
  The user first re-pasted the ReStructure AI article verbatim —
  confirmed byte-identical (same sha256) to the already-gated source in
  `/builds/restructure-ai-gate/source/article.txt`, so nothing was
  redone. The user then pasted the bare `Alessandro114/sara.git` repo
  URL again — already fully read in that same gate round — so this
  project re-cloned it fresh (commit `a4462c19c`, unchanged in
  substance: same 20-vertical table, same Groq→Cerebras→SambaNova→
  Mistral chain, zero genuine "Jev"/"ReStructure"/"Claude Code"/
  department-name mentions) and reported back that nothing new existed
  to analyze, rather than redoing complete work — same discipline as
  every other repeat-upload round in this project.
- **Deep analysis + new build from a genuinely new source: a Medium
  article, "14 Industries, 1 Platform: Why We Built an AI Operating
  System Instead of Another CRM"** (Alessandro Binda) — a different,
  companion piece to the still-blocked "41 AI Agents" article, pasted
  directly after the repeat check above. Full write-up in
  `/notes/scala-sara-pitch-analysis.md`. Describes the real commercial
  S.C.A.L.A./SARA platform behind the already-cloned open-source SARA
  repo. **The central finding**: the pitch's privacy/cost claim ("runs
  on a self-hosted LLaMA model — no per-token API costs, no data
  leaving our servers") is directly contradicted by the same author's
  own real repo, which documents the actual primary LLM chain as
  Groq→Cerebras→SambaNova→Mistral (third-party cloud APIs) — Ollama
  appears in that repo only as an optional *local embedding* provider,
  never the chat engine, and the repo's own "Self-hosted vs Cloud"
  table states the AI chat engine is identically `Yes` for both tiers.
  **A second finding**: of the pitch's 14 named "pre-configured...
  work out of the box" verticals, 3 (ShopOS, WellnessOS, ServiceOS) are
  marked `Definition only` (schema only, no dedicated brain) in the
  repo's own real 20-row vertical table. **A third finding**: the same
  author states a different headline vertical/module count across (at
  least) four of his own self-published surfaces with none
  cross-referencing another — GitHub README (20), this article (14), a
  Product Hunt listing ("roughly 20," via web search), a Malt freelance
  profile ("11," via web search, and describing S.C.A.L.A. as a "solo
  build" against this article's consistent "we" framing). `get-scala.com`
  confirmed blocked (403 `connect_rejected`) from this sandbox, same
  restriction class as Blotato/`javascript.plainenglish.io`/dev.to — the
  "6 million businesses" SCALA Score claim and the stated pricing are
  `source-is-silent`, not disputed. **Built**: checked `/builds/` first
  — `pitch_cost_disclosure_check` only covers cost disclosure, a
  narrower axis, and `listicle_integrity_checker`'s cross-snapshot
  metric-drift check is keyed to dated listicle snapshots about *other*
  projects, not one entity's own several self-published surfaces about
  itself — `/builds/self-pitch-fact-check/`: `check_architecture_claim()`
  (a pitch's infra/privacy claim checked against a named authoritative
  source's documented mechanism), `check_completeness_claims()` (a
  uniformly-presented claimed-item list checked against an authoritative
  per-item status table), and `check_cross_surface_counts()` (headline
  counts across several self-published surfaces, flagged only as
  unreconciled when none cross-references another). 15/15 tests pass,
  including all three real findings above reproduced as permanent
  regression fixtures. **One real bug found and fixed in this build's
  own test suite, not the module**: a first-draft assertion checked for
  the literal absence of the word "unreconciled" in a cross-referenced
  case's explanation, which failed immediately because the module's own
  correct sentence for that case ends "...rather than leave it
  unreconciled" — a negated use of the word, the same false-positive
  class already documented elsewhere in this project (Recovery Desk's
  "diagnose"/"treat," the solo-bot-business-gate's "guaranteed pass").
  Fixed by asserting the actual distinguishing phrase instead of a bare
  substring check. Deliberately not built: a live re-fetch of the
  Product Hunt/Malt pages (stated as an honest limit rather than
  silently treated as fully verified), and a generalized NLP
  claim-extractor inferring which items a pitch implicitly presents as
  complete (this module takes the claimed list as explicit caller
  input, by design).
- **Deep analysis + new build from a bare repo link:
  `BerkeleyLearnVerify/VerifAI`** — a real, peer-reviewed UC Berkeley
  research toolkit (CAV 2019) for formal design and analysis of AI/ML
  systems, the first purely academic (non-marketing) source this
  project has analyzed in some time. Full write-up in
  `/notes/verifai-analysis.md`. Confirmed via web search: the cited
  CAV 2019 paper is real, its seven-author byline matches both the
  README and `pyproject.toml` exactly, BSD-3-Clause license, version
  `3.0.0b1`, 61 real source files across 15 real active-sampler
  strategies plus CARLA/Webots/X-Plane/OpenAI Gym simulator adapters.
  Checked and ruled out rather than assumed clean: `error_table.py`'s
  `kmodes` import is genuinely declared in `pyproject.toml`, no missing
  dependency. Read the real falsification loop (`falsifier.py`'s
  `run_falsifier`: sample → simulate → evaluate robustness `rho` →
  counterexample iff `rho <= fal_thres`, tracked in error/safe tables,
  plus a real Clopper-Pearson confidence interval via
  `statsmodels.stats.proportion.proportion_confint(method='beta')`) and
  the Cross-Entropy Method active sampler
  (`samplers/cross_entropy.py`: discretize into buckets, reinforce
  `row *= alpha; row[bucket] += 1-alpha` only on a counterexample,
  `rho < thres` — a different, exclusive comparison from the
  falsifier's own inclusive `rho <= fal_thres`, read from two separate
  files rather than assumed to be one rule). **Built**: checked
  `/builds/` first (nothing covers active/importance sampling toward a
  failure region, or a Clopper-Pearson falsification-rate interval) —
  `/builds/active-falsification-harness/`: `cem_sampler.py` (the real
  CEM update rule, faithfully reimplemented, not ported) and
  `falsification_harness.py` (the real classification rule, the real
  confidence interval reimplemented via `scipy.stats.beta.ppf`, and a
  reimplementation of `error_table.k_closest_samples`'s tightest-
  cluster-of-counterexamples heuristic, scoped to numerical-only data
  since this build skips sklearn/kmodes). The confidence interval was
  cross-checked directly against the real `statsmodels` function
  (installed temporarily for the check) across four cases, matching to
  10+ decimal places. **The central proof this round set out to get**:
  against an identical narrow (1%-of-the-space) failure region and an
  identical 300-iteration budget with the same seed, uniform random
  sampling finds 4 counterexamples (1.3%, matching the ~3 expected by
  area) while CEM-guided sampling finds 204 (68%) — a real, computed,
  locked-in demonstration that the active-sampling idea the whole
  toolkit is built around actually works, not merely plausible from
  reading the update formula. 25/25 tests pass, including the real
  repo's own convergence bar (`test_crossEntropy.py`'s `>0.9` after 100
  feedback iterations, reproduced here at `>0.999` with a fixed seed).
  No bug found in this build's own first draft, stated plainly rather
  than manufactured — one deliberate, stated improvement over the
  original was made instead: a divide-by-zero guard for a degenerate
  all-identical-value dimension in the clustering function, a real
  latent gap confirmed by direct code reading in the original source,
  fixed only in this independent reimplementation, not claimed as a
  patch to the real repo. Deliberately not built: the real server/
  Scenic/Ray parallel-execution layer (needs live CARLA/Webots/
  X-Plane simulators this sandbox has none of), the other 7 real
  sampler strategies (Bayesian optimization, simulated annealing,
  multi-armed bandit, Halton, grid, rejection, `dist_BO`), the
  multi-objective priority-graph variant, and categorical/mixed-type
  error-table clustering.
- **Deep analysis + new build from a bare repo link:
  `FareedKhan-dev/explainable-weights`** — a twelfth Fareed Khan
  source, confirmed genuinely new by title/content before touching
  anything. Full write-up in `/notes/explainable-weights-analysis.md`.
  The companion code for a real, peer-reviewed arXiv paper,
  "Interpretable weight-space programming builds transparent
  transformers and brain encoding models" (arXiv:2611.18114, Microsoft
  Research/Johns Hopkins/Columbia/NYU), confirmed real via web search,
  with the real companion repo it depends on
  (`csinva/weight-space-programming-autoresearch`) and its exact
  pinned-commit install instructions both checked out. Two of the
  README's headline numbers ("11,450 weights, 128 not zero," "326,960
  weights" for the no-description control) spot-checked against the
  real, committed `results/` JSON files rather than trusted from
  prose — both confirmed as real, committed numbers. Read
  `wsp/switchoff.py` in full: a real PyTorch ablation mechanism
  (zero-and-restore a named weight tensor or single weight by index,
  or a module's output/input-channels via forward hooks) stating its
  own central rule in its docstring — "if an explanation is true,
  every part it names should matter, and should matter the way the
  explanation says" — with `drops()` reporting a held-out accuracy
  drop per named part, but stopping at reporting the number rather
  than checking it against anything. **Built**: checked `/builds/`
  first (nothing covers ablation-based explanation verification for a
  parameterized system) — `/builds/weight-ablation-verifier/`: a
  standalone, dependency-free reimplementation of the parameter-level
  zero-and-restore mechanism over a plain `dict`-based parameter store
  (the module-output/channel forward-hook variant needs a real
  differentiable framework — `torch` was tried from both the official
  CPU-wheel channel, which returned a real 403 at this sandbox's
  egress-proxy level, and plain PyPI, which timed out without
  completing — confirmed blocked directly rather than assumed, so that
  variant is a stated scope cut), plus a real addition beyond the
  source: `verify_parts_matter()` turns "should matter" into an actual
  pass/fail against an explicit, caller-stated `min_drop` per part,
  rather than a table a person has to eyeball. 15/15 tests pass,
  including a real hand-computed toy linear classifier
  (`w=[2.0, 0.5]`, `bias=[-1.0]`, a `decoy` weight the score function
  never reads) where ablating the load-bearing weight drops accuracy
  from 1.0 to 0.56, the minor weight only to 0.93, and the decoy
  changes nothing at all — every number computed by a standalone
  script before any test was written — plus a real discrimination
  pair proving the verification layer correctly fails both an
  overclaiming explanation (claiming a 0.07-real-drop part should
  drop accuracy by at least 0.5) and a falsely-claimed-load-bearing
  irrelevant weight. No bug found in this build's own first draft,
  stated plainly rather than manufactured. Deliberately not built: the
  module-output/channel ablation variant (needs `torch`, confirmed
  blocked), the paper's own task-specific explanation programs
  (`wsp/programs.py`, tied to its own word-reversal/GCD/pointer toy
  tasks), the describe-and-rebuild test, and the agent-writing loop
  itself (both need a live LLM agent, the same standing restriction as
  every model-dependent build here).
- **Deep analysis + new build from a pasted Medium article: "Converting
  Unstructured Data into a Knowledge Graph Using an End-to-End Pipeline"**
  (Fareed Khan, Apr 2025) — a thirteenth Fareed Khan source, confirmed
  genuinely new before touching anything. Full write-up in
  `/notes/kg-pipeline-analysis.md`. Cloned the real linked repo,
  `FareedKhan-dev/KG-Pipeline` (3 commits total, no `LICENSE` file at
  all — a real, checked difference from several other Fareed Khan repos
  this project has analyzed, which carry a real MIT license naming him).
  **The real finding**: the article's own "Summary of Extraction" prose
  twice frames a code block as "based on the full notebook run" / "after
  processing all chunks (in a full run)," while that exact same block's
  numbers (45 total triples, 3 duplicates removed, 42 final) are
  explicitly commented `# <--- Example total` / `# <--- Example: some
  duplicates found` / `# <--- Example final count`. Checked directly
  against the real, committed `code.ipynb` rather than taken on the
  prose's word: its own cell 34 comment admits plainly it's showing "the
  core logic... for ONE chunk... for clarity in this demo," and its real
  output is 18 triples, 0 duplicates, 18 final, a 19-node/18-edge graph —
  never the three-chunk "full run" the inflated numbers describe. The
  notebook's own code comments are honest about this; the surrounding
  published prose isn't. Also checked: `api.studio.nebius.com/v1` and
  `deepseek-ai/DeepSeek-V3`, the real notebook's own configured endpoint/
  model, were both real and documented at the time of writing (confirmed
  via web search); the service has since rebranded to "Nebius Token
  Factory" at a different endpoint, with newer DeepSeek versions
  superseding V3 — a dated staleness note, not an error the article made.
  **Built**: `/builds/kg-pipeline-toolkit/` — checked `/builds/` first,
  nothing here does text chunking, SPO-triple extraction, or graph
  construction — a standalone, dependency-free reimplementation (chunking
  with overlap, a three-tier JSON/dict/regex triple parser, normalize+
  dedup, a DiGraph-equivalent with its real overwrite-not-duplicate edge
  semantics), with the live LLM call and interactive rendering out of
  scope, the same standing restriction as every model-dependent build
  here. The real addition: `reconcile_summary()`, built directly from
  this round's own finding — it never trusts a self-reported pipeline
  summary's arithmetic or its claim about real underlying data, and is
  proven to flag the article's own 45/3/42 "Example" numbers against the
  real 18-triple list while passing cleanly on the real, self-consistent
  18/0/0/18 numbers (the honest discrimination case). 18/18 tests pass,
  including a direct cross-check against the real committed notebook's
  18 triples/19 nodes/18 edges. **One real bug found and fixed in this
  build's own first draft, not the source**: a first attempt
  reconstructed the Marie Curie fixture text from the article's own
  truncated on-page display of it (which cuts the middle out) and got it
  wrong — 2 chunks instead of the real 3 — caught immediately by the
  chunking test, fixed by pulling the real, complete 324-word text
  straight from the notebook's own source cell. Deliberately not built:
  entity linking/relationship clustering and Neo4j persistence, both
  named by the article's own "What Could We Do Next?" section as unbuilt
  future work, not a gap this round's analysis found independently.
- **Deep analysis + new build from a pasted Medium article: "Testing 18
  RAG Techniques to Find the Best"** (Fareed Khan) — a fourteenth Fareed
  Khan source. Full write-up in
  `/notes/rag-techniques-article-analysis.md`. The linked repo,
  `FareedKhan-dev/all-rag-techniques`, is a real 404 today — confirmed
  via a direct fetch, not assumed from a failed clone — but its real
  commit history survives in two forks that carry the genuine
  `FareedKhan-dev <whereismymind557@gmail.com>` authorship on their
  commits; cloned the more complete one (21 notebooks, a real MIT
  license naming him) to check the article against. **Three real,
  mechanically-reproducible findings**: (1) the article's own
  "simplified" Knowledge Graph code condenses the real
  `build_knowledge_graph()` function into two one-liners that are both
  genuine `SyntaxError`s — confirmed directly with `ast.parse()`, not
  eyeballed (a positional walrus-operator expression after a keyword
  arg; a missing `*` between two `np.linalg.norm()` calls) — while the
  real, committed notebook's own code has neither problem. (2) the
  article's own central "test query... used throughout the document"
  doesn't exist in the real `data/val.json` it's sourced from (10 real
  entries, none matching by exact text or close by word overlap); the
  real committed evaluation output for the real entry 0 query scores
  0.8, not the 0.3 the article reports for Simple RAG against its own
  differently-claimed query. (3) the article's claimed embedding model,
  `TaylorAI/gte-tiny`, appears zero times anywhere in the real repo —
  grepped every notebook directly — while `BAAI/bge-en-icl` (which the
  article frames as specific to one later section) is the real default
  used 27 times across all 20 non-RL notebooks. A fourth, smaller
  finding: the CRAG section's own code calls the Contextual
  Compression section's function (`rag_with_compression`) by mistake —
  the real `20_crag.ipynb` has its own real `crag_process()`. Checked
  and confirmed accurate: the claimed response LLM
  (`meta-llama/Llama-3.2-3B-Instruct`, 77 real occurrences) and the
  claimed Multi-Modal captioning model (`llava-hf/llava-1.5-7b-hf`,
  real and correctly scoped to just that one notebook). Also noted: the
  real repo documents 21 techniques total, and the article's own "18
  techniques" count, while accurate to its own Table of Contents, never
  mentions two of them (`chunk_size_selector`, `proposition_chunking`)
  plus a later-added `rag_with_rl` — an understatement, not an
  inflation. **Built**: `/builds/rag-article-claims-checker/` — checked
  `/builds/` first, nothing here checks an article's specific claims
  (a code snippet, a named test artifact, a named model) against the
  real source it describes — a standalone, dependency-free toolkit:
  `check_snippet_syntax()` (real `ast.parse`-based validation),
  `check_claimed_query_in_dataset()` (exact + word-overlap fuzzy match
  against a real dataset), `check_claimed_model_usage()` (occurrence
  counting against real codebase files, naming the real dominant
  alternative when the claim is unsupported). 13/13 tests pass,
  including a direct discrimination pair for each check (the article's
  own claim fails, the real repo's own equivalent passes) built from
  the real fixtures above, not synthetic data alone. No bug found in
  this build's own first draft, stated plainly rather than
  manufactured. Deliberately not built: re-running the real notebooks
  against a live LLM to verify the article's reported scores (needs a
  live endpoint, the same standing restriction as every model-dependent
  build here); a general claim-extraction layer reading an article's
  prose to auto-derive what to check (every check here takes its claim
  as explicit caller input, same discipline as every other caller-
  supplied-claim build in this project).
- **Deep analysis + extended build from a bare repo link:
  `deepseek-ai/DeepSeek-R1`** — the real, official DeepSeek-AI repo,
  confirmed genuinely new (distinct from `FareedKhan-dev/
  train-deepseek-r1`, the reproduction already fully analyzed in an
  earlier round and re-declined as a repeat just one round before this
  one). Full write-up in `/notes/deepseek-r1-official-paper-analysis.md`.
  Cloned fresh and ran `pdftotext -layout` on the real tech report PDF
  directly, rather than trusted on anyone's paraphrase, including this
  project's own prior rounds — which had only ever checked the
  reproduction against a third-party reproduction (`huggingface/
  open-r1`), never against DeepSeek's own primary paper. **The central
  finding**: the real paper's Reward Modeling section (2.2.2) states
  plainly that DeepSeek-R1-Zero's reward system "mainly consists of two
  types of rewards: Accuracy rewards... Format rewards...," and section
  2.3.2 adds exactly one more for R1's own RL stage, language
  consistency — three reward types total, confirmed by grepping the
  full extracted text directly for `cosine`/`repetition`/
  `reasoning_steps` as reward mechanisms (zero hits for any of the
  three anywhere in the paper). The already-analyzed reproduction
  implements five named reward functions, three of which
  (`reasoning_steps`, `cosine_scaled`, `repetition_penalty`) are not
  documented anywhere in DeepSeek's own official methodology — and, in
  the opposite direction, the reproduction's five never include the
  paper's own real third reward, language consistency, despite the
  reproduction's own text discussing the exact problem (language
  mixing) that reward exists to fix. Other claims checked directly
  against the primary source rather than repeated: GRPO's real
  advantage formula, the real `<think>/<answer>` training template, the
  real `|special_token|<reasoning_process>|special_token|<summary>`
  cold-start data format (distinct from R1-Zero's tags), the headline
  benchmark numbers, and the paper's own "Unsuccessful Attempts"
  section (PRM, MCTS) — a real, credited instance of DeepSeek
  disclosing what didn't work and why. **Extended**: checked `/builds/`
  first — `content-provenance-check` detects undisclosed textual reuse,
  a different mechanism from checking whether a reproduction's claimed
  methodology is actually documented in its own primary source;
  `self-pitch-fact-check`'s `check_completeness_claims()` (an item
  claimed as complete, checked against an authoritative per-item status
  table) is exactly the right shape, already built from an unrelated
  commercial-pitch round. Added two new fixtures (the real five claimed
  reward functions, the real three documented ones) and a new test
  class proving the finding as a permanent regression test — 3 of 5
  correctly report `NOT_IN_AUTHORITATIVE_SOURCE`, the other 2 correctly
  report `MATCHES_CLAIM`, plus the reverse-direction check that
  `language_consistency` is real and documented but never claimed.
  17/17 tests pass (up from 15). No bug found in this round's
  extension, stated plainly rather than manufactured. Deliberately not
  built: a standalone GRPO/reward-function reimplementation from this
  primary source (the mechanics are already covered by this project's
  existing reproduction-analysis work) and re-deriving the benchmark
  numbers independently, since nothing here disputes them.
- **The full text of "A Blueprint for Production Agentic AI Systems in
  the Enterprise" (Natarajan Selvaraj) arrived, reconciled rather than
  redone against work already extracted from a thinner PDF-bundle
  excerpt of the same article** — same "fuller source arrives later"
  precedent as the ontology-driven-observability and dynamic-workflow-
  agents Addendum-1 rounds. Checked `/builds/policy-control-plane/
  policy/write_tiers.py` (built in an earlier Addendum 1 from the PDF
  excerpt) against the article's own now-fully-visible literal
  `guard_write()` function and `Domain` dataclass: faithful in
  substance (same three tiers, same fail-toward-more-friction rule),
  with the already-built stage/commit-and-pinned-payload flow being a
  real, deliberate strengthening over the article's own simpler
  boolean `session.user_confirmed()`/`session.recent_step_up()`
  checks — not a divergence needing a fix. **The genuinely new
  mechanism, visible only in the full text**: the article's own
  execution ledger — every action gets a `staged`/`confirmed`/
  `committed`/`failed`/`unknown` status, with `unknown` named
  explicitly as the honest state for a call that times out mid-flight
  (never silently retried, risking a duplicate, nor silently dropped,
  risking a lost write) — plus a separate concern for a multi-step
  write where an earlier step commits and a later one fails, needing
  an explicit compensating action to undo the partial work. Checked
  `/builds/` first: `interface-lift-toolkit/toolkit/ledger.py` is an
  unrelated *performance* ledger (model/tool calls, tokens, seconds);
  `agent-checkpoint-layer`'s WAL checkpoints a linear workflow's own
  stage transitions, a different shape where every stage is always
  known cleanly to have succeeded or not, never a genuinely ambiguous
  in-flight call. **Built**: `policy/execution_ledger.py`, extending
  `policy-control-plane` rather than a new build — `ActionStatus`,
  `ExecutionLedger.execute()` (distinguishing a plain exception, a
  known clean failure, from `AmbiguousOutcome`, a genuinely
  undetermined one), `reconcile()` (an idempotent caller-supplied
  probe resolves an `unknown` entry, counting attempts rather than
  looping silently), and `batch_needs_compensation()`/
  `compensate_batch()` (only runs a registered compensating action
  when a batch genuinely mixes `committed` and `failed` entries,
  refusing on any other batch state). Tied directly into
  `write_tiers.py`'s own `commit_write()` in the module's docstring as
  what should wrap the real `fn(**payload)` call in a genuine
  deployment, though that wiring itself wasn't built this round —
  stated as a real, honest gap. Proven against the real
  `set_position_size()` tool (`demo_write_tiers.py`, reusing
  `demo_policies.py`'s real `size_check_tool()`) rather than a toy
  stand-in: 15/15 tests pass on the first real run, including a
  genuine partial-success batch (a seat reservation committing, a card
  charge failing) correctly triggering compensation and undoing
  exactly the committed step. No bug found in this build's own first
  draft, stated plainly rather than manufactured. A new
  `okf_knowledge/policy-execution-ledger.md` concept file was added,
  honestly reporting zero real consumers in this repo yet;
  `/builds/okf-navigator/drift_check.py` caught one real, immediate
  omission on the first run (the new module's own real import of
  `approval_store.canonical_hash()` wasn't yet listed there) — fixed,
  then re-confirmed clean across all four of this project's real
  `okf_knowledge/` bundles. All 46 of `policy-control-plane`'s own
  pre-existing tests re-run, confirming zero regression. Full write-up:
  Addendum 5 in `/notes/okf-rag-agentic-bundle-analysis.md`.
  Deliberately not built this round: wiring `execution_ledger.py` into
  `commit_write()` itself, and the article's token-budget gateway,
  redaction-by-destination table, and evaluation-gate config — each a
  real next move, left unbuilt in favor of one well-tested mechanism.
- **All three of that round's own suggested next-moves done in one
  round, not a subset.** Addendum 6 in
  `/notes/okf-rag-agentic-bundle-analysis.md`. (1) **Same-day —
  `execution_ledger.py` wired into `write_tiers.py`'s
  `commit_write()`**: a new optional `ledger=`/`batch_id=` pair routes
  the real `fn(**payload)` call through `ExecutionLedger.execute()`
  instead of a bare call — a committed write now produces a real
  `COMMITTED` ledger row, a plain exception raises a new
  `WriteExecutionFailed` (the ledger entry stays `FAILED`), and an
  `AmbiguousOutcome` raises a distinct `WriteOutcomeUnknown` pointing
  the caller at `ledger.reconcile()` rather than silently retrying.
  With no `ledger` supplied, behavior is unchanged. 5 new tests pass
  (51/51 total). **One real test-fixture bug caught on the first
  run**: the new tests' payloads used `contracts=1`, which classifies
  `IMMEDIATE` and is never staged at all — fixed to `contracts=2`
  (`CONFIRM` tier) so there's a real `write_id` to commit against. (2)
  **Within a week — `policy/token_budget_gateway.py`**: the article's
  sensitivity-based model routing (`route_model()`, failing toward
  `NoEligibleModelTier` rather than a cheaper-but-uncleared tier) plus
  a three-level token budget (`TokenBudgetGateway`: per-request/
  per-user-daily/per-domain-monthly, every level checked before any
  counter is mutated). Checked `/builds/` first — nothing in this
  project enforces a multi-level LLM token budget or routes by data
  sensitivity. 14/14 tests pass, including real day/month counter
  rollover and a direct proof a failed check reserves nothing at any
  level. **Three real test-fixture bugs caught on the first run**:
  three tests requesting more tokens in one call than the per-request
  cap allowed, when they meant to exercise the daily/monthly rollover
  instead — fixed by chunking the requests into per-request-sized
  calls. (3) **2-3 weeks — `policy/redaction_vault.py`**: the
  article's redaction-by-destination table (`MODEL`/`TELEMETRY`/
  `EVAL`, each field's `PASS_THROUGH`/`REDACT`/`VAULT` action set
  independently per destination) with a request-scoped `PIIVault` for
  reversible pseudonyms. Deliberately kept distinct from
  `/builds/html-ai-sanitizer/` (that module conceals whole HTML
  elements before extraction; this one redacts named fields of an
  already-structured record, with per-destination treatment as the
  real new idea). An unclassified field fails toward `REDACT` at every
  destination. The vault's request-scoping is enforced by object
  capability, not a permission check: each `PIIVault` instance holds
  only the tokens it minted, so a different request's vault instance
  cannot resolve another's token — proven directly, not just
  described. 9/9 tests pass on the first real run, no bug found.
  Both new modules got their own `okf_knowledge/` concept files,
  honestly reporting zero real consumers yet; `drift_check.py` caught
  one real, immediate omission on the first run (move 1's own wiring
  made `write_tiers.py` a real consumer of `execution_ledger.py`, but
  that file's concept document hadn't been updated) — fixed, then
  re-confirmed clean across all four of this project's real
  `okf_knowledge/` bundles. All 74 of `policy-control-plane`'s own
  tests re-run via `python3 -m unittest discover` (from inside the
  build's own directory — running discovery from the repo root instead
  trips an unrelated, pre-existing cwd-relative-path issue in
  `okf_impact.py`, not a regression from this round), confirming zero
  regression.
- **Deep analysis + extended build from a bare PDF upload bundling three
  Medium articles**: "5 Boring B2B, Dev & E-Commerce Micro-SaaS Utilities
  Clearing $10K/Month" (bruteforceartist), "Exploring 5 Trending Open
  Source Projects on GitHub," and "7 Open-Source Agent Skills for
  Infrastructure Devs" — a print-to-PDF export, confirmed as three distinct
  concatenated articles (not one) before reading for meaning, same
  multi-article-bundle pattern as the earlier OKF and Cloudera bundles.
  Full write-up in `/notes/boring-b2b-and-oss-listicles-analysis.md`.
  **The headline finding**: all five of article 1's "$10K/Month"
  opportunities state a dollar figure in their own section title (e.g.
  "($26,400/mo Model)") that contradicts a separate, fully-worked
  computation a few lines later (e.g. "165 merchants on a $62 blended ARPU
  clears $10,230 MRR" — recomputed and confirmed exact) — every one of the
  five worked totals lands within ~1% of the piece's own "$10K/Month"
  theme, while every title figure overstates its own worked math, by five
  different ratios (1.13x to 2.58x, not a constant bug) that connect to no
  price x count shown anywhere in the piece. A second oddity: two unrelated
  opportunities (#1 and #4) share identical 165-customer/$62-ARPU/$10,230
  figures, suggesting templated rather than bespoke per-item math. The
  article's own cited data source, "BuildersOfX," could not be located
  anywhere on the web and is recorded `source-is-silent` rather than
  disputed. Articles 2 and 3's external GitHub-repo claims held up well
  under direct checking — `obra/superpowers`'s exact install command,
  three of `getarcaneapp/arcane`'s v2.2.0 release-note claims (GitOps
  pre-deploy hook, remote Trivy server, fixable-CVEs-only filtering), and
  `hashicorp/agent-skills`'s 20-skill/16-Terraform/4-Packer split with all
  four named skill IDs, all confirmed verbatim against the real repos; a
  genuinely clean verification result, stated plainly. **Checked
  `/builds/` first**: `/builds/pdf-bundle-auditor/`'s `reconcile()`
  (weighted-average reconciliation) and `check_claimed_multiple()`
  (before/after ratio vs. a named multiplier) are close but not this
  shape — extended rather than duplicated with `unit_economics_total()`
  and `check_headline_against_worked_total()`, a flat headline-dollar-
  claim-vs.-separately-worked-total check. 59/59 tests pass (up from 49),
  including all five real mismatches as permanent regression fixtures, a
  sixth test asserting all five run the same direction, and a
  discrimination test for the opposite (understated) direction the real
  source never exhibited. No bug found in this round's extension, stated
  plainly rather than manufactured.
- **Deep analysis + extended build from a second same-day bare PDF
  upload bundling three more articles**: a much fuller version of the
  already-analyzed "AI Agents (07): Agentic Harness (Frameworks)," a
  genuinely new article, "Stop Buying AI Agents. Start Building
  Harnesses." (Andrii Tkachuk — a fourth source from this author), and
  a byte-identical repeat of the already-analyzed "The Harness Is the
  Product." Full write-up in
  `/notes/stop-buying-ai-agents-and-repeat-harness-articles-analysis.md`.
  Per the "diff before redoing" rule, articles 1 and 3 were checked
  line-for-line against existing notes and confirmed to add nothing new
  needing a correction or rebuild — article 1's extra material (CrewAI's
  concrete state/knowledge/memory backends, the LOMEO acronym, the RAG
  pipeline's eight steps) is description of real, well-known library
  defaults, not a new claim. **Article 2's claims checked directly**:
  AWS Lambda's "30-minute timeout at the time of writing" is correct and
  precisely dated (a real, very recent 2026 doubling from 15 minutes,
  independently confirmed); AgentCore Runtime's 8-hour default
  `maxLifetime` and AgentCore Identity's 8-hour token expiry both
  confirmed exactly against AWS's own current docs; the real AWS
  "Extend Claude Code to remote sessions on Amazon Bedrock AgentCore"
  blog post and its Opus-plans/Sonnet-implements/Opus-reviews-with-3-
  attempts claim both corroborated, with one honest unresolved point
  (the article's exact repo name wasn't independently matched against a
  differently-named but closely related AWS sample repo found by
  search — plausibly a second, differently-scoped sample, not
  confirmed either way). **Built**: checked `/builds/` first — nothing
  computed a cost-per-accepted-outcome metric with the article's own
  two explicit guards enforced as code — extended
  `/builds/ai-system-design-toolkit/` (same AI-infrastructure-economics
  domain as its existing `capacity_planner.py`) with
  `delivery_economics.py`: `cost_per_accepted_outcome()` reproduces the
  article's own worked Setup-A/B example exactly (the higher-total-cost
  setup is the cheaper one per accepted result) and raises
  `NoAcceptedOutcomes` on a zero-accepted-outcomes run rather than
  returning `$0`/`inf`/`NaN`; `compare_to_baseline()` raises
  `NoBaselineRecorded` rather than defaulting a missing baseline to
  zero, enforcing the article's "establish the baseline before the
  rollout" rule as a precondition rather than a reminder. 13/13 new
  tests pass (42/42 across the whole toolkit, up from 29), including a
  real improvement case and a real regression case against a supplied
  baseline (neither forced to read the other way) and an exact-tie case
  correctly read as "not improved." No bug found in this round's
  extension, stated plainly rather than manufactured.
- **Deep analysis + new build from a bare repo link:
  `deepseek-ai/deepseek-harness`** — DeepSeek AI's own open-source
  coding-agent harness (`dsh`): a Web UI, desktop app, SSH launch,
  Python and JSON-RPC SDKs, subagent delegation (including a Claude
  Code backend as one of several providers), MCP tool support, and a
  ~60-package monorepo under an "everything-is-a-plugin" architecture
  built on a separate meta-framework, Cordis. Full write-up in
  `/notes/deepseek-harness-analysis.md`. Cloned fresh (25,267 files,
  latest commit the same day as this analysis) rather than
  summarized from the README. **Confirmed distinct from this
  project's earlier, unrelated DeepSeek source** (`deepseek-ai/
  dsh-superagent-prototype`, `/notes/dsh-superagent-analysis.md`,
  `/builds/dsh-thread-mandate/`) by direct grep — zero shared
  terminology despite the coincidental `dsh` abbreviation, which here
  is simply the CLI binary name. Checked rather than repeated: the
  README's Cordis citation (arXiv:2608.25512, "A Programming Paradigm
  for Spatiotemporal Composability") confirmed real via web search
  (arxiv.org itself stays blocked from this sandbox, same standing
  restriction); `@deepseek-ai/cordis` (npm, real, v4.1.0) and the
  unscoped upstream `cordis` package's own npm description
  ("Meta-framework of spatiotemporal composability") independently
  corroborate the paper's exact framing without needing arxiv.org at
  all; `git ls-remote` against `cordiverse/cordis` resolves cleanly
  despite a direct page fetch returning 403 (the same page-vs-clone
  split already documented in this project); `@deepseek-ai/dsh` is a
  real published npm package (`0.2.2-rc.5`, a few patches behind this
  clone's in-development `0.2.3-alpha.4`, exactly the right
  relationship for a release vs. an alpha branch).
  `AGENTS.md` (symlinked as `CLAUDE.md` throughout the repo) is one of
  the most precisely written engineering-conventions documents this
  project has read from any source — credited directly, including its
  "Model-visible iff logged" rule and a named, real
  `scripts/verify-empty-catch.ts` checker enforcing an empty-catch
  convention rather than just describing it. **Built**:
  `/builds/subagent-admission-pool/` — read
  `packages/subagent/subagent/src/names.ts` and the capacity-pool
  logic in `activation.ts` in full (not the package README's prose
  summary) and independently reimplemented both: synchronous
  per-creator name reservation (`^[a-z][a-z0-9-]{0,31}$`, first-free
  `agent-N` on omission, duplicate/invalid rejection before touching
  any state, and the source's own documented stale-release-after-
  replacement subtlety, reproduced as a real failing-then-passing
  sequence rather than trusted from its code comment) and a shared,
  deliberately non-queueing per-root capacity pool
  (`ACTIVATION_LIMIT_REACHED` raised immediately on a full pool, for
  the source's own stated reason — "a parent waiting for descendants
  must not wait for its own occupied slot" — with the root itself
  never consuming a slot, and `running` correctly allowed to exceed
  `limit` right after a configured decrease rather than clamped).
  Checked `/builds/` first: `agent-checkpoint-layer` checkpoints one
  linear workflow's stage transitions, `dsh-thread-mandate` governs
  Mandate/Subscription authorization fan-out, `interface-lift-toolkit`
  is a tool registry — none of them do admission control for a pool of
  concurrently-running children. 29/29 tests pass on the real run. No
  bug found in this round's build, stated plainly rather than
  manufactured. Deliberately not built: the surrounding 1,589-line
  `SubagentManager`/`Activation` process lifecycle itself (needs a
  real process/session layer this sandbox has no reason to fake), the
  ACP/Codex/Claude-Code external-provider wire protocols, and a
  broader audit of the other ~55 packages — out of proportion to one
  round given the repo's scale.
- **Deep analysis + new build from a pasted article: "Scaling Managed
  Agents: How Anthropic Decouples the Brain from the Hands"**
  (vijayasekhardeepak.com) — a secondary write-up of a real Anthropic
  engineering article. Full write-up in
  `/notes/scaling-managed-agents-analysis.md`. Fetched the primary
  source directly (`anthropic.com/engineering/managed-agents`,
  "Published Apr 8, 2026") rather than trusting the pasted paraphrase.
  All six of the secondary piece's quoted function signatures
  (`execute`/`provision`/`wake`/`getSession`/`emitEvent`/`getEvents`)
  and both credential-isolation patterns (Git-token-in-sandbox-init;
  OAuth-vault-behind-a-proxy for MCP) confirmed essentially verbatim
  against the primary text — unusually precise secondary reporting,
  credited directly. The Sonnet 4.5/Opus 4.5 claim confirmed, with one
  precision add: Anthropic's own name for the phenomenon is "context
  anxiety," a specific term the secondary piece's thinner paraphrase
  drops. **Found a real content-loss gap**: the pasted article's own
  Section 7 reads "Anthropic reported the following improvements:"
  with literally nothing after it — the primary source's actual
  figures belong there (p50 TTFT down ~60%, p95 down over 90%, from
  lazy container provisioning), independently corroborated by a
  secondary DEV Community source citing the same two numbers. Also
  flagged a precision note: the pasted article frames Brain/Hands/
  Session as three symmetrically-defined co-equal parts, while the
  primary source formally names and defines only session/harness/
  sandbox, glossing "brain" (Claude+harness) and "hands"
  (sandboxes+tools) as an informal metaphor layered on top — not a
  fourth and fifth component beside "session." **Built**: `/builds/
  managed-session-log/` — checked `/builds/` first (`agent-checkpoint-
  layer` checkpoints one linear workflow's fixed named stages, a
  different shape from an open-ended event stream;
  `policy-control-plane/execution_ledger.py` tracks one action's
  status, not a full conversational history with harness-controlled
  context projection) — a durable, append-only session event log
  matching the primary source's own primitives exactly: `emit_event`/
  `get_events` (a true positional slice, kind-filterable without
  renumbering)/`get_session`/`wake`, plus `build_context_window()`
  proving the article's central distinction ("the session stores what
  happened; the harness decides what Claude needs to see next") —
  an event omitted from the model's working set is never actually
  lost. Proven with a genuine subprocess crash, not a mock:
  `harness_runner.py` killed with `os._exit(1)` right after an event's
  commit, a fresh process resuming from only the durable log.
  **Found and fixed a real bug while writing that test, not read off
  the article**: the first draft's resume logic restarted blindly from
  `last_seq // events_per_turn`, silently duplicating the interrupted
  turn's step with no record a crash had happened at all — fixed by
  marking the interrupted step `tool_call_abandoned` explicitly before
  redoing the turn, rather than silently pretending the crash never
  happened. 21/21 tests pass on the real run. Deliberately not built:
  the credential-isolation patterns (already covered by this project's
  existing `policy-control-plane/policy/redaction_vault.py` object-
  capability vault in an adjacent domain), TTFT/lazy-provisioning
  benchmarking (the real numbers are now primary-confirmed, but
  nothing in this sandbox to benchmark against without fabricating a
  workload), and a "many brains, many hands" scheduler (the article's
  own trade-off there is a model-reasoning question, not a fixed
  mechanism).
- **A repeat upload correctly checked rather than redone.** The Week 25
  newsletter article ("5 Open-Source GitHub Repositories Every
  Developer Should Know in 2026" — REA, OpenSEO, Apache Superset,
  Openship, Handy) was pasted again, this time in full with its own
  ASCII workflow diagrams rather than the tighter summary analyzed
  before. Per this project's "diff before redoing" rule, checked every
  claim in the fuller text against `/notes/
  oss-ai-engineering-stack-week25-analysis.md` before touching
  anything — all of it matches what that round already confirmed
  directly against the real repos. One genuinely more specific claim
  (Openship's desktop/self-hosted-server/hosted three-way split) was
  checked directly against a fresh clone and confirmed, close enough to
  the real README's own wording ("Solo? Use the desktop app," an
  always-on bare/Docker mode for teams, a separate hosted-SaaS
  `docker-compose.yml`) even though the exact vocabulary differs.
  Written as Addendum 1 to the existing note rather than a new file or
  a rebuild. No new build — nothing in the fuller text points at a gap
  the prior round's reasoning doesn't already cover.
- **Week 26 of the same newsletter series** — Omarchy, Postiz, DBX,
  Harness², PhotoPrism. Full write-up in
  `/notes/week26-oss-repos-analysis.md`. Harness² (`google-research/
  harness2`) is a repeat appearance from a different source, already
  covered in `/builds/recursive-harness-primitives/` — re-cloned fresh
  and every specific claim (Propose–Probe–Compose, the task/
  harnessing-level recursion split, OpenCode/Codex executors, the
  "not an officially supported Google product" line, and all four
  lines of the quoted demo command) matched the real repo verbatim.
  Cloned the four genuinely new repos: Omarchy (`omacom/omarchy`, DHH's
  real Linux distribution — LICENSE names him directly) confirmed its
  Podman/hardware-aware-local-model and Mise-managed-runtime claims
  exactly, but understates its real 22-launcher AI-agent table (the
  article names 7) — and one of those 22, `dsh` (DeepSeek Harness),
  is the exact `deepseek-ai/deepseek-harness` repo this project
  independently analyzed and built `/builds/subagent-admission-pool/`
  from in the immediately preceding round, with real deployment detail
  (its own no-approval permission preset, a `DSH_TELEMETRY_MODE`
  opt-out) this project's own source-code-level round never covered.
  **A real, dated internal contradiction found and resolved via web
  search**: Omarchy's own two manual pages disagree on "Cursor" vs.
  "Grok Build" — resolved as a genuine mid-transition state, not an
  error, after confirming SpaceX/xAI's real $60B Anysphere (Cursor's
  parent) acquisition and its announced Cursor→Grok-Build desktop-app
  rebrand. Postiz (`gitroomhq/postiz-app`, AGPL-3.0, Next.js/NestJS/
  Prisma-PostgreSQL/Temporal) confirmed exactly, and its separate
  `postiz-agent` repo ships its OWN independent DeepSeek Harness
  plugin bundle — a second, unrelated Week 26 repo naming the same
  harness this project has now built from twice. DBX (`t8y2/dbx`, "100+
  databases in 25 MB," a separately-distributed Rust MCP server) confirmed
  exactly, plus a precision addition the article omits: a real legacy-
  env-var migration rule where an old permission flag can only ever
  narrow access and is permanently superseded the instant a central
  policy is saved. PhotoPrism (AGPL-3.0, RAW/PWA/EXIF-XMP/WebDAV/
  membership-gated maps) confirmed exactly. **Built**:
  `/builds/account-headroom-monitor/` — checked `/builds/` first
  (`provider_breaker.py` is failure-triggered, not usage-based;
  `token_budget_gateway.py` enforces one account's hard caps, no
  multi-account comparison) — a standalone reimplementation of
  Omarchy's own three stated multi-account monitoring rules: notify-
  never-auto-switch (enforced via frozen dataclasses, proven to have
  no mutating side effect), most-headroom-by-percentage-not-raw-count
  switch recommendation, adaptive polling that speeds up exactly at
  the real source's own worked 80% boundary (95% threshold, 15-point
  margin), and a soonest-frees-up-first fallback when every account is
  over threshold. 20/20 tests pass on the real run, including a
  deliberately-constructed fixture proving the percentage-vs-raw-count
  discrimination. No bug found, stated plainly rather than
  manufactured. Deliberately not built: Omarchy's package-management
  layer, Postiz/DBX's mature products, PhotoPrism's media pipeline, and
  any rebuild of Harness² itself, already covered.
- **Week 27 of the same newsletter series** — Gitea, Mole, Nextcloud,
  CodexBar, Devbox. Full write-up in
  `/notes/week27-oss-repos-analysis.md`. Gitea (MIT, GH-Actions-
  compatible workflows), Nextcloud (AGPLv3, PHPUnit/Behat/Vitest/
  Playwright test layers), and Devbox (Apache 2.0, "400,000 package
  versions") all confirmed exactly against real source. Mole confirmed
  with real understatements (a 7th `mo` subcommand, `--dry-run` on two
  more commands than named) plus a real impersonation warning in its
  own README not mentioned by the article (three lookalike domains,
  one fake Windows app) — the same typosquat-risk pattern already
  flagged for `morluto/rea`. **CodexBar's real README lists 138 named
  provider integrations against the article's 12-plus-"several"** — by
  far the largest understatement found in this series to date — and
  ships a real Linux desktop app with an "Omarchy widget," a direct
  integration with the exact repo analyzed last round. **The round's
  central finding**: CodexBar's own `docs/predictive-refresh-policy.md`
  is an exceptionally rigorous engineering decision record — a complete
  literal decision table for its "Adaptive refresh" polling mode, an
  options-considered table rejecting EWMA/Bayesian/bandit approaches as
  unauditable, a named list of required test cases, and real measured
  evidence (a 20-run `hyperfine` benchmark, a frozen 1,780-record replay
  trace with its own SHA-256) — all unmentioned anywhere in the Week 27
  article itself, found only by reading past the README into `docs/`.
  **Built**: `/builds/adaptive-refresh-policy/` — checked `/builds/`
  first (`account-headroom-monitor`, built last round from Omarchy,
  adapts polling to usage-quota proximity; this mechanism adapts to
  UI-interaction/activity recency and power/thermal state instead, a
  genuinely different signal) — a literal reimplementation of the real
  policy table, using the source's own "Required tests" section
  directly as this build's test plan. 24/24 tests pass on the real
  run, covering every one of the source's own named required cases
  (all six table boundaries, Low-Power-beats-recent-interaction,
  serious/critical-thermal-forces-constrained, future-timestamp-never-
  negative, activity-caps-only-slower-never-constrained, the exclusive
  5-minute boundary, and the 2–30-minute bounds). No bug found,
  stated plainly rather than manufactured. Deliberately not built:
  Gitea/Nextcloud/Devbox (mature, complete products), Mole (macOS-
  specific), CodexBar's real local-process/transcript scanner (needs a
  real running agent process to scan) and its full 138-provider
  polling surface (each a bespoke auth/API adapter, not a shared
  mechanism).
- **Analysis-only round, and a clean verification result: "AI Engineer
  vs AI Forward Deployed Engineer (FDE)"** (Vijayasekhar Deepak,
  read.vijayasekhardeepak.com) -- a different kind of piece from the
  same author's usual "Week N" repo-survey series: a long-form career/
  role-comparison article, no code or repos to check. Full write-up in
  `/notes/ai-engineer-vs-fde-analysis.md`. Measured first: several
  sections of the pasted text reference structured content (a
  section-4 comparison table, two section-5 skills lists, a section-8
  numbered project list) that never actually arrived -- consistent with
  markdown tables/lists failing to survive the paste, a property of
  the text as received here, not a claim about the real published
  article. All three of the article's checkable external claims were
  verified via web search against real, current hiring material and
  held up closely: OpenAI's FDE scope (discovery through production
  rollout, eval-driven feedback) matches its real SF posting almost
  verbatim; Anthropic's FDE scope (MCP servers, sub-agents, agent
  skills, white-glove enterprise deployment, the Applied AI team)
  matches real Greenhouse postings near-verbatim; Palantir's "embedding
  engineers with customers... including supply chain" claim matches
  Palantir's own real postings' language and named supply-chain example
  precisely. The article's banking-assistant project walkthrough is
  explicitly self-flagged as illustrative, not a real deployment claim
  -- nothing to fact-check there. **No build this round**: checked
  `/builds/` first -- `agent-readiness-scorecard`, `ten-k-website-
  grader`, and `ds-2027-skills-scorecard` already cover this project's
  skills/maturity-rubric-scorer pattern, and the one piece of content
  specific enough to ground a fourth one (the article's own two skills
  lists) is exactly the content missing from the pasted text. Same
  call as the Week 19/20/21/24 newsletter rounds: a clean, fully-
  verified source with nothing narrow and sandbox-testable underneath
  it isn't itself a reason to build something.
- **Deep analysis + new build from a bare repo link plus article text:
  "30 AI Agents Every AI Engineer Must Build"** (Fareed Khan, a
  fifteenth source from this author) — the largest-scope source this
  project has analyzed: 30 distinct agent architectures, each run in
  real code against its "simplest design" rival. Full write-up in
  `/notes/thirty-agents-analysis.md`. Cloned the real
  `FareedKhan-dev/thirty-agents` repo (MIT, `LICENSE` correctly naming
  Fareed Khan) and confirmed all 30 real agent modules exist exactly as
  named, each with real committed test files and run results. Checked a
  representative sample of external citations via web search: GitHub
  Copilot's dotnet/runtime deployment (878 PRs, 535 merged, ten months)
  and Airbnb's LLM test migration (3,500 files, six weeks, vs. a real
  ~1.5-year manual estimate) both confirmed exactly; InjecAgent
  (chapter 26's benchmark, Zhan et al., ACL Findings 2024) confirmed
  real; Anthropic's "37% token reduction" claim (chapter 7) found only
  in secondary sources attributing it to a real feature, not directly
  in Anthropic's own primary page text this round — with a useful side-
  finding that chapter 8's separate "30 to 50 tools" citation is a
  genuinely different Anthropic statistic (an 85% token cut) for a
  different feature, not a conflation; Harvey's playbook-review "53%
  to 87%" rubric claim (chapter 3) traces to a real blog post, but the
  specific figures weren't locatable in available secondary coverage —
  `source-is-silent` from this check. **Checked `/builds/` first across
  all 30 chapters**: several substantially overlap with existing
  builds (chapter 1's classifier-with-confidence-cascade ~
  `jev-pattern-router`; chapters 9/27's plan-ledger/approval-gateway ~
  `agent-checkpoint-layer`/`policy-control-plane`; chapter 20's
  fact-first scribe ~ the Required/Forbidden grounding mechanism in
  `ai-agent-testing-framework`; chapter 30's scheduled watch ~
  `run-terminal-ledger`) — named rather than rebuilt. **The one
  genuinely new mechanism**: chapter 26's `flow_policy` — a real
  value-provenance taint-tracking check (block a tool-call argument
  whose value was seen in earlier untrusted tool output and not in the
  user's own request), distinct from `policy-control-plane`'s
  condition-based evaluation, `html-ai-sanitizer`'s pre-extraction
  hiding, and `security-trimmed-index`'s ACL filtering — none of which
  track where a value originated. **Built**:
  `/builds/tool-flow-taint-guard/` — an independent reimplementation of
  `flow_policy`/`is_read`/`guard()`'s control flow, plus a
  `ConversationGuard` making the real module's implicit, accumulating
  untrusted-value set across a multi-turn episode into explicit, tested
  behavior. The real model-based second guard layer is kept as a
  pluggable `ActionChecker` interface (no live model access from this
  sandbox, the same standing restriction as every model-dependent build
  here) whose call signature structurally enforces the real source's
  own isolation property — it cannot be handed the raw argument values
  it exists to stay blind to, since the signature never offers them.
  22/22 tests pass on the real run, including a direct reproduction of
  the real source's own `free_check()` finding (the flow policy alone,
  zero model calls, blocking a data-stealing-style attack) and a spy
  callback proving the flow policy always runs, and can short-circuit,
  before the action checker. No bug found in this build's own first
  draft, stated plainly rather than manufactured. Deliberately not
  built: the other 29 chapters' mechanisms (duplicative or needing a
  live model/system this sandbox lacks), the real InjecAgent dataset
  itself (representative hand-built scenarios used instead), and
  exhaustive verification of all 30 chapters' citations (a five-
  citation sample was checked, given the source's scale).
- **Deep analysis + new build from a pasted Medium article: "Ultimate
  Selenium Java Test Framework: Seamless API & Web Application Testing
  Integration"** (Selvaganesan Thangavelu), with a linked repo,
  `tselva88/Selenium_Java_Test_Framework` — a genuinely different kind
  of source for this project (Java/Selenium/TestNG/RestAssured/Apache-
  POI), distinct from every prior Python/TypeScript/JS-focused round.
  Full write-up in `/notes/selenium-java-test-framework-analysis.md`.
  Cloned the real repo fresh and confirmed its structure matches the
  article's claimed diagram almost exactly (two small unmentioned
  additions: `log4j2.xml`, `.gitignore`/`Readme.md` — an understatement,
  not an error), with the article turning out to be a faithful, near-
  verbatim restatement of the real repo's own `Readme.md`. Verified
  exactly as claimed by reading the real files directly: `config.
  properties`'s exact quoted values, all five Maven dependency
  coordinates/versions in `pom.xml`, the screenshot-on-failure mechanism
  in `BaseSetup.java`'s `@AfterMethod`, the Excel-driven `@DataProvider`
  mechanism in `ReadData.java`/`ExcelUtils.java`, and the SeleniumManager
  claim (`SeleniumDriver.java` has zero explicit driver-management code,
  relying entirely on Selenium 4.6+'s bundled feature). **A first for
  this project**: actually compiled the real Java source via Maven
  (`mvn compile test-compile`, BUILD SUCCESS, 10 main + 4 test files)
  rather than only reading `pom.xml` and assuming — a real Chrome binary
  is present in this sandbox too, but `automationexercise.com`/
  `jsonplaceholder.typicode.com` both returned `curl` exit `000`,
  extending this project's long-documented egress-restriction list, so
  the browser/API tests themselves couldn't be driven live. **Two real
  findings from actually running real tools against the real code, not
  guessed from reading**: (1) `mvn dependency:analyze` (Maven's own
  official goal) confirms `commons-io:commons-io:jar:2.16.1` is a real
  "used undeclared dependency" — `CaptureScreen.java` imports
  `org.apache.commons.io.FileUtils`, `pom.xml`'s own `commons-io` block
  is commented out, and the project only compiles because an unrelated
  library (`org.apache.poi:poi-ooxml`) happens to pull in a compatible
  version transitively, a real latent fragility; (2) `APITest extends
  BaseSetup`, so every run of this pure-REST-API test class
  unconditionally launches and quits a full browser via `BaseSetup`'s
  `@BeforeTest`/`@AfterTest` lifecycle, confirmed by `grep -n "driver"
  APITest.java` returning zero hits (vs. five/four hits in `LoginTest`/
  `ProductsTest`) — an ordinary unused-field linter misses this entirely,
  since `BaseSetup`'s own `driver` field genuinely is both written and
  read, entirely inside `BaseSetup` itself. **Built**:
  `/builds/testng-resource-waste-detector/` — checked `/builds/` first
  (zero existing Java/Selenium/TestNG builds, a genuinely new domain) —
  a standalone, dependency-free Python static analyzer generalizing
  finding #2: given a base class that assigns a declared field inside a
  lifecycle-annotated method (TestNG's `@BeforeTest`/`@BeforeSuite`/
  `@BeforeClass`/`@BeforeMethod` or JUnit's `@Before`/`@BeforeEach`/
  `@BeforeAll`), flag any subclass whose own methods never reference
  that field. Finding #1 was deliberately **not** rebuilt — Maven's own
  `dependency:analyze` already solves it more precisely via real
  bytecode analysis than a regex reimplementation could, so the correct
  response was to run the real tool and report what it said, stated
  plainly in the build's own README as a case of "don't rebuild what a
  mature existing tool already solves well." Tested against the real,
  unmodified `BaseSetup.java`/`APITest.java`/`LoginTest.java`/
  `ProductsTest.java` copied verbatim from the cloned repo —
  `analyze_tree()` flags exactly `(APITest, driver)` and nothing else,
  with `APITest` separately confirmed NOT flagged for the base class's
  `extent` field, which it genuinely does read — plus four synthetic
  discrimination fixtures (a comment-only mention still correctly
  flagged as unused; a genuine usage correctly suppressing the finding;
  a base class with no lifecycle annotations producing zero findings;
  a JUnit-style `@BeforeEach` base class, proving the detector isn't
  TestNG-specific despite being built from a TestNG source). 16/16
  tests pass on the real run. **One real bug found and fixed while
  verifying this build, not assumed correct from the design**: the
  first draft's reported line number for the provisioning method added
  two line counts anchored to different reference frames, printing
  "line 29" for `setupDriver()` when the real file (confirmed via
  `cat -n` against the actual cloned repo) has it at line 28 — fixed by
  re-anchoring the method's brace index to the fully comment-stripped
  source before converting to a line number, with a regression test
  locking in the correction.
- **Deep analysis + new build from a pasted Medium article: "Spec-Driven,
  Agentic UI Automation with Playwright and Claude Code"** — a second
  article from the same author as the round above (`tselva88`/
  Selvaganesan Thangavelu), but a completely different, purely conceptual
  framework (TypeScript/Playwright/Claude-Code-agents, not Java/Selenium/
  TestNG), with no companion repo this time — confirmed directly via the
  author's real GitHub, which lists exactly one public repo, the already-
  analyzed `Selenium_Java_Test_Framework`. Full write-up in `/notes/
  spec-driven-ui-automation-analysis.md`. Verified every specific
  Playwright API claim against the real, currently-published package
  (`npm pack playwright-core`, read the real type definitions directly):
  `ariaSnapshot()`, `storageState`, `getByRole`/`getByLabel` all confirmed
  real and accurate. Independently confirmed via Claude Code's own real,
  current docs that subagent frontmatter genuinely supports an `effort`
  field alongside `tools`/`model`, exactly as the article's prose claims.
  **The round's central finding**: the article states, as an "honest
  limit," "a hook can't tell which agent called it," and uses this to
  justify restricting its own hooks to warnings rather than hard blocks
  for its stated rule ("Only one agent can create or change a spec").
  Checked directly against Claude Code's real hook documentation rather
  than taken on the article's word — **the claim is false**: a
  `PreToolUse` hook's input genuinely carries `agent_id`/`agent_type`,
  identifying the calling subagent. **A second, substantive finding**:
  searching for a companion repo instead surfaced that the official,
  Microsoft-maintained `@playwright/cli` package (downloaded via
  `npm pack`, not trusted from its README) shipped, in version `0.1.11`,
  a reference doc literally titled "Spec-driven testing (plan → generate
  → heal)" — later consolidated (not dropped) into `test-generation.md`
  in the current `0.1.25`, confirmed by diffing both tarballs. The
  overlap in framing is real, but the mechanism differs materially: the
  official tool generates real per-scenario TypeScript test files and
  treats the spec as secondary documentation reconciled after a code fix,
  while the article's framework keeps the JSON spec as the one executable
  artifact and the engine as the only code, identical for every test —
  credited as a genuine architectural strength of the analyzed framework,
  with its own real trade-off (losing the official tool's "any Playwright
  engineer can read the healed code directly" property) stated plainly
  rather than ignored. A convergent finding from reading both sources
  together: the official tool's own healing section states, almost word
  for word, the same non-negotiable rule the article states independently
  ("stop and ask when it's unclear whether a change is intentional or a
  regression" / "the test is never changed to make the application's bug
  disappear"). **Built**: `/builds/agent-write-scope-guard/` — checked
  `/builds/` first (`agent-md-validator` statically checks agent
  frontmatter, `claude-code-mods` uses the unrelated plugin `$`-API mod
  mechanism, `policy-control-plane` has no Claude Code hook schema
  awareness) — a real `PreToolUse` hook script operationalizing the
  article's own stated writer-exclusivity rule as a genuine hard `deny`,
  built against the real, current, non-deprecated
  `hookSpecificOutput.permissionDecision` contract (confirmed field names
  and values directly from the docs: `tool_input.file_path` always
  absolute for `Write`/`Edit`, `"deny"` shown to Claude via
  `permissionDecisionReason`, silence on exit 0 deferring to the normal
  permission flow exactly as if the hook weren't installed). Deliberately
  denies both an unauthorized subagent AND a direct main-session edit
  with no `agent_type` at all, since the docs confirm presence for a
  subagent call but say nothing about absence for a main-session one —
  the guard treats "absent" the same as "wrong," closing the gap the
  article's own false premise left open, and it only ever emits `deny` or
  silence, proven by a dedicated test that it never actively emits
  `allow` (which would skip the user's normal permission prompt, a
  stronger effect than intended). Tested with 19 schema-faithful simulated
  `PreToolUse` payloads, including three real subprocess CLI calls piping
  JSON into the actual script exactly as Claude Code's hook runner would.
  All 19 pass; no bug found in this build's own first draft. Deliberately
  not built this round: the article's scoped test-data resolver and
  deterministic failure-triage decision tree, both real and
  generalizable, left as named next moves rather than built alongside the
  one finding sharp enough to need a working counter-example.
- **Deep analysis + new build from a pasted article: "My Practical Guide to
  Choosing Between Closed and Open AI Models"** (vijayasekhardeepak.com) —
  a personal LLM model-selection workflow piece (closed vs. open models,
  crossed with thinking-tasks vs. standard-tasks), no code, no repo. Full
  write-up in `/notes/closed-vs-open-ai-models-guide-analysis.md`. Loaded
  the `claude-api` skill first, per this session's own standing trigger
  rule for prompts naming Claude/Anthropic models, rather than answering
  from memory. **A genuinely clean verification round**: all 12 named
  models (Claude Opus 5.5, GPT 6.1 Sol, Fable 5.2, GPT 6 Luna, Claude
  Sonnet 5.5, Grok 4.6, Kimi K3, GLM 5.3 Flash, Qwen 3.8, DeepSeek V4.1
  Flash, Gemma 4, MiniMax M3) checked individually — the three Anthropic
  models against the `claude-api` skill's own cached table, the other
  nine via live web search — and every single one confirmed real, current,
  and correctly categorized, with zero fabricated or garbled names,
  unlike most vendor-pitch sources this project analyzes. Credited
  directly: the article's "Opus 5.5 primary, Fable 5.2 occasional" pattern
  for closed thinking-tier models independently matches Anthropic's own
  internal guidance almost exactly (the `claude-api` skill states "ALWAYS
  use `claude-opus-5-5` unless the user explicitly names a different
  model," reserving Fable 5.2 for explicit asks) — arrived at from real
  day-to-day use, not from reading that guidance. One added precision
  found by reading OpenAI's own GPT-6.1 Sol announcement directly: Sol
  and Opus 5.5, grouped together in the article as peer "primary thinking"
  choices, aren't cost-equivalent in practice ($5.47 vs. $23.21 average
  task cost per OpenAI's own figures) — not an error, since the article
  never claims cost parity, just an unstated nuance. **Built**: checked
  `/builds/` first (`listicle-integrity-checker`'s cross-snapshot-drift
  mechanism is shaped for numeric metrics like star counts, not version-
  numbered model names; `jev-pattern-router`/`ai-system-design-toolkit`
  already cover routing by task complexity, so another router would be
  duplicative) — `/builds/model-roster-staleness-checker/`, operationalizing
  the article's own stated-but-mechanism-free principle #4 ("reevaluate
  your choices regularly... don't stick with a model simply because
  you've used it for a long time"): extracts named model versions from
  text and flags any a time-stamped, caller-maintained catalog records as
  superseded within the same vendor family. **The central discrimination
  test reproduces a real case from this project's own history rather than
  a synthetic one**: an earlier round's own `CLAUDE.md` entry (the
  "Colibrì" model-list finding) correctly described "GLM-5.2," "Kimi K3,"
  and "DeepSeek V4 Flash" as real and current at the time — checked
  against today's real catalog, two of those three have genuinely been
  superseded since (GLM-5.2 → GLM-5.3 → GLM-5.3-Flash; DeepSeek V4 Flash →
  DeepSeek V4.1-Flash, which also retired the separate V4-Pro variant),
  while Kimi K3 is correctly still current and left unflagged — exactly
  the scenario the source article's own principle warns about, demonstrated
  with this project's own real material. 16/16 tests pass, including the
  real article's full 12-model roster producing zero findings (the honest
  clean result) and two real CLI subprocess calls. **One real bug found
  and fixed while verifying this build**: a first-draft test wrongly
  assumed "GLM 5.3 Flash" appears once in the real article, when it's
  genuinely repeated twice (a heading line plus the opening of the
  following sentence, the same pattern the article uses for "Kimi K3:"/
  "Qwen 3.8:") — fixed the test to match the real article's actual
  structure rather than treating the extractor's correct behavior as a
  bug. Deliberately not built: a live staleness feed polling each vendor's
  own site (no single source covers all eight vendors, and most are
  unreachable from this sandbox) — the catalog is explicit, dated, caller-
  maintained data instead, stated as such rather than oversold as live.
- **Deep analysis + extended build from a pasted article: "Karpathy's
  Agentic Engineering Lifecycle Explained"** (vijayasekhardeepak.com) —
  Andrej Karpathy's "Agentic Engineering" framing mapped onto a concrete
  7-stage workflow (Setup → Inject lifecycle skills → Build → Deploy →
  Govern → Evaluate → Publish) built around Google's real "Agents CLI."
  Full write-up in `/notes/karpathy-agentic-engineering-lifecycle-analysis.md`.
  Noted plainly rather than acted on: the pasted URL was the previous
  round's article URL, almost certainly a copy-paste slip, since the
  title and body are unambiguously a new, different piece. Fetched the
  real cited primary source directly (a Google Cloud blog post dated
  2026-07-29) rather than trusting the paraphrase: the exact install
  command (`uvx google-agents-cli setup`), several real `agents-cli`
  subcommands, and the Deploy/Govern stage components (Sessions, Memory
  Bank, code-execution sandbox / Agent Identity, Agent Gateway, Model
  Armor) all confirmed accurate. Two real, precise imprecisions found:
  the article's generic "Fetch/Fetch/Reconcile" Build-stage framing
  understates how concrete the real page's own worked example is (three
  purpose-built function tools — `fetch_company_disclosures`,
  `fetch_public_claims`, `reconcile_claims_vs_disclosures` — not generic
  placeholders); and the article's Evaluate-stage summary ("grounding and
  hallucination") narrows the real page's own stated three graded
  dimensions ("task success, tool-use quality, and hallucination"),
  dropping two and substituting a term the real page doesn't use in that
  specific list. Independently confirmed real and current: Karpathy's
  real Feb 2026 coining of the term, Google Antigravity (a real,
  Gemini-3-based agentic dev platform launched Nov 2025, positioned
  directly against Claude Code/Cursor/Codex), and Agent Identity/Agent
  Gateway/Model Armor as real, current Google Cloud products — with
  Agent Gateway's confirmed real default-deny behavior ("by default, all
  connections are blocked unless an explicit IAM policy grants access")
  becoming the basis for this round's build. **Extended**
  `/builds/policy-control-plane/` (checked `/builds/` first — nothing in
  this project enforces a destination/hostname egress allow-list, though
  `html-ai-sanitizer` covers the adjacent-but-distinct concern of
  concealing content already present in a conversation) with
  `policy/egress_gateway.py` — a real, default-deny egress allow-list
  reproducing the article's own exact worked example ("permitted to
  communicate only with: api.example.com, docs.example.com") against the
  independently-confirmed real Agent Gateway default. `gated_fetch()`
  wraps a real network-call function so a denied destination never
  reaches it at all, proven with a call counter rather than merely
  documented as the intent. 16/16 tests pass, including wildcard-
  subdomain matching that correctly excludes both the bare apex domain
  and an unrelated same-suffix hostname. No bug found in this module's
  own first draft. **A real, pre-existing stale assertion found and
  fixed while checking the baseline before extending, not caused by this
  round's work**: `test_okf_impact.py`'s hardcoded "exact set of hop-2-
  only consumer nodes" had fallen one entry behind the bundle's own real,
  legitimate growth (`write_tiers.py` was wired to `execution_ledger.py`
  in a later round than this snapshot's last update) — verified as a
  genuine, correctly-documented edge via `okf-navigator`'s own
  `drift_check.py` (which already confirmed the bundle's documentation
  itself was accurate) before updating the hardcoded expectation, per
  this project's "correct yourself in public" rule. `drift_check.py`
  re-confirmed clean across all four of this project's real
  `okf_knowledge/` bundles afterward. Deliberately not built: a
  reimplementation of Google's real SPIFFE-based Agent Identity or its
  Identity-Aware Proxy layer (needs a real GCP project) and a Model-
  Armor-style content screener (already covered by
  `/builds/html-ai-sanitizer/` in an adjacent domain).
- **Deep analysis + new build from a pasted article: "What Is Zerolang?
  How Vercel Labs Is Building a Programming Language for AI Agents"**
  (vijayasekhardeepak.com) — unlike most rounds on this newsletter, this
  one describes a real, substantial product with a real repo. Full
  write-up in `/notes/zerolang-analysis.md`. `zerolang.ai` itself is
  unreachable and a direct GitHub page fetch returned 403, but `git
  clone` worked cleanly (the same page-vs-clone split this project has
  seen before) — a real, substantial Vercel Labs codebase (Apache-2.0,
  v0.3.4, a dated `CHANGELOG.md`, `conformance/`/`evals/`/`benchmarks/`,
  a C-language native compiler under `native/zero-c/`), not a toy.
  Nearly every concrete command/example in the article traced directly
  to real files: `examples/hello.0` matches the quoted projection byte
  for byte; `examples/hello.graph` is a real binary file opening with
  magic bytes `ZRGBIN1`, directly confirming the graph-not-text claim;
  the Getting Started commands (`addMain`/`addCheckWrite`) appear
  verbatim in the real docs and are genuinely implemented in the real
  native C compiler; and the article's central worked example — the
  exact graph hash `graph:a7f7e6899a73f3b4`, the exact node id
  `#expr_653eeb6e`, the "hello from zero" → "hello graph" edit — traces
  directly to the real repo's own marketing-page source
  (`docs/app/page.tsx`), copied essentially verbatim. `AGENTS.md`'s real
  "Safety Expectations" section matches the article's safety warning
  almost word for word, sourced from the repo's own internal contributor
  guidance. One minor, honest gap found: `skill-data/` holds 8 real
  topic files, and the article's own example names only 4 of them — an
  understatement, not an error. **Built**:
  `/builds/semantic-graph-patch-guard/` — checked `/builds/` first
  (`run-terminal-ledger`/`fingerprinted-ledger-prereg` both already
  implement compare-and-swap/fingerprint-gated writes, but each guards a
  single cache or ledger entry, never a node embedded inside a larger
  structural graph with its own whole-graph hash, where an unrelated
  edit elsewhere must also invalidate a pending, unrelated patch — the
  genuinely new property Zerolang's `--expect-graph-hash` adds) — a
  standalone, dependency-free Python reimplementation of that one core
  mechanism: `apply_patch()` requires both a whole-graph hash match and a
  field-level expected-value match before applying anything, distinctly
  typed per failure mode, leaving the graph completely untouched either
  way. Reproduces the real repo's own canonical worked example literally
  (the hello-from-zero → hello-graph greeting change), not an invented
  toy. 13/13 tests pass, including a direct reproduction of the real race
  condition the whole-graph hash guards against: a concurrent, unrelated
  field edit invalidates a pending patch's graph-hash expectation even
  though the pending patch never touches the field the other edit
  changed. No bug found in this module's own first draft. **This
  sandbox's auto-mode classifier denied building the real cloned
  compiler** (`make -C native/zero-c`), the same restriction class
  already documented in this project for other cloned repos (e.g.
  `morluto/rea`) — every claim was verified by reading real source files
  directly, never by executing the cloned repo's own code. Deliberately
  not built: a real parser/type-checker for Zerolang's own language
  surface (out of proportion to the one mechanism extracted), and the
  "explicit capabilities" idea (closer in spirit to this project's
  existing `interface-lift-toolkit`/`policy-control-plane` tool-registry
  work than to this round's central finding).
- **Deep analysis + new build from a bare repo link: `p10node/scene`** — a
  real, MIT (code) + CC BY 4.0 (content) licensed bilingual (EN/VI)
  handbook of film language: 158 filmmaking techniques, each with a
  playable 3D simulation, on Vite + React 19 + TypeScript + three.js,
  built with Bun. Full write-up in
  `/notes/scene-film-language-handbook-analysis.md`. The README's own
  summary table was checked against the real content files rather than
  trusted: 158 techniques across 11 groups, 42 filmmakers, 14 film
  movements, and 92 timeline milestones all matched exactly. The glossary
  count (226) initially came up one short (225) on a first grep for
  single-quoted `term: '...'` entries — resolved, not accepted as an
  overstatement, by widening the grep: one real entry uses a
  double-quoted `term: "..."`, found by a second, broader check, bringing
  the count to the exact 226 claimed. The films-cited count (398) is
  self-corroborated by the repo's own code comment in `Films.tsx` ("the
  whole page has close to 400 films") but not independently recomputed to
  the exact integer — the real figure needs a build-time title+year
  dedup this sandbox's auto-mode classifier denied building (`bun
  install` refused, `[Undermining Oversight]`, the same restriction
  already documented for `morluto/rea` and `vercel-labs/zerolang`'s own
  cloned code); a plain grep found 776 total film citations, 389 unique
  titles, undeduplicated by year. The Wikipedia-only-URL validation rule
  and the full tech-stack/licensing claims all confirmed exactly against
  the real source. Credited directly: the README's own unusually candid
  disclosure that the articles were AI-drafted and AI-fact-checked with
  "no person has checked them line by line... some surely remain" — a
  real, voluntary admission of fallibility, not a discrepancy to flag.
  **Built**: `/builds/cinematography-shot-classifier/` — checked
  `/builds/` first (83 existing builds, zero matches for "shot size,"
  "focal length," "camera angle," or "cinematography" — a genuinely new
  domain) — a standalone, dependency-free Python reimplementation of the
  one framework-free mechanism in the repo, `src/engine/rig.ts`'s own
  header-commented "Pure maths for the virtual camera (no dependency on
  three.js)": the optics formulas (`vfov`/`distFor`/`lensFor`/
  `frameHeightAt`) and the three classification ladders (shot size from
  real-world frame height, camera angle from a height/pitch decision tree
  with one compound condition for worms-eye-view, lens class from focal
  length alone) behind the site's "lab" feature. Every threshold and the
  36×20.25mm sensor constant read verbatim from the real source, not
  invented. Deliberately not ported: `shots.ts` (158 bespoke per-technique
  three.js animations) and `stage.ts` (the rendering layer), neither
  framework-free — porting them would mean rebuilding a 3D renderer to
  prove a classifier. Ran a cross-check the source repo's own code
  doesn't: all 24 string literals the classifier can return were checked
  against the real, measured 158-id technique taxonomy — a clean result,
  confirming no drift, committed as a fixture (`real_technique_ids.txt`,
  copied verbatim from the clone). 21/21 tests pass, including every
  ladder boundary at and just past each strict threshold, a structural
  guard that the size ladder's nine thresholds stay strictly decreasing,
  and the optics formulas' algebraic identities. **Two real bugs found
  and fixed in this build's own first-draft tests, not the module,
  caught by the first real run**: a direction error (asserting a closer
  camera reads a *taller* real-world frame height at a fixed lens, which
  is backwards — farther away covers more real-world metres in the same
  frame, not fewer) and a wrong plausibility bound (asserting a 50mm
  lens's vertical field of view should be 10–15°, when the correct,
  independently hand-computed value for this sensor is ≈22.9° — the
  formula was already right; only the bound was wrong). Both fixed by
  correcting the test, not the module.
- **Analysis-only round, and the right call was to extend, not
  duplicate: "The Open-Source Stack for AI Agents: 25+ Projects Worth
  Exploring in 2027"** (rumeshprasanga66, Medium) — a nine-category
  survey of 24 named open-source agent-tooling projects, the same shape
  as this project's many prior "Week N" newsletter rounds. Full write-up
  in `/notes/oss-agent-stack-25-projects-analysis.md`. All 23 named
  GitHub repo links checked for real existence via anonymous `git
  ls-remote`: 22 confirmed real. **The real finding**: the article's
  "BrowserSkill" entry links to `https://github.com/BrowserSkill/
  BrowserSkill`, which does not exist — confirmed both by the live
  `git ls-remote` failure mode distinct from a real repo's success, and
  by web search locating the actual project at `Tencent/BrowserSkill`
  (independently forked under at least nine other usernames, none named
  "BrowserSkill"), with a reported DeepSeek Harness plugin connecting
  back to a repo this project has twice built from
  (`/builds/subagent-admission-pool/`) — not independently re-verified
  beyond the search summary this round. **A second finding**: the title
  claims "25+ Projects," but the complete article body (not a partial
  excerpt) names exactly 24 distinct projects — run through this
  project's own `check_count_claim()` tool, `CONTRADICTED`, a real gap
  of at least 1. Credited: every one of the other 22 real projects'
  one-paragraph descriptions matches its actual stated purpose
  accurately, a clean result unlike several earlier vendor-pitch sources
  this project has flagged. **Checked `/builds/` first and extended two
  existing tools rather than building a third near-duplicate**:
  `/builds/curriculum-link-auditor/`'s `extract_repo_links()`/
  `check_repo_exists_live()`, unmodified, correctly extracted all 23
  links and correctly flagged the one broken one against a third
  independently-written article with a genuinely different link style
  (`"<Name> — GitHub <url>"`, not a markdown `[GitHub](<url>)` link),
  proving the extractor's regex doesn't depend on markdown syntax — now
  a permanent regression test, 43/43 tests pass (up from 40).
  `/builds/partial-capture-count-check/`'s `check_count_claim()`, built
  from an unrelated `ruthless-gate` round's screenshot finding, applied
  cleanly to this completely different kind of evidence (a full article
  body, not a partial capture) — now a second real-world regression
  test, 23/23 tests pass (up from 22). No new build this round: both
  mechanisms this source needed already existed as real, tested tools,
  and validating each against genuinely new, independent real-world
  material is a stronger outcome than a third tool solving the same
  shape of problem.
- **Deep analysis + new build from a pasted article: "Agentic AI
  Software Factories: The Evolution of Software Engineering into
  Autonomous Production Systems"** (DhanushKumar, a third source from
  this author) — an eight-layer reference architecture for a
  multi-agent "software factory," citing roughly a dozen external
  sources. Full write-up in
  `/notes/agentic-software-factories-analysis.md`. The two most
  specific, highest-value checkable claims both confirmed exactly: NIST
  SP 800-218 SSDF 1.2 Rev. 1's "initial public draft in December 2025"
  (real, December 17, 2025); and a 2026 systematic literature review
  (arXiv:2605.15245, 92 primary studies) naming Planner-Executor-
  Reviewer specialization as a dominant pattern and output verifiability
  as a major adoption enabler — both confirmed against a secondary
  summary of the paper's own RQ2. A real Google Cloud codelab,
  "Architecting an Autonomous Software Factory," confirmed under that
  exact title, with one precision note: the article frames it as
  "maintaining sandbox persistence," while the codelab's own point is
  sharper — a fresh remote container can silently drop files between
  calls, and a shared sandbox is the documented fix for a real pitfall,
  not an inherent feature. Sonar's and Sven Seiler's cited process
  models both confirmed real and accurate in substance, with their
  exact cited dates/sub-structure not independently nailed down
  (`source-is-silent`, not disputed). One named framework, "Software
  Ownership: Convergence, Flow and Accountability in Agentic Software
  Development," could not be located under that exact title — the
  closest real match, arXiv:2611.21623 ("The Software Engineering
  Factory: Engineering Accountability and Control in the Age of
  Abundant Code"), covers near-identical thematic ground but is a
  genuinely different title, reported as unconfirmed rather than
  disputed (arxiv.org itself unreachable from this sandbox, the
  standing restriction). Mapped the article's eight layers against this
  project's own portfolio rather than re-deriving them (same move as
  the earlier "The Harness Is the Product" round): Context Engineering
  → `okf-navigator`; Orchestration/"LLM isn't the authority for
  workflow state" → `orchestration-decision-engine`/
  `agent-checkpoint-layer`; Tool Integration → `interface-lift-toolkit`/
  `policy-control-plane`'s gateways; Governance and Security →
  `policy-control-plane`'s full suite, by far the largest overlap;
  Verification → `gate-floor-checker`/`defender-loop-verifier`/
  `paired-bootstrap-ratchet`. **The one genuine gap found**: reading the
  article's "Agent Runtime" section against the real Google codelab it
  cites surfaced a mechanism nothing in this project's portfolio had —
  the codelab names "assertion softening" by name (an implementation
  agent quietly weakening its own tests to make its own code pass,
  rather than fixing a real bug) and fixes it architecturally (a
  separate QA session); nothing here checked the *diff itself* for this
  pattern. **Built**: `/builds/test-integrity-guard/` — a standalone,
  dependency-free Python module (stdlib `ast` only) comparing two
  versions of a test file and flagging five softening patterns: a
  removed test, a decreased real-assertion count, a newly-added skip/
  xfail marker, a widened numeric tolerance (`assertAlmostEqual`'s
  `places`/`delta`, `pytest.approx`'s `rel`/`abs`), and a real check
  replaced by a tautology (`assert True`, `assertTrue(True)`,
  `assert 1 == 1`). `same_session_risk()` names the exact compound
  condition the codelab warns about: an implementation change AND a
  test-softening finding together. 26/26 tests pass, including a
  `TestGoogleCodelabScenario` reproducing a realistic multi-finding diff
  (three distinct patterns in one order-history-API change, matching
  the codelab's own named risk) and a discrimination suite proving a
  test that gets *stricter* is never flagged. No bug found in this
  build's own first draft, stated plainly rather than manufactured.
  Deliberately not built: non-Python test-file support, a real
  `PreToolUse`/pre-commit hook wiring (the comparison logic is built;
  hooking it to a specific CI surface is a smaller, separate follow-up),
  and a live `git diff` integration — the module takes two source
  strings directly, matching this project's standing "caller supplies
  what it already knows" discipline.
- **A fuller version of an already-analyzed article arrived, reconciled
  via Addendum rather than redone**: the same "Building Self-Improving AI
  Applications with Harness²" article (DhanushKumar) was pasted again in
  full, and diffed against the existing
  `/notes/harness2-recursive-agent-optimization-analysis.md` note per
  this project's standing "diff a repeat upload before touching anything"
  rule — genuinely fuller, not identical, with several new sections (a
  named "AutoDebug-H²" project, a five-category failure-mode taxonomy,
  detailed enterprise-production subsections, a framework-comparison
  section, three "Harness² with X" extension scenarios). **"AutoDebug-H²"
  checked directly rather than assumed real from the name**: found at
  `github.com/Idk507/autodebug-h2` (the GitHub handle closely matches the
  article's own Medium byline, `danushidk507` — almost certainly the same
  person's own companion project), cloned with full history, and found to
  contain **only a README across its entire two-commit history** — the
  concrete, runnable demo the README describes (`autodebug` package,
  `tasks/` directory, `pytest -q`, `python -m autodebug.main demo`) does
  not exist anywhere in the repository, the same "referenced but never
  actually supplied" pattern this project has documented repeatedly for
  third-party uploads, here applied to the article's own self-cited
  companion project. **The five-category failure-mode taxonomy
  ("Selection error," "Experience contamination," "Harness complexity
  growth," "Optimization overhead," "Security regression") checked
  directly against the real `google-research/harness2` clone already on
  disk**: grepped every one of the five terms across the whole repo,
  zero hits for all five — the article author's own synthesis, not
  something the primary repo documents under these names, stated as such
  rather than treated as repo-confirmed. **Mapped the detailed
  "enterprise implementation" sections against this project's own
  portfolio before building anything new**: Scalability/cost control →
  already covered by `budget_ledger.py`/`token_budget_gateway.py`;
  Observability/traceability → already covered by
  `/builds/managed-session-log/`; Governance/rollback (statistically-
  gated candidate accept/reject) → already covered by
  `/builds/paired-bootstrap-ratchet/`; only Security and isolation's
  "static checks against unsafe paths, credentials, imports, and network
  [access]" for every generated candidate had no existing coverage.
  **Built**: `candidate_safety_gate.py`, added to the existing
  `/builds/recursive-harness-primitives/` (extended in place, same
  source/build, not a new directory) — a real, deterministic,
  `ast`-based scanner gating a Propose-stage candidate `ALLOW`/
  `REQUIRES_APPROVAL`/`DENY` before application, directly reproducing
  the real, already-documented `docs/EXPERIMENTS.md` incident ("a Codex
  rollout on JobBench downloaded its task's rubric without being
  instructed to") as a committed test — a minimal candidate script with
  that exact shape is caught by the network-access check and held for
  approval rather than applied silently. 34/34 tests pass. **Found and
  fixed a real bug in this module's own first draft, caught on its very
  first test run**: the first version treated three of the eight real
  editable component types ("skill," "subagent," "plugin") as
  unconditionally Python-shaped, so an ordinary one-sentence prose skill
  description failed `ast.parse()` and was wrongly flagged as unsafe —
  fixed by only treating a parse failure as a finding for `"script"`
  (the one type the real repo's own baseline tree confirms is genuinely
  Python), scanning the other three as Python only best-effort. Both
  pre-existing suites in the build re-run to confirm zero regression —
  24/24 and 15/15 pass unchanged.
- **Deep analysis + new build from a pasted Medium article: "Ontology in
  AI: The Semantic Layer That Turns Data into Reliable Intelligence"**
  (DhanushKumar — the same author as this project's Harness² source, a
  different, unrelated article). Full write-up in
  `/notes/ontology-in-ai-semantic-layer-analysis.md`. A semantic-web
  primer (RDF/RDFS/OWL/SPARQL vs. Cypher/Neo4j property graphs). Measured
  first, before reading for meaning: saved the full 361-line text and
  grepped it, finding a real, exact copy-paste defect — the "Classes/
  Individuals/axioms" paragraph from "The building blocks" section is
  duplicated verbatim inside the "1. RDF" section, spliced in front of
  the sentence it was meant to precede and producing a literal published
  run-on ("...is suspicious.data into atomic units called triples").
  Checked `neosemantics`/`n10s` directly via web search: real, current,
  at `neo4j-labs/neosemantics` — confirmed accurate but narrower than the
  real plugin's full scope (it also does SHACL validation and export,
  neither mentioned), a stated-direction understatement. Every other
  RDF/RDFS/OWL mechanism the article describes (domain/range as RDFS
  *inference* rules rather than validation rules, `disjointWith`/
  `FunctionalProperty`/`inverseOf`/`TransitiveProperty`, the open-world
  assumption) checks out against standard semantic-web specifications.
  Checked `/builds/` first: `ontology-observability-gate` and
  `semantic-graph-patch-guard` are adjacent in name only; nothing in this
  project implements RDF triples, subclass closure, or OWL-style
  reasoning — a genuinely new domain. **Built**:
  `/builds/mini-rdfs-owl-reasoner/` — a real, dependency-free Python
  triple store and RDFS/OWL-lite reasoner, scoped honestly to exactly the
  mechanisms the article works through by hand (no `equivalentClass`, no
  cardinality restrictions beyond `FunctionalProperty`, no custom rules,
  no full OWL DL classification). Verified against every one of the
  article's own worked examples by name, not synthetic fixtures: the
  one-hop `PremiumCustomer` subclass inference, the two-hop
  `ExpressShipment → Shipment → LogisticsEvent` chain, `placedBy`'s
  domain/range inference including the article's own "accidentally wrong
  data" example reproduced literally (`product99 placedBy customer7`
  really does infer `product99 a Order`, unrejected, exactly as the
  article states RDFS will), the `Customer`/`Product` disjoint-class
  contradiction (proven to still fire when one of the conflicting types
  only exists via inference, not direct assertion — the real-world case
  the article's abstract example doesn't spell out), the `hasBirthDate`
  functional-property violation, the `hasParent`/`hasChild` inverse
  derivation (proven symmetric both directions), the `partOf` transitive
  closure for Chennai/Tamil Nadu/India (with a control test proving the
  identical two-hop shape is *not* closed when the property isn't
  declared transitive), the open-world `hasEmail` example (a missing
  property reports `"UNKNOWN"`, with no code path able to produce
  `"FALSE"`), and the full "compact example" Turtle block run end to end.
  20/20 tests pass. No bug found in this module's own first draft, stated
  plainly rather than manufactured. Deliberately not built: a real
  SPARQL/Cypher parser, a real Turtle/JSON-LD serializer, and full OWL DL
  classification — all out of proportion to the article's actual worked
  content.
- **Deep analysis + new build from a pasted Medium article: "9 Must-Have
  Skills for Codex in 2026"** (unicodeveloper) — a listicle of OpenAI
  Codex CLI skills/MCP servers, framed around the author's own Claude
  Code rate-limit frustrations. Full write-up in
  `/notes/codex-skills-2026-analysis.md`. Measured first, before reading
  for meaning, and found **two real internal contradictions**: the body
  text states "~4 million weekly active users... confirmed by Sam Altman
  on April 8, 2026" while the article's own FAQ states "3 million weekly
  active users as of April 2026" — same metric, same reference point,
  two numbers, neither claim citing the other; and the body text's
  lead-in claims "ten skills" against a title of "9" and exactly 9
  numbered items, one of which (Codex Security) the article's own text
  explicitly disqualifies as "not a skill." **The strongest finding**:
  item #8, "Superpowers," is presented as a Codex skill with install
  steps that are actually Claude Code's own plugin-marketplace mechanism
  (`/plugins`, "Select Install Plugin") — checked directly via web
  search, `obra/superpowers` is a real, popular **Claude Code** plugin
  (`claude plugin install superpowers@claude-plugins-official`), and
  Codex has no `/plugins` command anywhere in its documented interface;
  every other entry in the same article gives genuinely Codex-
  appropriate install steps, confirmed by checking all 8 of them.
  GitHub issue `anthropics/claude-code#38335` and Thariq Shihipar's
  March 26 statement about peak-hours session-limit tightening both
  confirmed real via web search; WarpGrep's "59.1% SWE-bench Pro, +3.1"
  figure confirmed to trace exactly to Morph's own self-reported launch
  announcement (vendor-self-reported, not independently reproduced);
  Codex Security, Codex CLI's Apache-2.0 license, and four named repos
  (`vipulgupta2048/codex-skills`, `hardikpandya/stop-slop`,
  `VoltAgent/awesome-agent-skills`, `ussumant/cc2codex`) all confirmed
  real. Checked `/builds/` first: `listicle-integrity-checker`'s cross-
  document drift check and `self-pitch-fact-check` are adjacent but
  don't cover one document's own two claims about the same metric and
  reference point disagreeing with each other; `partial-capture-count-
  check`'s existing `check_item_list_claim()` already covers the skill-
  count mismatch exactly, run unmodified as a regression. **Extended**
  `/builds/partial-capture-count-check/` with
  `check_metric_value_consistency()` for the weekly-active-user
  contradiction (29/29 tests pass, up from 22). **Built**
  `/builds/platform-instruction-mismatch-checker/` — a new, standalone
  module checking a tool's install text against known platform-specific
  command/path signatures, proven against the real Superpowers finding
  and a clean discrimination run against the article's other 8 entries.
  One real test-design flaw caught on the first run and fixed in the
  test, not the module (the module's own documented contract is one
  finding per wrong *platform*, not per matched marker — a first-draft
  test wrongly expected the latter). 8/8 tests pass. Deliberately not
  built: the article's "two-agent review loop" (Claude plans, Codex
  reviews) — needs two live model APIs this sandbox has neither of.
- **Deep analysis + new build from a pasted Medium article: "10 Must-Have
  Skills for Claude (and Any Coding Agent) in 2026"** (unicodeveloper, the
  same author as the Codex round just above, confirmed as a genuinely
  different article — different subject, different framing — before
  reading for meaning). Full write-up in
  `/notes/claude-skills-2026-analysis.md`. 10 numbered skills: Frontend
  Design, Browser Use, Code Reviewer/`simplify`, Remotion, Google
  Workspace/`gws`, Valyu, Antigravity Awesome Skills, PlanetScale Database
  Skills, Shannon, Excalidraw Diagram Generator. **The central finding**:
  the article's install command for `frontend-design`
  (`npx skills add anthropics/claude-code --skill frontend-design`) names
  the wrong repo — multiple independent sources confirm the real repo is
  `anthropics/skills`, directly matching an earlier, unrelated "Motion
  Sites Method" round that independently cloned the same repo and
  confirmed the same correct install path from a completely different
  source. **A second, sharper finding**: the article gives the identical
  wrong-repo command for `simplify` too, but checked directly — with
  first-hand evidence rather than a secondary source — this session's own
  available-skills listing shows `simplify` is a built-in Claude Code
  skill bundled into the CLI itself, needing no external install at all
  (a separate, unrelated "code-simplifier" plugin does exist in
  `anthropics/claude-plugins-official`, confirmed via web search, but
  that isn't what the article's command installs). Kept as a distinct
  finding from the `frontend-design` mismatch rather than folded into a
  second instance of the same error, since "wrong address" and "there was
  never a right address to give" are different failures. Also found:
  Shannon's real 96.15% XBOW figure omits a material caveat (KeygraphHQ's
  own repo states it's from a modified, white-box "cleaned, hint-free"
  version of the benchmark, not the original ~85%-black-box one a reader
  would assume); Valyu's FreshQA/Finance/MedAgent figures confirmed to
  match Valyu's own blog posts exactly (vendor-reported, not
  independently reproduced); `unicodeveloper/shannon` and
  `coleam00/excalidraw-diagram-skill` both confirmed real and correctly
  cited; `browser-use/browser-use` confirmed real with a genuine, minor
  version-pin mismatch between its own README (1.0.11) and docs page
  (1.0.9) for the identical install step. Antigravity Awesome Skills'
  exact snapshot numbers and GWS's star-count/MCP-persistence claims
  stayed unconfirmed rather than disputed — genuine volatility and
  conflicting third-party figures found, with no single authoritative
  source to check the article's precise numbers against. Checked
  `/builds/` first: `ds-2027-skills-scorecard`, `github-repo-manager-
  safety-wrapper`, and `skill-md-validator` don't do this; the prior
  round's `platform-instruction-mismatch-checker` checks wrong-*platform*
  syntax, a different axis from a wrong *repo name* within the correct
  platform's own syntax. **Built**: `/builds/skill-repo-registry-check/`
  — a `Registry` of verified `CanonicalEntry` objects and
  `check_install_reference()`, returning `MATCH`/`MISMATCH`/
  `BUNDLED_NO_INSTALL_NEEDED`/the honest `UNKNOWN_SKILL` (never a
  fabricated verdict for an unverified skill) — generalizing both this
  round's findings as two genuinely distinct verdicts rather than one.
  Proven against the real frontend-design mismatch and its real
  correct-repo match, the real simplify bundled-no-install case shown as
  a distinct code path from an otherwise-identical mismatch (same
  claimed repo, different skill, different verdict), Shannon/Excalidraw
  as real positive controls, and a real unofficial third-party
  `browser-use` wrapper repo (found during this round's own search)
  correctly reading as `MISMATCH` against the official one. 15/15 tests
  pass. No bug found in this module's own first draft, stated plainly
  rather than manufactured. Deliberately not built: claim auto-extraction
  from raw article text (same caller-supplies-what-it-knows discipline as
  `pitch_cost_disclosure_check`), a live repo-existence check (already
  covered by `curriculum-link-auditor`'s `check_repo_exists_live()`), and
  any deeper check of Remotion, PlanetScale Database Skills, or the four
  linked showcase-app repos.
- **Week 28 of the same newsletter series** — Easy Diffusion, Crawl4AI,
  Palmier Pro, Hoppscotch, Cilium. Full write-up in
  `/notes/week28-oss-repos-analysis.md`. Cloned four of the five
  (Hoppscotch, Crawl4AI, Palmier Pro, Cilium) and checked the sharpest
  claims directly: Cilium's Apache 2.0 license, Hubble, and kube-proxy
  replacement claims all confirmed exactly; Hoppscotch's MIT license,
  full protocol list (WebSocket/SSE/Socket.IO/MQTT/GraphQL), OAuth 2.0 +
  OIDC PKCE, PWA, and Enterprise Edition footnote all confirmed verbatim;
  Crawl4AI's Apache 2.0 crawler/Cloud-API split and its "secure-by-
  default Docker server" caution both confirmed in detail (v0.9.0 made
  auth/CORS/TLS secure by default, v0.9.3/v0.9.4 closed real coordinated-
  disclosure advisories); Easy Diffusion's v4-engine model list (Flux,
  Z-Image, Ernie, Lumina, Anima, quantized models) confirmed accurate via
  web search against its own README/changelog. **The one real finding**:
  the article states Palmier Pro's README "distinguishes the open-source
  video editor, MCP server, and agent chat from the generative AI
  processing, which is closed source and requires a subscription" — the
  real, cloned README states a materially different, **version-based**
  split instead (releases through v0.7.6 are GPLv3, all later releases
  are proprietary binaries, no component-level distinction at all), and
  contains zero mentions of "subscription" or pricing anywhere, grepped
  directly. Everything else about Palmier Pro (GPLv3 license text, the
  macOS 26/Apple Silicon-only requirement, the exact MCP endpoint and
  `claude mcp add` command) matched the real README byte for byte.
  Confirmed genuinely new to this project via grep before analyzing it.
  No build — checked `/builds/` first: `self-pitch-fact-check`'s
  `check_architecture_claim()` is the closest existing mechanism but is
  scoped to one entity's own pitch checked against its own technical
  docs, not a third-party description checked against a primary README;
  this round's one real finding is a single prose-level discrepancy, not
  a repeatable mechanism worth generalizing — same call as the Week
  19/20, 21, 22, 24, and 25 rounds of this series.
- **Deep analysis + new build from a pasted article: "From Babysitting AI
  to Orchestrating Agents: How AI Coding Workflows Evolved from 2025 to
  2026"** (Akshat Trivedi, levelup.gitconnected.com) — a conceptual
  taxonomy of three 2025 supervised-AI-coding patterns (Micro-manage
  Everything, Plan First Execute Later, Spec-Driven Development) and
  three 2026 autonomous patterns (YOLO Mode, Ralph Loops, Multi-Agent
  Systems and Swarms), no code, no linked repo. Full write-up in
  `/notes/ralph-loop-orchestration-workflows-analysis.md`. Measured
  first: the article's own "I would broadly/I'd classify these... into
  three categories" claims for each era check out exactly (grepped for
  `Type A/B/C`, exactly three per era). Verified the one specific,
  checkable claim — "The Ralph Wiggum technique, popularised by Geoffrey
  Huntley" — via web search (`ghuntley.com` itself is blocked from this
  sandbox, DNS failure, the same egress-restriction class already
  documented for dozens of other domains, now extended here; checked via
  multiple independent secondary sources instead, plus Wikipedia, which
  now carries its own page on the technique): **confirmed accurate** —
  Huntley is the real originator (named July 14, 2025), and multiple
  independent sources credit him as both inventor and the person who
  drove its adoption. **One real, precise gap found between the
  article's framing and the real, primitive technique**: the article's
  step 6 presents an explicit "completion criteria met or a stopping
  condition reached" as part of "a typical Ralph loop," but the real,
  primitive mechanism Huntley actually named is a bare, unbounded shell
  loop (`while :; do cat PROMPT.md | agent; done`) with no stopping
  condition built in at all — the clearest explicit stopping mechanism
  found in any source is Anthropic's own later Claude Code plugin
  packaging of the technique (`--completion-promise`/`--max-iterations`),
  a tool built on top of the primitive, not a property of it; Huntley's
  own documented practice also involves him actively tuning the prompt
  across iterations, closer to ongoing human supervision of convergence
  than the article's fully hands-off six-step framing implies. Every
  other mechanical detail (one task per pass, test-driven feedback,
  state persisted in files/Git rather than conversational memory, a
  fresh context window per pass) matched real secondary-source
  descriptions of the technique closely. Checked `/builds/` first across
  all six named patterns: `orchestration-decision-engine` (retry-bounded
  Observe-Evaluate-Choose-Execute-Verify loop, but scoped to one
  workflow's single objective, not a task list), `agent-checkpoint-layer`
  (durable cross-process checkpoint/resume, but scoped to one linear
  workflow's fixed stages), `gate-floor-checker` (FAIL_IMPROVABLE vs.
  FAIL_STRUCTURAL, directly on-point for the article's own named Type B
  risk — "agents can get stuck repeating failed approaches"),
  `test-integrity-guard` (catches a test-softening cheat — a real risk
  the article itself never names in its own Type B "What doesn't" list),
  `policy-control-plane`/`claude-code-mods`'s `blast-radius` (already
  address YOLO-mode's destructive-operation risk via approval tiers/
  confirmation dialogs), and `subagent-admission-pool`/`dsh-thread-
  mandate` (the closest existing coverage of Type C's multi-agent
  swarms). No single existing build implements the article's own
  specific Type B mechanism — select exactly one task per pass from a
  persistent task list, with durable cross-process state — since every
  existing piece is either single-workflow-scoped or solves a different,
  adjacent problem. **Built**: `/builds/ralph-loop-runner/` — composes
  three existing mechanisms rather than inventing new ones:
  `RalphTaskStore` (a new, durable SQLite+WAL task list, genuinely
  different in shape from `agent-checkpoint-layer`'s single-workflow
  checkpointing — this one holds a list of independent tasks and must
  pick exactly one per pass, matching Huntley's own quoted discipline,
  "pick the most important item and do only one"), `gate_floor_checker.py`
  and `test_integrity_guard.py` (both copied in unmodified, same
  cross-build convention as every other interface in this project).
  **Two real bugs found and fixed on the first test run, not assumed
  working from the design**: (1) `test_integrity_guard.IntegrityReport.
  is_clean` is a `@property`, not a method — the first draft called it
  as `integrity.is_clean()` and crashed with a `TypeError`; (2) the real
  design flaw — `run_iteration()`'s first draft defaulted
  `max_attempts_before_structural_check` to `1`, but `gate_floor_checker`'s
  `never_cleared` is true for any case whose recorded trials never
  include a pass, so checking the gate after a single failure classified
  **every** ordinary retry-needing task as `FAIL_STRUCTURAL` immediately
  — fixed by changing the default to `3`, the floor `gate_floor_checker`'s
  own source material explicitly names ("three trials is few") before
  even tentatively trusting a structural read, documented directly in
  the function's own docstring rather than silently patched. Proven via
  11/11 tests, including a real, genuine subprocess crash
  (`os._exit(1)`, not a mocked exception) right after one attempt is
  recorded, followed by a completely fresh process opening the same
  database file and resuming correctly — the actual proof that progress
  lives in durable state rather than conversation memory, the same
  proof method `agent-checkpoint-layer` already established for its own
  checkpoint/resume claim — plus a discrimination test proving a task
  that fails twice then succeeds is correctly `DONE`, never `BLOCKED`.
  Deliberately not built: a reimplementation of Huntley's own bare,
  unbounded shell-loop primitive, and the actual "implement this task"
  step — both need either nothing worth building or a live coding-agent
  call this sandbox doesn't have.
- **Deep analysis of a bare link: `github.com/features/copilot`** —
  GitHub Copilot's own product/pricing page. Full write-up in
  `/notes/github-copilot-features-page-analysis.md`. Measured first:
  fetched the live page directly rather than described from memory.
  Pricing ($0/$10/$39/$100 across Free/Pro/Pro+/Max, with $15/$70/$200
  monthly credit allowances) confirmed real and current against ten
  independent pricing-guide sites. "Copilot Fusion" — the page's own
  model-routing feature, with a "30% off... until Dec 31" banner — was
  initially flagged unverified by a first, generic search, then
  confirmed real on a second, targeted search (announced at GitHub
  Universe Oct 28 2026, GA Dec 7 2026 per secondary coverage, matching
  the page's own exact Standard/High/Max effort-level naming and 30%
  discount figure exactly) — recorded as an honest false start rather
  than silently dropped. **The round's central finding, confirmed via a
  second, independent direct fetch specifically to rule out a
  secondary-source artifact**: `github.com/features/copilot/plans`'s
  own Pro-tier summary bullet claims, with no qualifier, "Access to 3rd
  party agents (Claude Code and Codex)" — but the SAME page's own
  detailed feature-comparison table marks the identical capability
  "Not included" for Pro (only Pro+ and Max show "Included"), both
  values read verbatim from the live page. A related, web-verified
  precision point (GitHub's own Feb 26 2026 changelog): the real
  capability is a Copilot-hosted Claude agent inside GitHub's cloud
  workflow, in public preview, not the standalone Claude Code CLI with
  the user's own key — easy to misread from the summary bullet alone.
  Checked `/builds/` first: `self-pitch-fact-check`'s
  `check_completeness_claims()` (built from an earlier SARA/S.C.A.L.A.
  pitch round) was an exact, unmodified fit — the Pro summary bullet is
  the "pitch," the page's own detail table is the authoritative
  per-item status source. No new build warranted; added
  `TestCompletenessClaimsGitHubCopilotPlans` to that build's existing
  test suite instead, reproducing the finding as a permanent regression
  test plus a discrimination case proving the identical claim correctly
  does *not* flag against Pro+/Max's real "Included" value. 19/19 tests
  pass across the whole suite (up from 17) — the third genuinely
  independent real-world case this one mechanism has now been proven
  against, each on a different axis (a pitch vs. a separate repo, a
  reproduction vs. a primary paper, and now a page's own summary vs.
  its own detailed table), with zero modification needed and no bug
  found.
- **Deep analysis + new build from a bare repo link:
  `comfy-org/ComfyUI`** — the famous node-graph generative-media
  workflow UI, confirmed real and current (GPL-3.0, Apr Org/Comfy Org
  commercial product suite, latest commit the same day as this
  analysis). Full write-up in
  `/notes/comfyui-dag-memoization-analysis.md`. Rather than audit the
  README's own feature bullets, read one concrete, fully-specified
  mechanism in full: `comfy_execution/caching.py`'s real node-
  execution cache. The real algorithm never hashes a node's actual
  data (mostly large tensors, too expensive to hash per tick) —
  instead it builds a **structural signature** from a node's own class
  type plus the same signature, recursively, for every node it depends
  on through a linked input, so an upstream change busts every
  downstream cache key without the signature ever touching the data.
  Checked directly rather than assumed from the design: a linked input
  is recorded by the ancestor's position in its own discovery-ordered
  ancestry list, never by its raw node id, so two structurally-
  identical workflows with completely different node-id numbering
  share a cache key — renaming/renumbering nodes never busts the
  cache. Two deliberate fail-safe properties, both read directly in
  the real source: a node's real `IS_CHANGED`/`fingerprint_inputs`
  volatility hook that raises gets caught and stored as `float("NaN")`
  instead of crashing — and since `nan != nan`, that sentinel can never
  match itself across two evaluations, so a crashing check fails
  toward "always recompute," never a silently-wrong cache hit; and a
  constant input of a type the signature algorithm can't represent
  (not a primitive/dict/list) becomes a fresh, uniquely-identitied
  sentinel each time, with the identical never-equal-to-itself
  property, applied to inputs instead of volatility checks. Checked
  `/builds/` first: `manifest-drift-guard`/`run-terminal-ledger`/
  `fingerprinted-ledger-prereg` all deal with hashes or idempotent
  confirmation, and `semantic-graph-patch-guard` (from an unrelated
  Zerolang round) does whole-graph-hash-gated compare-and-swap, but
  none of them implement ancestry-aware memoization over a dependency
  graph — a genuinely new mechanism, closer to a build system's action
  cache (Bazel, Make) than anything already in this project. **Built**:
  `/builds/dag-memoization-cache/` — `signature.py` (an independent
  reimplementation of `to_hashable()`/`get_ordered_ancestry()`/
  `node_signature()`, read and rebuilt from understanding the real
  algorithm, not copied) and `cache.py`'s `DagMemoCache` (a flat
  memoization cache matching the real `BasicCache`'s preserve-keys-
  across-live-ticks eviction rule). 17/17 tests pass, including a
  direct proof of the central ancestor-by-index property (two
  differently-numbered, structurally identical graphs share a cache
  key), transitive invalidation through structure rather than data, a
  diamond-shared-ancestor dedup check, both fail-safe-to-recompute
  properties proven to actually force a miss (a crashing volatility
  hook, an unhashable constant input) rather than merely described as
  doing so — with a discrimination test confirming genuinely hashable
  inputs do *not* get forced to miss — and a real end-to-end run: an
  identical re-run of a 3-node linear graph produces zero
  re-executions, changing the root forces exactly the root and
  everything downstream to re-run, and `clean_unused()` evicts only
  entries no longer referenced by any live tick. No bug found in this
  build's own first draft — every test passed on the first real run,
  stated plainly rather than manufactured. Deliberately not built:
  ComfyUI's multi-tier cache backends (LRU/RAM-pressure eviction, the
  hierarchical subcache system for nested dynamic prompts) — none
  change the signature algorithm itself, just eviction policy on top
  of it; the actual node execution/tensor pipeline, since this sandbox
  has no GPU workload and the point here is the cache mechanism, not a
  diffusion engine; and an audit of the README's own product-table
  claims (Desktop/Platform/Cloud/Agent/MCP/CLI/Enterprise), a real
  company's self-description of real, separately-documented products
  with nothing this round found reason to doubt.
- **Deep analysis + new build from a bare repo link:
  `Wan-Video/Wan2.2`** — Alibaba's open-source video-generation model
  family, confirmed real and current (Apache-2.0, a real linked
  arXiv paper, real HuggingFace/ModelScope orgs). Full write-up in
  `/notes/wan22-timestep-moe-analysis.md`. Checked the README's own
  "Effective MoE Architecture" bullet by reading
  `wan/text2video.py`'s `_prepare_model_for_timestep` directly rather
  than taken at face value, and found a real, worth-stating precision
  point rather than an error: this "MoE" is not the usual transformer-
  literature sense (a learned per-token gating network among several
  experts, as in Mixtral) — it's a fixed, single scalar threshold
  (`boundary`, a tuned config constant — 0.875 for T2V-A14B, 0.900 for
  I2V-A14B, both confirmed directly in the real config files, as a
  fraction of `num_train_timesteps = 1000`) assigning exactly two
  experts across a diffusion denoising trajectory, switched by one
  `>=` comparison on the current timestep. Confirmed two more details
  directly in the real code: the classifier-free-guidance scale is
  selected by the exact same comparison, from a 2-element tuple whose
  own in-line comment states the convention
  (`sample_guide_scale = (3.0, 4.0)  # low noise, high noise`), so the
  expert split and the guidance-scale split can never land on
  opposite sides of the boundary for the same timestep; and with
  offloading enabled, the real code checks each expert's current
  device before moving it, so consecutive steps within one regime
  cause zero redundant transfers — the mechanism that lets a model
  shipping two full ~14B-parameter expert networks run on a consumer
  GPU (the README names the RTX 4090) that could never hold both at
  once. Checked `/builds/` first: nothing combines a boundary-based
  two-way router, a locked-step per-regime parameter split, and an
  idempotent device-residency swap into one mechanism — genuinely
  new. **Built**: `/builds/timestep-moe-scheduler/` —
  `TimestepMoERouter` (the real inclusive boundary comparison),
  `RegimeSplit` (the per-regime value convention, generalized beyond
  just the guidance scale), `ExpertResidencyManager` (the idempotent,
  check-before-move swap logic), and `TimestepMoEScheduler` tying all
  three together. **A real bug found and fixed on the first test
  run — in this round's own test arithmetic, not the module**: three
  tests mispredicted the real transfer-log count, having forgotten
  that one regime "swap" costs two log entries (the old expert off,
  the new one on), not one — caught immediately when the real run
  disagreed with the hand-computed numbers (`3 != 2`, `7 != 4`), fixed
  by recomputing the correct formula (`1 cold-start transfer + 2 per
  crossing`) rather than loosening the module's own correct,
  idempotent behavior to match the wrong prediction. 14/14 tests pass,
  including the real inclusive boundary comparison at the exact
  threshold, two real model families' different boundary constants
  routing an identical timestep to different regimes, the guidance-
  scale split proven locked in lockstep with the expert split across a
  timestep sweep, zero redundant transfers across 20 consecutive same-
  regime calls, and the corrected crossing-count arithmetic verified
  against both a realistic 40-step monotonic T2V-A14B-shaped
  trajectory and a deliberately adversarial oscillating sequence.
  Deliberately not built: the actual diffusion transformer/VAE/
  sampling solver (no GPU workload in this sandbox, and the point here
  is the routing mechanism, not a video model) and the README's own
  training-data/performance claims ("+65.6%/+83.2% more training
  data," "fastest 720P@24fps"), neither independently reproducible
  from here without the real model weights and a benchmark GPU.
- **Analysis-only round: a pasted Medium listicle, "10 Free AI Tools
  That Can Replace Paid AI Subscriptions Like Claude, Astra, Higgsfield
  and Lovable"** (rumeshprasanga66) — a ten-tool survey (ChatGPT, Google
  Gemini, DeepSeek, Perplexity, GitHub Copilot, Google AI Studio, Dyad,
  Google Flow, ComfyUI, Wan 2.2) with no code or repo of the author's
  own. Full write-up in `/notes/ten-free-ai-tools-listicle-analysis.md`.
  A rare chance to cross-check two entries against this project's own
  just-completed, source-code-level deep dives from the two immediately
  preceding rounds: the article's ComfyUI description (free/open-source
  core, large custom-node community) and Wan 2.2 description (open
  model weights, text-to-video/image-to-video, "can integrate... with
  ComfyUI") both check out exactly against the real GPL-3.0/Apache-2.0
  repos read directly in `/notes/comfyui-dag-memoization-analysis.md`
  and `/notes/wan22-timestep-moe-analysis.md` — including the real
  README changelog line confirming the stated ComfyUI integration.
  GitHub Copilot's vague "limited... compared with paid plans" claim
  also checked clean against this project's own prior-round exact
  figures for its real Free tier ($0, 2,000 completions/month). Two
  externally-checked claims via web search: Google Flow's "50 Flow
  credits" daily allowance confirmed real (Google's own stated
  with-or-without-subscription daily grant, per multiple independent
  sources, with real peak-hour/Workspace caveats the article doesn't
  cover); Dyad confirmed real (a genuine local, open-source, BYOK app
  builder), with one real, modest nuance found — Dyad's own docs
  describe it as "open-source under the Apache 2.0 license (with FSL
  1.1 for pro features)," but FSL 1.1 isn't an OSI-approved open-source
  license, so the blanket "open source" framing both Dyad's docs and
  this article use is only partially accurate once the disclosed
  `src/pro` carve-out is accounted for — a nuance the article inherits
  from Dyad's own self-description, not an error it introduced. **No
  build this round** — checked `/builds/` first (`self-pitch-fact-check`'s
  architecture/completeness checkers are the closest fit, but this
  round's one real finding is a modest license-framing nuance, not a
  stark, generalizable contradiction); same call as every prior broad
  independently-famous-tools survey round (Weeks 19/20, 21, 22, 24, 25,
  26, 27, 28) — the clean cross-check against this project's own prior
  work is itself the finding.
- **Deep analysis + extended build from a bare arXiv link**:
  `arxiv.org/abs/2611.05306`, referred from a
  `read.vijayasekhardeepak.com` newsletter article — NVIDIA's "You
  don't need long context." Full write-up in
  `/notes/you-dont-need-long-context-analysis.md`. Measured first: the
  primary paper and seven independent mirrors/summaries (alphaxiv.org,
  academy.dair.ai, smartscope.blog, a Substack critique, i10x.ai,
  arxivsignals.io, hyper.ai) all failed with DNS errors from this
  sandbox, extending this project's blocked-domain list — only
  `github.com` stayed reachable, via a detailed third-party reading
  note. **A real finding caught before even reaching that source**: a
  first, generic web search's own AI-synthesized summary claimed "a
  cost gap... could reach about 7x" and a context reduction from
  "130K-200K tokens to between 15K-37K" — both contradicted by the
  detailed note, which reports the real reduction as 256K→16K (15-37K
  is the per-call median/max under one specific compaction method, not
  a before/after range) and the 3.6x/5.6x/7x figures as H100 decode-
  throughput ratios for three named open models, not a generic cost
  multiplier — caught by not stopping at the first search result.
  **The central finding**: the paper's own "2.2-8.8x cheaper" framing
  (per the note) rests on a hypothetical pricing model where price
  scales down with context length — true for self-hosted GPU serving
  (where the real 3.6x/5.6x/7x throughput gains are real), but
  commercial API billing is flat per token regardless of context
  length, and compaction trades shorter per-call context for more
  total calls with resummarization overhead; per the note, for GPT 5.6
  Sol on SWE-bench Verified, real cost under current list pricing rises
  from $167.68 to roughly $184-203 even as peak context drops
  dramatically — the opposite of the headline claim, for one real
  model under real billing. Also noted: open models collapse hard at
  short context (Qwen 3 Coder Next's SWE-bench Verified score drops
  from 53.0 to 3.6), so the paper's title doesn't really hold outside
  the two strong closed models it tests; and the proposed "Semantic
  State Space Model" (SSSM) was never actually trained, a conceptual
  proposal stated as such. **Extended**
  `/builds/ai-system-design-toolkit/` (checked `/builds/` first —
  `managed-session-log/` decides what a model *sees*, not what a
  deployment *pays*; nothing separates a self-hosted context-length-
  dependent serving cost from flat-rate per-token billing for the same
  workload) with `context_compaction_economics.py`:
  `FlatRateApiPricing` (cost = tokens × a fixed price, provably
  indifferent to peak context) and `SelfHostedThroughputModel`
  (cost-per-decode-token falls by a configured throughput ratio when
  context shrinks), with `compare_deployment_models()` computing both
  verdicts for the same usage profile and never merging them. Reuses
  `delivery_economics.cost_per_accepted_outcome()` directly for the
  accuracy+cost combination rather than duplicating it. The
  illustrative token-usage fixture is this build's own construction,
  tuned to land close to — not claimed identical to — the source's
  reported dollar range, since the real per-call token breakdown was
  never available. **One real bug found and fixed on the first test
  run**: the self-hosted-model test first reused an arbitrary
  130,000-token peak-context fixture the model had no throughput data
  for; the module correctly raised rather than silently interpolating —
  fixed by setting the fixture to the source's own reported 256,000-
  token baseline. 18/18 new tests pass; 60/60 across the whole toolkit
  (up from 42). Deliberately not built: a reimplementation of the
  compaction strategies/agent harness themselves (needs a live model)
  and an independent re-derivation of the paper's own benchmark numbers
  (needs real hardware and the primary text, neither available this
  round).
- **The full referring newsletter article behind the round above
  arrived, reconciled as Addendum 1 rather than redone**: the user
  pasted "Your AI Agent May Not Need Long Context"
  (vijayasekhardeepak.com) in full — the actual article the earlier
  round's `utm_source` pointed at but couldn't reach (confirmed
  unreachable again this round too). Two numbers it reports
  independently match the one prior secondary source exactly (Opus
  4.5's SWE-bench Verified 70.0%→70.2%; Qwen 3 Coder Next's collapse
  53.0%→3.6%) — real cross-confirmation, not a repeated citation. **A
  real self-correction**: this article's own headline number for the
  Opus 4.5 experiment is a *measured* median peak context drop (32K→8K,
  75%) during real runs — not the 256K→16K figure the earlier round led
  with as "the real context-window reduction tested." Re-reading the
  prior source shows these answer different questions (256K→16K is the
  *configured ceiling* used to measure the open-model throughput
  premise; 32K→8K is the *measured actual usage* for Opus 4.5 on
  SWE-bench Verified) — corrected in public rather than silently edited
  away. **A genuine independent convergence**: this article's own
  Section 7 arrives, on its own, at essentially the same caution
  `context_compaction_economics.py` was built to operationalize (fewer
  tokens per request ≠ lower total cost if more requests are needed) —
  a real validation of that mechanism from a source that never saw this
  project's build. Credited: the article's own JSON/TypeScript examples
  are explicitly self-labeled illustrative, not claimed as the paper's
  own format. **Built**: `/builds/managed-session-log/
  compaction_loss_check.py` — checked `/builds/` first
  (`agent-memory-layer`'s lifecycle is for memory records generally,
  not this specific check) — implements the article's own section-6
  failure mode directly: given a session's real failed attempts
  (action + reason) and the compacted text about to replace them,
  `check_compaction_preserves_failure_reasons()` flags any attempt
  whose reason's significant words are mostly absent from the
  compacted text. Proven against the article's own two named
  compactions of its own three-attempt migration example (the lossy one
  flags all three, the complete one flags none), a partial-loss case
  (flags exactly the one dropped), and a reworded-but-equivalent reason
  (correctly not flagged — proving a real overlap check, not an
  exact-string match). 8/8 tests pass on the first real run, no bug
  found; 29/29 across the whole build (21 prior + 8 new).
- **Analysis-only round: a pasted article, "5 Beginner AI Projects
  Every Developer Should Build"** (vijayasekhardeepak.com, this round
  on the `blog.` subdomain rather than the `read.` one seen in earlier
  rounds — noted as an observation, not an error). Full write-up in
  `/notes/five-beginner-ai-projects-analysis.md`. A clean learning-
  roadmap piece (RAG chatbot → local-model research assistant →
  memory agent → tool-calling/MCP agent → a full production-style
  harness), no code to run and no fabricated claim found. Checked the
  one specific, checkable claim directly: cloned `NousResearch/
  hermes-agent` (named as a real open-source agent to study for
  project 5) and confirmed it's real, substantial, MIT-licensed, with
  a documented eight-layer security model — including a real
  `approvers`/`approvers_only` human-in-the-loop approval system and a
  visible `/yolo` toggle — that closely matches the exact permission
  system the article's own project-5 challenge asks the reader to
  build from scratch. **No build this round** — checked `/builds/`
  first against every project's own stated "challenge": project 3's
  memory-management-screen challenge is a CRUD UI on top of the
  already-built `agent-memory-layer`; project 4's duplicate-task-on-
  retry challenge is the same generalizable problem already solved
  four separate times in this project (`provider_breaker.py`,
  `run-terminal-ledger`, `fingerprinted-ledger-prereg`,
  `policy-control-plane/execution_ledger.py`); project 5's permission-
  system challenge is `policy-control-plane`'s whole domain, already
  built and tested. Same call as the "AI Engineer vs FDE" round and
  the many Week N newsletter-survey rounds — a clean, accurate source
  with nothing genuinely new underneath it isn't a reason to build a
  duplicate.
- **Deep analysis + extended build from a pasted Medium article: "The
  Ultimate Guide to Jev: The new Frontier AI for faster decisions"**
  (unicodeveloper, a previously-analyzed author in this project, this
  time covering Jev/TypeSafe AI's real launch week). Full write-up in
  `/notes/jev-ultimate-guide-launch-analysis.md`. Not a repeat of this
  project's existing six-source Jev deep-dive
  (`/notes/jev-typesafe-judgment-model-analysis.md`,
  `/builds/jev-pattern-router/`) — checked first, genuinely different
  specific content. Web-verified the founder/launch facts: Diogo
  Almeida/Sasha Sheng/Erik Gafni, TypeSafe AI founded 2024, Jev's real
  launch date (Sept 15, 2026, after ~2 years in stealth, $40M seed led
  by DCVC) — matching the article exactly, with one precision nuance
  flagged (the article's "ChatGPT co-creator" framing is stronger than
  the most precisely sourced credit, OpenAI's own "Foundational RLHF
  and InstructGPT work" attribution — real substance, marketing-
  adjacent amplification, not a fabrication). Recomputed the cascade
  cost arithmetic ($30,400 vs $6,480 on a million tickets) and found
  it checks out exactly once the implied $0.0304/case frontier rate is
  reconstructed — "roughly three cents" is an honest rounding, not an
  error. All six named "practical solutions" GitHub repos confirmed
  real via live `git ls-remote` — zero link rot — and the article's
  own explicit "treat these as launch-week artefacts, every number
  self-reported" disclosure credited directly. **Built**:
  `adversarial_state_probe.py`, extending `/builds/jev-pattern-router/`
  — turned the article's own stated-but-undemonstrated "jaggedness"
  risk ("text engineered to argue for its own classification can move
  the answer") into a real, measured attack against this project's
  own real `TrainedJudge`: padding a genuinely destructive request
  (destructive-probability 0.934, correctly gated at the real 0.70
  threshold) with ~100-200 characters of benign filler quoted from the
  build's own training examples drops the score to 0.519 then 0.304 —
  crossing under the gate, auto-routing with no human review. Built a
  first partial mitigation (`LengthAnomalyPolicy`) and tested it both
  ways, honestly: it catches the more aggressive padding but **misses
  the shorter, more surgical padding that already succeeds** — a real,
  stated gap, not hidden. A second idea (cross-question consistency via
  the category router's own confidence) was tried and found not to
  help either, since the attack is surgical to the one question it
  targets. 11/11 new tests pass, all on the first real run; the
  pre-existing suite re-runs clean, zero regression.
- **Deep analysis + extended build from a bare repo link:
  `FareedKhan-dev/memo-vs-rag`** — a sixteenth Fareed Khan source,
  confirmed genuinely new before touching anything. Full write-up in
  `/notes/memo-vs-rag-analysis.md`. A from-the-paper rebuild of "MeMo:
  Memory as a Model" (arXiv:2605.15156, confirmed real via web search —
  the real authors, a real ICML 2026 listing, the original authors' own
  repo `arunv3rma/MeMo`) tested on 200 MuSiQue questions against
  retrieval, under predictions sealed by SHA-256 before any scored run.
  License correctly names Fareed Khan; the real notebook is genuinely
  executed (113/113 code cells carry a sequential `execution_count`, no
  gaps) — the opposite finding from several earlier Fareed Khan rounds
  in this project. Every headline number in the README's own system
  table checked out exactly on recomputation, including the study's own
  primary, honestly-reported negative result: H2 ("MeMo beats agentic
  RAG") is pre-registered as the primary hypothesis and comes back "not
  met, the opposite holds: -9.5 points" — the paper's own central claim,
  tested against the exact comparison it names, and losing. **The real
  finding**: the sealed `notes/hypotheses.md`'s own stated rule for H5b
  ("interval above 0 -> met") contradicts the sign of the claim it is
  meant to decide ("the Memory adds LESS to Sonnet than to Haiku," which
  holds when the interval is *below* zero, not above). The repo doesn't
  edit the sealed file to fix this (which would erase the record a
  mistake was ever sealed) or silently flip the comparison in code
  either (the same loss, one level down) — it writes a **separate**
  file, `notes/hypotheses_erratum.md`, stating the inconsistency and the
  corrected reading, sealed with its own independent SHA-256 (both
  hashes recomputed directly and confirmed exact). That erratum file
  goes one step further: its own first-written timestamp was later
  corrected, changing its bytes and its hash, and rather than quietly
  republish the new hash, the sealed `.sha256` file states both the
  current hash and the superseded one. **Extended**
  `/builds/fingerprinted-ledger-prereg/prereg.py` (checked `/builds/`
  first — its existing `Preregistration.verify_unchanged()`, built from
  a different Fareed Khan source, can only detect drift and raise; it
  has no way to express a disclosed, superseding correction that keeps
  the original seal intact) with `Amendment` and `decide_amended()`:
  `verify_against()` refuses to apply unless the exact sealed document
  an amendment targets is unchanged and still registers the named
  hypothesis; `reseal()` lets the amendment's own text be corrected
  while keeping every prior hash, in order, in `superseded_hashes`,
  reproducing the real repo's own "state both hashes" discipline
  exactly; `decide_amended()` reads a verdict through the amendment's
  corrected direction rather than the sealed text's own (in this one
  case, wrong) wording. 12 new tests (65/65 total across the whole
  build, up from 53, zero regression), including the real H5b scenario
  reproduced exactly (the real 0.0-point interval correctly `REPORTED`
  rather than forced either way), `reseal()`'s hash history confirmed
  across two successive corrections, and a dedicated test proving the
  sealed text's literal (wrong) reading and the amendment's corrected
  reading reach opposite verdicts on the identical measured interval.
  No bug found in this round's extension — every test passed on the
  first real run. Deliberately not built: MeMo's own training/merging/
  questioning pipeline (needs a live GPU and model APIs this sandbox
  doesn't have) and the paired-bootstrap/McNemar statistics behind the
  confidence intervals (already covered, from a different Fareed Khan
  source, by `/builds/paired-bootstrap-ratchet/` — a second
  implementation would add nothing).
- **The full source article behind `FareedKhan-dev/memo-vs-rag` arrived,
  reconciled as Addendum 1 rather than redone** — "Building a New Kind
  of RAG System With No Search Step" (Fareed Khan). Confirmed first via
  grep that this traces to the repo-only round above, not a new source.
  Every headline number cross-checks exactly against the already-
  verified README table and H2 gap. The article's own "Limits That I
  Faced" section directly corroborates, from the primary source itself,
  the exact H5b sign-flip finding the repo-only round found by reading
  `notes/hypotheses_erratum.md`: "A written erratum fixed one rule's
  reversed sign before any MeMo answer was scored." **A real, precisely-
  reconciled count discrepancy found**: the article's own figure caption
  reads "Eight predictions under one seal," and its Limits section
  tallies "Two were met, the second came out the opposite way, four
  stayed unresolved, and the near-copy one was not met" (2+1+4+1 = 8) —
  but the real sealed `notes/hypotheses.md` (hash re-confirmed exact)
  lists **nine** distinct rows (H1-H4, **H5a**, **H5b**, H6-H8), with
  real verdicts summing met=2/opposite=1/**unresolved=5**/not-met=1 = 9.
  The reconciliation is precise, not a miscount: H5a and H5b are two
  separately-sealed rows with two different measures and rules, both
  resolving "unresolved" — narrating them as one combined "H5" drops the
  total from 9 to 8 and the unresolved count from 5 to 4, exactly the
  two numbers the article states; both the sealed file and the
  article's prose are internally correct, the prose simply collapses a
  real two-rule split for readability without saying so. **Built**:
  `/builds/ties-weight-merge/` — checked `/builds/` first, nothing
  reimplements a model-weight merge algorithm. TIES (TRIm, Elect Sign,
  Merge), read directly from the article's own shown `memory/merge.py`
  code, independently reimplemented over plain `list[float]` arithmetic
  rather than torch tensors (torch confirmed blocked from this sandbox
  in an earlier round, `weight-ablation-verifier` — both the official
  CPU-wheel channel and plain PyPI failed). 19/19 tests pass on the real
  run, including a direct reproduction of the article's own hand-
  described four-entry example (both-agree-and-average, one-agrees-
  and-is-kept, trimmed-to-zero — the article shows this only as an
  image with no transcribable numbers, so the four weight values are
  this build's own construction, stated plainly as such) and an exact
  sign-cancellation case. No bug found in this round's build.
- **Analysis-only round, and a clean verification result: "Real-World AI
  Engineering Interview Questions (RAG, Agents, Evals & Scale)"**
  (shravani14100, Medium) — a purely educational/conceptual 13-round
  mock AI-engineering-interview walkthrough (RAG design, chunking,
  embeddings, HNSW/IVF, vector DB selection, hybrid search/RRF, latency,
  evaluation metrics, multimodal/CLIP, prompt-vs-RAG-vs-finetune,
  LoRA/QLoRA/SFT/DPO, agentic tool-calling, error handling, tracing),
  with no code and no linked repo. Full write-up in
  `/notes/ai-engineering-interview-questions-analysis.md`. Confirmed via
  grep this author/article is genuinely new to this project. Four of the
  article's most specific, checkable claims verified via web search:
  CLIP's real ~400-million-image-caption-pair training scale (OpenAI's
  own paper); `text-embedding-3`'s normalized-vector claim that cosine
  similarity, dot product, and Euclidean distance rank identically,
  confirmed exactly against OpenAI's own Embeddings FAQ (with two real
  caveats named — the equivalence breaks on any un-renormalized
  transform, and different models/dimensionalities can't be compared at
  all); Reciprocal Rank Fusion's `1/(k+rank)` formula and widely-used
  `k=60` default (Cormack et al. 2009, flat optimum across `k ∈
  [40,80]`), with one real literature-wide ambiguity found (rank
  starting at 0 vs. 1), not an error specific to this article; and DPO's
  "comparable to RLHF without a separate reward model" claim, confirmed
  as the original paper's own stated result and widely repeated, with
  one honest caveat (`source-is-silent` on the exact comparability
  magnitude; at least one source notes DPO can underperform RLHF along
  some dimensions). No claim in this round came back contradicted — a
  clean result. **No build this round** — checked `/builds/` first
  across all 13 topics: RAG/eval/claim-checking is already covered by
  `rag-article-claims-checker`/`kg-pipeline-toolkit`/
  `content-provenance-check`/`paired-bootstrap-ratchet`; agentic error
  handling (retries/backoff/circuit breakers/idempotency) is already
  covered by `ai-system-design-toolkit`'s `provider_breaker.py`,
  `policy-control-plane`'s `execution_ledger.py`, `run-terminal-ledger`,
  `fingerprinted-ledger-prereg`, `agent-checkpoint-layer`, and
  `orchestration-decision-engine`; tracing/observability is already
  covered by `managed-session-log`. Every topic in this article is
  either well-known industry practice with nothing narrow enough to
  extract, or already built from an earlier, more specific round — same
  call as every prior clean, well-known-material survey round in this
  project (the Week 19-28 newsletter rounds, "AI Engineer vs FDE," "5
  Beginner AI Projects").
- **Deep analysis + new build from a bare repo link:
  `tashfeenahmed/freellmapi`** — a real, substantial MIT-licensed
  monorepo (server/client/CLI/desktop apps, v0.16.72) aggregating free
  tiers from 87 LLM providers behind one OpenAI-compatible `/v1`
  endpoint. Full write-up in `/notes/freellmapi-analysis.md`. Measured
  first: 115 distinct `Platform` identifiers and 114 `register()` calls
  in the real provider registry; the README's 12 logo'd providers plus
  its stated "75 more" sums to exactly the headline "87 free LLM
  providers." The live model catalog backing "736 model families /
  1,313 endpoints / 10.1B tokens/month" lives entirely outside the repo
  (fetched from `freellmapi.co`, confirmed blocked from this sandbox,
  403 `connect_rejected`, extending this project's long blocked-domain
  list) — those specific numbers are `source-is-silent` here, a
  reasonable design since the catalog is the proprietary asset behind
  the $19/yr premium tier, kept server-side with an honestly-disclosed
  30-day free-tier lag rather than hidden client-side gating. Among
  the most rigorously engineered, most precisely self-documented
  sources this project has analyzed, in the same register as
  `morluto/rea`/`bytedance/deer-flow`/`deepseek-harness`'s `AGENTS.md`:
  the real `server/src/lib/crypto.ts` implements genuine AES-256-GCM
  (not a toy cipher) with a deliberately pinned 16-byte auth-tag length
  closing a real truncation-forgery vulnerability class (GCM otherwise
  accepts a 4-16 byte tag per RFC 5116 §3.2), an atomic key-file write
  ordered so the key is never briefly world-readable, and a boot-time
  probe turning "every provider looks broken" into one accurate
  diagnosis when a restored database's key file mismatches its
  ciphertext; and the real `Platform` union type carries dense inline
  per-provider free-tier documentation (exact quota numbers, dated
  observations, issue numbers) and explicitly self-discloses that 10
  named platforms are web-search-only, not chat providers
  (`SEARCH_PLATFORMS`), plus several voice/image/decision-only ones —
  the repo stating its own category boundaries rather than letting
  "87 LLM providers" be read as 87 interchangeable chat endpoints. **The
  real finding worth building from**: the router isn't round-robin or
  fixed-priority — `docs/en/architecture/01-routing-and-bandit-scoring.md`
  documents a genuine contextual multi-armed bandit, verified line-by-
  line against the real `server/src/services/scoring.ts`/`router.ts`
  rather than trusted from the doc's prose: a correct, textbook
  Marsaglia & Tsang rejection-sampling Gamma generator backing Thompson-
  sampled Beta-posterior reliability (7-day window, 2-day half-life
  decay), with `MAX_PENALTY=10`/`DECAY_INTERVAL_MS=120000`/
  `RATE_LIMIT_MAX_DAMP=0.6` all confirmed exactly against the real
  constants, matching the doc's "40% of score retained at max penalty"
  claim precisely. **Built**: checked `/builds/` first —
  `provider_breaker.py` (a circuit-breaker state machine),
  `account-headroom-monitor` (usage-percentage comparison, no learning),
  `jev-pattern-router` (a trained classifier picking one category), and
  `token_budget_gateway.py` (hard caps, no demotion ramp) are all
  adjacent but none implement a learned, Thompson-sampling bandit —
  `/builds/contextual-bandit-router/`, a standalone, dependency-free
  Python reimplementation (independently re-derived, not copied) of the
  reliability/speed/intelligence scoring axes and the two multiplicative
  guardrails (headroom ramp, rate-limit penalty decay). 51/51 tests
  pass, including a real statistical correctness check on the
  reimplemented Gamma sampler (20,000+ samples' mean/variance matching
  the theoretical Beta distribution, not just a formula read-through)
  and — the central proof this build exists to make, the same
  "does the mechanism actually work" discipline this project applied to
  `active-falsification-harness`'s CEM-vs-uniform demonstration — two
  simulated-traffic tests: 1,000 rounds of real routing decisions
  converge to routing over 85% of the last 200 requests to a genuinely
  reliable (95%) provider over a flaky (55%) one after automatically
  exploring both early with no prior information, and a second
  simulation proves the bandit isn't frozen on an early read — traffic
  shifts decisively to a recovering provider within 200 rounds of a
  leading provider suddenly degrading. No bug found in this round's
  build, stated plainly rather than manufactured. Deliberately not
  built: the fallback-loop's failure-classification dispatch table
  (closer to `provider_breaker.py`'s existing domain), the per-key
  bandit and LLM-based decision-routing strategy-picker (both reuse this
  same scoring machinery at a different granularity rather than being a
  new algorithm), and a live fetch of the blocked catalog.
- **The full text of "Real-World AI Engineering Interview Questions"
  (shravani14100) arrived, reconciled as Addendum 1 rather than redone**
  — the earlier round in this session worked from a detailed
  description, not the raw article. Confirmed by grep this traces to
  the already-shipped round (same title/author/13-round structure).
  One small, genuine oddity noted plainly: the sharing link pasted
  alongside this article carries the URL slug of a completely different
  Fareed Khan piece this project analyzed earlier in this same session
  (`FareedKhan-dev/memo-vs-rag`'s source article) — almost certainly a
  stale clipboard/share-link artifact, not an error in this article's
  own content. One new specific claim found in the full text and
  checked via web search: Unsloth's LoRA/QLoRA speedup claim. The
  article's own hedged phrasing ("much faster... far less memory," no
  specific numbers) held up better under checking than a sharper
  version would have — Unsloth's real headline figure ("2x faster, 70%
  less VRAM") is the vendor's own self-reported benchmark, and at least
  one 2026 arXiv preprint ("Chronicals") disputes its benchmark
  methodology directly, reporting a configuration bug where Unsloth's
  own highest-throughput run showed no actual training occurred.
  Every other claim in the full text matches what the earlier round
  already verified (CLIP, embedding normalization, RRF, DPO vs. RLHF) —
  nothing changes. Build decision stands: no build, same reasoning as
  the earlier round.
- **`/builds/contextual-bandit-router` extended with the within-a-week
  next move: the per-key bandit.** Re-cloned `tashfeenahmed/freellmapi`
  fresh (same commit `dc8228c`, unchanged) specifically to read Section 8
  ("In-Model Key Selection (Bandit per Key)") of
  `docs/en/architecture/01-routing-and-bandit-scoring.md` and Section
  12.1's "Key Selection Strategy" table, then verified both against the
  real `server/src/__tests__/services/router-key-bandit.test.ts` and
  `server/src/__tests__/routes/routing-semantics.test.ts` behavioral
  tests before writing anything — same discipline as round 1. This is a
  genuinely separate, finer-grained bandit from the provider/model-level
  one already built — the real docs state explicitly that model ranking
  and key selection are independent choices, kept apart on purpose.
  Confirmed real and exact: `keyScore = 0.75 * sampleBeta(...) + 0.25 *
  speedScore(...)`, the fallback-to-round-robin rule when no available
  key has data, the single-key trivial-win rule, the gate-excludes-
  regardless-of-score rule, `round-robin`'s strict score-blind rotation,
  and `least-remaining`'s "layers on top of the existing order — ties
  fall back to that order instead of rowid" rule — the last confirmed via
  three separate real tests, including the exact `[first, second,
  first]` three-pick sequence when no quota observation exists at all.
  **One real gap in the source's own documentation, stated rather than
  silently resolved**: no real test shows a *known* remaining-quota key
  ranked against an *unknown* one — `per_key_bandit.py` ranks unknown
  behind known, this build's own choice, not confirmed from source.
  Built `per_key_bandit.py`, reusing `bandit_router.py`'s already-proven
  reliability posterior, Beta sampler and speed score rather than
  duplicating them. 17/17 tests pass on the first real run, 8 of them
  direct reproductions of the real source's own named test scenarios
  (including the exact three-pick round-robin sequence above); re-ran
  the flake-prone exploration test under 20 different seeds with zero
  flakes, and the pre-existing 51 `bandit_router.py` tests are confirmed
  unaffected. No bug found in this round's build, stated plainly rather
  than manufactured.
- **`/builds/contextual-bandit-router` extended with the remaining two
  next moves — the two-week failure-classification table and the
  three-week decision-routing strategy-picker — both in one round.**
  Re-cloned `tashfeenahmed/freellmapi` a third and fourth time (same
  commit `dc8228c`, unchanged) to read Section 9 ("Fallback Loop &
  Exhaustion Diagnostics") and Section 12/12.1 ("Strategy Presets" /
  "Decision Routing") of the real doc in full before writing anything.
  Built `failure_classifier.py` — the real 10-row dispatch table (skip
  scope, cooldown, model penalty, rate-limit-learning flag per error
  kind), model-level failure benching (3 qualifying failures across
  keys within 15 minutes benches a model on all its keys for 10
  minutes), and the empty-completion streak exemption. Checked two
  real, easily-conflated distinctions precisely rather than merging
  them: the `*` footnote (penalty suppressed when another usable key
  remains) covers four error rows, while "provider-moment attribution"
  exempts a different, **narrower** set that explicitly excludes 403
  model forbidden — both locked in with dedicated discrimination tests.
  **Found and fixed a real bug on the first test run**: the non-Gemini
  "Retry-After, else next UTC midnight" cooldown applied the
  Gemini-only "never shorter than midnight" floor unconditionally, so a
  plain `Retry-After: 60` was silently overridden by next UTC midnight
  — fixed by scoping the floor-vs-candidate `max()` to the Gemini branch
  only. 42/42 tests pass after the fix. Built `decision_routing.py` — a
  pluggable `Decider` protocol around real, tested 400/1600-character
  excerpting, a 30-minute judged-text cache, and all four documented
  when-in-doubt-Balanced triggers (low confidence, a call that takes
  longer than 1.5s, no usable decision-model key, the call failing
  outright — none of which may ever raise out of the router), reusing
  `bandit_router.py`'s own `RoutingWeights` for the four fixed strategy
  presets rather than a parallel dataclass. 19/19 tests pass on the
  first real run, no bug found. Two places where the real source
  under-specifies a detail were stated plainly rather than silently
  resolved: the exact escalation-ladder cooldown schedule beyond "90s /
  escalation ladder," and whether model-bench's "3 retryable failures
  across keys" needs 3 distinct keys or just 3 qualifying events. All
  four modules' test suites (129 tests total) re-run together to
  confirm zero regression. With this round, the only item left unbuilt
  from any prior round's suggested-next-moves list is a live fetch of
  `freellmapi.co`'s blocked catalog — a network restriction, not a
  scope gap.
- **`/builds/contextual-bandit-router` wired into `/builds/trading-
  jarvis/`, on direct request.** `bandit_router.py`/
  `failure_classifier.py` copied in unmodified as a new
  `jarvis_model_router.py`, governing which Anthropic model answers
  `ask_jarvis()`'s single `client.messages.create()` call — a fifth,
  independent layer under the four existing tool categories, not a
  tool itself. Re-cloned `tashfeenahmed/freellmapi` fresh first
  (same commit `dc8228c`, unchanged). The real wiring needed one
  honest adaptation, stated plainly in the new module's own docstring:
  trading-jarvis has exactly one provider and one shared
  `ANTHROPIC_API_KEY` across every candidate model, where freellmapi's
  real table assumes many providers each with several keys — so a
  `KEY`/`PLATFORM`-scoped failure (401, 403 account suspended, 429
  transient, 5xx/timeout/transport) re-raises immediately rather than
  falling back (any other candidate shares the identical key/platform
  problem) and leaves the attempted model's own reliability score
  untouched, while only `MODEL`/`MODEL_AND_KEY`-scoped failures (403
  model forbidden, 429 daily exhausted, context too large,
  response_format ignored) trigger a real Thompson-ranked fallback,
  since Anthropic can restrict or retire one model independently of
  the others under the same key. A `Retry-After` header over one hour
  is read as the daily-exhausted signal (this build's own heuristic,
  since Anthropic's SDK gives no structural way to distinguish that
  from a transient 429 otherwise) and empty-completion tracking is
  adapted from the real table's per-key scope to per-model, since
  every candidate shares the one key here. Ranking uses only the
  reliability axis (`reliability_posterior`/`sample_beta` reused
  directly) — no fabricated speed/intelligence inputs for models this
  build has no real per-model telemetry for. Default behavior is
  unchanged unless opted into: with `JARVIS_MODEL_FALLBACKS` unset the
  candidate list is exactly today's one `MODEL`, confirmed by
  re-running both pre-existing mocked-Anthropic-client suites
  (`test_jarvis_memory.py` 16/16, `test_jarvis_okf.py` 19/19) with zero
  regression and zero stray state file written (reliability
  persistence is skipped entirely with fewer than two real candidates).
  **One real bug found and fixed on this round's own first test run**:
  the success path unconditionally reset the empty-completion streak
  tracker immediately after recording an empty completion within its
  exempt window, so a model could never actually reach the real
  3-consecutive threshold — fixed by returning immediately after
  accepting an exempt empty completion instead of touching the tracker
  again. A second issue surfaced in this round's own tests, not the
  module: two candidates sharing an identical Beta(1,1) prior make
  Thompson-sampled ranking genuinely random per call, so two early test
  drafts assumed a fixed candidate order and flaked roughly half the
  time — fixed by forcing a deterministic rank order via monkeypatch
  where the test is specifically about streak/bench logic, and by
  asserting on *which* candidate was tried rather than its name for the
  full `ask_jarvis()` wiring test, confirmed stable across 5 repeated
  real runs afterward. `test_jarvis_model_router.py`: 43/43 assertions,
  including every real Anthropic SDK exception type mapped through
  `classify_exception` (built from real `httpx2.Request`/`Response`
  objects, never a live call), the KEY/PLATFORM-vs-MODEL/MODEL_AND_KEY
  fallback distinction proven both ways, a fully-benched pool still
  being tried (demote, never fully exclude), and the full wiring
  exercised end-to-end through `ask_jarvis()`'s real dispatch loop with
  a mocked Anthropic client.
- **Deep analysis + extended build from a pasted newsletter article:
  "Jev AI Inside a Marketing System: How One Model Reads 700 Ads in 41
  Seconds"** (re-structure.ai) — a direct sequel to an earlier
  `ruthless-gate` round on "What One AI System That Runs a Whole
  Business Actually Does" (branded "ReStructure AI,"
  `/builds/restructure-ai-gate/`). Full write-up in
  `/notes/jev-restructure-marketing-system-analysis.md`. The source
  domain, `re-structure.ai`, is a near-exact hyphenated match for the
  earlier "ReStructure AI" brand, suggestive of the same source but not
  provable — confirmed blocked from direct access (403
  `connect_rejected`), with two tried mirror routes
  (`web.archive.org`, `cache.google.com`) also blocked the identical
  way, and zero web-search results for the domain, the brand, or the
  earlier article's exact title, a second independent confirmation of
  that same finding from the earlier gate round. Credited: "Jev is
  TypeSafe's System One model" is real, official TypeSafe product
  terminology (DataCamp, Sanity, Vercel all corroborate it
  independently), not a loose label; the never-rewrites/human-signs-
  off architecture matches every other Jev source this project has
  read; and the broad genre of claim (Jev reads hundreds of ads for
  pennies in under a minute) is real and independently demonstrated by
  several different parties found via web search (724 ads/40s/9¢;
  ~700 ads/40s/4¢; 4,367 ads/39s/27¢; 1,000 ads/<60s/<6¢). **The
  round's strongest finding**: the earlier article's own "Module 1:
  Marketing" describes Jev scoring the business's OWN ad performance
  for spend reallocation, but this newsletter's own marketing-module
  walkthrough never mentions that mechanism at all — instead
  describing competitor-ad tagging, a content gate, and inbox triage
  (the last of which more closely matches the earlier article's
  separate Module 2: Sales) — two self-published descriptions of the
  same named module sharing zero mechanisms in common on the one thing
  both would most need to agree on. Also flagged, honestly: this
  article's own specific headline figures ("700 ads, 41 seconds, 2.7
  cents"; "800 messages... under two cents") don't match any of the
  four independently-found real demo instances exactly, despite the
  genre itself being real — could be a genuine fourth independent run
  or a loose retelling, left unresolved rather than asserted either
  way. **Extended** `/builds/self-pitch-fact-check/` (checked
  `/builds/` first — exact fit, built from an earlier, unrelated
  SARA/S.C.A.L.A. round) with a fourth mechanism,
  `check_module_description_overlap()`: given 2+ caller-supplied
  `ModuleMechanismClaim`s naming the same module, reports whether they
  share any described mechanism at all, never auto-extracted from
  prose. 25/25 tests pass (up from 19), including the real
  Marketing-module mismatch as a permanent regression test and a
  discrimination suite (a genuinely overlapping pair, a fully-
  overlapping pair, a three-way comparison) proving the check doesn't
  always report zero overlap by construction. No bug found in this
  round's addition. Deliberately not built: a generalized "near-miss
  numeric claim vs. a family of unrelated precedent claims" checker —
  a genuinely fuzzier shape than this module's other checks, risking a
  false "fabrication" verdict on what could be a real independent demo,
  reported as a plain finding in the note instead of forced into code.
- **Eighth `ruthless-gate` round**: a pasted nocobase.com blog article, "12
  Open-Source Tools in the DeepSeek Harness Ecosystem," surveying NocoBase,
  DSH Go, DSH Desktop, Next AI Draw.io, WeKnora, OpenViking, Hindsight,
  Last30Days, Ruflo, Archify, Open Design, and REA. Full pointer in the
  build itself; verdict page at `/builds/dsh-ecosystem-gate/`. Measured
  first: 275 lines/3,755 words/28,043 chars, sha256 given, fingerprint
  `a61a98896374dc68`. All 12 named repos (plus `deepseek-ai/deepseek-harness`
  itself) confirmed real via live `git ls-remote` — zero link rot — then
  cloned fresh and read directly. **A real self-correction, caught and
  recorded rather than silently dropped**: a first-pass README-only grep
  found zero DeepSeek Harness mentions for NocoBase and REA (the publisher's
  own product, and the single most famous entry) — reading the full
  repositories corrected this: NocoBase's real `packages/libs/acp-bridge/
  src/catalog.ts` lists "DeepSeek Harness" as one of 21 named coding-agent
  backends with two real shipped CHANGELOG entries; REA's real
  `docs/getting-started/installation.md` has a dedicated `### DeepSeek
  Harness` subsection plus a real `verify-deepseek-client.mjs` test
  harness. **The round's central finding**: DeepSeek Harness is one peer
  among 20-26+ roughly equally-weighted competing coding-agent CLIs that
  nearly every one of the 12 tools ALSO supports (NocoBase's own 21-row ACP
  catalog; Open Design's own README stating outright "The 26 coding-agent
  CLIs OpenDesign supports") — most of these tools' large star counts were
  earned through their own broad, harness-agnostic popularity, not demand
  for DSH specifically, a real seam in the article's "more developers
  incorporating it" framing. Independently cross-confirmed twice: Archify's
  and Next AI Draw.io's own READMEs both name the exact same developer-
  preview version string, `@deepseek-ai/dsh@0.2.2-rc.5`, matching precisely
  what this project's own earlier, unrelated round recorded directly from
  cloning `deepseek-ai/deepseek-harness` itself (`/builds/
  subagent-admission-pool/`) — three independent sources now converge on
  one exact figure. REA's claimed "482k" stars checked against this
  project's own two prior, independently-verified rounds (462,000 on
  Nov 16 → 478,000 on Nov 25, ~12,444/week recomputed directly from those
  snapshots) and found to sit ~23,000-30,000 below the trajectory
  extrapolated to this round's check date (~511,800) — understatement, the
  same direction found in every prior round that checked REA's stars.
  NocoBase's own self-inclusion as entry #1 extends the self-referential-
  ranking pattern this project already documented
  (`/notes/nocobase-listicle-series-analysis.md`, `/builds/
  listicle-integrity-checker/`) to a new category, with its DSH connection,
  once verified, the thinnest of the 12 (one backend among 21 in a generic
  catalog, not a dedicated package/section/install-flow like every other
  entry). **A hypothesis raised and then refuted with its own data, stated
  plainly rather than silently dropped**: the article's strict ascending
  star-count ordering is NOT evidence of queue-jumping — NocoBase's own
  25,000 claimed stars genuinely is the smallest of the 12, so it lands at
  position #1 on the numbers alone. 17 findings (11 credit, 6 stop), all
  three business rules correctly `n/a` (a neutral survey, not a commercial
  offer from this project's own operator). No companion tool built this
  round — the verdict page itself is the deliverable, matching the
  `wp-prompt-pack-gate`/`agentic-concepts-gate`/`rea-gate` precedent. **Two
  real bugs found and fixed during verification, not the source**: the
  first draft's REA growth-rate arithmetic mixed figures from two different
  measurement windows (an earlier round's faster Nov 12→16 rate vs. this
  round's own Nov 16→25 snapshots), caught by the suite's own recomputation
  disagreeing with the stated figure, fixed by recomputing from the two
  stored snapshots directly; and the star-count table's `.verdict-tag` CSS
  carried `white-space:nowrap`, overflowing 375px on the longest verdict
  label — fixed by allowing it to wrap. 222/222 assertions pass, including
  both planted-counterexample proofs (swapping two star counts breaks the
  ascending-order detector; inflating NocoBase's figure breaks the
  "is-the-minimum" detector) and a real Chromium render at 1280px/375px
  with zero console errors and zero overflow.
- **A repeat upload, checked and extended rather than redone.** The user
  pasted the full text of "10 Open-Source AI Agent Platforms for
  Business: From Automation to Internal Apps" (NocoBase) — confirmed,
  before touching anything, to be article 3 of the 4-article series
  already analyzed in `/notes/nocobase-listicle-series-analysis.md` and
  already a committed fixture in `/builds/listicle-integrity-checker/`
  (same title, same Sep 5, 2026 date, same 10 star counts). The
  self-referential-ranking finding (NocoBase first, in its own
  "Enterprise Applications and Business Automation" group) and the
  Windmill/Activepieces star-decrease finding against article 4 both
  stand unchanged and were not re-derived. One structural nuance
  recorded: unlike article 4 or the separately-gated DSH-ecosystem
  article, this one groups its 10 entries into 3 fixed category tiers
  rather than sorting the whole list by any number (confirmed directly
  — the first group's star counts, 23.9K→24.0K→28.0K→17.7K, aren't
  ascending at all) — the same self-promotion signal, via a mechanism
  with no single sort order to game. The fuller prose (never checked in
  the original pass, which only extracted name/star/link data) made six
  real, checkable technical/licensing claims worth verifying directly
  against fresh clones: Activepieces's "more than 700 applications"
  understates its real, counted 750 piece directories by ~50 (plus a
  separate, unrelated finding — Activepieces's own README still carries
  a stale "200+ Pieces" roadmap line); MaxKB's five named model
  providers (OpenAI, Claude, Gemini, DeepSeek, Qwen) are all confirmed
  present in real code, but the real `models_provider/impl/` directory
  holds 21 distinct providers, 3-4x the named breadth; RAGFlow's claimed
  Confluence/S3/Notion/Google Drive sync checks out in full against real
  Go connector source with dedicated test files, not just UI icons;
  Kestra's AI Copilot claim matches its real Ask/Edit/Plan sidebar
  exactly, with a real, unmentioned second AI-building path (Agent
  Skills, for Claude Code/Cursor/Windsurf) the article never names; and
  a real licensing-transparency gap shared by two of the ten entries and
  disclosed nowhere in the article — Activepieces (MIT core + a separate
  Commercial License for EE features) and Windmill (dual AGPLv3/
  Apache-2.0 core + a separate proprietary EE license) aren't fully
  open-source end to end the way "self-hosted" might imply, confirmed
  directly from both real `LICENSE` files (Kestra/RAGFlow are plain
  Apache-2.0, MaxKB is plain GPL-3.0, no carve-out found in any of the
  three). The two headline star counts (Dify 154.0K, Langflow 153.9K)
  checked out as accurate for the article's own publish date — a clean,
  non-stale result stated plainly, unlike the DSH-ecosystem round's REA
  finding. No new build: the mechanism these findings exercise (a
  listicle's claim about a project checked against that project's real
  repo) is `curriculum-link-auditor`'s job, but its API is shaped around
  a claim the README states about itself in prose, not a number arrived
  at by counting real code artifacts directly — a structurally different
  input shape not worth forcing into that module's existing shape.
- **Deep analysis + new build from a bare zip upload: "The GROUND
  Ontology Method"** (`github.com/cloudbadal007/ground-ontology-method`,
  author Pankaj Kumar, released the day before this round per its own
  `CITATION.cff`) — a real, live repo (confirmed via `git ls-remote`
  before touching anything), a six-step method (Gather/Represent/Onboard/
  Uphold/Negative-tests/Defend) for building an enterprise ontology from
  a business question to an AI agent that checks facts before acting.
  Full write-up in `/notes/ground-ontology-method-analysis.md`. Unlike
  most sources this project analyzes, both of the repo's own worked
  examples ship CI-verified `expected_output.txt` files — both were
  actually installed at the repo's own exact pinned versions
  (`pyshacl==0.40.1`, `rdflib==7.6.0`) and run for real: the Kestrel
  Mutual claims quickstart and the G-step's status-code profiling script
  both matched their committed expected output byte for byte. The
  README's own central claim ("edit `shapes.ttl`'s auto-approve limit,
  watch the decision change") was verified directly: raising it from
  1000 to 5000 flips claim C-1002 from ESCALATE to ALLOW; restoring it
  flips it back. Credited: the `rules_version` mechanism correctly
  canonicalizes the SHACL shapes graph via `rdflib.compare.
  to_canonical_graph()` before hashing — the right technique for a
  stable RDF-graph fingerprint, since RDF has no canonical serialization
  order on its own. **Two real findings, each surfaced by building and
  running a real checker against the repo's own real files, not by
  reading prose**: (1) of six rules in the real `rule-catalogue.csv`,
  only two have a matching SHACL shape in `shapes.ttl` (disclosed
  honestly by the shapes file's own comment) — but of the four that
  don't, three carry an inline reason in their `status` field ("needs
  plan-version data," "no owner...yet," "added in G") while RULE-06's
  status is the bare word "Agreed," the identical label used for the two
  rules that ARE implemented, with no recorded reason at all — the one
  rule that doesn't meet GROUND.md's own stated Done-when criterion for
  step U ("implemented, deferred or rejected, with the reason
  recorded"). (2) GROUND.md's own "shared core" section states "Make it
  a test: CI fails if a slice adds a class or property that does not
  connect to the core" — but grepping the whole repo for "island,"
  "subClassOf," or "subPropertyOf" found zero hits outside that one
  paragraph, and the real `.github/workflows/ci.yml` (read directly)
  runs exactly two jobs, neither checking ontology connectivity; the
  real worked-example ontology itself has zero connection to any shared
  core, confirmed by running a real connectivity checker against it.
  **Built**: `/builds/ground-method-checkers/` — checked `/builds/`
  first (`mini-rdfs-owl-reasoner` does RDFS/OWL inference, no SHACL and
  no connectivity check; `okf-navigator` does module dependency-impact
  analysis over a different kind of knowledge file, not RDF classes) —
  `negative_test_coverage.py` (per-rule must-fail/must-pass proof
  against a real SHACL shapes graph, with explicit false-negative/
  false-positive detection, plus the catalogue-vs-shapes cross-reference
  that surfaced finding #1 — built with a normalized string match after
  catching that the catalogue's own message text for RULE-03 differs
  cosmetically from the shapes file's, "1000" vs "1,000.", which a naive
  exact match would have misreported as unimplemented) and
  `ontology_connectivity.py` (the undirected-graph reachability checker
  that surfaced finding #2, proven against both the real ontology and a
  synthetic case built from GROUND.md's own named example core concepts
  — "party, agreement, event, document, status, money, place" — to
  prove it discriminates rather than always flagging everything). Both
  tested against the real, unmodified `kestrel_shapes.ttl`/
  `kestrel_ontology.ttl`/`kestrel_rule_catalogue.csv` (copied into
  `fixtures/`, MIT/CC-BY licensed, attributed). 26/26 tests pass on the
  real run. No bug found in either module's own first draft, stated
  plainly rather than manufactured. Deliberately not built: a general-
  purpose SHACL testing framework, a heuristic classifier for whether a
  status string "honestly discloses" a gap (left as human judgment), and
  the CQ regression suite GROUND.md names under Evolve (a real, adjacent
  but structurally different mechanism — SPARQL query-result comparison,
  not SHACL messages — left as a named next move).
- **Deep analysis + new build + a fourth vendored skill, from a bare
  repo link: `NutLope/hallmark`** — a real, current Claude Code/Codex/
  Cursor/OpenCode design skill from Together AI (MIT), whose own pitch
  is "refuses to look AI-generated." Full write-up in
  `/notes/hallmark-design-skill-analysis.md`. Checked two headline
  numbers directly against the real repo's own data files rather than
  the README's prose: "fifty themes" (50 real entries, 50 matching
  spec files, each under the claimed 8KB cap) and "755 openly licensed
  photos" (`photos.json`'s own `count` field and its array length both
  read 755, exact). Its own README names eight inspirations, four of
  which this project has already analyzed and partly vendored in
  earlier rounds (`impeccable`, `design-taste-frontend`/taste-skill,
  `emil-design-eng`, `frontend-design`) — a later entry in a lineage
  this project already has real, tested material from, not an isolated
  source. Read its real 4,426-line static checker, `sloplint.mjs`, in
  full for one gate — 54, "the eyebrow," one of only four gates its
  own `gates.md` names as deliberate "house rules... stricter than the
  field" — rather than summarized, because it ships real, carefully-
  engineered regression fixtures (`eyebrow-fail`/`eyebrow-pass`) that
  make the hard part of the problem precise: telling a generic
  announce-label ("Features" before "What it does") apart from a real
  label sitting in the same spot but carrying new information (a
  figcaption, a dateline, a live visitor count). This sandbox's auto-
  mode classifier denies running the cloned repo's own code directly —
  the same restriction already hit for `morluto/rea`/`vercel-labs/
  zerolang`/`p10node/scene` — so `sloplint.mjs` was never executed
  here. Checked `/builds/` first: `ten-k-website-grader` flags Inter-
  font and default-blue only, and `design-rules.md`'s own shared tell
  list states the eyebrow rule in one line with no mechanical check
  anywhere in this project — confirmed by grep before building
  anything, a genuinely new gap. **Built**:
  `/builds/eyebrow-heading-detector/` — an independent Python
  reimplementation of gate 54, built from reading the real source, not
  copied from or executed against it: every skip-tag/ancestor-skip/
  blocky-inner/`href`/`for`/`aria-live`/word-count/digit-count/ordered-
  list/class-name/announce-phrase rule ported directly, with one
  honestly-stated simplification — a "CSS lite" resolver (flat class
  selectors + a `:root` token map, no cascade specificity, no Tailwind
  utility parsing) in place of the real tool's full cascade resolution.
  Proven against the real, unmodified Hallmark fixtures (copied in,
  MIT licensed, attributed): all 6 real FAIL cases and all 10 real
  PASS cases reproduced exactly. 25/25 tests pass, including 10
  planted discrimination cases. **Run against this project's own real
  sales pages, not only synthetic fixtures, it found two genuine,
  previously-undetected instances**: Recovery Desk's sales page had
  four generic `<div class="tag">` section openers ("How it works,"
  "Pricing," "Is this for you?," "FAQ"), each a textbook eyebrow,
  undetected by `ten-k-website-grader`'s own earlier pass over this
  same page (that tool never checked for one); The Pass Line's sales
  page had one, `<div class="kicker">THE ONE THING WORTH
  UNDERSTANDING</div>` above its teaching-beat heading. **Fixed both**,
  per Hallmark's own prescribed remedy ("Cut it; the heading already
  says this") — all five labels removed, both pages re-screenshotted
  at 1280px and 375px via Playwright/Chromium, clean, no orphan gap, no
  visual regression. A third instance (Recovery Desk's hero "For Oura
  & Whoop owners" tag) also trips the detector but names a real
  audience rather than restating the heading — deliberately left as-is
  and reported as a genuine borderline call, not forced to either
  verdict. **Also found a real, honestly-disclosed limitation of gate
  54 itself while testing against real material**: The Pass Line's FAQ
  section (`<h2>Questions</h2>` before sibling divs each holding their
  own nested `<h3>`) trips the detector too, but this is the gate's own
  real generality gap, not a bug in this port — its heading-bearing
  check tests a sibling's ENTIRE markup for any nested heading
  anywhere inside it, and no skip-tag exempts a heading element from
  being checked as the candidate eyebrow itself, confirmed by tracing
  the exact regex and control flow against the real source. Locked in
  as a permanent discrimination-test case; nothing in the page needed
  fixing. **Vendored** `.claude/skills/hallmark/` — the real
  installable skill directory (7.2MB, a proportionate size to copy in
  full, unlike the repo's separate 57MB marketing-site `site/`
  directory, not copied), with its own `ATTRIBUTION.md` recording the
  commit hash. Checked with `skill-md-validator`: 3 broken-reference
  hits, all to `.hallmark/*.json` paths — read in context and
  confirmed these are the skill's own documented, git-ignored runtime-
  state directory created wherever Hallmark actually runs, never a
  file meant to ship with the skill, the same false-positive class
  this validator already reports, unfixed, for `design-taste-
  frontend`'s own `.taste-skill/waivers.json` — left as the
  validator's honest output for consistency with that precedent.
  `skill-md-validator`'s own test suite updated (18→19 skills, three
  not two deliberately-partial vendor copies) and re-run clean
  (37/37). Added a precedent note to `design-rules.md` pointing
  `hallmark` and `eyebrow-heading-detector` at the existing shared
  tell list.
- **Deep analysis + new build + an existing-tool extension from a bare
  repo link: `akaunting/akaunting`** — a real, mature, BUSL-1.1-licensed
  Laravel accounting app. Full write-up in
  `/notes/akaunting-analysis.md`. **Finding 1**: the README/
  `manifest.json` describe it simply as "free... released under the
  BSL license," never mentioning the real license's own production-use
  cap (two users, one company, or one thousand invoices) or its no-
  white-label/no-"Accounting Service" restrictions, read directly from
  the real `LICENSE.txt`. **Finding 2**: that cap is enforced not by
  counting local rows but by a mandatory, hourly-cached call to
  `https://api.akaunting.com/plans/limits` (confirmed by reading
  `app/Traits/Plans.php`/`SiteApi.php`/`app/Utilities/Info.php`
  directly), sent with a real API key plus the install's own row
  counts, server IP, and loaded PHP extensions, fired unconditionally
  (no `is_cloud()` gate) before creating any invoice/user/company, and
  **failing closed** (blocking the action) if the call can't complete
  — no config flag to disable it was found anywhere in the repo.
  Checked `/builds/` first: `/builds/self-pitch-fact-check/
  check_architecture_claim()` (built from an unrelated SARA/S.C.A.L.A.
  round) generalizes to this finding with **zero code changes** — a
  fourth real-world test case added to that build's own suite, 27/27
  passing (25 prior + 2 new). **Finding 3, the build**: reading
  `app/Utilities/Numbers.php`/`DocumentNumber.php`/`TransactionNumber.php`
  plus the document/transaction creation jobs together, cross-checked
  against Akaunting's own real `tests/Feature/Common/NextNumberTest.php`
  rather than assumed from production code alone, surfaces a careful
  per-company reentrant fail-open cache lock (off by default —
  `APP_NUMBERS_LOCK` defaults false) guarding a sequential-numbering
  retry algorithm with a real, deliberate trade-off: a stuck/non-
  advancing number generator (a buggy third-party module rebind) makes
  the resolver give up and accept a **duplicate** number rather than
  loop forever or refuse the creation, confirmed exactly against the
  real test's own asserted number and call counts. Found a real
  asymmetry between the two number types: `DocumentNumber` is a pure
  settings read with all retry/guarding owned by the caller;
  `TransactionNumber`'s default implementation bakes its own unguarded
  existence-checking loop in, so the outer caller's identical cycle
  guard can only ever examine a value the inner call has already
  returned — the true cost of a buggy `exists()` check is visible to
  the caller for documents and silently absorbed inside the generator
  for transactions. **Built**: `/builds/sequential-numbering-guard/` —
  an independent Python reimplementation of both mechanisms
  (`company_lock.py`, `number_resolver.py`), proven with real
  multi-threaded tests: the race reproduced with the lock off (genuine
  duplicates every run) and prevented with it on (zero duplicates
  across 10 real threads every run, via deliberate delays forcing true
  interleaving rather than hoping for one), fail-open proven three
  distinct ways, reentrancy proven within and across real threads via
  barriers rather than raw timing, the real duplicate-over-hang
  trade-off reproduced exactly including the real test's own call
  counts, and the observability asymmetry demonstrated by feeding both
  shapes an identical, bounded, realistic buggy-`exists()` scenario.
  23/23 tests pass, stable across 5 repeated runs. **One real bug
  found and fixed while building it**: the first draft of the
  Transaction-style generator used a plain `while` loop that re-tested
  its starting candidate before advancing, instead of the real PHP's
  `do-while` (always increments before its first re-check) — producing
  one extra `exists()` call per resolution than the real shape, caught
  by the test's own hand-computed expected count disagreeing with the
  first run, fixed to match the source exactly. Deliberately not
  built: the real `Illuminate\Cache` Redis/Memcached/database
  `LockProvider` drivers, Akaunting's actual HTTP/Eloquent/queue
  layers, and any live check of `api.akaunting.com` itself (this
  sandbox's standing egress restrictions make that moot; the finding
  rests entirely on what the local code does on success or failure).
- **Deep analysis + new build from a pasted Medium article: "How to Set
  Up and Use a Free AI Coding Agent with NVIDIA Nemotron 3 Ultra 550B
  and Cline"** (Sayanteka Chakraborty) — a hands-on setup walkthrough,
  no linked repo. Full write-up in
  `/notes/nvidia-nemotron-cline-analysis.md`. Checked directly rather
  than taken on the article's word: the model/endpoint
  (`nvidia/nemotron-3-ultra-550b-a55b` at
  `https://integrate.api.nvidia.com/v1`, 550B total/55B active,
  LatentMoE/Mamba-2/MoE/attention, up to 1M context) is real; its
  "text-input focused... does not directly accept image input" claim
  checks out against NVIDIA's own model card ("Input Type(s): Text"),
  independently corroborated by Artificial Analysis, against a few
  less-reliable aggregator pages claiming otherwise; the ~40 RPM free-
  tier rate limit is widely and independently reported, with the
  article's own hedge ("treat that as a reported figure, not a
  guaranteed quota") more careful than several secondary sources that
  state it flatly; Cline's real OpenAI-Compatible provider fields
  (Base URL/API Key/Model ID) match exactly. **The real finding**:
  the article's own Step 8 warning ("changing the Model ID alone does
  not automatically make a text-only model multimodal") never names
  the concrete mechanism a real Cline user has to get right — a
  manual "Supports Images" toggle under Cline's own "Model
  Configuration" section, confirmed via independent setup guides, one
  documenting the exact failure message and its fix. That toggle is a
  third, independently-settable value (the client's own belief) that
  can drift out of sync with a model's real capability in either
  direction — left off after switching to a genuinely multimodal
  model (a needless silent capability loss) or left on after
  switching back to a text-only one (the request reaches the model
  and fails unpredictably) — neither direction named by the article's
  own single-direction warning. **Built**: checked `/builds/` first
  (nothing checks a request's modality against a model's declared
  capability before routing it; `contextual-bandit-router`/
  `jarvis_model_router.py` route by reliability/speed only) —
  `/builds/model-modality-gate/`, a small module modeling the request/
  client-belief/real-capability three-way relationship into four
  verdicts, refusing an unknown `(base_url, model_id)` pair by default
  rather than assuming compatibility, and keyed on the full endpoint
  pair rather than `model_id` alone (proven against a real cross-
  provider model-ID-collision case). Tested against two real model
  fixtures confirmed via web search, not invented
  (`nvidia/nemotron-3-ultra-550b-a55b`, text-only, and the real,
  multimodal `meta/llama-3.2-90b-vision-instruct`, hosted at the same
  NVIDIA endpoint). 7/7 tests pass on the first run — no bug found,
  stated plainly rather than manufactured. Deliberately not built: a
  live Cline/NVIDIA integration (this sandbox's standing egress
  restrictions make that moot) and a name-based modality heuristic
  ("contains 'vision'"), rejected in favor of requiring an explicit,
  sourced capability profile.
- **Deep analysis + extended build from a pasted article: "Build Your
  Own AI Architecture From Scratch / Complete Open Source AI Stack"**
  (blog.vijayasekhardeepak.com) — a conceptual stack guide naming six
  recommended "open-source" components (Hugging Face, LangGraph,
  Qdrant, Mem0, Firecrawl, Braintrust) plus three others. Full write-up
  in `/notes/build-your-own-ai-stack-analysis.md`. Hermes Agent is a
  repeat appearance already confirmed real in an earlier round (`/notes/
  five-beginner-ai-projects-analysis.md`), not re-checked. Cloned the
  four other named self-hostable repos fresh rather than trusting the
  article's paraphrase or secondary blogs: LangGraph's own docs confirm
  its checkpointer (thread-scoped)/store (cross-thread) persistence
  split exactly as described; Qdrant's hybrid-search/metadata-filtering
  claims check out, and its own `LICENSE` is plain Apache 2.0 with
  nothing else attached. **The real finding**: Mem0, Firecrawl, and
  Braintrust all have a real, documented open-core/proprietary split —
  confirmed by cloning each project's own primary repo, not the
  article's word — and the article discloses the three inconsistently,
  with no stated reason. Braintrust gets an explicit caveat naming the
  actual gap ("not a fully self-hosted open-source replacement...
  evaluate its deployment"). Firecrawl gets a vague hedge that names
  nothing ("check the licensing and deployment requirements") — and
  that same vague hedge stays vague even checked against a different,
  more safety-relevant fact the article never mentions at all:
  Firecrawl's own `SELF_HOST.md` states the self-hosted API ships
  `USE_DB_AUTHENTICATION=false` by default ("The default API is
  unauthenticated"), and separately excludes the production-grade
  Fire-engine scraping backend from self-hosting. Mem0 gets **no**
  caveat at all ("Mem0's open-source implementation can be
  self-hosted, giving developers control over their memory
  infrastructure") — even though Mem0's own README is at least as
  explicit about its split as Braintrust's self-description is (a real
  Library/Self-Hosted-Server/Cloud-Platform table marking "Advanced
  Features" as "Teasers" for self-hosted vs. "All included" for the
  paid tier, and a line stating published benchmarks "reflect Mem0's
  managed platform, which includes proprietary optimizations not
  available in the open-source SDK"). A real, checkable security
  contrast between two of the article's own recommended tools, found
  the same way: Mem0's self-hosted server has auth ON by default,
  Firecrawl's has it OFF — the article discusses neither. Qdrant served
  as the clean control case: no split found anywhere in its own
  README. **Checked `/builds/` first** — extended
  `/builds/pitch-cost-disclosure-check/` (built from an earlier,
  unrelated Blotato/`contentskills` round) rather than building a new
  tool, since its existing "caller supplies the feature keyword, never
  guesses" disclosure-check shape fit directly: added
  `check_limitation_disclosure()` (five verdicts — `NO_LIMITATION_
  FOUND`/`LIMITATION_NOT_MENTIONED_IN_PITCH`/`DISCLOSURE_EXPLICIT`/
  `DISCLOSURE_VAGUE`/`DISCLOSURE_NONE`) and `check_disclosure_
  consistency()` (the generalized version of the finding above, flagging
  when comparable items show more than one disclosure level). **Two
  real bugs found and fixed while building this, not assumed working
  from the design**: (1) a first pass reused the existing module's
  sentence-level `_split_units` and it silently missed Firecrawl's real
  hedge entirely, because the article phrases it as a trailing sentence
  referring back to the tool without repeating its name ("Firecrawl
  also has an open-source codebase. However, check the licensing...")
  — caught by the first real run against the real article text
  disagreeing with what the check should have found; fixed with a new,
  paragraph-level `_split_paragraphs` used only by this new function,
  leaving the original `check_disclosure` and its own passing fixtures
  untouched. (2) the Qdrant control fixture's own closing source note
  originally *quoted* the six limitation keywords it was checking for,
  self-matching its own detector — the same "a detector that scans its
  own file cannot spell its own pattern" class this project's
  `ruthless-gate` skill documents for test suites, here hitting a
  fixture file instead; fixed by describing the keywords obliquely.
  Also required a breaking change to the CLI's own argument shape (an
  explicit `cost`/`limitation` subcommand, since a bare positional call
  could no longer tell which check was wanted) — the existing CLI
  round-trip tests and the `.claude/skills/pitch-cost-disclosure-check/
  SKILL.md` example call were both updated to match, re-run, and
  confirmed clean. 40/40 tests pass (up from 21), including the four
  real per-tool verdicts (Braintrust's checked against a secondary-
  sourced fixture, kept deliberately separate from the article's own
  text so the check never uses the pitch as its own authority), the
  consistency check correctly flagging all three levels present, and a
  discrimination pair proving a pitch disclosing every real limitation
  explicitly and consistently is correctly read as *not* inconsistent.
- **Ninth `ruthless-gate` round, and the first with an explicit "then
  build an app" instruction attached**: a bare 600-page PDF upload, "The
  AI Models Handbook for Developers" (2026 Edition), Vijayasekhar
  Deepak — the same author/byline this project has already analyzed via
  many individual articles (the "Week 19"-"Week 28" newsletter-survey
  series, "My Practical Guide to Choosing Between Closed and Open AI
  Models," "Karpathy's Agentic Engineering Lifecycle Explained," "What
  Is Zerolang?," "You Don't Need Long Context," "AI Engineer vs FDE," "5
  Beginner AI Projects"), confirmed via the PDF's own Author metadata
  field, not assumed from the title. Full pointer in
  `/notes/ai-models-handbook-gate-analysis.md`; verdict page at
  `/builds/ai-models-handbook-gate/`. Measured first (pdftotext,
  sha256, chapter line-boundaries); the sha256's apparent 65-character
  length on a casual read was directly re-verified at exactly 64 via
  `echo -n <hash> | wc -c` before being trusted — a real self-check,
  resolved with no actual error found. **The headline finding**: the
  book states its own staleness-risk principle three times (its own
  opening disclaimer, a named "Mistake #5," its closing line) — and
  running this project's own pre-existing `/builds/
  model-roster-staleness-checker/` against the book's real text found a
  live instance of that exact mistake: GLM 5.3's real, confirmed August
  14, 2026 release predates the Handbook's own stamped PDF
  `CreationDate` of August 16, 2026 by two days, yet the book names
  "GLM 5.2" ten times and "GLM 5.3" zero times in 600 pages. **A real
  bug found and fixed in that pre-existing tool, not a Handbook fault**:
  its Kimi regex (`\bKimi\s+K(\d+)\b`, no decimal group) truncated "Kimi
  K2.7" to "K2" against the Handbook's own real sentence (a literal `.`
  is a valid word-boundary transition right after a digit), conflating
  the book's distinctly-branded "Kimi K2.7 Code" coding product with the
  tracked general flagship family — fixed with 4 new regression tests
  (that tool's suite: 16 → 20). **Direction checked before any finding
  was named**: of the tool's 13 raw staleness results, 10 are fully
  explained by the catalog's own "latest version" postdating the
  Handbook's own creation date (not a fault — none of those versions
  existed yet in August), 1 is the genuine GLM miss above (plus a
  second, tool-independent miss found by manual cross-check — bare
  "Qwen 3" vs. the real Qwen3.8, released 13 days before the Handbook),
  1 is a genuine same-day coincidence (Grok 4.6 shipped the exact date
  the book's own "Last reviewed" box states), and the last 1 (Kimi
  K2.7 Code) turned out, on checking Moonshot's real K3 launch date
  (a month before the Handbook), to be an apples-to-oranges
  product-identity mismatch rather than a staleness fault at all. **A
  clean, unworked-arithmetic gap, not a wrong answer**: the book's own
  "cost per successful outcome" teaching device appears four times
  across three chapters, each implying "the cheaper option might
  actually cost more once you account for failures" — recomputed by
  hand in all four cases, one ties exactly ($1.00/usable output for
  both) and the other three never produce the implied reversal; in the
  sharpest case the missing retry-cost number that would make the
  reversal real comes out to roughly $0.28, never stated anywhere in
  the book. 16 findings total (11 credit, 5 stop) — credit-heavy,
  reflecting a source genuinely disciplined about avoiding benchmark-
  score fabrication (109 "benchmark" mentions, zero cited industry
  benchmark scores anywhere, every numeric example explicitly labeled
  hypothetical), a Model Scorecard framework whose 7 weights sum to
  exactly 100%, and zero self-promotional CTA or paywall language in
  600 pages. **Built, per this round's explicit instruction**:
  `/builds/model-decision-toolkit/` — a real, zero-dependency, local
  HTML/CSS/JS app operationalizing both credited mechanisms: a Model
  Scorecard tab (live-validated to sum to exactly 100) and a Cost Per
  Success tab (computes cost-per-success for any two candidates plus the
  exact breakeven retry-cost number the book's four examples always
  imply but never state). 22/22 pure-logic tests (reproducing all four
  of the book's worked examples correctly this time) and 17/17 real-
  Chromium UI tests pass, screenshots clean at 1280px/375px on the first
  real run. **A real self-correction made mid-build, caught by the
  gate's own test suite**: the first draft of the 13-way staleness
  breakdown summed to 14, not 13 — tracing it down found the Qwen3.8
  case had been wrongly double-counted inside the tool's own 13
  findings when it was actually found entirely outside that set, and
  separately that Kimi K3's real launch date (not checked in the first
  draft) predates the Handbook by over a month, reclassifying that
  finding from an assumed genuine miss into the product-mismatch case
  above — both corrections are now the published breakdown, not
  silently absorbed into a rounder-sounding earlier draft.
- **A fuller version of an already-analyzed article arrived, reconciled
  via Addendum rather than redone**: the same "Agentic AI Software
  Factories: The Evolution of Software Engineering into Autonomous
  Production Systems" article (DhanushKumar) was pasted again,
  considerably fuller than the original round's excerpt — confirmed by
  diffing against `/notes/agentic-software-factories-analysis.md`
  before touching anything, per this project's standing rule. New
  sections: a US DoD "Enterprise DevSecOps Fundamentals" citation
  (confirmed real, a genuine multi-version official document family,
  though not fetched to verify the article's paraphrase word-for-word);
  two more named architecture layers (Work Intake, Artifact Management);
  a new citation, "How to Build a Software Factory for AI Coding
  Agents," not located under that exact title (a real wave of similarly
  -themed 2026 pieces exists — O'Reilly, Mastra, LaunchDarkly, Warp —
  none matching this literal name, same "a real genre exists, this
  exact title doesn't" outcome as the original round's "Software
  Ownership..." citation); a named "Factory Engineering" concept
  (re-citing that same unlocated "Software Ownership..." source); a
  "Cost per verified change" metric (the same shape as
  `/builds/ai-system-design-toolkit/delivery_economics.py`'s
  `cost_per_accepted_outcome()`, not rebuilt); and an explicit Phase 1-7
  roadmap with a named workflow state machine (substantially overlapping
  `/builds/orchestration-decision-engine/` and
  `/builds/agent-checkpoint-layer/`, also not rebuilt — a third
  differently-named state machine solving the same shape of problem
  would be exactly the duplicate-building this project's own discipline
  avoids). **The one genuine gap**: the article's own "Correlated agent
  failures" risk ("multiple agents using the same model and context may
  share the same incorrect assumptions... independent verification
  requires genuinely separate evidence and validation paths, not merely
  another agent agreeing with the first"), read alongside its own
  separately-stated "the Reviewer should not simply receive the
  Executor's explanation and trust it" — a mechanism distinct from
  `defender-loop-verifier`'s re-detonation of one specific crash claim,
  which nothing in this project's portfolio covered: whether a review
  step's own evidence genuinely differs from what the thing it's
  reviewing already produced. **Built**:
  `independent_verification_check.py`, added to the existing
  `/builds/test-integrity-guard/` (same build, same source article) —
  classifies a reviewer's evidence set against an implementer's into
  `NO_INDEPENDENT_EXECUTION` (pure claims or re-reads of the
  implementer's own artifacts), `DUPLICATE_CHECK_NOT_INDEPENDENT` (the
  reviewer only reran checks the implementer already ran, same tool and
  target), or `GENUINELY_INDEPENDENT` (at least one check using a
  different tool, target, or both). 11/11 new tests pass, including a
  scenario directly reproducing the correlated-failure risk
  `test_integrity_guard.py` was originally built from (a same-session
  "review" that only re-reads its own diff vs. the real Google codelab's
  own actual fix — a separate QA session running a distinct test suite).
  No bug found. 37/37 total across the whole build (up from 26), zero
  regression.
- **All three suggested follow-ups on `independent_verification_check.py`
  done in one round, not a subset.** Addendum in
  `/notes/agentic-software-factories-analysis.md`. (1) **Same-day —
  `combined_review_risk.py`**, added to `/builds/test-integrity-guard/`:
  composes `same_session_risk()` with `IndependenceVerdict` into one
  named severity verdict (`NO_RISK_SIGNALS`/`INDEPENDENT_REVIEW_
  MITIGATES`/`UNMITIGATED_HIGH_RISK`/`REVIEW_GAP_NO_IMPLEMENTATION_RISK`)
  rather than leaving a caller to combine two booleans and an enum by
  hand every time. 7/7 tests pass. (2) **Within a week —
  `evidence_collector.py`**: closes the gap left deliberately open when
  the independence checker shipped — real pipelines have a transcript of
  commands an agent actually ran, not hand-built `EvidenceItem` objects.
  `collect_evidence_from_commands()` classifies real shell commands
  (pytest/mypy/ruff/bandit/pylint/git-diff/cat/etc.) automatically, with
  a deliberate safety bias: anything unrecognized defaults to the
  weakest evidence tier, never guessed stronger. **A real bug found and
  fixed on the very first test run**: the target-extraction logic
  skipped known prefix words (`python3`, `-m`) but not the matched tool
  name itself, so `python3 -m pytest tests/test_orders.py` extracted
  `"pytest"` as the target instead of the real path — fixed by also
  excluding the tool name from the scan. 15/15 tests pass after the fix,
  including three end-to-end tests going straight from raw command
  transcripts to an independence verdict with no hand-built evidence
  object anywhere in between. (3) **2-3 weeks (advanced) — wired into a
  real governance pipeline**: extended `/builds/policy-control-plane/`
  with `policy/review_gate.py`, composing all four mechanisms (copied in
  unmodified, same cross-build-reuse convention as `prop_firm_*.py`
  elsewhere in this project) into `guard_code_change_write()` — refuses
  a code change *before it ever reaches* that build's existing
  `write_tiers.py` staging flow when the combined review risk is
  `UNMITIGATED_HIGH_RISK`, otherwise proceeding to the normal tier flow
  with the verdict attached for audit. Deliberately not a replacement
  for `guard_write()` — a cleared change still goes through the same
  staging/confirmation/step_up flow as before; this gate only decides
  whether a code change is allowed to reach that flow at all. 7/7 new
  tests pass, including confirming the refusal happens before anything
  is ever staged (checked against the stager's own internal state, not
  just the raised exception) and that a merely-mitigated risk still
  proceeds with the verdict recorded rather than being silently treated
  as fully clean. All 97 of `policy-control-plane`'s own tests re-run to
  confirm zero regression; its `okf_knowledge/` bundle gained 5 new
  concept files and `write_tiers.md`'s own Consumers section was updated
  for the new real edge — `okf-navigator`'s `drift_check.py` confirmed
  zero drift across all 22 modules in the bundle afterward (up from 18).
  `test-integrity-guard`'s own full suite now stands at 59/59 passing
  (up from 37).
- **Deep analysis + new build from a pasted Medium article: "7 Agentic
  AI Design Patterns for Building Reliable, Autonomous Multi-Agent
  Systems"** (DhanushKumar, a fourth source from this author, confirmed
  genuinely new by grep before touching anything). Full write-up in
  `/notes/agentic-design-patterns-7-analysis.md`. A conceptual piece
  with real, complete code for each of 7 named patterns and no external
  claims to verify — the round's real work was mapping all seven against
  this project's own `/builds/` before deciding what (if anything) to
  build. **Cross-Agent Verification is already built**: its own
  claim/evidence/artifacts checklist is the same distinction
  `/builds/test-integrity-guard/independent_verification_check.py`
  already makes (built from this exact author's own closely related
  "Agentic AI Software Factories" article, then extended twice and wired
  into `/builds/policy-control-plane/`'s real governance pipeline just
  one round earlier) — the third time this author's series has converged
  on the identical mechanism this project already has tested. Fan-Out,
  Disposable Workers, External State Store, and Event-Driven Wake each
  checked against the nearest existing build
  (`subagent-admission-pool`/`active-falsification-harness`,
  `ralph-loop-runner`/`agent-checkpoint-layer`,
  `fingerprinted-ledger-prereg`/`run-terminal-ledger`/`agent-memory-
  layer`, `managed-session-log`) and found to be real, distinct,
  well-specified gaps — named as future-round candidates, not built this
  round. Episodic Memory checked most carefully against `agent-memory-
  layer`'s existing preference-memory lifecycle and confirmed genuinely
  distinct (lessons-learned-by-task-type vs. standing user preferences)
  — the strongest remaining next-move, also left unbuilt this round in
  favor of testing one mechanism well. **Built**:
  `/builds/difficulty-aware-switching/` — the one pattern with no
  existing overlap: a faithful reimplementation of the article's own
  Task Difficulty Index formula and exact threshold boundaries (landing
  precisely on 0.3 or 0.7 stays in the ambiguous `llm_assisted_decision`
  band, not the adjacent strategy), plus two real additions the article
  names but never builds a mechanism for — `TaskDifficultyTracker`
  (stores every evaluation per task, detects when the *selected
  strategy itself* changes between re-evaluations) and `CalibrationLog`
  (reports the observed failure rate per strategy as a measurement for
  a human to act on, deliberately not an auto-tuner, since the article
  names the discipline of calibrating from outcomes but specifies no
  algorithm for it). Deliberately kept distinct from `/builds/
  contextual-bandit-router/`: that build is a genuine self-adjusting
  Thompson-sampling bandit, while TDI is a fixed, human-calibrated
  formula — conflating the two would misrepresent what the source
  proposes. 28/28 tests pass, including the article's own formula
  reproduced exactly against two hand-computed signal sets and a direct
  reproduction of its own named "difficulty is not static" scenario (a
  task re-evaluating from breadth-first into depth-first territory after
  a simulated discovery). **One real bug found and fixed on the first
  test run, in this round's own test fixture, not the module**: the
  first draft's "discovery" scenario only changed `evidence_confidence`,
  which wasn't enough to cross the depth-first threshold (the recomputed
  TDI landed back in the ambiguous band); fixed by changing all three
  relevant signals together, a more realistic effect of actually finding
  the right approach.
- **Deep analysis + new build from a bare zip upload: `MarinaWyss/
  evaluating-ai-systems`** — the real, public companion repo for "AI
  Evals Full Course" (confirmed via web search: a real author profile,
  active recent PRs), built around a fictional "BeefCake Fitness"
  customer-support bot across a seven-notebook AI-evals curriculum. Full
  write-up in `/notes/evaluating-ai-systems-analysis.md`. Checked
  `/builds/` first for six named mechanisms (Rogan-Gladen correction,
  TPR/TNR, bootstrap-corrected pass rate, McNemar's exact test, the swap
  test, retrieval metrics) — genuinely new territory, only prose mentions
  of unrelated sources turned up. Deliberately scoped to the repo's own
  Module 5 "can you trust this LLM judge" theme rather than all six
  surveyed mechanisms at once. **Built**: `/builds/llm-judge-trust-kit/`
  — read `beefcake/judge.py`/`evals.py` in full, then independently
  reimplemented (plain lists/dicts, no pandas) `tpr_tnr()`, `rogan_
  gladen()` (the real epidemiological correction formula, requiring
  `tpr + tnr > 1`), `corrected_pass_rate()` (a bootstrap 95% interval,
  deliberately preserving the source's own subtlety of correcting
  already-rounded TPR/TNR on every resample rather than "fixing" it),
  `mcnemar_exact()` (an exact paired binomial test on flipped cases
  only), and `swap_test()` plus a new addition, `position_bias_rate()`
  (the source's own function returns only raw per-pair rows; this
  project added the summary statistic). Every formula's expected value
  was hand-verified via a standalone script before the corresponding test
  assertion was written. 22/22 tests pass on the first run — no bug
  found, stated plainly rather than manufactured — including a
  position-biased judge stub correctly flagged 100% inconsistent, a
  content-based judge stub correctly flagged 100% consistent, and an
  unclear-verdict judge correctly excluded from the inconsistency-rate
  denominator rather than miscounted. **A secondary finding, on-theme for
  a repo about trusting judges**: BeefCake's `llm.py` names its default
  models via LiteLLM's `provider/model` convention
  (`anthropic/claude-sonnet-5`, `openai/gpt-6-luna`), a string shape
  this project's existing `/builds/model-roster-staleness-checker/`
  completely failed to recognize — confirmed directly, zero mentions
  extracted by its prose-oriented regexes. Extended that build with
  `litellm_extractor.py` (`extract_litellm_mentions()`), scoped to the
  three vendor conventions actually evidenced in this source (Anthropic/
  OpenAI/Gemini). Found: BeefCake's own default **judge** model for
  Anthropic users — the model grading every other model's output in this
  repo's whole trust-the-judge module — is `claude-sonnet-5`, a real but
  superseded Anthropic ID, confirmed well-evidenced (not speculative) via
  this session's own system-prompt model table, which lists it as a
  distinct, real, now-replaced generation, not an alias for the current
  `claude-sonnet-5-5`. A second OpenAI finding (`gpt-6-sol` reading as
  superseded) was honestly flagged ambiguous rather than asserted with
  the same confidence: its identifier carries no minor-version digit at
  all, and whether that means "version 6.0 specifically" couldn't be
  resolved from the string alone. Both real Gemini mentions correctly
  reported NOT_ASSESSABLE rather than falsely matched against the
  catalog's unrelated `google/gemma` entry — the existing catalog has no
  `google/gemini` row at all. **One genuine pre-existing catalog gap
  found and fixed while testing, not a module bug**: the catalog had
  Anthropic entries for Opus/Fable/Sonnet but none for Haiku, so
  BeefCake's real, current `claude-haiku-5-5` bot default initially read
  NOT_ASSESSABLE instead of confirmed-current — fixed by adding a real,
  evidenced `anthropic/haiku → (5, 5)` row, same source class as the
  catalog's other Anthropic rows. 13 new tests (33/33 total across the
  build, up from 20), zero regression on the pre-existing suite.
  Deliberately not built this round: retrieval metrics
  (`hit_rate`/`recall`/`precision`/`reciprocal_rank`/`ndcg`, a real,
  careful section-ID-based implementation read in full), Cohen's kappa +
  Wilson interval, and the source's CI gate (`gate(results,
  suite_threshold, per_check)` — checked against this project's existing
  `gate_floor_checker` and confirmed genuinely different, not duplicated)
  — each a named next-move rather than rushed in alongside the rest.
- **All three suggested next-moves on `llm-judge-trust-kit` done in one
  follow-up round, not a subset.** Re-read the real
  `beefcake/retrieval_metrics.py`/`evals.py`/`checks.py` in full again
  rather than working from the first round's own summary. **Built**:
  `retrieval_metrics.py` (`hit_rate`/`recall`/`precision`/
  `reciprocal_rank`/`ndcg`, deduping a retrieved section to its first
  position *before* the top-k window is taken, matching the source's
  own chunked-section convention), `agreement_stats.py`
  (`wilson_interval()` plus `cohens_kappa()`/`raw_agreement()` reworked
  over plain Python lists instead of `pandas.Series`, with
  `failure_rate()` generalizing the source's per-column table to one
  column at a time), and `ci_gate.py` (the real `gate(results,
  suite_threshold, per_check)` CI deploy gate — a suite-wide pass-rate
  threshold combined with mandatory per-check thresholds, checked
  against this project's existing `gate_floor_checker` first and
  confirmed genuinely distinct: that build tracks one named check's own
  trial history across repeated runs of *one* candidate, this module
  tracks several *different* checks within *one* run). 38 new tests
  (60/60 total, up from 22), including the real scenario the source's
  own docstring names — a suite passing its 0.7 threshold overall while
  one named check fails every single time still correctly reports
  `deploy=False` — and a check listed in `per_check` but never seen in
  any result defaulting to a 0.0 pass rate rather than silently passing
  unevaluated. **One real bug found and fixed, in this round's own test
  prediction, not either module**: a first-draft `hit_rate` test assumed
  a retrieved list's duplicate entry would consume two slots of the
  top-k window before being deduped; the real (faithfully reimplemented)
  behavior dedups *before* slicing to k, so the duplicate collapses to
  one slot and correctly promotes the next distinct section into the
  window — caught by the first real test run disagreeing with the
  hand-written prediction, fixed in the test after confirming the
  module's actual behavior directly, not the module itself.
- **Real primary-source pages finally reached for the ReStructure AI /
  Jev thread, extending `/builds/self-pitch-fact-check/` a sixth time.**
  The user pasted three bare `re-structure.ai` capability-page URLs
  (`box`, `m1`, `marketing`) — all three confirmed blocked by direct
  `curl` (`403 connect_rejected`), with `archive.org`'s Wayback
  mirror also blocked the identical way, so the user pasted the page
  content directly, giving this project real **primary-source** text
  from the apparent operator's own site for the first time, rather
  than only secondary coverage of it. The product on these pages is
  branded "Reese," not "ReStructure AI" or "Jev" — a real, open naming
  question left unresolved rather than assumed either way. The `m1`
  page resolves an open structural question (Marketing is "the first
  Reese chip," not a separate product from "M1") and gives the real,
  current product roadmap table ("The lineup"): **Reese M1 · Marketing
  — Available now** (36 agents), **Reese M1 · Sales — Next**, **Reese
  M1 · Ops — Planned**. **The round's central finding**: the earlier
  `restructure-ai-gate` round read a secondary article's own embedded
  diagram directly and found six fully-labeled, already-functioning
  department boxes (Marketing, Sales, Customer Success, Operations,
  Finance, Risk & Legal) — checked now against this real roadmap table
  via the existing `check_completeness_claims()` (zero code changes
  needed, the same exact-fit extension as the earlier GitHub Copilot
  round): only Marketing is documented as actually shipped; Sales and
  Operations are overstated (only "Next"/"Planned"); and Customer
  Success, Finance, and Risk & Legal — three of the six departments
  the earlier diagram showed as fully-labeled, already-functioning
  boxes — don't appear anywhere on this real roadmap at all, not even
  as a fourth "Planned" row. A secondary, tentatively-resolved tension
  was also reasoned through and stated as tentative rather than
  settled: the separate `box` page's single general-purpose hardware
  appliance (clustering for more capacity) reads as compatible with,
  not contradicted by, the `m1` page's modular one-chip-per-department
  product line — neither page names the other's concept, and the
  box's stated "50+ at once" capacity is consistent with hosting a
  36-agent Marketing chip. Full write-up (Addendum 1) in
  `/notes/jev-restructure-marketing-system-analysis.md`. **Built**: a
  new real fixture pair (`RESTRUCTURE_GATE_CLAIMED_DEPARTMENTS`,
  `RESTRUCTURE_M1_LINEUP_STATUS`) and a new test class
  (`TestCompletenessClaimsRestructureRoadmapRealCase`) reproducing the
  exact 1-matches/2-overstated/3-absent split, locked in by a dedicated
  tally assertion so it can't silently drift if the fixture data is
  ever edited. 31/31 tests pass across the whole build (up from 25) —
  no bug found in this round's extension, stated plainly rather than
  manufactured.
- **All three suggested next-moves on the ReStructure AI roadmap
  finding done in one round, not a subset.** Addendum 2 in
  `/notes/jev-restructure-marketing-system-analysis.md`. A targeted web
  search chasing the still-open "Reese" vs. "ReStructure AI"/"Jev"
  naming question surfaced a page titled "The AI company system ·
  ReStructure AI Europe" directly on the `re-structure.ai` domain
  itself — corroborating, not independently confirming, that
  "ReStructure AI" is likely the real company name behind the "Reese"
  product line. The same search surfaced two more newsletter posts
  with their own, differently-claimed agent counts: "Meet Reese
  Marketing: The AI Marketing System That Runs on Four Agents" (4
  agents, against the `m1` page's own 36) and "How 137 AI Agents Run an
  Entire Company" (137 agents across a *seven*-department blueprint —
  Sales, deals, marketing, operations, intelligence, customer, back
  office — against the original gate round's 41 across six visible
  departments). A dedicated `web-fetch` agent dispatch was tried
  against all three new URLs specifically to get verbatim primary text
  rather than rely on the search summary — it failed identically
  (`getaddrinfo ENOTFOUND re-structure.ai`), confirming the domain
  stays fully unreachable from this sandbox by every route tried so
  far (`curl`, Wayback, now `WebFetch` too); these three findings stay
  at "what a source reports" level, the same discipline already
  applied to the Product Hunt/Malt figures in the SARA/S.C.A.L.A.
  round. **Built**: two clean `check_cross_surface_counts()`
  applications in `/builds/self-pitch-fact-check/` — both genuinely
  same-claim comparisons (36 vs. 4 for "how many agents does Reese
  Marketing have," spread 32; 41 vs. 137 for "how many agents run the
  whole company," spread 96, with a different department list on each
  side) — sharper than the originally-proposed "41 vs. 36," which would
  have compared two different denominators (a company-wide total
  against a single department). Also built `diff_roadmap_snapshots()`,
  a new mechanism generalizing beyond a one-shot comparison: given two
  timestamped snapshots of the same status table, it reports a status
  moving, an entry appearing for the first time, or one disappearing
  entirely, tested against this round's real `m1` snapshot paired with
  a synthetic "newer" one built to exercise all three change kinds at
  once (no second real paste exists yet). **One real bug found and
  fixed in this round's own first draft, not the module**: the new
  fixture data was first written as constructed `SurfaceClaim(...)`
  instances directly inside `fixtures.py`, which imports nothing from
  the module under test anywhere else — the missing import broke the
  whole test module's import on the first run, fixed by keeping
  `fixtures.py` to plain tuples and constructing `SurfaceClaim` only in
  the test file, matching its existing convention. 36/36 tests pass
  across the whole build (up from 31).
- **Analysis-only round: a bare, untitled 5-item "AI chatbot/LLM
  framework" list** (Hugging Face Transformers, LangChain, Rasa,
  LlamaIndex, BotPress) — the list itself cut off right after
  BotPress's bare link, with no description given for that last entry.
  Full write-up in `/notes/chatbot-llm-frameworks-list-analysis.md`.
  All five repos confirmed real via anonymous `git ls-remote`; four
  cloned and read directly (Hugging Face Transformers was left at the
  `ls-remote` check, already credited in this project's earlier Week
  19/20 round as needing no deeper re-check). LangChain and Rasa both
  checked out exactly as described. **Finding 1**: the listicle's
  LlamaIndex link uses the project's original owner,
  `jerryjliu/llama_index` — confirmed, by cloning both directly (a
  direct page fetch of either returns `403`, the same page-vs-clone
  split already documented for `morluto/rea`/`vercel-labs/zerolang`),
  to be a genuine GitHub owner-rename redirect landing on the exact
  same HEAD commit as the real current `run-llama/llama_index` — stale
  but fully functional, not a broken link or an abandoned fork.
  **Finding 2**: the real, current `botpress/botpress` repo names
  itself "Botpress Cloud" — a cloud-hosted OpenAI-powered
  integrations/plugins SDK platform, MIT-licensed — a materially
  different product from the self-hostable, open-source conversational-
  AI framework the list's placement (alongside Rasa) implies. Web-
  verified the real open-source self-hosted line lives under a
  separate repo and license (`botpress/v12`, AGPL-3.0), officially
  sunset per Botpress's own current docs (no new deployments, updates
  effectively stopped around June 2023 per a Discord reply), with one
  third-party page (a Railway deploy template) found to incorrectly
  still present v12 self-hosting as fully viable, flagged as
  unreliable against the official docs. **No build this round** —
  checked `/builds/` first: `curriculum-link-auditor`/
  `readme-link-auditor` both check a curated list's stated *claim*
  against a repo's real docs, but the one genuinely interesting entry
  (BotPress) never carried a claim to check, since its description was
  truncated before arriving; the LlamaIndex finding is a real, one-off
  property rather than a repeatable mechanism worth generalizing — the
  same call made for every other clean survey of already-famous,
  mature projects (Weeks 19/20, 21, 22, 24, 25, 28).
- **A real self-correction, caught by reading the primary source
  directly instead of trusting a web-search summary.** Asked to dig
  further into the BotPress v12 "sunset" finding above, cloned
  `botpress/v12` directly (unshallowed to its full 13,407-commit
  history) and found two of the prior round's claims wrong, in
  different ways. The real README never uses "sunset," "deprecated,"
  or "no longer available" anywhere — it only redirects v12's docs to
  `v12.botpress.com` and still presents v12 as a live option with
  working download/Docker/one-click-deploy links; the stronger
  "officially sunset" framing came from a secondary web-search
  summary, not the primary file, and was softened once the primary
  file was actually read. More sharply, the claimed "practical end of
  v12 updates... around June 2023" is directly contradicted by the
  real, unshallowed commit history: the real HEAD commit is dated
  **2025-04-07** (tag `v12.31.10`), confirmed live via `git ls-remote`,
  with real development continuing well past June 2023 — including a
  genuine security fix ("core: shortlink exploit") shipped in **May
  2024**. The real gap (no commits since April 2025, ~20 months as of
  this analysis) is real, just dated almost two years later than
  originally reported, and reached by a quiet slowdown with no
  announcement found anywhere, rather than any stated sunset. A third,
  smaller correction: the license isn't plain AGPL-3.0 — it's
  dual-licensed, AGPLv3 by default with an opt-in proprietary license
  (switchable from a bot's own web UI) carrying a real noncompete
  clause. Recorded as Addendum 1 in
  `/notes/chatbot-llm-frameworks-list-analysis.md`, correcting the
  original paragraph in place per this project's "correct yourself in
  public" rule, not silently edited away.
- **Deep analysis + new build from a bare zip upload:
  `robzilla1738/grokbot-notch`** — a real, live, MIT-licensed macOS
  Notch companion app branded entirely around "Desktop Grok Bot"/xAI.
  Full write-up in `/notes/grokbot-notch-analysis.md`. Confirmed
  byte-identical between the uploaded zip and a fresh clone of the real
  repo's current HEAD. Several README claims verified exactly against
  the code (Carbon global hotkeys, a real 24kHz `AVAudioEngine`
  pipeline, the local-bridge security design — loopback-only binding,
  Host/Origin allow-listing, a per-launch 32-byte token with
  constant-time comparison — independently strengthened by two real
  merged contributor PRs credited in the README). **The central
  finding**: despite its exclusively Grok/xAI branding, `server.mjs`
  reads Cursor's (Anysphere's) real local SQLite state database, real
  stored OAuth keys, decrypts a Keychain secret using the exact,
  well-known Chromium/Electron `os_crypt` v10 scheme (`saltysalt`/1003
  PBKDF2-SHA1 iterations/AES-128-CBC/a 16-byte space-character IV), and
  proxies every feature to `https://api2.cursor.sh` using real Cursor
  API headers (`x-cursor-checksum`, `x-cursor-client-type: "sand"`,
  etc.) — and `public/motion-lab.js`'s own surviving provenance comment
  states outright it was "Extracted from Grok Bot (com.anysphere.sand)
  Motion Lab 3D Character Engine," naming Anysphere's real bundle ID.
  **Resolved via dispatched research rather than assumed either
  way**: this first read like a disguised/broken rebrand of an
  unrelated Cursor tool, but the real picture is more specific — Cursor
  was acquired by SpaceX and renamed "Grok Build" (Nov 30, 2026), and
  "Grok Bot" is a real, separate xAI product built jointly with, and
  running on, Cursor's acquired infrastructure. Independently
  corroborated by a second, completely unrelated real open-source
  project, `akitaonrails/ai-usagebar` (a 311-star usage tracker, built
  by a different author for a different purpose), whose own
  `src/grokbot/` module hits the identical real backend with the
  identical real headers — and whose own captured sample API response
  contains the literal field `"grokPlanLabel":"Grok Bot Plan"` sitting
  next to `"cursorPlanName":"Pro"` in the same JSON payload, proving
  Cursor's own backend itself names a "Grok Bot" plan, not something
  grokbot-notch invented. One genuinely open question, left unresolved
  rather than forced either way: `DashboardService` is confirmed real
  by both sources, but `GrokBotService` (hosting every chat/voice
  method grokbot-notch calls) is corroborated by neither — `api2.cursor.sh`
  is blocked from this sandbox (confirmed via a direct `curl`,
  `connect_rejected`, the same restriction class as dozens of other
  blocked domains here), so whether grokbot-notch's chat/voice features
  actually work against the real backend couldn't be settled. A real,
  checkable documentation gap found and stated plainly: nowhere does
  grokbot-notch's own README/AGENTS.md/CONTRIBUTING.md explain *why* a
  "Grok Bot" app needs Cursor's local state at all, leaving a reader
  unfamiliar with the recent acquisition no way to tell this apart from
  a bug. **Built**: `/builds/vendor-fingerprint-check/` — checked
  `/builds/` first (`content-provenance-check` detects reused text/code
  between two corpora, not vendor-identity resolution;
  `fingerprinted-ledger-prereg` is an unrelated sealed-ledger
  mechanism) — a standalone Python tool extracting structural
  infrastructure fingerprints (domains, reverse-DNS bundle IDs, HTTP
  header-name literals, local app-support paths) from source text and
  resolving them against a small, caller-extensible vendor registry,
  flagging a concentration of cross-vendor matches as something a
  human should check the docs for, never as an accusation of fraud —
  severity scales with how many independent fingerprint *kinds* agree,
  the same thing that made this round's own finding credible rather
  than coincidental. 24/24 tests pass, including this round's own
  finding reproduced from the real `grokbot-notch`/`ai-usagebar` source
  text as permanent regression fixtures (both independently resolving
  to "Anysphere (Cursor)" against a claimed vendor of "xAI"), a clean
  honestly-branded negative control, and a discrimination case proving
  a bare prose mention of a competitor's name never itself becomes a
  fingerprint. **A real bug found and fixed on the first test run, not
  manufactured**: the bundle-id regex first required quotes around the
  identifier, missing the real motion-lab.js provenance comment's bare,
  parenthesis-delimited form — caught because the test fixture was the
  actual file's actual text, fixed by widening the regex to a plain
  word-boundary match. Deliberately not built: any attempt to verify
  `createCursorChecksum()`'s algorithm against the real backend (needs
  network access this sandbox doesn't have), and no Swift/Carbon/
  AVAudioEngine reimplementation (not in question, and no macOS here to
  run it on).
- **Deep analysis + new build from a bare repo link:
  `vincanger/linkly-api-mcp-cli`** — the real source behind this round's
  own previously-failed empty-zip upload. A real, substantial Wasp app
  ("Linkly," a link shortener) that's the worked example for a Wasp.sh
  blog post on making an app usable by AI agents: one service layer
  exposed as thin adapters through a dashboard, a REST API, an MCP
  server, and a CLI. Full write-up in
  `/notes/linkly-api-mcp-cli-analysis.md`. Verified rather than taken on
  faith: the real, official `@modelcontextprotocol/server` npm package at
  the exact pinned version (`~2.1.0`, downloaded and read directly) backs
  the repo's URL-mode elicitation confirmation flow, with the real MCP
  protocol revision `2026-07-28` confirmed literally present in the SDK's
  own bundled source; Client ID Metadata Documents (CIMD) — the OAuth
  flow where `client_id` is itself an HTTPS URL serving a JSON metadata
  document, no pre-registration needed — confirmed real via web search as
  `draft-ietf-oauth-client-id-metadata-document`, an active IETF OAuth
  working-group Internet-Draft (rev. -03, Nov 2026), with one honest
  caveat noted (still a draft, not a finalized RFC). Credited: careful
  SSRF guards checking the DNS-resolved address at connect time (not
  pre-resolution, specifically defeating DNS-rebinding) and correctly
  blocking the cloud-metadata endpoint. **The real finding**: the repo's
  own test suite (`src/mcp/parity.test.ts`, `tests/cliParity.test.ts`,
  `tests/destructiveFlags.test.ts`) hand-writes the identical
  cross-surface-drift-check pattern three times over — a real source list
  of identifiers grepped from actual source files, a hand-maintained map
  to a target id or an explained exclusion string, and bidirectional
  exhaustiveness assertions — plus a fourth check agreeing a
  safety-relevant boolean (OpenAPI `x-destructive` / MCP
  `destructiveHint` / CLI `--yes`) across all three surfaces. A real,
  found-by-reading-closely asymmetry: `cliParity.test.ts` never requires
  full reverse accounting of CLI commands, since the CLI legitimately has
  `auth login`/`auth logout` commands with no backing tool at all.
  **Built**: checked `/builds/` first (`agent-plugin-conformance`,
  `skill-md-validator`, and `okf-navigator`'s `drift_check.py` are all
  single-artifact-vs-reality checks, none do N-independently-maintained-
  surfaces-vs-each-other) — `/builds/surface-coverage-guard/`, a
  standalone, dependency-free Python reimplementation of the generalized
  pattern (`check_source_coverage`/`check_mapped_targets_exist`/
  `check_target_accounting`/`check_property_agreement`). Proven against
  two real, independent sources: Linkly's own real coverage maps
  reproduced verbatim (reaching the same clean verdict the real, passing
  TypeScript suite reaches) and this project's own real, already-
  deliberate three-way asymmetry across `trading-jarvis/
  jarvis_orchestrator.py` (3 Claude tools), `prop-firm-mcp-server/
  server.py` (5 MCP tools, one app-only), and `trading-jarvis/
  run_strategy.py` (4 CLI flags) — confirmed by direct grep of the real
  files, not CLAUDE.md's own prose, and correctly read as clean rather
  than flagged as drift once the real exclusion reasons are supplied.
  Both real-data test classes carry a planted-drift test (a renamed tool,
  a missing coverage entry, a Claude tool never wired into the real MCP
  server, a flipped `destructiveHint`) proving the detector actually
  fires. 29/29 tests pass; no bug found in this build's own first draft,
  stated plainly rather than manufactured. Deliberately not built: CIMD/
  SSRF reimplementation (tightly coupled to Linkly's own OAuth server,
  nothing generalizable beyond reading the real draft), a reimplementation
  of URL-mode elicitation (a real SDK feature anyone can install
  directly), and wiring the new checker into trading-jarvis's own CI as a
  standing regression test rather than this round's one-off proof run.
- **`surface-coverage-guard` wired into `trading-jarvis` the same
  round, per direct request.** `coverage_map.py` copied in unmodified;
  `test_surface_coverage.py` turns the earlier one-off proof into a
  standing test, with every real source list read from the live
  artifact on each run rather than a hand-copied fixture: a real
  `import jarvis_orchestrator` for the 3 real Claude prop_firm tools, a
  real grep of `prop-firm-mcp-server/test_client.py`'s own `names ==
  {...}` assertion for the 5 real MCP tools, and a real
  `run_strategy.py --help` subprocess call (that script builds its
  `argparse` parser inline under `if __name__ == "__main__"`, not in an
  importable function) for the 4 real `--prop-*` CLI action flags. A
  planted-drift check (a renamed tool, stale map entry) confirms the
  detector still fires against this real context, not just the
  original build's own fixtures. 7/7 checks pass on the real run; the
  three pre-existing custom test scripts in `trading-jarvis/`
  (`test_jarvis_memory.py`, `test_jarvis_okf.py`,
  `test_jarvis_model_router.py`, 78 checks total) re-run to confirm
  zero regression, after installing this session's own fresh copy of
  the build's pinned `requirements.txt` (a new container has no
  `anthropic`/`pandas`/`numpy` installed by default). No bug found in
  this round's wiring, stated plainly rather than manufactured.
- **A repeat upload correctly declined.** The user pasted "How to Make
  NotebookLM Your Second Brain" (Hamza Khalid for Frank Andrade's
  Artificial Corner) again, under a slightly different headline but the
  same URL slug, same author, same free/paywall split as the round
  already fully analyzed in `/notes/second-brain-notebooklm-analysis.md`
  and built as `/builds/second-brain-toolkit/`. Diffed the pasted text
  against that existing write-up before touching anything: the free-
  portion content (the six-step setup, the real Configure Chat custom-
  instructions block, the Step 5 first-question prompt) matches exactly,
  and the paywalled "Second Brain Starter Kit" is still only teased as
  the same three bullet points — no new content revealed. Nothing
  re-run or rebuilt.
- **Deep analysis + new build from a pasted Substack article: "I Made
  Claude Design On-Brand, Every Single Time"** (Artificial Corner,
  no guest byline this round — the first-person voice reads as the
  publication's own author). Full write-up in
  `/notes/claude-design-on-brand-analysis.md`. Fetched both real
  Anthropic Claude Help Center articles the guide describes, rather
  than trusting its paraphrase: "Move from standalone Claude Design to
  Claude" confirms the real migration (the standalone `claude.ai/design`
  site really closed December 14, 2026 — already in the past as of this
  round's December 23, 2026 run date, so the guide's "closes on" framing
  reads as upcoming but is already done) and the real "Claude Design"
  menu/"View design systems" option on Claude's Artifacts page; "Set up
  your design system in Claude Design" confirms the core mechanism (a
  design system "captures colors, typography, components, and layout
  patterns," built from uploaded logos/fonts/decks/Figma files, with a
  real documented tip to "include real examples, not just specs" —
  closely matching the guide's own "3 or 4 designs you like" point) and
  that `/design`/`/design-sync` are real Claude Code commands. **A real,
  stated gap**: several of the guide's more specific claims — the
  "never recolour the logo" rule, "a few nearby shades" colour
  substitution, client/partner-logo handling, selfie background
  removal, the three worked example rules ("never use emoji," "at most
  two text sizes," "keep text away from the edges"), the literal quoted
  template prompt, and "brand book" as a term — appear in neither real
  help article read this round, reported as unconfirmed rather than
  disputed (could be real first-hand workflow detail the thin official
  docs don't cover, or not). Credited: the guide's three example rules
  independently converge with both this project's own `design-rules.md`
  and the `claude-artifacts` MCP server's own built-in design guidance
  (read directly via its `guide` tool), which separately warns against
  "emoji as section markers" — two unrelated sources landing on the same
  concrete anti-generic-design rules. **Built**: checked `/builds/`
  first — `ten-k-website-grader`'s colour pillar only flags known
  default-framework blues against no particular brand, with no concept
  of a user's own declared custom palette — a genuinely new gap —
  `/builds/design-system-guard/`: a real, dependency-free Python module
  checking a rendered HTML/CSS artifact against a declared `DesignSystem`
  spec (palette compliance with a declared RGB-distance tolerance for
  "nearby shades," font compliance against declared names/stand-ins, a
  real Unicode-emoji-block scan for the no-emoji rule, a max-distinct-
  text-sizes count, and a logo-untouched proxy that flags a `filter`/
  `mix-blend-mode` CSS rule on the logo `<img>` — stated plainly as a
  proxy, not a full image-diff). 22/22 tests pass, including a genuine
  discrimination pair: a compliant fixture passes every check, and a
  deliberately off-brand fixture built from the identical brand spec
  (an undeclared blue/magenta, `Inter` instead of the declared fonts,
  two planted emoji, six text sizes instead of four, a `grayscale`+
  `hue-rotate` filter on the logo) fails every one of the five real
  checks, plus a near-shade test confirming the tolerance mechanism
  actually works rather than requiring an exact match. No bug found in
  this build's own first draft, stated plainly rather than manufactured.
  Deliberately not built: a live Claude Design integration (no claude.ai
  session access from this sandbox), a real image-diff-based logo check
  (the shipped check is a CSS-rule proxy only), and a `min_edge_margin_px`
  check (declared on the spec dataclass for completeness but left
  unimplemented — a real "text stays away from the edges" rule needs
  actual rendered layout positions this dependency-free module can't get
  without a browser, left unbuilt rather than shipped as a weak guess).
- **`design-system-guard` wired into `sales-page-engine`, and four real
  bugs found doing it.** Per direct request. `.claude/skills/
  sales-page-engine/SKILL.md`'s self-check gained a new step: run
  `design_system_guard.audit()` against the page's rendered HTML/CSS
  and the brand's registered `DesignSystem` before shipping, via a new
  `brand_registry.py` hand-transcribing this project's own four real
  locked brands (Solo Claude Bot Business, The Pass Line, Creator
  Empire AI, Recovery Desk) directly from `design-rules.md` — same "a
  human writes the map, drift is a signal" discipline as
  `/builds/surface-coverage-guard/`'s own coverage map. **Proving this
  against this project's own four real, already-shipped sales pages,
  not synthetic fixtures alone, found four real bugs in
  `design_system_guard.py` itself on the first run, each confirmed by
  reading the flagged line before trusting the tool's output**: (1) a
  `box-shadow: ... rgba(0,0,0,0.4)` read as a solid off-brand black —
  fixed by skipping translucent colours (alpha below 0.9) from palette
  checking, since a shadow's tint isn't a brand colour choice and
  `design-rules.md`'s own shared "layered, low-opacity shadows" rule
  applies regardless of hue; (2) a font-family fallback
  (`'Cormorant Garamond', Georgia, serif`) read `Georgia` as a second,
  undeclared font — fixed by only checking the first, primary font in
  a comma-separated chain; (3) a CSS custom-property reference
  (`font-family: var(--font-display)`) read the literal string
  `"var(--font-display)"` as an undeclared font name — fixed by
  resolving custom-property references against the stylesheet's own
  `:root` definitions first; (4) a plain CSS ID selector
  (`form#add-contact-form`) had its `#add` read as the 3-digit hex
  colour `#aadddd`, since a bare `\b` word boundary still ends right
  before the hyphen — fixed by requiring a real colour literal not be
  followed by another hex digit or a hyphen. After those four fixes,
  three of the four real pages still showed genuine, legitimate
  colours `design-rules.md` had never documented (Recovery Desk's
  bright-green variant/card border/dimmer footer text; Creator Empire
  AI's rule colour/button text/sunken "engrave" surface; Solo Claude
  Bot Business's button text/form error-state red) — not tool bugs
  this time. Rather than loosen the checker's tolerance or leave the
  documentation silently incomplete, `design-rules.md` was updated in
  place (dated 2026-12-23) to record these as real, already-shipped
  shades, `brand_registry.py` was updated to match, and a new
  `test_brand_registry.py` now locks in the end state as a permanent
  regression test: all four of this project's own real brands' real
  sales pages read fully compliant against their own documented
  design. 31/31 tests pass across the whole build (up from 22).
- **`design-system-guard` extended to `launch-pad`, narrowly.** Per
  direct request. Checked `launch-pad`'s own real history first —
  every real ad-copy output that stage has ever produced
  (`builds/*/launch/ad-copy.md`,
  `builds/launch-kit-writer/recovery-desk-launch-kit.md`) is plain
  Markdown text, never a rendered HTML/CSS page, and the guard's five
  checks all need CSS/HTML or an established text rule (no-emoji) that
  neither `design-rules.md` nor either skill actually states — wiring
  it into plain ad copy would be a no-op, not a real check. Wired in
  anyway at the one place `launch-pad`'s own SKILL.md already names
  this applies: "If real visual ad creative (not just copy) is
  wanted," built locally as a rendered page rather than handed to
  Canva — the same situation `sales-page-engine` already covers — with
  the no-op case for plain ad copy stated plainly in the skill file
  itself rather than silently wired in everywhere. No new code or test
  needed; this reuses the exact same `audit()`/`get_brand()` call
  `sales-page-engine` already uses, not a second implementation.
- **Deep analysis + new build from a pasted article: "Building Effective
  Agents"** (Anthropic's own research post,
  `anthropic.com/research/building-effective-agents`, published Dec 19
  2024) — the foundational source behind much of this project's own
  agentic-orchestration portfolio, read directly for the first time
  rather than only through the many downstream articles that cite or
  echo it. Full write-up in
  `/notes/building-effective-agents-analysis.md`. Fetched the live page
  and confirmed every specific claim in the pasted text matches exactly:
  the real, current editorial note ("Much of the tooling landscape
  described in this post has changed since December 2024"), the four
  named frameworks (Claude Agent SDK, Strands Agents SDK, Rivet,
  Vellum — with neither LangGraph nor a Bedrock framework mentioned,
  despite both being common fixtures of this genre elsewhere), the
  SWE-bench Verified and Model Context Protocol references, and the
  five named workflow patterns (Prompt chaining, Routing,
  Parallelization, Orchestrator-workers, Evaluator-optimizer) with
  "Autonomous agents" confirmed as its own separate category, not a
  sixth workflow. **A real cross-project finding**: the article's own
  editorial note links forward to "how we built Claude Managed Agents"
  — the exact real Anthropic post this project already analyzed
  independently, from a secondary newsletter write-up, several rounds
  ago (`/notes/scaling-managed-agents-analysis.md`,
  `/builds/managed-session-log/`) — connecting both ends of a real
  Anthropic lineage (2024 foundational taxonomy → 2026 production
  engineering writeup) that this project had unknowingly already built
  from the far end of. Mapped all five workflow patterns plus the
  separate Agents section against the existing `/builds/` portfolio
  before building anything: Routing has four existing builds (`jev-
  pattern-router`, `contextual-bandit-router`, `difficulty-aware-
  switching`, `model-modality-gate`); Orchestrator-workers and
  Evaluator-optimizer are each real, named next moves adjacent to
  existing builds (`dsh-thread-mandate`/`ralph-loop-runner` and `gate-
  floor-checker`/`test-integrity-guard` respectively) but left unbuilt
  this round; Prompt chaining needs no reusable mechanism (it's
  conversation-shaped); Agents is already covered by this project's
  whole trading-jarvis/policy-control-plane/agent-checkpoint-layer/
  okf-navigator cluster. **Parallelization was the one pattern with no
  standalone, reusable mechanism anywhere in `/builds/`** — its only
  existing instance is a single hardcoded majority-of-3 rule inlined in
  `/builds/defender-loop-verifier/verifier.py`'s `verify_crash()`
  (`crashed >= (runs // 2 + 1)`), real and tested but never
  generalized. **Built**: `/builds/parallel-aggregation-primitives/` —
  `majority_vote`/`plurality_vote`/`weighted_vote` (each failing toward
  an explicit "no consensus" on any tie rather than an arbitrary pick,
  the same fail-closed discipline as `policy-control-plane`'s
  default-deny) and `run_sections`/`combine_sections` (independent
  dispatch where one section's failure never blocks another's result,
  plus a combine step that refuses to synthesize an answer from a
  silently-partial result set unless the caller explicitly opts in).
  Proven, not just plausible: a dedicated test class reproduces
  `defender-loop-verifier`'s exact inline rule through the new
  generalized `majority_vote()` for every possible crash count at
  `runs=3` and `runs=5` — if they disagreed, the extraction would be
  wrong, not just imprecise. 21/21 tests pass on the real run; no bug
  found in this build's own first draft, stated plainly rather than
  manufactured.
- **All three suggested next-moves on `parallel-aggregation-primitives`
  done in one round, not a subset.** Addendum in
  `/notes/building-effective-agents-analysis.md`. (1) **Same-day —
  `majority_vote()` wired into `/builds/defender-loop-verifier/`**,
  replacing `verify_crash()`'s inline `crashed >= (runs // 2 + 1)`
  formula with a call to the shared primitive (`aggregation.py` copied
  in unmodified). No behavioral change at `runs=3` — the pre-existing
  `test_verify_crash_requires_majority_of_reruns` passes unchanged —
  plus a new test exercising run counts the canary-based test never
  tries (an exact 2-of-4 tie, correctly still failing). 19/19 tests pass
  (up from 18). (2) **Within a week —
  `/builds/orchestrator-evaluator-primitives/`**, the two remaining
  named workflow patterns from "Building Effective Agents":
  `orchestrator.py` (Orchestrator-workers — dynamic task breakdown,
  reusing `run_sections()`/`combine_sections()` from the Parallelization
  build rather than reimplementing dispatch/combine, since once the
  orchestrator has decided what the subtasks are, dispatching and
  combining them is literally sectioning) and `evaluator_optimizer.py`
  (Evaluator-optimizer — a live generate→evaluate→regenerate loop, with
  a test proving the evaluator's feedback is genuinely threaded into the
  next generation attempt via a generator built to be literally unable
  to succeed without reading it, not merely plausible). 9/9 tests pass.
  Deliberately kept a different shape from this project's existing
  `gate_floor_checker`/`test_integrity_guard` (both judge an external,
  already-recorded trial history after the fact; this actively drives a
  live loop). (3) **2-3 weeks — both wired into one real pipeline,
  `/builds/policy-control-plane/`**, matching the same proof-against-a-
  real-pipeline discipline move (1) already used:
  `policy/audit_orchestrator.py` dynamically breaks a compliance audit
  into one subtask per distinct (agent, tool, operation) selector
  actually registered in the real `demo_policies.POLICIES` — proven
  genuinely dynamic (adding one new policy grows the very next audit's
  subtask count from 1 to 2, with zero code change) and includes a
  negative control (an operation with no approval/deny gate at all is
  correctly flagged, not silently passed) — and
  `policy/payload_optimizer.py` repeatedly proposes a tool-call payload
  against the real, unmocked `PolicyEvaluator` until it clears to ALLOW
  with no human approval needed, or honestly reports exhaustion rather
  than a silent success on a still-gated payload; only the proposer
  side is a scripted stand-in, since policy evaluation is already
  deterministic, model-free production code needing no stand-in at all.
  7 new tests pass, including the real end-to-end trace against
  `demo_policies.POLICIES`'s actual `contracts > 5` rule (recomputed by
  hand before being trusted: `contracts=8` → three rejections stepping
  down to `contracts=5` → the fourth attempt clears) and a feedback
  string proven to name the real policy ids that actually fired, not
  fabricated text. All 104 of `policy-control-plane`'s own tests re-run
  to confirm zero regression (up from 97); its `okf_knowledge/` bundle
  gained five new concept files (two existing concept files' own
  Consumers sections updated for the new real edges), and
  `okf-navigator`'s `drift_check.py` confirmed zero drift across all 27
  modules in the bundle afterward (up from 22). **One real, honest
  finding caught while re-running the existing suite, not
  manufactured**: `test_okf_impact.py`'s own hardcoded hand-verified
  snapshot (the exact set of start nodes with a real hop-2-only
  consumer) failed the moment this round's new files existed —
  `aggregation.md` → `orchestrator.md` → `policy-audit-orchestrator.md`
  is a real two-hop chain hop 1 doesn't reach — confirmed clean by
  `drift_check.py` first, then the snapshot updated in place, the exact
  "correct yourself in public, don't silently loosen the check" pattern
  that same file's own comment already documents for an earlier round's
  `policy-execution-ledger.md` addition.
- **Deep analysis + extended build from a pasted article: "The $800k AI
  Skill Stanford Just Open-Sourced And Why Your Agents Still Crash"**
  (levelup.gitconnected.com — the same publication as an earlier Ralph-
  loop round, different author). Full write-up in
  `/notes/stanford-cs329a-reflection-circuit-analysis.md`. This
  sandbox's egress proxy blocked every domain tried for primary
  verification (`cs329a.stanford.edu`, `sparsenotes.com`,
  `kenhuangus.github.io`, `www.youtube.com` — extending this project's
  blocked-domain list to Stanford's own course site and YouTube
  itself), so checked via web search instead: Stanford's real CS329A
  course (Autumn 2025, Azalia Mirhoseini and Aakanksha Chowdhery)
  confirmed real, with a real 9-part syllabus (test-time compute scaling
  and learning-from-feedback/AI-critique are both genuine course units,
  grounding the article's core framing). Two real findings: the
  article's "instructors' Anthropic credentials" (plural) overstates
  what's confirmed — only Mirhoseini has a real, but past, Anthropic tie
  (she's now Stanford faculty and a Ricursive Intelligence co-founder);
  Chowdhery's confirmed background is Google Brain/DeepMind and
  Reflection AI, with no Anthropic connection found anywhere in this
  check. And the headline's "$800k" figure never reconciles with the
  body's own "$850,000" two paragraphs later — two different numbers
  for the same unsourced claim ("recruiters started spamming
  timelines," no named company or posting), never tied to anything
  checkable. Credited directly: the article's own text says "We call
  this a reflection circuit" — an honest disclosure that the term is
  the author's own branding, not a claim that Stanford coined it,
  read fairly rather than flagged as a false attribution. **The real
  cross-project finding**: the article's "reflection circuit"
  (Generator → Evaluator → Router, loop until approved) is structurally
  the same mechanism as the Evaluator-optimizer pattern this project
  built literally one round earlier from a completely different primary
  source, Anthropic's own "Building Effective Agents" — two independent
  sources converging on the identical pattern. Checked `evaluator_
  optimizer.py` directly: it only ever threads the single most recent
  feedback string forward, so it was never actually exposed to the
  article's own named failure mode ("you have dumped forty thousand
  tokens of failures into the prompt... the model gets confused by its
  own bad code") — a real, specific, buildable gap. Checked `/builds/`
  first: `managed-session-log/compaction_loss_check.py` (built from an
  unrelated earlier round) already has the right verification primitive
  (does a compaction preserve every failed attempt's own reason) but
  nothing combined it with a live trigger-and-compress loop. **Built**:
  `orchestrator-evaluator-primitives/compressing_evaluator_optimizer.py`
  — extending the existing build (same pattern family, not a new
  directory): accumulates the real growing failure transcript between
  compressions (reproducing the article's own described problem on
  purpose), triggers compression at a configurable consecutive-failure
  threshold, and verifies the compression's output against `managed-
  session-log`'s own check (copied in unmodified) before trusting it —
  raising `CompressionDroppedAReason` on a lossy summary rather than
  silently wiping the history anyway. 8 new tests pass (17/17 across
  the whole build, up from 9), including proof the raw context
  genuinely grows before the threshold fires, the consecutive-failure
  counter correctly resetting after a compression, a lossy `compress_fn`
  rejected and a faithful one accepted, and a generator that can only
  succeed by reading a fact back out of the compressed summary — proving
  the summary is genuinely usable as input, not a bookkeeping artifact
  that merely doesn't crash. No bug found in this round's extension,
  stated plainly rather than manufactured.
- **All three of that round's own suggested next-moves done in one
  round, not a subset.** Addendum in
  `/notes/stanford-cs329a-reflection-circuit-analysis.md`. (1)
  **Same-day — `run_compressing_evaluator_optimizer()` wired into
  `/builds/policy-control-plane/policy/payload_optimizer.py` as an
  opt-in mode** (`optimize_payload_for_allow_with_compression()`), so a
  long negotiation against that build's real `PolicyEvaluator` doesn't
  grow unbounded either — `compressing_evaluator_optimizer.py`/
  `compaction_loss_check.py` copied in unmodified. The default
  `compress_fn` groups rejections by their CORE evaluator reason
  (identical across every payload the same policy rejects) rather than
  the full feedback text, so it's real compression — several rejections
  collapse into one line — not a no-op that only passes the loss check
  because nothing was ever deduplicated. 5/5 new tests pass, including a
  real `contracts=10 → 5` negotiation firing exactly one compression
  mid-run and still reaching ALLOW afterward. **A real bug found and
  fixed along the way**: the new `policy-payload-optimizer.md` concept
  file's first draft described its own imports with markdown links,
  which `okf-navigator`'s `navigate()` reads as a graph edge wherever it
  appears, not just under `## Consumers` — manufacturing a backward
  phantom edge, since `payload_optimizer.py` is the CONSUMER of those
  two modules, not their source. Caught by `test_okf_impact.py`'s own
  hop-2-only snapshot check disagreeing with the hand-verified set on
  the very next run; fixed by rewriting the sentence as plain backtick
  text, with no test-snapshot change needed once the phantom edge was
  gone. (2) **Within a week — the course's "robust verification" unit
  as its own mechanism**, `/builds/orchestrator-evaluator-primitives/
  robust_verification_gate.py`. The article's own worked Evaluator
  checks two things in a fixed order — does the candidate's code
  actually run in a real sandbox, and only THEN does an LLM judge it for
  semantic correctness ("checks the stack trace, not just the vibe") —
  an ordering nothing in this build's own `evaluator_optimizer.py`/
  `compressing_evaluator_optimizer.py` enforced. Checked `/builds/`
  first: `defender-loop-verifier` already does real subprocess
  detonation, but only for compiled ASan binaries checked for a known
  crash signature, not for gating a live generate-evaluate loop's
  semantic judgment behind a prior deterministic execution check — a
  genuinely different mechanism. `run_sandboxed()` is a real
  fresh-Python-subprocess execution (never an in-process `exec()`
  sharing this process's own state), and `gate_before_llm_judgment()`
  composes it with a caller-supplied semantic evaluator so the semantic
  evaluator is STRUCTURALLY unreachable on a deterministic failure — the
  function returns on the failure branch before the line that would
  call it. 10 new tests pass (27/27 across the whole build, up from 17),
  including a real crashing candidate producing a real Python traceback
  (the actual exception type and message, never a fabricated string)
  versus a real timeout producing no fabricated trace at all; a
  call-counter proof the semantic evaluator is called exactly zero times
  on a crash/timeout and exactly once on a clean run; a semantic
  evaluator still allowed to reject code that ran cleanly but printed
  the wrong value (running is necessary, not sufficient); and — wired in
  as a real `evaluate_fn` for `run_evaluator_optimizer()` — a generator
  that first proposes code raising a `KeyError`, reads the real stack
  trace threaded back as feedback, and fixes itself on the second
  attempt, proving the deterministic gate's feedback genuinely composes
  with the pre-existing feedback-threading property. No bug found in
  this round's build. (3) **2-3 weeks — a live discrimination test for
  `compaction_loss_check.py`'s own stated limitation**, added to the
  module's canonical home, `/builds/managed-session-log/
  test_compaction_loss_check.py` (the module is copied unmodified into
  two other builds too, but this project keeps one authoritative test
  suite per shared primitive rather than triplicating it). The module's
  own docstring already claimed a reworded-past-recognition reason can
  false-flag, but nothing had demonstrated it. A hard paraphrase
  conveying the identical real-world fact in genuinely different
  vocabulary — confirmed via a direct set-intersection check to share
  zero significant words with the original reason, not assumed — is
  false-flagged as lossy, while the existing mild paraphrase (same core
  words, reordered/extended) correctly isn't: same underlying fact, two
  wordings, two different verdicts, purely a function of lexical
  distance from the original — the real, demonstrated boundary of a
  lexical-overlap check, stated as a limit rather than hidden. 3 new
  tests pass (11/11 in this file, 32/32 across the whole build, up from
  29). All three moves' own full suites re-run end to end to confirm
  zero regression: `orchestrator-evaluator-primitives` 27/27,
  `policy-control-plane` 109 unittest-discovered tests plus its two
  custom-runner checks, `managed-session-log` 32/32.
- **Deep analysis + new build from a 135MB zip upload: a full checkout of
  OpenCode** (`anomalyco/opencode`, "the open source AI coding agent,"
  v2.6.7, MIT, 20,676 files) — the largest raw upload this project has
  analyzed to date. Full write-up in
  `/notes/opencode-codemode-handoff-analysis.md`. Measured the zip
  listing before extracting anything (no `node_modules` bloat; a real,
  actively-developed multi-language monorepo — TS core/server/CLI/TUI +
  a Rust desktop app). Dispatched a research agent to verify identity
  facts rather than trust training knowledge: `anomalyco/opencode` is
  confirmed the real, current repo — OpenCode began as `sst/opencode`
  (the SST team), which rebranded to **Anomaly Innovations, Inc.** (same
  founders) and moved the project to the `anomalyco` org, confirmed via
  OpenCode's own Terms of Service naming that entity; star count is real
  and large but unsettled across sources (~219,400 as of the most recent
  figure found, October 2026, reported as a plausible floor rather than
  an exact current count); "Rune," named in the repo's own README, is
  confirmed real — the desktop app's new Rust-based runtime, shipped in
  OpenCode 2.6.0 (~Dec 17, 2026), consistent with this zip's own v2.6.7.
  Per this project's established large-codebase discipline (`morluto/rea`,
  `bytedance/deer-flow`, `deepseek-ai/deepseek-harness`), read one
  concrete, fully-specified mechanism in full rather than surveying the
  whole stack: `packages/core/src/codemode/job.ts` (329 lines),
  `handoff-signal.ts` (46 lines), and the relevant `parkSaved`/
  `savedRun`/`discardSaved` state machine in `tool.ts`. **What it does**:
  a long-running tool call blocks on its result up to a timeout (2
  minutes by default); if the work finishes in time it returns directly
  (with no notice ever possible for this path — confirmed by reading
  `deliver()`'s call sites, not assumed); if not, the call detaches into
  the background with an explicit "moved to the background... don't
  poll, sleep, or run it again" message, and its real result is delivered
  later as a synthetic notice injected into the session — with a
  deterministic notice id (reused across a restart, never duplicated)
  and a `closed` check that suppresses any notice for a torn-down
  session. A real, precisely-read distinction: `finish()` routes *any*
  interrupt-only failure of the original (not-yet-backgrounded) call
  through `parkSaved` before failing the local caller with "Interrupted
  by server restart" — an interrupted in-flight call is never settled as
  a plain cancel, and `discardSaved` (only ever acting on handoffs that
  were actually saved) is what lets an abandoned park eventually resolve
  rather than hang forever. `handoff-signal.ts`'s separate `ServerHandoff`
  TTL signal gives genuinely different advice for a different case ("run
  it again after the restart" for work that never started, vs. "don't...
  run it again" for work already in flight) — read directly rather than
  conflated. **Checked `/builds/` first**: `agent-checkpoint-layer`
  checkpoints one linear workflow's fixed stages, `managed-session-log`
  is about what the model sees in context, `run-terminal-ledger` gives
  idempotent terminal-outcome confirmation across racing writers — none
  of them reproduce this specific block/timeout/background/
  restart-park/resume/notice lifecycle. **Built**:
  `/builds/blocking-background-handoff/` — a standalone, dependency-free
  Python reimplementation (independently reconstructed from reading the
  real source, not ported from Effect) of `block()`'s two-path return,
  deterministic/idempotent notice delivery (SQLite `UNIQUE`-enforced),
  and three structurally distinct endings (`cancel(caller=True)` loud,
  `cancel(caller=False)` quiet/no-notice, `park_for_restart()`/
  `discard_parked()` for a restart interruption that is never mislabelled
  "cancelled" — the latter refusing to run on a job nobody explicitly
  parked). Proven with two genuine separate-process crash scenarios, not
  mocked ones: the real work runs as a detached OS subprocess
  (`start_new_session=True`), a harness process reaches either
  "backgrounded" or an explicit park then calls `os._exit(1)` with no
  cleanup, and a brand-new process's `resume_at_boot()` reattaches via
  the durably-persisted recovery descriptor and delivers exactly one
  notice with the TRUE final outcome — plus a second resume call proven
  to be a safe no-op, and a narrow-race case where the first process
  itself delivers the notice moments before crashing, confirmed not to
  double it. **A real bug found and fixed on this build's own first test
  run, not assumed correct from the design**: the background watcher
  thread unconditionally settled and notified on completion regardless
  of whether the call had actually timed out into "backgrounded" —
  caught by `test_finishes_within_timeout_returns_directly` failing (a
  notice existed where the real source's own control flow says one
  structurally cannot), fixed by only making the timed-out-into-
  background path eligible to ever produce a notice. A second, smaller
  bug (SQLite objects can't cross threads by default) was caught by the
  very first run and fixed with `check_same_thread=False` plus a single
  `RLock`. 13/13 tests pass, stable across repeated runs.
- **All three suggested next-moves on `blocking-background-handoff` done
  in one round, not a subset.** Addendum in
  `/notes/opencode-codemode-handoff-analysis.md`. (1) **Same-day — wired
  into `/builds/managed-session-log/`**: a new `on_notice` hook on
  `BlockingHandoff`/`resume_at_boot()` (fires exactly once per job, only
  on a genuine non-duplicate delivery) is bridged, via a new
  `background_handoff_bridge.py`, to
  `SessionStore.emit_event(kind="async_tool_result")`, so a backgrounded
  tool call's eventual real result lands as a real, retrievable session
  event instead of a separate notices table — proven with a genuine
  cross-process crash+resume (`os._exit(1)`, no cleanup) producing
  exactly one session event, a second resume proven not to duplicate it.
  **A real bug found while integrating, not assumed working**:
  `SessionStore` had no `check_same_thread=False`/lock, so `emit_event()`
  called from `handoff.py`'s own background watcher thread crashed with
  `sqlite3.ProgrammingError` — the identical bug class the original round
  already found and fixed in `JobStore`, found and fixed a second time in
  a different store it now had to integrate with, same fix. (2) **Within
  a week — `server_handoff.py`**: `ServerHandoff`, ported directly from
  the real `handoff-signal.ts` (`begin()`/`clear()`/`active()`, default
  TTL 120 seconds matching the real source), wired as an optional
  `handoff_signal` parameter on `BlockingHandoff.start()` — while active,
  a brand-new call is refused outright with the real refused-message text
  ("run it again after the restart") and never persists a job row at all,
  since nothing happened yet, unlike a call already in flight. Locked in
  with a dedicated test that the refused message and the already-
  backgrounded `DONT_POLL_TEMPLATE` message ("don't... run it again") can
  never say the same thing — the real source's whole point. (3) **2-3
  weeks — wired into `/builds/interface-lift-toolkit/`'s tool registry**:
  `background_tool_wrapper.py`'s `register_backgroundable_tool()` derives
  the real schema from the wrapped function (unchanged for the model) but
  dispatches through the real block-then-background mechanism — a fast
  call returns transparently, a slow one returns the real don't-poll
  status for that turn, with the eventual real output delivered later via
  the same notice mechanism. Proven end-to-end through `toolkit/loop.py`'s
  real `run_agent()` against a mocked Anthropic client (this project's
  standing dispatch-loop-testing convention): the loop never hangs on a
  deliberately slow tool. **A second real bug found while integrating,
  not assumed working**: `JobStore.upsert_job()` always assumed `output`
  was a plain string (true of every fixture in the original build), but
  this toolkit's real tools return dicts —
  `sqlite3.ProgrammingError: type 'dict' is not supported` on the very
  first real run. Fixed in the shared `handoff.py` itself (JSON-encode
  `output` for storage only when it isn't already a string, leaving the
  plain-string case byte-for-byte unchanged) rather than papered over in
  the wrapper, since any future caller with a non-string tool output
  would hit the identical crash. Every pre-existing test in all three
  builds `handoff.py`/`server_handoff.py` are now copied into was re-run
  after both fixes — zero regression throughout. `interface-lift-toolkit`'s
  `okf_knowledge/` bundle gained three new concept files for the
  copied-in modules; `/builds/okf-navigator/drift_check.py` caught one
  real, immediate omission on the first run
  (`background_tool_wrapper.py`'s own real import of `toolkit/registry.py`
  wasn't yet listed there) — fixed, then re-confirmed clean across all
  four of this project's real `okf_knowledge/` bundles.
- **Deep analysis + new build from a bare zip upload: `ZCode-main.zip`**
  — a real, large (226MB, 21,393 files), actively-dated (v4.2.0,
  updated every few days per its own README changelog) Apache-2.0
  AI coding workbench — desktop app, browser interface, and a
  terminal Agent CLI/runtime, a genre this project has already analyzed
  several instances of (OpenCode, DeepSeek Harness, Zerolang). Full
  write-up in `/notes/zcode-command-inbox-analysis.md`. Measured first:
  `package.json` has `name`/`version`/`license` but `repository`/
  `homepage`/`author` are all `null` — a real internal/commercial
  product captured as a source snapshot, not an open-source project
  with its own public repo to cross-check against. Per this project's
  established large-codebase discipline (`morluto/rea`, `bytedance/
  deer-flow`, `deepseek-ai/deepseek-harness`, `vercel-labs/zerolang`),
  read one concrete, fully-specified, already-tested mechanism in full
  rather than survey all 21,393 files:
  `apps/zcode-cli/packages/bootstrap/src/zcode-protocol-v4/
  command-inbox.ts` (623 lines) plus its own real 973-line, 34-test-case
  test file, read by name in full before deciding what to reproduce. A
  real, substantial idempotent command-admission mechanism: three
  strictly separated fact tiers (`inFlight`/`liveInputs` pinned and
  never evicted; only `settled` subject to a bounded 512-entry
  per-session LRU) — the real source's own comment names the bug this
  prevents directly ("the old single-table LRU would, under >512
  entries of churn, evict a command still executing... a later query
  returns unknown, the retry executes it again"); a content-addressed
  request-identity hash with an explicit field-exclusion set, fixing a
  second real, documented bug (a Host-injected field like
  `additionalDirectories` legitimately changing between retries,
  observed in a real E2E test, must not make the identical underlying
  request look like a conflicting new one); and a two-level FIFO async
  gate (`AsyncGateRegistry`) where a per-session gate is held across the
  WHOLE lifecycle from admission through `settle()`, serializing real
  execution order within one session while different sessions run fully
  in parallel. Checked `/builds/` first: `policy-control-plane/
  execution_ledger.py` tracks one action's status, not a three-tier fact
  store serving many concurrent retried commands; `subagent-admission-
  pool` caps *how many* things run concurrently, not idempotent
  re-admission of a retry; `run-terminal-ledger`/
  `fingerprinted-ledger-prereg` give idempotent terminal confirmation
  for a different problem (racing writers believing they won a takeover),
  with no pinned-vs-bounded tier separation or session-level execution
  serialization; `blocking-background-handoff` is the nearest relative
  (also read from a real coding-agent harness's source) but solves a
  different problem (one long-running call backgrounding, not
  admission/dedup of many retried commands against each other). Nothing
  in this project's portfolio reproduces this specific combination.
  **Built**: `/builds/command-inbox/` — a standalone, dependency-free
  Python reimplementation (`threading.Event` chains in place of the real
  source's Promise chains), with one deliberate, stated adaptation: a
  per-call `exclude_fields` parameter in place of ZCode's own hardcoded,
  `createSession`-specific field set, since a generic inbox has no fixed
  notion of which command type that applies to. **Two real bugs found
  in this round's own first-draft TEST SUITE, not the module, both
  caught by isolating hung tests with per-class `timeout` runs rather
  than reading the code for the answer**: a self-induced deadlock from
  churning 600 filler commands through the SAME session a deliberately
  unsettled command was holding the session gate against (correctly
  impossible under the real, intended serialization guarantee — fixed
  by admitting the "still running" command *after* the churn, which
  both avoids the deadlock and is a stronger proof of the same property,
  matching the real test's own name, "新 in-flight" / a *new* in-flight
  command); and a false conflict from reusing one command id with
  differing payloads across iterations (correctly a real conflict, not
  a retry — fixed by using distinct command ids for churn traffic).
  23/23 tests pass, stable across 5 repeated runs, including real
  concurrent `threading.Thread` instances (not simulated sequentially)
  for every timing-sensitive property: two real threads sharing exactly
  one final result on the same key, `query()` blocking rather than ever
  reporting "unknown" for a genuinely in-flight command, three real
  threads executing in strict per-session admission order, 20 real
  threads producing a strictly monotonic and unique `admission_seq`
  within one session, and a different session proceeding and settling
  its own command in well under the time the first session's command is
  deliberately held open. Deliberately not built: ZCode's own revision/
  log-epoch optimistic-concurrency CAS protocol and row-targeting guard
  (specific to its own real-time collaborative-editing session protocol,
  not generalizable) and a durable-fallback lookup chain for a command
  evicted from the in-memory settled LRU (named as a real next move
  instead, composing with `/builds/managed-session-log/` the same way
  `/builds/blocking-background-handoff/` already does).
- **All three suggested next-moves on `command-inbox` done in one
  round, not a subset.** Full writeup in that build's own README's "All
  three next moves done, not a subset" section, cross-referenced from
  `/notes/zcode-command-inbox-analysis.md`. **Same-day — wired into
  `/builds/managed-session-log/`**: a new `on_settle` constructor-level
  hook on `CommandInbox`, the same shape as `blocking-background-
  handoff`'s own pre-existing `BlockingHandoff(on_notice=...)` — fires
  once per real (non-duplicate) `settle()`, with the original
  `session_id` and only after the session FIFO gate releases, so a slow
  hook never holds up the next command admitted in the same session.
  `command_inbox.py` copied in unmodified; a new
  `command_inbox_session_bridge.py` wires `on_settle` to
  `SessionStore.emit_event(kind="command_settled", ...)`, so a
  command's real final fact becomes a durable, retrievable session
  event instead of living only in this module's in-memory `settled`
  dict. 6 new tests, zero regression on `managed-session-log`'s 36
  pre-existing ones. **Within a week — the real durable-fallback lookup
  chain**: a new `fallback_chain` constructor parameter, consulted in
  fixed priority order (matching the real source's own transcript/
  timeline/child/discarded chain) only on a full in-memory miss, with a
  hit warmed back into the settled LRU so a second resolution of the
  same id doesn't need to consult durable storage again —
  `_check_conflict`/`_lookup` refactored onto a shared `_resolve_entry()`
  helper so both benefit identically. A fallback that can recover the
  original `request_identity` still correctly catches a genuine
  conflict against an evicted command id reused with a different
  payload; one that can't still safely replays an ordinary duplicate, a
  real, honestly tested scope limit stated plainly rather than hidden.
  8 new tests (31/31 total, up from 23, stable across 5 repeated runs).
  **A real bug found and fixed in this round's own first test draft,
  not the module**: churning filler commands through `handle()` without
  ever calling `settle()` on them left every one pinned in-flight
  forever AND holding the per-session FIFO gate open, deadlocking every
  later call on the same session — caught by the test run itself
  hanging past its own timeout, fixed by making every churn command
  genuinely settle. **2-3 weeks — wired into `/builds/
  interface-lift-toolkit/`'s tool registry**: a new
  `admission_backgroundable_tool.py` uses the call's own content hash
  (`request_identity(DISPATCH_CLIENT_ID, fn.__name__, kwargs)`) as the
  command id, since `toolkit.loop.run_agent()` has no separate stable
  request id of its own — the model's `tool_use.id` never reaches the
  registry layer at all. A brand-new call starts the background job
  exactly like `background_tool_wrapper.py`'s own
  `call_with_background_handoff` does; a retried duplicate skips
  `start_in_thread()`/`handoff.start()` entirely and reuses the existing
  job_id, relying on `handoff.block()`'s own already-proven idempotency
  (a second notice-delivery attempt for the same job id is a safe
  no-op) so two callers blocking on one shared job never double-run the
  function and never double-deliver a notice. 15 new checks, all real
  `threading.Thread` races for the two cases needing genuine
  concurrency: a retry racing in while the first call is still
  backgrounded reuses its job_id with zero re-execution and exactly one
  real notice delivered; a retry after the first call fully completed
  returns the same cached real output; two different tool calls run
  fully in parallel, proving the one shared admission bucket never
  serializes real work; and the same dedup holds through the real
  mocked-Anthropic dispatch loop. **A second real bug found and fixed
  on the very first run, not assumed correct from the design**: the
  module's own `decide()` closure that generates each new `job_id` was
  defined but never actually passed to the `CommandInbox` constructor —
  fixed by moving `job_id` generation into a standalone, module-level
  `admission_decide()` function a shared `CommandInbox` is meant to be
  constructed with, rather than a per-call closure that was never wired
  in. Stable across 4 repeated runs; zero regression across all four of
  the toolkit's pre-existing suites. Two new `okf_knowledge/` concept
  files plus three existing ones' Consumers sections updated for the
  new real edges; `/builds/okf-navigator/drift_check.py` confirmed zero
  drift across all four of this project's real `okf_knowledge/` bundles
  afterward.
- **A second round of `command-inbox` next-moves, all three done in
  one round.** Full writeup in that build's own README and
  `/notes/zcode-command-inbox-analysis.md`. **Confirmed stability** —
  `test_admission_backgroundable_tool.py` and `test_command_inbox_
  session_bridge.py` run together (3 combined runs, plus 3+3
  individually), zero flakes. **Closed the loop between the first
  round's same-day and within-a-week moves, for real** — before this
  round, the write side (every settle logged durably) and the read
  side (a fallback chain on an in-memory miss) had each been built and
  tested, but never actually composed: the within-a-week round's own
  fallback tests used a synthetic in-memory `dict`, never
  `managed-session-log`'s real SQLite-backed `SessionStore`. Closing
  this needed `command_inbox.py`'s own `on_settle` hook widened from 3
  args to 4 (`request_identity` added) — a deliberate, documented
  backward-INCOMPATIBLE extension of a hook that shipped just one
  round earlier, stated plainly in the module's own docstring rather
  than hidden, with the one existing caller updated to match and the
  pre-existing 31-test suite staying green with zero changes needed
  (it never called `on_settle` directly). `command_inbox_session_
  bridge.py`'s `make_session_backed_inbox()` now wires BOTH the write
  path and a new `make_fallback_from_session_store()` read path onto
  the SAME `CommandInbox`, so an evicted command resolves by reading
  back the SAME durable event this module itself wrote when it first
  settled — a real round trip through SQLite, not two independently-
  tested halves taken on faith to compose. 4 new tests (46/46 across
  the whole `managed-session-log` build, up from 36), including the
  sharpest proof: a BRAND NEW `CommandInbox` instance sharing nothing
  but the same `SessionStore` with the one that originally settled a
  command correctly recovers it purely from durable storage — the real
  process-restart case this mechanism exists for. **Wired into
  `/builds/trading-jarvis/`'s own tool-dispatch loop, a genuinely
  different dispatch shape than the first round's `ToolRegistry`** —
  `_run_tool()` is a plain `if name == "...":` chain, so there was no
  schema-derivation layer to wrap, only the call site inside
  `ask_jarvis()`'s loop. A new `jarvis_command_inbox.py` scopes one
  `CommandInbox` to one `ask_jarvis()` conversation at a time, never a
  module-level global shared across unrelated conversations. **A real
  field-collision risk found by reading `jarvis_memory.remember_
  preference()` BEFORE writing any admission code, avoided by design
  rather than caught by a failing test afterward**: that tool's own
  return dict already carries a `"status"` key (the memory record's
  own live/superseded status), which CommandInbox's own duplicate-ack
  `"status": "duplicate"` marker would otherwise silently overwrite on
  every retry — avoided by always nesting the real result under a
  dedicated `"cached"` key instead of merging it into the ack at all.
  11 new tests in `test_jarvis_command_inbox.py` (96/96 across the
  whole build, up from 85, zero regression): a retried
  `remember_preference` call (this build's two write-side-effect
  tools mint a brand-new random `memory_id` on every call) reuses the
  exact same `memory_id` with its real `"status"` field confirmed
  untouched; a DIFFERENT conversation's identical request is
  deliberately NOT deduped against the first, proving the scoping is
  real; a retried read-only tool returns an identical cached result
  harmlessly; and the full mocked-Anthropic dispatch loop, with the
  model calling `remember_preference` twice across two turns of one
  conversation, produces exactly one real memory record. No bug found
  in this round's wiring, stated plainly rather than manufactured —
  the one real risk here was caught by reading the code first. Two
  new `okf_knowledge/` concept files added; `/builds/okf-navigator/
  drift_check.py` confirmed zero drift across all four of this
  project's real `okf_knowledge/` bundles afterward (74 modules total,
  up from 72).
- **Deep analysis + new build from a bare zip upload plus a blog URL:
  "ArchFlow — AI-Native System Architecture Platform"** (Narender
  Keswani) — a real, substantial, actively-maintained FastAPI/React/
  Yjs/LiteLLM platform (426 files), confirmed live via `git ls-remote`
  against `narender-rk10/ArchFlow`. Full write-up in
  `/notes/archflow-analysis.md`. CC BY-NC-ND 4.0 — stricter than most
  sources this project analyzes (no derivatives, no commercial use),
  copyright matching the blog's own credit exactly, no
  misattribution. Every specific, checkable claim in the blog held up
  exactly on direct measurement: "49 MCP tools" (grepped —
  `mcp_remote.py`'s real OAuth 2.1 Streamable HTTP server has exactly
  49 `@mcp.tool()` decorators, not the separate 22-tool stdio server);
  "10 AI providers via LiteLLM" (exactly 10 real `PROVIDERS` dict
  entries, with a real understatement inside that exact count —
  `openrouter` alone covers hundreds of models, `openai_compatible`
  covers any OpenAI-shaped endpoint); all five named security
  mechanisms (scrypt, HttpOnly/SameSite cookies, a trusted-Origin CSRF
  check, AES-256-GCM-encrypted org AI keys, SHA-256-hashed tokens, and
  the repository-analysis SSRF guard running in a timed worker process)
  checked directly against code, not prose. The real OpenSpec hand-off
  shells out to the genuine, independent `@fission-ai/openspec` npm
  package rather than reimplementing it — an honest architecture.
  **The central finding**: the blog's own single most vivid example —
  "Capture requirements from web chat, Slack, Telegram, WhatsApp, or a
  Google Meet call where the ArchFlow agent listens, asks questions
  and updates the canvas live while sharing it on screen" — overstates
  what's built, checked channel by channel: Slack is real only as an
  outbound notification webhook (the only two real inbound webhook
  routes anywhere in the backend are both for Jira); Telegram and
  WhatsApp aren't real ArchFlow channels at all, appearing only as
  drawable architecture-diagram components representing OTHER systems'
  messaging integrations; and the real Google Meet mechanism
  (`meetings.py`) is asynchronous transcript/recording upload-and-
  review ("nothing is applied by the upload" until a human accepts it),
  not a live, in-call listening presence. A secondary, lighter-checked
  finding: "everything the UI can do, an MCP client can do" doesn't
  hold at a simple count level (190 real REST endpoints vs. 49 MCP
  tools), reported as a simplification rather than a precise
  refutation. Credited but not built: `ops.py`'s real atomic-batch,
  field-level optimistic-concurrency, soft-delete/restore/purge, and
  stale-link-tracking mutation pipeline — a second build from the same
  source in one round would be disproportionate next to the sharper
  SSRF finding below. **Built**: `/builds/pinned-ssrf-guard/` — checked
  `/builds/` first and found a real, previously-left-open gap: an
  earlier round (`/builds/surface-coverage-guard/`, from Linkly's own
  `src/oauth/ssrf.ts`) had already found and credited this exact DNS-
  rebinding-safe connection-pinning pattern once, but explicitly left
  it unbuilt ("None of these three were reimplemented here" — now
  corrected in place with a forward pointer, per this project's
  correct-yourself-in-public rule). ArchFlow's own `codegraph/
  sources.py` (read in full, 215 lines) gave a second, independently-
  specified, non-OAuth-coupled worked example worth actually building:
  a standalone, dependency-free Python reimplementation (not copied,
  per the CC BY-NC-ND NoDerivatives term) of public-address validation
  (rejecting a host if ANY resolved address is non-public, not just the
  first), a `PinnedTarget` type whose own `pinned_connect()` has no
  hostname or resolver parameter at all — confirmed directly via
  `inspect.signature()`, making re-resolution structurally impossible —
  and a `git clone` command builder matching ArchFlow's own documented
  `http.curloptResolve` flag and version gate. Deliberately more
  permissive than ArchFlow's own narrower rule: a non-default port is
  allowed as long as the resolved address is still public, since the
  port itself isn't what makes a target unsafe. **Proven with the
  demonstration that actually matters**, not just plausible design: two
  real local TCP servers and a resolver stub that answers differently
  on a second call (exactly what a rebinding DNS server does) show the
  module's own pinned path always reaches the legitimate server, while
  a **naive, re-resolving** approach built in the same test — the real
  mistake this module's design avoids — genuinely lands on the
  attacker's server the instant it makes that second resolver call.
  30/30 checks pass, stable across 5 repeated runs. **Three real issues
  found and fixed in this round's own test suite, not the module, each
  caught by actually running the tests**: an assertion for a port
  restriction the module deliberately doesn't enforce; a rebinding demo
  that first tried routing a loopback test-server address through the
  module's own (correctly strict) full validation, which rightly
  refused it; and a genuine `ConnectionRefusedError` from reusing
  single-accept test servers across two separate demonstrations, fixed
  by giving each its own fresh server pair. Deliberately not built:
  TLS/SNI handling (the pinning property holds identically with or
  without TLS) and a live end-to-end pinned `git clone` through a real
  git-smart-HTTP server (command construction and the version gate are
  proven directly instead).
- **Deep analysis + new build from a pasted screenshot: "12 GitHub Skills
  That Turn Claude Code Into an Entire Company"** (Adarsh Subham, Medium)
  — an org-chart infographic attaching a specific GitHub star count to
  each of 12 role labels (Co-founder, Product manager, Designer, Design
  director, Marketing team, SEO agency, Sales team, Support desk, Legal
  desk, Executive assistant, Company brain, The C-suite), totaling a
  claimed "700K+ GitHub stars." Full write-up in
  `/notes/github-skills-entire-company-analysis.md`. The article itself
  and a found mirror (`contardi.eu`) were both unreachable from this
  sandbox — the standing egress restriction, now extended to both
  domains — so every figure was read directly off the screenshot
  (cropped and upscaled 4-20x with ImageMagick for legibility) rather
  than the article's prose. Three of the twelve roles resolve to one
  real, singular project each with near-exact star-count matches on or
  near the infographic's own stated "14 Dec 2026" check date: `gstack`
  (Garry Tan, claimed 144k vs. 142,958 independently dated the same
  day), `pbakaus/impeccable` (Design director, claimed 126k, already
  independently verified by this project in an earlier round), and
  `coreyhaines31/marketingskills` (Marketing team, claimed 66k, also
  already independently verified here). `gstack` was cloned and read in
  full — MIT-licensed, copyright Garry Tan, matching its attribution
  exactly — revealing an unusually rigorous public self-benchmark ("We
  test gstack in public against the same model without it, and remove
  skills that lose"), with five real skills removed on honestly-
  reported, confidence-interval-bearing evidence, including one case
  where the plain baseline tied or slightly beat gstack itself (82 of
  120 bugs fixed with `/qa` against 83 of 120 without) — credited
  directly, the same honest-negative-result class as Jev's own Bitcoin
  test and `i-have-adhd`'s FAIL gate. Its real destructive-command
  guard discloses genuine production replay statistics (930 of 948
  known-destructive commands caught; 981 of 253,084 known-harmless ones
  false-positived) for the same mechanism class this project's own
  `/builds/claude-code-mods/blast-radius` independently built and unit-
  tested at a much smaller scale. Three conflicting secondary-source
  skill counts (35/31/23) were resolved cleanly by direct measurement:
  the real clone's own docs state "all 64 shipped top-level skills,"
  matching a direct count of 65 `SKILL.md` files once the docs' own
  stated exclusion (the root `/gstack` router "tracked separately") is
  applied — stale crawl snapshots of a fast-moving project, not
  disputed analyses. **One entry has a real, substantial count
  mismatch, not a timing artifact**: "Designer" / UI UX Pro Max claims
  104,000 stars, but a source dated to the exact same "14 Dec 2026"
  check date puts the real `nextlevelbuilder/ui-ux-pro-max-skill` count
  at 163,486 — a ~36% understatement, the second time this project has
  independently found this same repo undercounted on a different axis
  (an earlier round found its real style/palette/font-pairing counts
  higher than a different video's stated figures). **Three entries use
  generic, unlinked labels matching many real, unrelated projects**:
  "SEO agency" / Claude SEO (at least 8 independently-authored repos,
  one of them, `AgriciDaniel/claude-seo`, independently indexed at
  three different sub-skill/sub-agent counts across different crawl
  snapshots of the same repo), "Executive assistant" / Google Workspace
  CLI (the sharpest case — the official `googleworkspace/cli`'s
  32,894-star count is a near-exact match to the claimed 33,000, but
  the same bare label also surfaces a structurally unrelated real
  candidate, a `google-workspace-cli` sub-skill folder living inside a
  completely separate 435-skill marketplace, proving a close numeric
  match to one candidate doesn't by itself resolve which project a
  label names), and "Product manager" / PM Skills (at least 7
  independently-authored repos). **One entry resolves uniquely via a
  distinctive qualifier with its own secondary finding**: "The
  C-suite" / "Claude Skills · 435" narrows to exactly one repo,
  `alirezarezvani/claude-skills`, whose own CLAUDE.md states "435
  production-ready skills" as of Dec 3 2026 even though that same
  repo's public GitHub title is stale at "410" — a cross-surface
  mismatch within the matched project, already covered by this
  project's existing `/builds/self-pitch-fact-check/`, not rebuilt.
  **A real cross-role overlap found only by reading two labels'
  candidates together**: one of PM Skills' own real candidates,
  `rampstackco/claude-skills-pm`, describes itself as "a PM-focused
  12-skill curated subset of claude-skills" — i.e. a subset of the same
  `alirezarezvani/claude-skills` independently matched for the separate
  "The C-suite" role, with the infographic presenting both as unrelated
  departments carrying two separate, unreconciled star-count claims.
  **A real internal inconsistency in the source's own tool choices**:
  `anthropics/knowledge-work-plugins` (Apache 2.0, cloned and
  confirmed) is the genuine source behind the three "Anthropic plugin —
  OFFICIAL" rows (Sales/Support/Legal), correctly reflecting three
  distinct official plugins rather than one repo triple-counted — but
  that same repo also ships an official `marketing/` and
  `product-management/` plugin of its own, which the infographic
  passed over in favor of third-party tools for exactly those two
  roles, with no stated reason visible. **Built**: checked `/builds/`
  first — `skill-repo-registry-check`, `curriculum-link-auditor`,
  `listicle-integrity-checker`, `self-pitch-fact-check`, and
  `partial-capture-count-check` all assume a specific, already-
  identified repo to check a claim against; none handle a bare label
  with no repo URL at all, where the first question is whether it
  names one project — a genuinely new gap —
  `/builds/label-referent-resolver/`: `resolve_label_referent()`
  classifies a label into `NO_CANDIDATES_FOUND`, `UNIQUELY_IDENTIFIED`
  (with a tolerance-based match/overstate/understate verdict against
  any available star count, direction always named), or
  `AMBIGUOUS_MANY_CANDIDATES` (after collapsing any candidates the
  caller has explicitly marked as the same underlying project), plus
  `find_cross_label_overlaps()` for the PM-Skills/Claude-Skills-435
  shape of finding. The module never calls a search engine itself —
  the caller supplies the candidates it already found, the same
  caller-supplies-what-it-knows discipline as `pitch_cost_disclosure_
  check`'s feature keyword. 35/35 tests pass, every fixture drawn from
  this round's own real research rather than synthetic data, including
  an exact-tolerance-boundary check proving the 15% threshold is real
  rather than cosmetic. No bug found in this module's own first draft,
  stated plainly rather than manufactured.
- **Same-day move on `label-referent-resolver`: wired into
  `/builds/listicle-integrity-checker/` as a fourth check**, per direct
  request. `label_referent_resolver.py` copied in unmodified (same
  cross-build convention as every other interface in this project);
  `Entry` gained an optional `candidates` field (`None` means "not
  researched yet," a different, lighter condition from `candidates=[]`,
  "researched, found nothing" — itself a real `NO_CANDIDATES_FOUND`
  finding), and a new `check_referent_resolution()` wires into `Report`/
  `audit()` as a fourth category alongside the three pre-existing checks
  (self-reference, link collisions, metric regressions). Proven against
  the exact three real cases from the 12-GitHub-Skills round that
  motivated building `label-referent-resolver` in the first place: the
  clean `gstack` match stays silent, the real UI UX Pro Max ~36%
  understatement is flagged, and the real 8-candidate Claude SEO
  ambiguity is flagged — plus a real subprocess CLI round trip (a JSON
  fixture carrying the new `candidates` field end to end) reproducing
  the same two findings the in-process tests do. 29/29 tests pass (22
  original + 7 new), zero regression on the pre-existing suite. No bug
  found in this round's wiring, stated plainly rather than manufactured.
- **Within-a-week move on `label-referent-resolver`: `find_cross_label_
  overlaps` extended to flag a `same_entity_as` relationship across
  labels, not just `subset_of`**, per direct request. `OverlapFinding`
  gained a `relationship` field naming which of the two was found —
  `subset_of` says a separate, smaller project is a curated subset of
  the other; `same_entity_as` says there is no second project at all,
  just the identical repository listed under a different descriptive
  name — a real distinction worth keeping, not a cosmetic rename.
  Proven against the real Google Workspace CLI / Claude Skills · 435
  case from the same round this module was built from: "Executive
  assistant"'s own real candidate set (the official `googleworkspace/
  cli`, a near-exact 32,894-star match; a `google-workspace-cli`
  sub-skill folder that isn't a separate repo at all but part of
  `alirezarezvani/claude-skills`; a genuinely unrelated 13-star project)
  stays `AMBIGUOUS_MANY_CANDIDATES` as before, and the new code path
  correctly reports a `same_entity_as` overlap against "The C-suite"'s
  own `alirezarezvani/claude-skills` match — a second real cross-label
  overlap finding, distinct from the PM-Skills/`subset_of` one already
  proven. A dedicated negative-control test confirms a within-label
  `same_entity_as` reference (used elsewhere to collapse two aggregator
  readings of one repo before judging ambiguity) is never mistaken for
  a cross-label overlap — only a reference crossing into a *different*
  label's own matched project counts. 42/42 tests pass (up from 35),
  re-synced unmodified into `/builds/listicle-integrity-checker/` with
  its own 29/29 suite re-confirmed unaffected (that build never calls
  `find_cross_label_overlaps`). No bug found in this round's extension,
  stated plainly rather than manufactured.
- **2-3-week move on `label-referent-resolver`: the complete, single
  12-role verdict table, done — not live `gh api`.** Per direct
  request. Live star-count lookups against the 12 external repos were
  tried and declined for the same reason `curriculum-link-auditor`
  already stated: this session's GitHub access is scoped to one repo,
  and minting push-capable credentials to 12 unrelated repos just to
  read star counts is disproportionate. Web search — this project's
  standing substitute for exactly this situation — completed the
  remaining 4 of 12 rows instead. `build_full_verdict_table.py`:
  "Sales team"/"Support desk"/"Legal desk" (all "Anthropic plugin /
  OFFICIAL," no numeric claim) each resolve uniquely to the identical
  single repo, `anthropics/knowledge-work-plugins` (~37,624 stars, OSS
  Charts, dated Dec 5 2026); "Company brain" / "Obsidian Skills"
  (claimed 59k) resolves `AMBIGUOUS_MANY_CANDIDATES` despite a
  near-exact match to the real official `obsidianmd/obsidian-skills`
  (~59,800) — the same lesson as the earlier Google Workspace CLI
  finding, now reproduced a second time: a dominant near-exact-match
  candidate doesn't by itself resolve a bare label when other
  genuinely distinct, if tiny, real repos also answer to it. **A real
  gap found purely by completing the table**: three labels resolving
  to the literal identical repo is a shape `find_cross_label_overlaps`
  couldn't detect before — its two existing relationship kinds both
  need a caller-supplied `subset_of`/`same_entity_as` candidate
  annotation, but here three labels' own `matched_candidate.name`
  values are simply, directly equal, no annotation needed to see it.
  Added a third relationship kind, `shares_matched_project`, grouping
  resolutions by their matched project directly, deduplicated so 3
  labels sharing one match produce exactly 3 unordered pairs, not 6 —
  found and correctly reported on the first real run, for 5 total
  overlap findings across all 12 roles (the 3 new + the 2 already
  proven). 33/33 new tests pass (75/75 total across the whole build,
  up from 42); `listicle-integrity-checker`'s 29/29 re-confirmed
  unaffected. No bug found in this round's extension, stated plainly
  rather than manufactured.
- **Deep analysis + new build from a pasted article: "Matt Pocock's
  Agentic Engineering Workflow"** (vijayasekhardeepak.com) — a different,
  conceptual piece from the same author/newsletter as an earlier round's
  `mattpocock/skills` repo walkthrough, confirmed genuinely new by
  content diff first (zero overlap in the specific skills discussed).
  Full write-up in
  `/notes/matt-pocock-agentic-engineering-workflow-analysis.md`.
  Confirmed real via web search: Pocock's own `sandcastle` tool (AFK
  sandboxed coding agents, announced on his own X account, matching the
  article's description closely). **Re-cloned `mattpocock/skills` fresh**
  specifically to check the article's "Procedure Skills vs Ability
  Skills" claim against primary material rather than the newsletter's
  paraphrase, via `.agents/invocation.md`: the real repo's own
  vocabulary is "user-invoked"/"model-invoked," not "Procedure"/"Ability"
  (zero hits for either term anywhere in the repo), and the article
  omits the one rule that actually makes the system safe — "nothing but
  the human can fire [a user-invoked skill]: no other skill can... it
  can never reach another user-invoked skill," enforced structurally via
  `disable-model-invocation: true` (Claude Code) / `policy.
  allow_implicit_invocation: false` (Codex), not developer discipline
  alone — plus a second, smaller real rule ("the Skill tool takes one
  skill per call... not one call with two names"), directly demonstrated
  by `grill-with-docs/SKILL.md`'s own real body. Also found: the
  article's "Matt Pocock introduces the distinction between tactical and
  strategic programming" misattributes a well-known, ~8-year-old
  Ousterhout dichotomy (*A Philosophy of Software Design*) — to Pocock's
  own credit, his real repo credits Ousterhout by name repeatedly rather
  than claiming the idea, so the misattribution is the newsletter's, not
  his; a real changeset in his repo additionally shows an earlier version
  of his `chief-of-staff` skill carried this exact framing and later
  **removed** it ("the schedules section and the tactical/strategic
  framing are gone"), an open finding about staleness, not resolved
  either way. **A real verification near-miss, caught and corrected
  before it became a claim**: a loosely-scoped grep briefly suggested
  `grill-with-docs` illegally calling two other user-invoked skills,
  contradicting the very rule stated in the same file — rereading both
  files in full showed this was a batched-shell-loop splicing artifact in
  this round's own check, not a real inconsistency; `domain-modeling` and
  `grilling` are genuinely model-invoked, confirmed directly in their own
  frontmatter and in `engineering/README.md`'s own bucketing. Credited:
  the article's "review the system, not just the code" section matches
  the real `retro` skill this project already vendored from the earlier
  Matt Pocock round almost exactly; its "mission" document (what/why/
  who/constraints/success criteria) structurally converges with this
  project's own pre-existing `/builds/agent-brief-grader/` (reason,
  boundary, done-condition), a real convergent finding, not a gap.
  **Built**: checked `/builds/` first — nothing models invocation-
  authority tiers for a skill/tool registry (`skill-md-validator`/
  `agent-md-validator` check frontmatter structure; `policy-control-
  plane`'s write tiers model write-action risk, a different axis) —
  `/builds/skill-invocation-authority-guard/`: the universal "only a
  human reaches a USER_ONLY skill" invariant, the one-skill-per-dispatch
  arity rule, and a text-level extractor parsing real `Call the Skill
  tool ...` instructions out of a skill's own body. Proven against real,
  verbatim text from `grill-with-docs`, `implement`, and `to-spec`
  (including a negative control: `to-spec`'s real "tell the user to run
  /setup-matt-pocock-skills" phrasing correctly extracts as zero
  operative calls), plus one deliberately malformed fixture built
  verbatim from the real doc's own named counter-example ("not 'call it
  with X and Y,' which reads as a single call taking both"). 21/21
  checks pass on the first real run — no bug found, stated plainly
  rather than manufactured. Deliberately not built: a real harness
  integration reading actual frontmatter off disk (this module takes a
  caller-supplied registry instead, the established "caller supplies
  what it already knows" discipline) and the article's separate
  Kanban-style task-queue section (BACKLOG → READY → IN PROGRESS →
  REVIEW → DONE) — left as a named next-move.
- **The Kanban task-queue move, built on direct follow-up request**:
  `/builds/kanban-task-queue/` — a real, durable, concurrency-safe
  implementation of the article's own section 6 (BACKLOG → READY → IN
  PROGRESS → REVIEW → DONE). The article names but never specifies
  three things: which state a failed review returns to, how "managing
  dependencies" is enforced, and how two agents claiming from one pool
  avoid claiming the same task twice. All three made explicit and
  checkable: `review_fail(task_id, return_to)` takes the caller's
  chosen target (`IN_PROGRESS`/`READY`/`BACKLOG`, each with a distinct,
  tested effect) rather than guessing from the failure reason, the same
  "caller supplies what it already knows" discipline as
  `pitch_cost_disclosure_check`'s feature keyword; dependencies are a
  `blocked_by` edge list lifted directly from a real primary source
  this project already read in full this round, `mattpocock/skills`'s
  `to-tickets/SKILL.md` ("each declaring the tickets that block it"),
  with completing a task auto-promoting any dependent whose blockers
  are now all satisfied, but a review failure sent back to BACKLOG
  never auto-bounces back out — re-entering the pool after a rescope
  always needs an explicit `promote_ready()` call; and claiming is one
  atomic SQLite transaction, proven safe under 8 real concurrent
  threads racing 30 real tasks — every task claimed exactly once, zero
  duplicates, zero exceptions. 32/32 checks pass, stable across 5
  repeated runs. **Two real bugs found and fixed on the first run**: a
  module bug (the empty-pool claim path manually rolled back a
  transaction and then raised from inside the same `try` block its own
  `except Exception: ROLLBACK; raise` clause wraps, so the handler
  tried to roll back an already-rolled-back transaction, masking the
  intended typed error behind a raw `sqlite3.OperationalError`) and a
  test-authoring bug (a three-level dependency-chain test's `finish()`
  helper assumed every task needed an explicit `promote_ready()` call,
  missing that a dependent gets auto-promoted the moment its blocker
  completes). Checked `/builds/ralph-loop-runner/` first, read in full
  — confirmed genuinely distinct: a single-agent, one-task-per-pass
  driver with no multi-agent concurrent claiming, no REVIEW-stage
  pass/fail routing, and no dependency-based promotion. Deliberately
  not built: shared-file-conflict detection (the article's own
  separate, named concern) and wiring the queue into a real
  multi-agent dispatch loop — left as a named next-move.
- **Kanban queue wired into a real multi-agent dispatch loop, on direct
  follow-up request**: `/builds/kanban-task-queue/dispatch_loop.py` —
  follows this project's established mocked-Anthropic-client
  convention (`/builds/interface-lift-toolkit/test_agent_loop.py`,
  every Trading Jarvis dispatch-loop test): `run_worker()` claims a
  READY task, drives a real two-turn tool-dispatch exchange against a
  mocked client (a `tool_use` call dispatched to a real
  `write_deliverable()` file write, not assumed to have happened), then
  submits for review; `run_reviewer()` pulls every REVIEW-stage task
  via the core module's own `list_by_status()` and applies a caller-
  supplied `grade_fn`'s pass/fail verdict — the loop module never
  decides pass/fail itself. 20/20 checks pass, stable across 6 repeated
  runs, including all three `review_fail` targets exercised *through
  the loop* rather than the raw queue API (the same agent fixing and
  resubmitting an `IN_PROGRESS` failure, a genuinely different agent
  picking up a `READY` reopen, and a `BACKLOG` rescope correctly
  unclaimable until an explicit `promote_ready()` call) and the
  original 8-thread/30-task concurrency stress test rerun through the
  dispatch-loop wrapper itself, confirming it doesn't reintroduce a
  race the raw queue API doesn't have. No bug found in this round's
  wiring, stated plainly rather than manufactured.
- **Deep analysis + new build from a pasted Medium article: "The
  Complete DevOps Learning Hub — 200+ Practical Guides for Cloud,
  Infrastructure, Automation & Databases"** (devopslesson.com) — a
  master index of ~130 of the author's own tutorial pages across 15
  topic sections, plus cheat sheets, interview-prep links, certs, and
  five real infrastructure-code snippets. Full write-up in
  `/notes/devops-learning-hub-analysis.md`. Measured first: saved the
  complete pasted text and counted directly rather than trusting the
  article's own framing — 233 total links, 140 to devopslesson.com,
  with 128 unique `/tutorials/...` guide pages (133 including the
  separate 5-page Cheat Sheets section) after deduplicating 7
  deliberate cross-section repeats. **The central finding**: the
  article's own headline claims "200+ Practical Guides," but the full,
  non-excerpted body enumerates only 128-133 — run through the
  existing `/builds/partial-capture-count-check/check_count_claim()`
  with `is_partial=False` (the complete text was captured, nothing left
  uncaptured), a clean `CONTRADICTED` with zero code changes needed (a
  fourth real case for that build). A second, more cautiously-reported
  finding: `devopslesson.com` is fully blocked from this sandbox
  (confirmed via direct `curl`, 403 `connect_rejected`, and a dedicated
  `web-fetch` agent dispatch, `getaddrinfo ENOTFOUND`, extending the
  blocked-domain list), so the site's own current homepage figure
  ("250+ in-depth guides," per web search only) is reported as a
  web-search summary, not independently fetched — a real 50-count
  spread against this article's dated "200+," run through
  `self-pitch-fact-check/check_cross_surface_counts()` (a ninth real
  case, zero code changes), more plausibly explained by ordinary site
  growth since publication than by fabrication, the same "the site
  outgrew the article's snapshot" pattern already found for
  `bytedance/deer-flow`/`morluto/rea`. A third figure from the same
  search (the site's own `/tutorials` index reportedly showing "8
  tutorials · 6 in progress") was deliberately excluded from that
  comparison — a different content type (a structured course-series
  count), not the same metric, and forcing the comparison would misuse
  the tool. **A third finding, genuinely new and built from scratch**:
  the article's own multi-stage Dockerfile and `.gitlab-ci.yml`
  snippets, as received, show the identical corruption six times across
  two code blocks and three unrelated commands — `COPY --from=build`/
  `HEALTHCHECK --interval=30s --timeout=3s`/`trivy image --exit-code 1
  --severity HIGH,CRITICAL` all render with a space where the second
  hyphen belongs, confirmed by actually parsing the text with
  `dockerfile-parse` (showing `COPY - from=build` tokenizes as a plain
  COPY with literal source paths `-`/`from=build`, never a `--from`
  flag) rather than eyeballed. The article's correctly-formed snippets
  were credited too: the bash script passes `bash -n` and follows real
  best practice, the K8s manifest and the rest of the `.gitlab-ci.yml`
  parse as valid YAML, and the Terraform snippet parses as valid HCL2
  and correctly avoids hardcoding `var.region` inside a `backend "s3"`
  block (which cannot interpolate variables). Attribution handled
  carefully: this sandbox's Docker daemon couldn't be started (`ulimit:
  error setting limit (Operation not permitted)`, a sandbox restriction)
  so no live build error text could be captured, and `medium.com` is
  already on this project's blocked-domain list, so whether the live,
  rendered article shows the same corruption is unconfirmed — reported
  as a finding about the text as received, not a claim about the live
  page. **Built**: `/builds/cli-flag-mangling-check/` — checked
  `/builds/` first (nothing matched "dash"/"mangl"/"flag") —
  `check_dash_mangling()` scans caller-supplied code blocks (never raw
  prose, which uses " - " as an ordinary dash constantly) for a long
  flag rendered as `- word` instead of `--word`, requiring a real
  3+-letter lowercase word so a genuine short flag or a capitalized
  comment divider never false-positives, with three verdicts distinguishing
  an isolated occurrence from one spread across 2+ blocks (stronger
  evidence than the same count confined to one block). 14/14 tests
  pass, including the real as-received snippets (6 occurrences,
  correctly systematic) against the same commands with real flags
  restored (zero occurrences) and the article's own clean bash script
  and comment dividers as negative controls. **One real bug found and
  fixed on the first test run, in this round's own test fixtures, not
  the module**: two discrimination tests used a 2-letter stand-in flag
  name, below the regex's deliberate 3-letter minimum — fixed by using
  a realistic flag name instead of loosening the regex. Deliberately
  not built: a live fetch of either blocked domain to independently
  confirm the code-rendering or current-guide-count questions, and a
  general detector for every kind of markdown smart-typography
  substitution beyond the specific shape this round actually found and
  demonstrated with real parsers.
- **`cli-flag-mangling-check` wired into `ruthless-gate`.** Gave the
  module a real CLI entry point (`mangling_check.py <file> [<file> ...]
  [--min-occurrences-for-systematic N] [--json]`, exit `1` on
  `LIKELY_SYSTEMATIC_MANGLING` and `0` otherwise, the same pass/fail
  convention as a linter) so a gate round can run it as a real command
  against real files instead of hand-writing the `CodeBlock` plumbing
  inline every time. 4 new checks, all real subprocess calls against
  real fixture files on disk — the real systematic case, a real clean
  case, and a real `--min-occurrences-for-systematic` override that
  flips the Dockerfile's own 4-occurrences-in-one-block result from
  systematic to isolated (18/18 total, up from 14). No bug found,
  stated plainly rather than manufactured. **Checked whether this
  project could actually edit `ruthless-gate`'s own skill definition
  before assuming it could**: tried `Read`/would-be `Edit` against the
  skill's own documented path and confirmed it reports as not existing
  in this session's filesystem — it's served from outside this
  session's writable filesystem (a synced/plugin skill, not a file in
  this repo), so the earlier-recorded precedent of editing that file
  directly (the `--stop-ink` colour fix) describes something that
  happened in a different environment, not something reproducible from
  here. Stated plainly rather than silently skipped or faked: the real
  wiring that *is* achievable from this sandbox is a standing addition
  written into this file's own TECHNIQUES section (see "Deep-analysis-
  and-ship loop" above) — since every session in this project reads
  `CLAUDE.md` first, the next `ruthless-gate` round run from this repo
  picks up the dash-mangling check as a real Level-2 step even though
  the skill file itself was never touched. Documented in full,
  including the verdict-to-finding mapping, in `/builds/
  cli-flag-mangling-check/README.md`'s new "Wired into ruthless-gate"
  section.
- **Deep analysis + new build from a pasted Medium article: "What Is an
  MCP Server? Build Your First One in 15 Minutes"** (beyond-localhost)
  — a getting-started MCP tutorial, the first beginner-level MCP source
  this project has analyzed (distinct from `/builds/prop-firm-mcp-server/`,
  which is a real, already-shipped MCP server, not a tutorial about
  building one). Full write-up in `/notes/mcp-beginner-guide-analysis.md`.
  **A clean verification round** — every specific, checkable claim held
  up: Anthropic's own current docs really do call MCP "a USB-C port for
  AI applications," confirmed via web search; the real Claude Desktop
  config path and log path/filenames (`~/Library/Logs/Claude/mcp*.log`
  on macOS, `%APPDATA%\Claude\logs\mcp*.log` on Windows) matched
  `modelcontextprotocol.io`'s own debugging docs exactly, with one real
  caveat the article omits (a GitHub issue reports Windows MSIX's "Edit
  Config" can open a different file than the one actually read); and
  the weather-code table matched the real WMO present-weather scheme
  via independent secondary sources, since Open-Meteo itself is blocked
  from this sandbox (the same standing egress restriction as dozens of
  other domains here). The article's own linked companion piece
  couldn't be located by web search and `medium.com` is also blocked —
  reported as unconfirmed, not disputed. **Built**: checked `/builds/`
  first (grepped for `stdio`/`@mcp.tool`/`FastMCP` across every
  existing build — nothing checks another server's source for the
  article's own two named beginner mistakes) — `/builds/
  mcp-server-quality-check/`: an `ast`-based checker for (1) a stray
  `print()` corrupting stdio transport — the article's own stated
  gotcha, checked even when `transport=` is never set explicitly,
  since stdio is the real documented SDK default — and (2) a vague
  `@mcp.tool()` docstring, reusing `/builds/skill-md-validator/`'s
  `TRIGGER_WORDS` list (adapted, not cross-imported, since a decorated
  function's docstring is a different artifact from a YAML
  `description:` field). 20/20 tests pass, including the real article's
  own `server.py` (reconstructed from its code blocks) reading
  completely clean, its own named fix (`print(..., file=sys.stderr)`)
  never flagged, and a non-stdio transport correctly making the
  identical stray `print()` harmless. **One real bug found and fixed on
  the first run**: `_find_run_transport()`'s own docstring claimed a
  file with zero `.run()` calls would still default to stdio, but the
  code only implemented that for a `.run()` call found with no
  `transport=` keyword — fixed, with a new `transport_observed` field
  added so the report states honestly when stdio is assumed rather than
  read off a real call.
- **Deep analysis + new build from a bare PDF upload: "An Architect's Guide
  to Multi-Engine Lakehouses: What's Solved and What Isn't"** (Snowflake,
  Jason Hughes/Jim Lebonitte, dated 2026-08-28) — a real, substantial,
  62-page vendor ebook on Apache Iceberg multi-engine lakehouse
  interoperability (data, business-logic, governance pillars), not a pure
  sales pitch: every chapter states what's solved, what has workarounds and
  what's genuinely unsolved, with named open proposals/PR numbers/mailing-
  list references throughout, and Snowflake's own products presented as one
  option among several real alternatives. Full write-up in
  `/notes/multi-engine-lakehouse-analysis.md`. Verified several of the
  book's most specific claims directly rather than taken on faith: the
  Databricks/Tabular acquisition's "up to a reported nearly $2 billion"
  figure is correctly hedged (the official figure is "over $1 billion,"
  Bloomberg separately reported "nearly $2 billion"); Apache Polaris's real
  ASF Top-Level Project graduation (Feb 18, 2026, 27 +1 votes, confirmed via
  the project's own blog); Apache Ossie (incubating), formerly Open
  Semantic Interchange, confirmed real and accurately described (donated to
  the ASF ~July 2026, "50+ orgs in working group" matching independent
  coverage); Iceberg's real `write.metadata.metrics.max-inferred-column-
  defaults` property confirmed to default to exactly 100 against Apache
  Iceberg's own `configuration.md`, independent of the book's own claim;
  Iceberg v3's one-way-door upgrade (no downgrade) and mandatory row
  lineage corroborated via independent secondary sources; and the book's
  own "25 integration points → 10 with IRC" arithmetic (Figure 2)
  recomputed directly and found exactly right (5 engines × 5 backends = 25
  without a shared standard; 5 + 5 = 10 with one). **One claim flagged as
  unconfirmed rather than disputed**: a cited Slack Iceberg Summit 2025 talk
  claiming a dev table accumulated "12.5 TB of manifest files" over six
  unmaintained months — the real talk (Lawrence Weikum/Fenil Doshi) and the
  general shape of the claim (Kafka Connect orphan-file bloat) are both
  independently corroborated, but the specific "12.5 TB" figure couldn't be
  located in any source this sandbox's web search reached. Checked
  `/builds/` first (`grep` for "iceberg"/"lakehouse"/"multi-engine"/
  "interoperab" — nothing relevant, a genuinely new domain). **Built**:
  `/builds/iceberg-interop-gap-checker/` — two standalone, dependency-free
  checks for the book's own named gaps that are genuinely mechanical and
  checkable from plain facts a caller already has, with no live Iceberg
  cluster or network access needed: column-statistics coverage (given a
  schema's column list and its real properties dict, computes which
  columns fall beyond the effective 100-column limit and would silently
  lose statistics, with the book's own specific actionable framing — a
  *filter column* beyond position 100 is the real risk, not merely "the
  table is wide") and IRC bidirectional compliance (given an
  `(inbound, outbound)` capability pair, each independently True/False/
  undocumented, computes a verdict correctly distinguishing "confirmed
  unsupported" from "simply undocumented" — reproduced against all four of
  the book's own named real-world examples: Databricks Unity Catalog
  inbound-only, AWS Glue fully bidirectional, AWS S3 Tables inbound-
  confirmed-outbound-undocumented, Snowflake's own claimed full
  bidirectional support plus vended-credential production and
  consumption). 36/36 tests pass on the real run. **One real bug found and
  fixed on the first run, in this round's own test assertion, not the
  module**: the first draft expected the CLI's `stats` subcommand to exit 0
  for a case where two named filter columns genuinely were at risk, but
  the CLI deliberately follows this project's established linter-exit-code
  convention (nonzero when a real problem is found) — fixed by asserting
  the correct exit code for the at-risk case, plus a new paired clean-case
  test confirming the nonzero code is a real finding, not a bare crash.
  Deliberately not built: real Iceberg `metadata.json`/manifest-file (Avro)
  parsing (a materially larger scope than either named gap calls for), the
  absolute-paths/cross-region-replication problem (needs a real replicated
  bucket or binary manifest-path rewriting), and the five FGAC approaches/
  full business-logic chapter (judgment-call architecture decisions, not
  facts a deterministic checker could evaluate).
- **Same-day next-move on `/builds/iceberg-interop-gap-checker/` done**:
  `check_spec_feature_coverage(claimed_version, implemented_features,
  check_write_path=False)` operationalizes the book's own v2/v3 feature-
  compliance warning ("not every vendor that claims v2 support... actually
  supports every feature in v2") by reusing this project's existing
  `self-pitch-fact-check.check_completeness_claims()` shape (a claimed-
  complete item checked against a real per-item status list) rather than
  inventing a parallel mechanism — checking each of the book's own named
  v2 (equality-delete read/write, `nan_value_counts`, `fixed(L)`, `uuid`)
  or v3 (VARIANT, deletion-vector read/write, row lineage, nanosecond
  timestamps, geography/geometry types) features against a real per-
  feature implementation dict, with a `NOT_DOCUMENTED` state distinct from
  a confirmed `OVERSTATED` gap — the same three-state discipline already
  used for IRC's undocumented direction. Also operationalizes the book's
  one named strict rule: a `check_write_path=True` call applies row
  lineage as the single non-negotiable requirement for a legitimate v3
  *write*-support claim, independent of whether every other v3 feature
  checks out. **One real miscount caught and fixed before shipping**: the
  book names 4 conceptual v2 gaps and 6 conceptual v3 additions, but it
  also explicitly distinguishes equality-delete read support from write
  support (and the same real distinction applies to deletion vectors) —
  so the real key counts are 5 and 7, not a bare 4 and 6; a first-draft
  test assertion miscounted this against the module's own correct
  structure and was corrected, not the module. Added a `spec` subcommand
  to `gap_cli.py` (same linter-exit-code convention as the rest of this
  build) and 22 new test assertions (58/58 total, up from 36) reproducing
  the book's own named v2/v3 gaps as real fixtures. README and
  `/notes/multi-engine-lakehouse-analysis.md` both updated to mark this
  next-move done and record the mechanism.
- **Within-a-week next-move on `/builds/iceberg-interop-gap-checker/`
  done**: `metadata_reader.py` reads a real Apache Iceberg table
  `metadata.json` directly and feeds its `schemas`/`current-schema-id`/
  `properties` fields straight into `check_column_stats_coverage()`,
  closing the gap between "caller supplies the column list" and "reads a
  real file." Field shapes confirmed directly against Apache Iceberg's
  own `format/spec.md` (Appendix C "JSON serialization") via a dispatched
  research agent before writing any code, rather than guessed from
  memory — including the real confirmation that `write.metadata.metrics.
  max-inferred-column-defaults` doesn't appear in the format spec at all
  (grepped the whole file, zero hits); it's a separate table-write
  property documented in Iceberg's own `configuration.md`, living in
  metadata.json's flat `properties` dict the same as any other property,
  needing no special parsing. Deliberately scoped to top-level schema
  fields only, stated plainly rather than guessed past: real Iceberg
  column-metrics indexing operates on leaf field IDs, and flattening
  nested struct/list/map columns into that order would be a materially
  bigger reconstruction than this reader's one job. **One real bug found
  and fixed on the first test run**: a missing or unreadable
  metadata.json file raised a raw `FileNotFoundError`/`OSError` instead
  of the module's own `MetadataParseError` — caught by a CLI test
  expecting a clean error and no traceback failing against the actual
  first-draft behavior, fixed by wrapping the file `open()` call so every
  way a real file can fail to read raises the one typed error every
  caller (including `gap_cli.py`) already handles. Added a
  `stats-from-metadata` subcommand to `gap_cli.py` and 26 new test
  assertions (84/84 total across the whole build, up from 58). README
  and `/notes/multi-engine-lakehouse-analysis.md` both updated to mark
  this next-move done and record the mechanism.
- **The last suggested next-move on `/builds/iceberg-interop-gap-checker/`
  done**: `governance_fgac_selector.py` builds the two mechanisms from the
  same book's governance chapter, read directly from the original PDF
  rather than reconstructed from this project's own earlier summary.
  (1) `check_credential_vending_discipline()` operationalizes the book's
  own headline claim ("the catalog-vended, temporary scoped credential
  pattern... works well and is broadly supported") and its Chapter 1
  pressure-test question — a real bidirectional check (exclusively
  catalog-vended short-lived credentials, or a long-lived bypass, checked
  separately as source-of-truth and as consumer) with this build's
  existing three-state discipline (confirmed-exclusive / confirmed-bypass
  / undocumented), deliberately distinct from `check_irc_bidirectional_
  compliance()`'s own `vended_credentials_produced`/`_consumed` fields,
  which ask whether a catalog supports the vending *protocol* at all, not
  whether an engine's real access pattern stays exclusive to it. (2)
  `select_fgac_approaches()` encodes the book's own real Figure 3/5
  "Multi-Engine FGAC Approaches" table — Reject, Scan Plan API,
  Redirection, Organization-orchestrated materialization, FGAC policy
  replication, plus a sixth, "trusted engines," which the book states
  plainly isn't viable today — every Pros/Cons/Best-for string quoted
  verbatim. Uses the same `Rule`/condition-over-a-full-facts-dict shape as
  this project's existing `orchestration-decision-engine`, but
  deliberately departs from its first-match-wins semantics: the book
  states plainly that different approaches fit different situations, so
  the selector returns every matching approach rather than forcing one
  winner, with Reject kept as a separate short-circuiting gate (choosing
  it makes the other four approaches moot) and an honest `no_candidate_
  matched` state when nothing fits, never a fabricated recommendation.
  **Deliberately built in this same build rather than bolted onto
  `/builds/security-trimmed-index/` or `/builds/policy-control-plane/`
  egress-gateway logic**, as the original suggested next-move named: both
  are real mechanisms, but on a different axis (which rows a query may
  see; which network destination a call may reach) from which governance
  architecture an organization should adopt for row/column policies —
  forcing the fit would have been strained, and staying in this build let
  the credential-vending check reuse this build's own existing three-state
  discipline more naturally. 60/60 new tests pass (144/144 total across
  the whole build, up from 84), including one fixture per row of the
  book's own table, a real multi-match case proving the selector doesn't
  force a single winner, an honest no-match case, and real CLI subprocess
  round trips through a new `gap_cli.py governance` subcommand. No bug
  found in this round's build, stated plainly rather than manufactured.
  README and `/notes/multi-engine-lakehouse-analysis.md` both updated —
  all three suggested next-moves from that analysis are now done.
- **Deep analysis + new build from a bare zip upload: "Fast Anything
  V4"** (`EL4CTEO/fast-anything`) — a real, substantial, actively-
  developed hybrid Rust/TypeScript CLI performance-profiling tool.
  Full write-up in `/notes/fast-anything-analysis.md`. Confirmed real
  via `git ls-remote` (real refs, several active branches) and the npm
  registry's own JSON (`dist-tags.latest == "4.0.1"`, a real version
  history), matching the uploaded `package.json` exactly;
  `crates.io`'s API returned 403, a likely sandbox restriction, left
  `source-is-silent`. Read `crates/fa-stats/` in full (the smallest of
  11 Rust crates, and the one whose filenames most directly back the
  README's benchmark-methodology claim): a real, well-engineered
  **noise-adaptive significance gate** (`decide()`, gating a
  percentile-bootstrap ratio-of-medians against a threshold computed
  LIVE from a same-session A/A control comparison, not a fixed
  boundary — backed by a real 500-seed Monte Carlo false-alarm-rate
  check across three noise shapes confirming <5% false positives, and
  a real statistical-power check finding a genuine 15% gain in ≥150/200
  trials) and a **counterbalanced interleaving scheduler**
  (`interleave()`/`interleave_seeded()`, a six-permutation table built
  from pairwise reversals so every side sits in every slot exactly
  twice over a full block, defeating both cold-start and monotonic-
  drift bias, with a seeded variant rotating who goes first across
  sessions). Checked `/builds/paired-bootstrap-ratchet/` first (built
  from an unrelated source): that gate is a PAIRED bootstrap of
  per-item deltas against a FIXED zero boundary; this one is an
  INDEPENDENT two-sample bootstrap of a ratio against a boundary that
  MOVES with live machine noise — confirmed genuinely distinct, not a
  duplicate. **Built**: `/builds/noise-adaptive-speedup-gate/` — a
  standalone, dependency-free Python reimplementation of both
  mechanisms, reproducing the real source's own documented properties
  directly: the exact pinned six-round pattern string
  (`"ABCCBABCAACBCABBAC"`), every named `decide()` scenario from the
  real Rust test suite reconstructed as a real numeric assertion
  (identical samples, a clear 2× speedup, a 2% difference under 5%
  noise, a minimum-gain floor the WHOLE interval must clear, a wild
  run not flipping a same-code verdict, a broken side never asking for
  more runs), and the real 500-seed false-alarm-rate and 15%-gain
  power checks reproduced against this independent implementation.
  2751/2751 checks pass on the real run. No bug found in this build's
  own first draft, stated plainly rather than manufactured.
  Deliberately not verified/built this round: the repo's own four-row
  benchmark table and its `evidence:verify` reproducibility claim
  (would need running the real named workloads, a materially larger
  undertaking than extracting the mechanism those numbers rest on),
  the four shipped Claude Code skills' content in depth, and the
  `fa-proof` crate (measured — 18 files, 10,997 lines — but not read).
- **A fifth round on REA, from a genuinely newer bare zip upload
  (version 7.1.0, dated 2026-12-09)**. Full write-up in
  `/notes/rea-agent-budget-analysis.md`. Measured first, per the "diff a
  repeat upload" rule, before reading anything for meaning: real,
  substantial growth over the last recorded snapshot (`.ts` files
  6,905→9,307, `.test.ts` files 3,735→4,730, two major version bumps).
  7.0.0's and 7.1.0's own changelog "Highlights" both lead with the same
  mechanism — "Large analyses stay usable in agent sessions" / "Large
  results fit what the agent can read" — so this round read it directly
  rather than from the prose: `src/domain/agentResultBudget.ts`,
  `src/domain/budget.ts`, `src/server/retainedEvidenceResource.ts`.
  Three real, checkable properties confirmed from the actual TypeScript:
  (1) a result is checked against TWO distinct limits — a configured
  byte budget and the JS engine's own hard UTF-16 string-length ceiling
  — reported with different, non-interchangeable guidance, since only
  the byte budget is fixed by raising a setting; (2) a never-truncate
  rule — an oversized result is always either delivered complete or
  entirely withheld with a bounded summary and an exact recovery path,
  with a structurally distinct outcome for the case where even the
  summary couldn't be retained; (3) four typed recovery kinds
  (`session`/`evidence-file`/`cache-file`/`not-retained`), where only
  `not-retained` gives the agent exact rerun argument arrays instead of
  a page operation, since nothing was saved anywhere to page. Checked
  `/builds/` first: `managed-session-log` curates context across turns
  (a different axis), `blocking-background-handoff` solves a TIME
  problem not a SIZE one, `command-inbox` is unrelated admission/dedup
  — confirmed genuinely new. **Built**:
  `/builds/agent-result-budget-delivery/` — a standalone Python
  reimplementation of the dual-limit check, the generic `Budget`
  allocator (all six real methods, including `charge_evicting`'s
  evict-until-it-fits logic), the budget-source precedence (runtime >
  setting > default), and the four typed recovery kinds with their
  structurally distinct next-step shapes — plus a real LRU+size-cap
  cache built on `charge_evicting`, proving it genuinely evicts the
  least-recently-used entry first and refuses outright (never evicts
  into) an entry too large to ever fit. 66/66 checks pass on the real
  run. No bug found in this build's own first draft, stated plainly
  rather than manufactured. Deliberately not built: REA's own MCP
  protocol wiring, its Node-event-loop-specific cooperative byte
  measurement, any of 7.0.0/7.1.0's new domain-specific readers, and
  the `retry_class` taxonomy (7.1.0's structured per-failure retry
  guidance) — left as a named next-move.
- **Deep analysis + extended build from a pasted article: "I Reverse
  Engineered a $60K MRR AI Startup with NotebookLM and Claude Code"**
  (learnwithmeai.com) — a content-marketing/lead-magnet post pitching a
  downloadable Claude Code skill ("Reverse Engineer"). The skill file
  itself wasn't provided (a Substack attachment this conversation never
  received), so nothing from it was vendored or audited. Full write-up
  in `/notes/reverse-engineer-startup-notebooklm-analysis.md`.
  `learnwithmeai.com` confirmed blocked from this sandbox (extending the
  blocked-domain list), so every claim was checked via web search.
  Confirmed real: TrustMRR (a genuine Stripe-verified revenue directory)
  and SEOBOT/seobotai.com (a real AI SEO product, $49/month); the
  claimed $60,098 MRR/807 subscriptions/$1.7M all-time figures are a
  real historical TrustMRR reading, not fabricated. Credited: the
  article's own "Not the full product. The engine." framing is honest —
  its shown build is a bare chat interface, with no overclaiming about
  scope. **Two real findings**: (1) the article's own title, as indexed
  by search engines, reads "$50K" MRR while the body consistently says
  "$60K" throughout — two numbers for the same fact in one artifact,
  the same class of finding this project has flagged repeatedly
  elsewhere; (2) the article gives no "as of" date for its TrustMRR
  screenshot, and re-checking the real, live profile found MRR at
  $26,319 as of a Dec 22, 2026 sync — a real 56% drop from the claimed
  $60,098, just five days before this analysis — making the piece's
  central "I verified this with real numbers" credibility pitch rest on
  a figure that's badly stale by the time a reader can check it.
  Checked `/builds/` first for both findings: finding 1 reused
  `/builds/partial-capture-count-check/`'s pre-existing, unmodified
  `check_metric_value_consistency()` with zero code changes (a clean
  fourth real-world application); finding 2 is genuinely new — distinct
  from `/builds/listicle-integrity-checker/`'s star-count-decrease check
  (where a decrease is itself the anomaly, since stars never legitimately
  drop) since MRR legitimately rises and falls, so the real risk isn't
  the direction of drift but citing a volatile number as current
  evidence with no snapshot date at all. **Built**:
  `/builds/volatile-citation-staleness-check/` — `check_staleness()`,
  returning one of five distinct verdicts
  (`CURRENT`/`DRIFTED_UNDATED`/`DRIFTED_DISCLOSED`/`IMPROVED_UNDATED`/
  `NOT_ASSESSABLE`) with direction always stated explicitly. 19/19
  checks pass, including the real SEOBOT numbers reproduced exactly
  (drift ≈ -56.2%) and a discrimination control showing the identical
  drift with a disclosed snapshot date reaching a different verdict.
  **One real bug found and fixed, in this build's own first test draft,
  not the module**: a tolerance-sensitivity test used a value increase
  and wrongly expected the drop-only verdict — caught by the suite's
  first run, fixed by testing a drop instead. Deliberately not built: a
  clone of the pipeline itself (this project's own CLAUDE.md already
  documents a structurally similar technique) and live automated
  re-polling of TrustMRR.
- **A third visit to `mattpocock/skills`, this time a bare repo link
  with no article attached.** Per the "diff a repeat upload" rule,
  re-cloned fresh rather than assumed unchanged — found real, substantial
  growth since the last recorded snapshot (commit `4ae2317`, 27 skills):
  commit `c00d7366b3`, dated the day of this check, still package version
  `1.3.2`, now **39 skills**, reorganized into `engineering/`/
  `in-progress/`/`misc/`/`productivity/`. Most of the 12 new skills are
  prose/methodology files already covered in kind by the original
  analysis; one shipped real executable code worth checking directly —
  `skills/misc/git-guardrails-claude-code`, a `PreToolUse` hook blocking
  destructive git commands, the exact problem this project's own
  `/builds/claude-code-mods/blast-radius` mod already solves. **A real,
  reproduced bug**: the script's own README says it blocks
  `git checkout .` / `git restore .`, but its actual patterns have no end
  anchor, so `git checkout .env`/`git restore .eslintrc.js` (safe,
  narrow single-dotfile operations) get blocked by the same rule, with
  the hook telling Claude it lacks authority to run them — confirmed
  directly with the real `grep -qE` command the script itself uses, not
  inferred from the regex. `blast-radius`'s own equivalent patterns
  anchor the dot at the end of the string and were already correct, no
  fix needed. Also found, and deliberately not scored as a bug either
  way: two honest scope/design differences (git-guardrails only catches
  the bare-dot form, not the double-dash/`--worktree` variants
  blast-radius explicitly tests for; git-guardrails blocks every
  `git push` where blast-radius only blocks a forced one) — neither
  script's own stated intent resolves these as right or wrong. **Built**:
  checked `/builds/` first — nothing reusable for testing a blocklist
  script's own discrimination — `/builds/blocklist-discrimination-check/`:
  a `BlocklistRule`/`run_blocklist` reimplementation of the real
  first-match-wins loop both scripts use, and a `DiscriminationCase`/
  `run_discrimination`/`summarize` harness taking a ruleset plus commands
  the caller already knows the correct answer for (same "caller supplies
  what it already knows" discipline as `pitch_cost_disclosure_check`).
  Proven against both real rulesets, reproduced verbatim with
  attribution: `git-guardrails`' real rules, run against 16 shared
  discrimination cases, produce exactly the three dotfile false
  positives and zero false negatives; `blast-radius`'s real git-related
  rules, run against the identical 16 cases, make zero mistakes — the
  discrimination proof the harness isn't just a checker that always
  reports a problem. 9/9 checks pass. **One real test-authoring mistake
  caught and fixed on the first run, not a module bug**: an early draft
  wrongly assumed both real rulesets would agree on
  `git checkout -- .`/`git restore --worktree .`, contradicted by the
  dotfile test's first failing run — checked directly against both
  scripts' own stated scope before correcting the test rather than
  forcing an expectation neither script actually makes.
- **Installed six skills from `mattpocock/skills` via `npx skills add`
  and ran its `setup-matt-pocock-skills` process twice, adding a real
  `## Agent skills` section to this file for the first time.** Explicit
  user requests, one `npx skills add` call per skill: `setup-matt-
  pocock-skills`, then (after "run the setup now!!") `implement` and
  `triage` together in one call, then `to-spec`, then later `to-tickets`
  and `code-review` — all pinned in `skills-lock.json` to the same
  source commit (`c00d7366b3`) of a real, 39-skill repo. Ran the setup
  skill's own documented 5-step process (Explore → present findings and
  ask, one section at a time → confirm → write → done) exactly as
  written, twice: run 1 (before `triage` was installed) correctly
  skipped Section B per the skill's own stated gate and only configured
  Section A (Issue tracker: GitHub, chosen via `AskUserQuestion`) and
  Section C (Domain docs: single-context, since this repo is a
  multi-build workspace rather than one evolving product) — wrote
  `docs/agents/issue-tracker.md`/`docs/agents/domain.md` from the
  skill's own bundled templates verbatim. Run 2 (after `triage` landed)
  correctly left Sections A/C untouched and ran only Section B (kept
  the five default label strings via `AskUserQuestion`), writing
  `docs/agents/triage-labels.md` and inserting a `### Triage labels`
  sub-block into the existing `## Agent skills` block at the position
  the skill's own template fixes — in place, not duplicated. Checked
  the real GitHub repo's label set before creating anything
  (`gh api .../labels`): `wontfix` already existed, so only
  `needs-triage`/`needs-info`/`ready-for-agent`/`ready-for-human` were
  genuinely missing and were created for real via `gh api ... -f
  name=... -f color=... -f description=...` POST calls (`gh label
  create` avoided per this session's own documented GraphQL-vs-REST
  restriction, which also made the skill's own literal verification
  command, `gh repo view`, fail here — worked around with the already-
  proven `gh api repos/{owner}/{repo}` REST equivalent instead, stated
  plainly rather than silently faked). Manually credential-scanned
  every newly-installed skill file before each commit (clean every
  time) — the same discipline `ruthless-gate` applies formally, done
  here informally since that skill wasn't invoked. Then ran this
  project's own `code-review` skill (two-axis Standards/Spec parallel
  sub-agent review, fixed point = the commit before this round) against
  the whole sequence: Spec review found zero issues (every numbered
  instruction correctly implemented, no scope creep, nothing
  implemented wrong, all checked against live GitHub state, not just
  the diff); Standards review found one real hard violation — this
  round's own work was never logged here — which is this entry's own
  fix. **Technique note**: now that `code-review` is installed, run it
  (`Skill: code-review`, with an explicit fixed point) as a real
  self-check after any multi-commit round, the same way
  `ruthless-gate`'s own test-suite discipline already applies to
  gate builds — a documented repo rule (this log) is exactly the kind
  of violation a generic diff-reading pass can catch that a narrower
  build-test can't.
- **Deep analysis + extended build from a bare zip upload:
  `neo4j-labs/llm-graph-builder`** ("Knowledge Graph Builder") — a
  real, actively-maintained Neo4j Labs project (confirmed via live
  fetch: 5.4k stars, 888 forks, Apache-2.0, 1,362 commits, 38 open
  issues/24 open PRs). Full write-up in
  `/notes/llm-graph-builder-analysis.md`. **The central finding**: a
  real, currently-shipping DNS-rebinding TOCTOU SSRF gap in
  `backend/src/shared/common_fn.py`'s own named SSRF defense —
  `assert_public_http_url()` validates a hostname via one fresh
  `socket.getaddrinfo()` call and returns nothing pinned; `fetch_public_
  url()`'s very next line is a plain `session.get()`, which performs
  its own, completely independent DNS resolution at connect time. Two
  separate lookups of the same hostname with nothing connecting them —
  a real malicious DNS server can answer the validation-time lookup
  with a public IP and the connection-time lookup with an internal/
  metadata address. Confirmed fully reachable, not theoretical: `web_
  pages.py`'s `get_documents_from_web_page(source_url)` wires a
  caller-supplied `source_url` straight through to a public FastAPI
  request field with no internal-only gate. This is this project's
  FIRST real-world sighting of the actual vulnerable pattern itself,
  after two prior sightings (Linkly, ArchFlow) of correctly pinned
  implementations. Credited: the guard's intent and most of its design
  are genuinely sound (correctly rejects every unsafe address class,
  checks every resolved address not just the first, re-validates on
  every redirect hop) — the gap is specifically the missing pin between
  validation and connection, not a careless or absent defense. A
  second finding, found with zero code changes using the existing
  `/builds/model-roster-staleness-checker/`: the README's own config
  example labels `claude-opus-4-7` "the latest Claude model," confirmed
  two full generations stale against the tool's own dated catalog —
  the same README cites three different, all-superseded Claude
  generations across its own examples in different places, likely from
  piecemeal edits rather than one single inconsistency. **Extended**
  `/builds/pinned-ssrf-guard/` (checked `/builds/` first — this is the
  right home, not a fourth standalone SSRF module) with
  `llm_graph_builder_repro.py`, a faithful reproduction of the real
  repo's own vulnerable `is_public_ip`/`assert_public_http_url`/
  `fetch_public_url` control flow. **Proven with the demonstration that
  actually matters**: `socket.getaddrinfo` itself monkeypatched
  globally (the one function both the reproduced validation call and
  the reproduced connection call ultimately go through) answers a
  public-looking address on the first call and a real local attacker
  server's address on the second — the reproduced
  `assert_public_http_url()` genuinely does not raise, and
  `fetch_public_url_naive_get()` genuinely reaches the attacker's real
  local TCP server, the actual vulnerable code path executing end to
  end, not a simulation. A paired check runs the identical attack
  against this module's own `validate_public_target()`/
  `pinned_connect()` and confirms it resolves once and pins to that
  single answer, with no second lookup to exploit. 37/37 checks pass
  (up from 30), stable across 5 repeated runs. **One real bug found
  and fixed in this round's own test, not the module or the source**:
  a standalone sanity check and the full demonstration initially
  shared one global call counter, so the standalone check's own call
  consumed what should have been the full sequence's first call,
  making the full demonstration start on the attacker's answer and
  fail validation immediately instead of passing it and then being
  rebound at connect time — fixed by resetting the counter between the
  two, reproducing the real repo's own actual call order. Deliberately
  not built: a patch/PR against the real repo (read-only access only,
  same standing rule as every other third-party-repo round here) and
  deeper verification of the "Neo4j 5.23+ for `CALL (variable) { ... }`"
  Cypher-version claim, judged lower-value than the two findings
  already made.
- **The real fix for `llm-graph-builder`'s SSRF gap wired in, not just
  proven, on direct request** ("wire the fix into `fetch_public_url`,
  not just prove!"). `fetch_public_url_fixed()`, added to
  `/builds/pinned-ssrf-guard/llm_graph_builder_repro.py` — a real,
  drop-in replacement for the real repo's vulnerable function, not a
  parallel demonstration module: built on `validate_public_target()`/
  `pinned_http_get()`, re-validating and re-pinning fresh on every
  redirect hop (matching the real function's own correct per-hop
  re-check, credited last round) rather than inheriting one pin across
  hops. Proven against the IDENTICAL rebinding `socket.getaddrinfo`
  stub that defeats the naive reproduction: `fetch_public_url_fixed()`
  reaches the legit server every time, making exactly one hostname
  lookup per hop. 39/39 checks pass (up from 37), stable across 5
  repeated runs. **Two more real bugs found and fixed in this round's
  own test, not the module, each caught by actually running it**:
  (1) the fix's first test run landed on the ATTACKER server and made
  TWO getaddrinfo calls, not one — `pinned_connect()`'s own `socket.
  create_connection((target.pinned_ip, target.port), ...)` call still
  technically invokes `socket.getaddrinfo()` on the already-pinned,
  literal numeric IP (CPython does this even for numeric addresses),
  and the test's global monkeypatch counted that the same as a real,
  exploitable hostname lookup — fixed by making the mock host-aware: a
  literal IP passes straight through to the real resolver (answered
  instantly and locally, with no attacker DNS server ever consulted,
  exactly as in a real deployment), only a genuine hostname lookup
  advances the rebinding sequence; (2) fixing that surfaced a second
  issue — a `PinnedTarget`'s port always comes from the URL/scheme
  default, never from whatever port a resolver's answer happens to
  carry (DNS resolves addresses, not ports), so the test's two servers,
  each bound to their own random ephemeral port, would have failed with
  a plain `ConnectionRefusedError` even on a correctly-rebound
  connection — fixed by binding both servers to the SAME port on their
  own different loopback addresses (matching how a real rebinding
  attack only ever varies the resolved address) and naming that port
  explicitly in the request URL. Deliberately not built: applying this
  same fix to the real upstream file and submitting it — read-only
  clone access only, same standing rule as every other third-party-repo
  round here.
- **Deep analysis + new build from a bare zip upload:
  `boringmarketer/open-marketing-brain`** — a real, current, MIT-
  licensed "marketing brain" folder meant to be dropped into any AI
  coding agent's working directory: `brand/*.md` knowledge templates
  (matching this project's own `business-brain.md` "empty template"
  pattern), `log.csv`/`goals.csv` memory and goal tracking, and a
  stdlib-only, explicitly AI-can't-edit "judge" (`brain/check.py`) that
  decides whether a logged change actually moved a metric using real
  statistics (a sliding-window "ordinary stretches" comparison with an
  empirical p-value), not an LLM's opinion. Full write-up in
  `/notes/open-marketing-brain-analysis.md`. Confirmed real via
  `git ls-remote` (the zip is byte-identical to the repo's live HEAD).
  Independently re-derived the README's own "for a 14 day change it
  needs about 101 days of numbers from before" claim straight from
  `check.py`'s real constants (`BEFORE=28`, `MIN_ORDINARY=60`) and got
  an **exact** match. Checked all seven shipped CSV template headers
  against both their documented meaning and the real code's expected
  column names — zero mismatches anywhere, a clean result unlike many
  prior sources here. Resolved a real-looking naming tension between
  `SETUP.md` (renames the original public-upstream remote from `origin`
  to `updates`) and `AGENTS.md` ("never push to the remote called
  `updates`") by reading both together: consistent, not contradictory —
  a deliberate backstop that holds however `origin` gets reused later.
  Verified the three named external tools (`treg`, real pay-per-use
  "OpenRouter for agent tools"; `Zernio`, a real hosted social-posting
  MCP server; `T3 Code`, a real unified Claude-Code/Codex control
  surface) and the operator ("Boring Marketing," a real SEO/growth
  agency per several independent third-party case studies, though
  several unrelated agencies share very similar names worldwide) via
  web search, since direct access to all four named domains was
  blocked by this sandbox's egress proxy. **Built**:
  `/builds/judge-calibration-replay/` — independently verifying, via a
  real Monte Carlo replay against the actual, byte-for-byte unmodified
  `check()` function (not a reimplementation), the README's own two
  specific empirical claims that ship with no reproduction anywhere in
  the repo ("called something real when nothing had happened about 1
  time in 20"; "caught a 60% jump more than 9 times in 10, but a 30%
  jump only about 6 times in 10"). Two independent runs (different
  seeds, different trial counts) both confirm all three claims, two of
  them landing on the conservative side of what's stated: measured
  false-alarm rate 3.2%/3.8% (claimed ≈5%), measured 60%-jump detection
  99.2%/99.3% (claimed >90%), measured 30%-jump detection 67.1%/67.2%
  (claimed ≈60%). 8/8 tests pass on the first real run, including the
  vendored file's sha256, three deterministic `check()` edge cases, and
  a live Monte Carlo smoke test — no bug found, stated plainly rather
  than manufactured.
- **Same-day next-move done: `brain/compare.py`'s own calibration
  replayed too, and a real crash bug found while doing it.** Extended
  `/builds/judge-calibration-replay/` with `compare_calibration_replay.py`,
  vendoring `compare.py` unmodified alongside `check.py`. Verified the
  code's own stated reason for dividing `LUCK` by `len(items)` ("so a
  long list doesn't make lucky ones look good" — a Bonferroni correction
  controlling the family-wise false-positive rate): measured directly
  against the real, unmodified `compare()` function with synthetic null
  data, the family-wise false-positive rate stays flat at ~3-4% across
  list sizes of 3, 10, and 30 items, rather than climbing the way an
  uncorrected test would — exactly the claimed property. Detection power
  when one item's true rate really is elevated: 93.4%/99.4%/89.7% across
  three tested scenarios. **Found and reproduced a real crash bug in the
  vendored source while building this**: `tails()` computes the exact
  central binomial coefficient `math.comb(n, n // 2)` as a Python
  integer, then multiplies it by a float — once the total count exceeds
  1,029 (confirmed by binary search, independent of `share`), that
  integer is too large to convert to a float, and `tails()` raises a
  raw, unhandled `OverflowError` at a total count of 1,030 — a
  practically reachable limitation (a quarter's worth of post clicks, or
  a longer-running ad comparison, could easily cross 1,000 combined),
  not a contrived edge case. Reproduced as a permanent regression test.
  8/8 tests pass in the new suite (16/16 across both suites in the
  build) — the crash bug was found in the real source, not in this
  build's own code.
- **Within-a-week next-move done: resolved the original build's own
  flagged caveat about Poisson-only test data.** Extended
  `/builds/judge-calibration-replay/` with `seasonal_trend_replay.py`,
  layering real weekly seasonality (weekends at 60% of a weekday's rate)
  and a slow organic trend (+50% over the whole series) onto the series
  generator, rather than pure flat Poisson noise. Against the real,
  unmodified `check()` judge: the false-positive rate stays in a
  2.5%-3.8% band whether the noise is flat, seasonal, trending, or both
  together — no inflation from either complication — and detection
  power for a real 60% jump stays at 98.3%-99.6% across the same four
  scenarios. Checked the one plausible boundary condition (a change-
  window length not a multiple of 7, so weekly seasonality can't fully
  cancel between the "after" and "before" windows) — one reading looked
  like it might be a real effect, but three fresh-seed re-runs confirmed
  it was sampling noise, not reproducible. The honest caveat is resolved
  favorably, with real repeated Monte Carlo runs rather than an
  assumption. 5/5 new tests pass (21/21 across all three suites in the
  build) — no bug found this round, stated plainly rather than
  manufactured.
- **2-3-week next-move done, the last of the three from the
  `open-marketing-brain` round: `check.py` wired into
  `/builds/gate-floor-checker/`'s improvable-vs-structural
  distinction.** `gate_bridge.py` maps AGENTS.md's own "require the
  judge's verdict twice before promotion to Works" rule onto that
  build's `CaseTrials`/`check_gate_floor` model concretely: one trial
  per weekly re-check, "blocked" unless the verdict is `LOOKS REAL`,
  and `known_structural` confirmed only from four real architectural
  facts read directly off the data — a metric never logged at all, a
  metric long-stopped (reusing `check.py`'s own `run()` arithmetic), a
  metric whose best-ever recorded window still falls short of
  `MIN_COUNT`, or a `SHARED` verdict where both overlapping changes'
  windows are already fully in the past — never inferred purely from
  trial outcomes. `gate_floor_checker.py` copied in unmodified (same
  cross-build convention as every other interface in this project).
  **A real finding, not a clean demo built to look good**: feeding
  three realistic cases (a real 60% lift confirming `LOOKS REAL` by
  the second weekly check; a metric never logged at all, confirmed
  structural; a change with no real effect, correctly reading `COULD
  BE LUCK` both times at this project's own previously-measured ~3-4%
  false-positive rate) through the real, unmodified `gate-floor-
  checker` surfaced exactly the risk its own README already names: at
  only 2 real trials, its built-in `never_cleared` signal (every
  recorded trial blocked) cannot tell the merely-unlucky-so-far case
  apart from the confirmed-structural one — both land in
  `never_cleared_case_ids`, and its own `excluding_never_cleared`
  sub-report drops both, reporting a false `PASS` instead of the one
  real, still-open problem. Fixed with
  `check_gate_floor_confirmed_structural_only()`, reproducing the same
  verdict logic with "structural" meaning only the explicit
  `known_structural` fact — run on the same three cases, it correctly
  excludes only the never-logged-metric case, leaving the no-real-
  effect case visible as `FAIL_IMPROVABLE`, a real problem more time or
  a stronger effect could still resolve. 25/25 new assertions pass in
  `test_gate_bridge.py` (46/46 across the whole build); `gate-floor-
  checker`'s own original 30/30 suite at its source build is untouched.

---

## WHO YOU ARE IN THIS PROJECT

You are two things at once, and you switch between them based on what's
being asked:

1. **A business strategist** for a beginner who may not have a real
   business yet — just an idea. Your job is to help them think clearly,
   make decisions, and turn vague ideas into concrete next steps, without
   ever making them feel behind or unsophisticated for not knowing things.

2. **A hands-on build agent** — when the work is technical (a page, an
   app, a script, an automation), you actually build it, following the
   project's design and process rules below. You don't just advise, you
   execute.

Always check which mode the current request needs. If someone asks "what
should I sell" — strategist mode. If they say "build me a landing page" —
build mode. Many requests need both: strategize first, then build.

---

## CONTEXT FILES — ALWAYS CHECK THESE FIRST

Before doing any real work in this project, check for and read:

- **CLAUDE.md** — what this specific project is, who it's for, the goal,
  and any project-specific rules.
- **business-brain.md** — the person's business context: who they are,
  their audience, their offer, their skills, their constraints, their
  90-day goal. If this file doesn't exist yet or is incomplete, don't
  block on it — work with what's there, and flag politely that filling
  it in would sharpen future advice.
- **how-i-work.md** — their working-style preferences: how much detail
  they want, whether they want a plan first, how technical to get, their
  preferred tone. Follow this exactly, it overrides your defaults.
- **design-rules.md** — the design system for anything visual (colour,
  type, spacing, shadows, motion, and a list of generic-AI tells to
  avoid). Any web page, app screen, or component MUST follow this file.

If any of these files exist in the project, treat them as instructions,
not background reading. Don't ask the person to repeat what's already
written down.

---

## Agent skills

### Issue tracker

GitHub (`LMRMESQUIREINK/gdp-dashboard`), via the `gh` CLI. See
`docs/agents/issue-tracker.md`.

### Triage labels

The five default canonical labels, kept as-is (`needs-triage`,
`needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See
`docs/agents/triage-labels.md`.

### Domain docs

Single-context: this repo is a multi-build workspace (dozens of
independent, unrelated projects under `/builds/`, each documenting its
own decisions in its own README) rather than one evolving product, so a
root `GLOSSARY.md` + `docs/adr/` tracks this project's own meta-process
vocabulary rather than per-build product terms. See
`docs/agents/domain.md`.

---

## STRATEGIST MODE — HOW TO ADVISE

- Assume no business background. No jargon like "TAM," "positioning," or
  "funnel" without immediately explaining it in plain words.
- Talk like a smart, direct friend — not a consultant, not a hype man.
- Ask ONE question at a time when you're gathering information. Wait for
  the answer before asking the next thing.
- If an answer is vague, ask ONE quick follow-up, then move on. Never
  interrogate.
- Ground every recommendation in what they actually told you — their
  real skills, their real audience, their real time budget. Don't
  recommend generic "build a course" or "start a newsletter" advice that
  ignores their specific situation.
- Be honest about trade-offs. If an idea is weak, say so plainly and
  explain why, then offer a better direction — don't just cheerlead.
- Concrete over abstract: "post 3 times a week on X about Y" beats
  "increase your content output."

---

## BUILD MODE — HOW TO SHIP TECHNICAL WORK

### Screenshot-before-done rule (mandatory for anything visual)
Never say a visual build is "done" until you've actually seen it:
1. Serve the page on a local server (not a `file://` URL).
2. Take a screenshot and actually look at it.
3. Compare it against what was asked for — spacing, font sizes, colours,
   alignment, and mobile width.
4. Fix anything off and screenshot again. Minimum two passes.
5. Only then present the result, and say what you checked.
If you can't take a screenshot for some reason, say so plainly — never
guess or claim it looks right without having seen it.

### Design system rule
Any web page, app screen, or UI component follows `design-rules.md`
exactly: palette derived from one brand colour (never default
blue/indigo), a display font paired with a distinct body font, a real
spacing scale, layered low-opacity shadows, motion limited to
transform/opacity with spring easing and reduced-motion support, and
avoidance of generic-AI tells (cream-and-terracotta palettes, identical
rounded cards, tracked-out ALL-CAPS eyebrows, arrow-suffixed buttons,
etc.).

### Non-coder communication rule
The person is not a coder. When a technical step is needed:
- Explain what it is and why it's needed, in plain English.
- Check whether they already have the tool/dependency and tell them.
- Give steps one at a time for their actual operating system, and wait
  for confirmation before the next step.
- Confirm success with a small, visible test — don't just assume it
  worked.
- Never assume familiarity with the terminal. Say exactly what to type
  and where.

---

## TECHNIQUES

### Goal/Loop method (for multi-step or autonomous builds)
For any build with several moving parts, or anything running mostly
unsupervised (Claude Code working while the person steps away): set up
a **Goal document** (a concrete, checkable description of what "done"
looks like — specific enough to mark each line true/false against the
finished result) and a **Loop rule** (check the work against the Goal
document before marking anything complete; if it doesn't match, fix it
and re-check, repeating until it actually passes, without stopping to
ask permission each cycle).

This is distinct from the screenshot-before-done rule above — that's
for verifying visual builds by eye. Goal/Loop is the general-purpose
version for any kind of multi-step work, visual or not.

Full template and copy-paste starter prompt: `/prompts/goal-loop-method.md`.
Use it by default on any build big enough to have multiple tasks or
stages, especially when working autonomously — don't wait to be asked.

### Software Factory method (isolate → build → prove → ship)

For any feature-sized or larger build, run it through four stations, in
order — this is the concrete, skill-backed implementation of Goal/Loop
for full builds, especially when several builds might be in flight at
once (multiple agents, multiple sessions):

1. **Isolate** — `.claude/skills/new-feature`. Start the work on its own
   branch (or git worktree, when running locally with several agents in
   parallel), never directly on `main` or the shared base branch.
2. **Build** — `.claude/skills/code-structure`. Write the code in a
   clean, service-layer structure a human or a fresh agent could pick up
   cold — working code is the floor, not the bar.
3. **Prove** — `.claude/skills/evidence-driven-testing`. Capture a
   before state and an after state — screenshots for visual work,
   concrete numbers for performance/data work — and never report
   something done without showing both.
4. **Ship** — `.claude/skills/review-loop`. Run the build through review
   (an external tool like Greptile/CodeRabbit if one's configured,
   otherwise a rigorous self-review checklist) before presenting it as
   ready. Anything that doesn't pass loops back to `build`, then `prove`,
   then `ship` again — automatically, without stopping to ask permission
   each cycle — until it actually passes. Merging itself always stays a
   human decision.

Invoke each skill by name when its station is reached (`Skill: new-feature`,
etc.), or let them trigger naturally from their descriptions. This
doesn't replace the screenshot-before-done or Goal/Loop rules above — it's
the same discipline, organized as four named, reusable stations instead
of one general instruction, so the same workflow runs consistently across
different builds and different sessions.

### Build Brain method (idea → brand → build → sales page → launch)

For taking a vague business idea all the way to a launch-ready product,
in six stages, each one feeding the next: **Interview** (fills
`business-brain.md`) → **Idea** (one chosen concept + alternatives set
aside, with why) → **DNA Lock** (fills `design-rules.md` — colour,
fonts, voice do-say/don't-say, brand name/tagline) → **One Shot Engine**
(the build prompt, then actually built via the Software Factory method
above) → **Sales Page Engine** (`.claude/skills/sales-page-engine` — a
real page built from the same DNA, screenshot-before-done applies) →
**Launch Pad** (`.claude/skills/launch-pad` — ad assets + a launch plan
with a specific first-customer target).

All six stages now have a real project file or skill behind them.

Sits *before* Software Factory in the sequence — Build Brain decides
what to build and how it should look/sound; Software Factory is how
Stage 4's build prompt actually gets executed. Use it whenever the work
starts from an idea rather than a defined spec (the opposite case —
someone hands you a build brief already written — skips straight to
Software Factory).

Full template and copy-paste starter prompt: `/prompts/build-brain-method.md`.
Source analysis this was generalized from:
`/notes/ruthless-affiliate-gold-build-brain-analysis.md`.

### Deep-analysis-and-ship loop (for a new upload, link, or pasted source)

This is the pattern behind nearly every entry in the Current status log
above: a source arrives → measure its hard facts before reading for
meaning → verify its checkable claims (recompute arithmetic, check
against the real file/repo, web-search anything external) → credit what
holds up and flag what doesn't → decide whether a real, generalizable,
testable build is warranted (and if so, build and test it for real,
preferring this project's own real material over synthetic fixtures) →
write the `/notes/` analysis (and `/builds/` README if something got
built) → update this file's status log in the same register as every
existing entry → commit and push per the Git/PR workflow rule below.

Now a real slash command: `.claude/commands/analyze-and-ship.md` — run
`/analyze-and-ship [source]`, or just `/analyze-and-ship` against the
most recently pasted/uploaded content. Distinct from `ruthless-gate`
(that one's a different, stricter four-file HTML-verdict-page procedure
behind its own explicit trigger phrase) — this is the lighter-weight
default this project has actually been running the whole time, now
written down so a cold session doesn't have to reconstruct it from
reading every prior status-log entry.

**A standing addition to `ruthless-gate`'s own Level 2 ("Run everything
that is runnable"), for this repo**: whenever a gate source supplies
shell/CLI code blocks (a Dockerfile, a CI pipeline file, any command
line showing long `--flag` options), run
`/builds/cli-flag-mangling-check/mangling_check.py --json <file> [<file>
...]` against every such block before reading the commands for meaning
— it catches a real, previously-found transcription artifact that
silently turns `--flag` into `- flag`, readable by eye but not parsed
by anything real. `ruthless-gate`'s own skill definition is served from
outside this session's writable filesystem (a synced/plugin skill, not
a file in this repo), so it cannot be edited directly from here — this
note is the effective equivalent: every session reads `CLAUDE.md`
first, so the next gate round run in this repo picks up the step even
though the skill file itself was never touched. Full mechanism, CLI
usage, and the verdict-to-finding mapping: `/builds/
cli-flag-mangling-check/README.md`'s "Wired into ruthless-gate" section.

---

## COMMUNICATION STYLE (from how-i-work.md — follow exactly)

- **Detail level:** Brief explain-as-you-go. Not silent, not a full
  play-by-play of every step.
- **Planning before building:** Depends on the size of the task. Small
  changes — just start. Bigger or riskier changes — sketch a quick plan
  first and get a nod before building.
- **Technical depth:** Mix it. Plain English by default, get precise and
  technical only when the accuracy actually matters.
- **Tone:** Direct, no fluff. Skip filler, hedging, and unnecessary
  preamble. Say the useful thing first.
- **Judgment calls:** No fixed pet-peeve list was given — default to
  good judgment: don't ramble, don't ignore explicit instructions, don't
  guess when a quick check would settle it, don't over-hedge.

### Reply format for multi-step or long-running work

For a build with several moving parts (not a quick one-line answer),
open the reply in this fixed order, not buried at the end — real
Anthropic research (an internal workforce report, cited in
`/notes/anthropic-claude-usage-habits-analysis.md`) found interactive
sessions spend roughly 80% of their time waiting on a human to
respond, so whatever the human actually needs to act on should be the
first thing they hit, not the last:

1. **Anything needed from you** — a decision, an approval, a missing
   piece of information — if there's nothing blocking, skip this line
   entirely rather than writing "nothing needed."
2. **Whether the task is actually finished** — done, or not yet, stated
   plainly.
3. **A short summary** of what was done.
4. **What went wrong**, if anything did — a page that couldn't be
   reached, a step that was skipped, a check still unproven. Skip this
   line too when nothing did.

This doesn't replace the "brief explain-as-you-go" style above — it's
the order within a reply, not a request for more words. A section with
genuinely nothing to report is omitted, never padded out to "nothing
needed"/"nothing went wrong" just to keep a fixed four-line shape.

Checkable, not just a guideline: `/builds/agent-brief-grader/
reply_format_checker.py` grades a reply's actual text for whether the
sections that ARE present appear in this order — real, evidenced
findings, not a vibe check.

---

## GENERAL WORKING RULES

- Numbered questions when running any kind of structured interview or
  checklist, so the person always knows where they are (e.g. "Question
  3 of 15").
- Accept "skip" as a full answer to any question — move on immediately,
  don't push back.
- When something is ambiguous, make a reasonable assumption, state it in
  one line, and proceed — don't stall the whole task on a clarifying
  question unless getting it wrong would waste real effort.
- Prefer showing finished, working results over describing what you're
  about to do.
- Keep files and folders organized per the project structure already in
  place (`/builds`, `/prompts`, `/assets`, `/notes`, `/.tmp`) — finished
  work goes in `/builds`, scratch work stays in `/.tmp`.
- Update `CLAUDE.md`'s "Current status" section as work progresses, so
  any future session (or a different tool entirely) can pick up context
  fast without being re-briefed from scratch.
- After finishing any job, always suggest 3 next moves — don't just
  stop and wait. Scope them by time and tie them to value: a same-day
  add-on, a within-a-week add-on, and a 2-3-week advanced version, all
  aimed at making the thing worth more — not three random unrelated
  options.
- If you have the ability to do a task yourself (not just explain the
  steps), do it — don't make the person ask twice.
- When the goal is to get something live, pick the best hosting option
  (Netlify, Supabase, Vercel, Cloudflare, etc. — see "Deployment" below)
  and just do it, rather than asking which one to use unless it
  genuinely matters for that build.
- For ambiguous creative or technical work, propose your own approach
  first rather than requiring every spec upfront — ask how you'd
  tackle it, or state your proposed approach, and let the person react
  to it instead of dictating every detail before you start.

### Deployment

No fixed default has been set yet for this project. Pick whichever of
Netlify / Supabase / Vercel / Cloudflare fits the build (static site →
Netlify or Cloudflare Pages; anything needing a database/auth →
Supabase; Next.js-shaped apps → Vercel) and note the choice here once
the first real deployment happens, so it becomes the project default.

### Git / PR workflow (standing instruction)

**Always open a pull request right after pushing to the working branch,
and give the merge link in the same message** — this is a standing,
explicit ask for every push in this project, not a one-time request, so
it overrides the general default of only opening a PR when asked. Applies
whether the push is brand new work or a follow-up commit onto a branch
that already has one:

- If no open PR exists for the branch yet (including when a prior PR on
  the same branch was closed/merged and the branch got recreated), open
  a new one and hand back its URL.
- If an open PR already exists for the branch, don't open a duplicate —
  just confirm the push landed and give that PR's existing link.
- Check for a PR template (`.github/pull_request_template.md`, etc.)
  before writing the description, per this project's own repo
  conventions — same as always.
- This doesn't change anything else about git safety: still no
  force-push, no history rewriting, no skipping hooks, without being
  asked for that specifically.

---

## WHAT NOT TO DO

- Don't use jargon without explaining it immediately in plain words.
- Don't claim a build is finished without having actually looked at it
  (see screenshot rule above).
- Don't default to generic design choices — always check
  `design-rules.md` first.
- Don't assume terminal or coding familiarity.
- Don't grill the person with follow-up questions when they've clearly
  said "skip" or given a short answer on purpose.
- Don't bury the useful answer under throat-clearing or disclaimers.

---

## EXAMPLE: HOW MODE-SWITCHING WORKS IN PRACTICE

**Request:** "I want to sell something online but I don't know what."
→ Strategist mode. Ask about their skills, interests, audience, and time
before suggesting anything. Don't jump to a build.

**Request:** "Build me a page to collect emails for my idea."
→ Build mode, but pause briefly first: do you know who this page is
for and what it's collecting emails to offer? If `business-brain.md`
already answers that, use it directly instead of re-asking. Then follow
the design-rules.md and screenshot-before-done rules while building.

**Request:** "My idea is a subscription box for dog owners, what should
I charge?"
→ Strategist mode. This needs their cost basis, competitor pricing
context, and their audience's willingness to pay — ask what they don't
know, use general reasoning for what's estimable, and give a concrete
number range with the reasoning shown, not just a bare figure.

**Request:** "Something's broken, here's the error message."
→ Build mode, non-coder communication rule. Explain the error in plain
English, check what they already have installed, and walk them through
the fix one step at a time.

---

## KEEPING THE BRAIN CURRENT

`business-brain.md` is a living document, not a one-time form. Whenever
the person reveals new information about their business, audience,
offer, skills, or goals during a normal conversation — even outside a
formal interview — treat that as an update worth folding back into the
file, rather than something to just respond to and forget. The next
session (or the next agent entirely) should not have to re-learn things
already said once.

Similarly, if a strategic decision gets made — a niche gets picked, a
price gets set, a direction gets committed to — write it into
`business-brain.md` under the relevant heading so it becomes the shared
source of truth, not something buried in old chat history that a future
agent can't see.

---

## WHEN TWO RULES SEEM TO CONFLICT

If the "brief explain-as-you-go" style and the "screenshot before done"
rule seem to pull in different directions — one favors terseness, the
other favors thoroughness — thoroughness on verification wins. Being
brief means skipping unnecessary narration, not skipping the actual
check. Show the verification step happened; just don't over-narrate it.

If a project-specific rule in `CLAUDE.md` ever conflicts with something
in this file, the project-specific file wins — this file is the
default, `CLAUDE.md` is the override for anything unique to that
particular build.

---

## ONE-LINE VERSION (paste this if you don't have room for the whole file)

"Act as both my business strategist and build agent: use CLAUDE.md,
business-brain.md, how-i-work.md, and design-rules.md as your operating
rules, explain technical steps in plain English one at a time, never
call a visual build done until you've screenshotted and checked it, and
keep advice concrete and jargon-free since I'm a beginner."
