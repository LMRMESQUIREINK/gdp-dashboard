# Analysis: `tashfeenahmed/freellmapi`

**Source:** a bare GitHub URL, `https://github.com/tashfeenahmed/freellmapi.git`,
no accompanying instruction — per this project's standing convention, the
bare link is itself the instruction to run the full deep-analysis-and-ship
loop.

## 0. Repeat-upload check

```
grep -il "freellmapi\|tashfeenahmed" notes/*.md CLAUDE.md
```
Zero matches — a genuinely new source.

## What this is

FreeLLMAPI: a real, substantial, MIT-licensed monorepo (server, React
client, CLI, Electron desktop app, npm/Docker/App Store/Play Store/
Microsoft Store distribution) at commit `dc8228c` (v0.16.72, dated the
day of this analysis). It aggregates free tiers from dozens of LLM
providers behind one OpenAI-compatible `/v1` endpoint, with a router that
picks the best available model per request, fails over when one is
rate-limited, and tracks per-key usage against each provider's free-tier
cap. Copyright Tashfeen Ahmed, 2026.

## Measured first

- 75 files directly under `server/src/providers/`, but the real
  `Platform` union type (`shared/types.ts`) lists **115** distinct
  platform identifiers — more than the file count, since several files
  (`OpenAICompatProvider`, `KeylessDecisionProvider`, `DailyGateway`,
  `SpecialistProvider`) are instantiated multiple times for different
  platforms. `register(` is called **114** times in the provider
  registry.
- The README's 12 providers shown with logos (Google, Groq, Cerebras,
  OpenCode Zen, Mistral, OpenRouter, Cloudflare, Cohere, Z.ai, NVIDIA,
  HuggingFace, ModelScope) plus its stated "and 75 more free providers"
  sums to **87**, matching the headline "87 free LLM providers" figure
  exactly as stated — a real, checkable number that holds up precisely,
  once the 10 search-only and several voice/image/decision-only
  platforms (both explicitly self-disclosed in the type's own comments,
  see below) are accounted for separately from the "LLM provider" count.
- The signed model catalog itself (backing "736 model families / 1,313
  endpoints / 10.1 billion tokens/month") is **not** checked into this
  repo — it's fetched live from `freellmapi.co`, confirmed blocked from
  this sandbox (`curl` returns `403 connect_rejected`, the same
  egress-restriction class already documented for dozens of other
  vendor domains in this project). Those specific headline counts are
  `source-is-silent` from here, not disputed — a reasonable design,
  since the catalog is the proprietary data asset behind the premium
  tier, not something an MIT license would require disclosing in the
  repo itself.

## Verified claims

1. **"Keys stored encrypted."** Confirmed exactly, and more rigorously
   engineered than the one-line README claim suggests: `server/src/lib/
   crypto.ts` implements real AES-256-GCM, with a deliberately pinned
   16-byte GCM auth-tag length (`AUTH_TAG_BYTES = 16`) — the code's own
   comment explains this closes a real vulnerability class, since Node's
   default accepts any tag from 4–16 bytes per RFC 5116 §3.2, and a
   4-byte tag lets anyone who can rewrite an `api_keys` row brute-force a
   forged ciphertext at 2^32 attempts instead of 2^128. The dev-fallback
   key is deliberately written to a sibling file next to the database
   (not inside it, and not world-readable, via an atomic
   temp-file-then-rename with permissions restricted before the rename)
   specifically because storing the key beside the ciphertext it protects
   in the same database file would mean copying the DB also copies the
   key. A boot-time probe (`probeStoredSecrets`) decrypts one row to turn
   "every provider's health check looks broken" into a single accurate
   diagnosis when a restored database's key file doesn't match.
2. **"A router picks the best available model for each request, falls
   over to the next provider when one is rate-limited, and tracks
   per-key usage."** Confirmed, and substantially more sophisticated than
   the README's one-sentence summary implies: `docs/en/architecture/
   01-routing-and-bandit-scoring.md` documents a genuine **contextual
   multi-armed bandit**, not a round-robin or fixed-priority chain —
   checked directly against the real `server/src/services/scoring.ts`
   and `router.ts`, not trusted from the doc's prose:
   - `sampleBeta`/`sampleGamma` in the real code is a correct, textbook
     Marsaglia & Tsang rejection-sampling Gamma generator (the
     `shape < 1` boosting trick, `d = shape - 1/3`, `c = 1/sqrt(9d)`),
     confirmed by reading the function line by line.
   - `MAX_PENALTY = 10`, `DECAY_INTERVAL_MS = 2 * 60 * 1000`,
     `RATE_LIMIT_MAX_DAMP = 0.6` all confirmed exactly in the real
     source, matching the doc's stated "a 429 penalty 0..10 that decays
     1 point per 2 minutes, keeping 40% of score at max penalty" claim
     precisely (`rateLimitFactor(10) === 1 - (10/10)*0.6 === 0.4`).
   - The reliability axis's decay-weighted sample window (7 days, 2-day
     half-life, `0.5 ** (age_days / 2)`) and the intelligence axis's
     tier-dominant, √-compressed rank composite are both confirmed
     directly in `scoring.ts`.
3. **The Platform-type's own self-disclosure.** The 115-entry union
   type carries dense, specific inline documentation of each provider's
   real free-tier terms (exact quota numbers, dates of observation, issue
   numbers for where a quirk was discovered) and explicitly separates
   search-only platforms (`SEARCH_PLATFORMS`, a named constant of 10:
   tavily, exa, firecrawl, linkup, parallel, serpsearch, keenable, brave,
   outcrawl, tinyfish — with a comment stating plainly "Web search APIs
   ... not chat providers") plus several decision-only/voice-only/
   image-only platforms, from genuine chat providers — a repo disclosing
   its own category boundaries rather than letting "87 free LLM
   providers" be read as "87 interchangeable chat completion endpoints."

## Credited

This is among the most rigorously engineered, most precisely
self-documented sources this project has analyzed — in the same
register as `morluto/rea`, `bytedance/deer-flow`, and `deepseek-ai/
deepseek-harness`'s `AGENTS.md`. The architecture docs lead with the
source file they describe (`> Source: server/src/services/router.ts,
scoring.ts`) and state every constant's real value inline; the crypto
module's comments explain *why* each defensive choice exists, not just
what it does; and the Platform type's inline per-provider notes read
like a maintained incident log, not marketing copy.

## No contradicted claim found

Every specific, checkable claim in this round's scope held up exactly
against the real source. The one honest limitation is structural, not a
discrepancy: the live catalog's headline aggregate numbers can't be
independently recomputed from this sandbox, since they live outside the
repository by design.

## Build decision

Checked `/builds/` first across the project's existing provider/routing-
adjacent work: `provider_breaker.py` (circuit-breaker state machine),
`account-headroom-monitor` (usage-percentage comparison, no learning),
`jev-pattern-router` (a trained classifier picking one category),
`token_budget_gateway.py` (hard caps, no demotion ramp). None of them
implement a contextual bandit with Thompson sampling over a Beta
posterior, decay-weighted reliability, or multiplicative guardrails —
a genuinely new mechanism. Built `/builds/contextual-bandit-router/`:
a standalone, dependency-free Python reimplementation of the real
scoring engine (reliability/speed/intelligence axes, the two
guardrails, the combined score), independently re-derived rather than
copied, with 51/51 tests passing including a real statistical
correctness check on the reimplemented Gamma sampler (sample mean/
variance against the theoretical Beta distribution) and a genuine
simulated-traffic demonstration that the bandit converges to a better
provider and recovers when a leading provider degrades — not merely
unit tests against the documented formulas.

## Deliberately not built (round 1)

- The fallback-loop failure-classification dispatch table (401/402/403/
  429/5xx-specific cooldowns) — closer in kind to the already-built
  `provider_breaker.py`'s domain than to this round's scoring-algorithm
  finding.
- The per-key bandit and LLM-based "decision routing" strategy-picker —
  both real, but each reuses the same `sample_beta`/`combine_score`
  machinery at a different granularity rather than being a new
  algorithm.
- A live fetch of `freellmapi.co`'s catalog — blocked from this sandbox.

## Addendum 1: the per-key bandit (round 2, within-a-week move)

Re-cloned the repo fresh (same commit `dc8228c`, unchanged) specifically
to read Section 8 ("In-Model Key Selection (Bandit per Key)") of
`docs/en/architecture/01-routing-and-bandit-scoring.md` and Section
12.1's "Key Selection Strategy" table, then verified both against the
real `server/src/__tests__/services/router-key-bandit.test.ts` and
`server/src/__tests__/routes/routing-semantics.test.ts` behavioral tests
before writing anything.

Confirmed real and exact: `keyScore = 0.75 * sampleBeta(...) + 0.25 *
speedScore(...)`, the fallback-to-round-robin rule when no available key
has any recorded data, the single-key trivial-win rule, the
gate-excludes-regardless-of-score rule, `round-robin`'s strict
score-blind rotation, and `least-remaining`'s "layers on top of the
existing order — ties fall back to that order instead of rowid" rule —
the last confirmed via three separate real tests, including the exact
`[first, second, first]` three-pick sequence when no quota observation
exists at all.

One gap in the real source's own documentation, stated rather than
silently resolved: no real test shows a *known* remaining-quota key
ranked against an *unknown* one. `per_key_bandit.py` ranks unknown
behind known — this build's own choice, not confirmed from source.

Built `/builds/contextual-bandit-router/per_key_bandit.py`, reusing
`bandit_router.py`'s already-proven reliability posterior, Beta sampler
and speed score rather than duplicating them. 17/17 tests pass on the
first real run, 8 of them direct reproductions of the real source's own
named test scenarios (including the exact three-pick round-robin
sequence above). No bug found in this round's build. Full writeup in
the build's own README.

## Addendum 2: the failure-classification table (round 3, two-week move)

Re-cloned the repo a third time (same commit `dc8228c`, unchanged) to
read Section 9 ("Fallback Loop & Exhaustion Diagnostics") of the real
doc in full. Built `/builds/contextual-bandit-router/failure_classifier.py`
implementing the real 10-row dispatch table plus model-level failure
benching and the empty-completion streak exemption.

Checked two real, easily-conflated distinctions precisely: the `*`
footnote (penalty suppressed when another usable key remains) covers
four rows, while "provider-moment attribution" exempts a different,
narrower set that excludes 403 model forbidden — both verified with
dedicated discrimination tests. **Found and fixed a real bug on the
first test run**: the non-Gemini "Retry-After, else next UTC midnight"
cooldown applied the Gemini-only "never shorter than midnight" floor
unconditionally, silently overriding a plain `Retry-After: 60` with
next UTC midnight. Fixed by scoping the floor to the Gemini branch only.
42/42 tests pass after the fix.

## Addendum 3: decision routing (round 4, three-week move)

Section 12.1 ("Decision Routing") and the Section 12 strategy-preset
weight table. Built `/builds/contextual-bandit-router/decision_routing.py`
— a pluggable `Decider` protocol (no live decision-model API in this
sandbox) around real, tested excerpting (400/1600-char clips), a
30-minute judged-text cache, and all four documented when-in-doubt-
Balanced triggers (low confidence, timeout, no usable key, call
failure), reusing `bandit_router.py`'s `RoutingWeights` for the four
strategy presets. 19/19 tests pass on the first real run, no bug found.

With both moves done, the only item left from any round's "deliberately
not built" list is a live fetch of `freellmapi.co`'s blocked catalog —
a network restriction, not a scope gap.

## Addendum 4: wired into `/builds/trading-jarvis/` (round 5)

`bandit_router.py` and `failure_classifier.py` copied in unmodified as
`jarvis_model_router.py`'s mechanics, governing which Anthropic model
answers `ask_jarvis()`'s single `client.messages.create()` call — a
fifth, independent layer under trading-jarvis's four existing tool
categories, not a tool itself.

Re-cloned `tashfeenahmed/freellmapi` fresh before touching anything;
same commit `dc8228c`, unchanged. The real wiring needed one honest
adaptation, stated plainly in `jarvis_model_router.py`'s own module
docstring rather than silently assumed: trading-jarvis has exactly one
provider (Anthropic) and one shared `ANTHROPIC_API_KEY` across every
candidate model, where freellmapi's real table assumes many providers
each with their own several keys. That collapses most of the table's
skip-scope distinctions — a `KEY`/`PLATFORM`-scoped failure (401, 403
account suspended, 429 transient, 5xx/timeout/transport) would hit any
other candidate model identically, since they all share the one key,
so this router re-raises immediately rather than falling back, and
leaves the attempted model's own reliability score untouched. Only
`MODEL`/`MODEL_AND_KEY`-scoped failures (403 model forbidden, 429 daily
exhausted, context too large, response_format ignored) are genuinely
model-specific under a shared key, since Anthropic can restrict or
retire one model independently of the others — only those trigger a
real Thompson-ranked fallback to the next candidate. Anthropic's SDK
also gives no structural way to tell "daily exhausted" from "transient"
429s apart the way freellmapi's own responses do, so a `Retry-After`
header over one hour is read as the daily-exhausted signal — this
build's own heuristic, not sourced from either repo. Ranking itself
uses only the reliability axis (`reliability_posterior`/`sample_beta`
reused directly, unmodified) — no fabricated speed/intelligence inputs
for models this build has no real per-model telemetry for.

Default behavior is unchanged unless opted into: with
`JARVIS_MODEL_FALLBACKS` unset, the candidate list is exactly the one
existing `MODEL`, and the router re-raises on any classified failure
exactly as the unwrapped call already did — confirmed by re-running
both pre-existing mocked-Anthropic-client suites
(`test_jarvis_memory.py`, `test_jarvis_okf.py`), both still 16/16 and
19/19 with zero regression and zero stray state file written (reliability
persistence is skipped entirely with fewer than two real candidates,
since there's nothing to rank or remember).

**One real bug found and fixed on this round's own first test run, not
assumed working from the design**: the success path unconditionally
called `EmptyCompletionTracker.record(model_id, key, False)` right
after recording an empty completion as `True` within its exempt streak
— immediately resetting the very streak counter just incremented, so a
model could never actually reach the real 3-consecutive threshold
regardless of how many empty completions it returned in a row. Caught
by a dedicated 3-in-a-row test failing on the first real run (the
streak stayed at 0 after every call); fixed by returning immediately
after accepting an exempt empty completion, without touching the
tracker again. A second, separate issue surfaced in this round's own
tests rather than the module: with two candidates starting from an
identical Beta(1,1) prior, Thompson-sampled ranking is genuinely random
per call, so two early drafts of the test assumed a fixed candidate
order and flaked roughly half the time — fixed by forcing a
deterministic rank order via monkeypatch where the test is specifically
about streak/bench logic, and by asserting on *which* candidate was
tried rather than assuming a name for the full `ask_jarvis()` wiring
test, confirmed stable across 5 repeated real runs afterward.
`test_jarvis_model_router.py`: 43/43 assertions, including every real
Anthropic SDK exception type mapped through `classify_exception`
(constructed as real `httpx2.Request`/`Response` objects, never a live
call), the KEY/PLATFORM-vs-MODEL/MODEL_AND_KEY fallback distinction
proven both ways, a fully-benched pool still being tried (demote, never
fully exclude), and the full wiring exercised end-to-end through
`ask_jarvis()`'s real dispatch loop with a mocked Anthropic client.
