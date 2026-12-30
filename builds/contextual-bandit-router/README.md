# Contextual Bandit Router

A standalone, dependency-free Python reimplementation of the model/provider
routing engine documented in `tashfeenahmed/freellmapi`'s
`docs/en/architecture/01-routing-and-bandit-scoring.md`, read directly
against the real `server/src/services/scoring.ts` and `router.ts` before
anything was written here. Nothing is copied — every formula and constant
was independently re-derived and re-implemented in plain Python.

## Source

`https://github.com/tashfeenahmed/freellmapi` — FreeLLMAPI, a real,
substantial MIT-licensed monorepo (server + React client + CLI + Electron
desktop app, ~v0.16.72) that aggregates free tiers from 87+ LLM providers
behind one OpenAI-compatible `/v1` endpoint. Full write-up:
`/notes/freellmapi-analysis.md`.

## The mechanism

When you're spreading requests across many unreliable, rate-limited
free-tier providers, two naive strategies both fail: strict priority order
keeps hammering a provider that's currently down, and plain round-robin
wastes traffic on providers that are reliably worse. FreeLLMAPI's real
router solves this with a **contextual multi-armed bandit**:

- **Reliability** is sampled from a **Beta posterior** via **Thompson
  sampling** — `α = successes + 1`, `β = failures + 1` (Beta(1,1) uniform
  prior), with `successes`/`failures` themselves decay-weighted pseudo-
  counts over a 7-day window with a 2-day half-life (`0.5 ** (age/2)`).
  Exploration is automatic and proportional to uncertainty — no separate
  epsilon-greedy schedule needed.
- **Speed** blends saturating throughput (`1 - exp(-tok/s / 60)`) with a
  linear TTFB ramp (300ms→1.0, 5000ms→0.0), 60/40.
- **Intelligence** is a tier-first, √-compressed rank composite
  (`tierValue*1000 - sqrt(rank)*31`) so the worst model in a higher tier
  always strictly beats the best model in the tier below.
- Two **multiplicative guardrails** — never hard gates — demote a model
  that's near its monthly token budget (a tunable ramp from 20%-remaining
  down to a 10%-of-score floor) or currently throwing 429s (a 0–10 penalty
  that decays by 1 point every 2 minutes, capping damage at 60% of score).

## Verified against the real source before building

- The Beta/Gamma sampler is a correct, textbook Marsaglia & Tsang
  rejection-sampling implementation in the real `scoring.ts` — confirmed
  by reading the code line by line, not assumed from the doc's one-line
  description.
- `MAX_PENALTY = 10`, `DECAY_INTERVAL_MS = 2 * 60 * 1000`,
  `RATE_LIMIT_MAX_DAMP = 0.6` all confirmed exactly in the real
  `scoring.ts`/`router.ts`, matching the architecture doc's stated
  formulas and "keeps 40% of score at max penalty" claim precisely.
- The key-encryption module (`server/src/lib/crypto.ts`) backing the
  README's "keys stored encrypted" claim is genuine AES-256-GCM, not a
  toy cipher — with a deliberately pinned 16-byte auth-tag length closing
  a real truncation-forgery vulnerability class (GCM otherwise accepts a
  4–16 byte tag per RFC 5116 §3.2), an atomic key-file write ordered so
  the key is never briefly world-readable, and a boot-time probe that
  turns "every provider looks broken" into one accurate diagnosis when a
  restored database's key file doesn't match its ciphertext.
- The `Platform` union type (115 entries) carries per-provider free-tier
  terms as inline comments with real, specific numbers (e.g. "30
  calls/5-hour account allowance," "$5/workspace in recurring monthly
  credits," "100K tokens/day over 'free and basic' models only") and
  explicitly separates 10 web-search-only platforms
  (`SEARCH_PLATFORMS`) and several decision-only/voice-only/image-only
  ones from genuine chat providers — the repo discloses this distinction
  itself rather than letting a reader assume every platform is a chat
  LLM.
- `freellmapi.co` (the live, signed model catalog the README's "736
  model families / 1,313 endpoints / 10.1B tokens/month" headline
  depends on) is blocked from this sandbox (`403 connect_rejected`),
  the same restriction class already documented for dozens of other
  vendor domains in this project. Those specific headline counts are
  `source-is-silent` from here — unverifiable, not disputed — since the
  catalog itself is intentionally not checked into the MIT-licensed repo
  (it's the proprietary data asset behind the $19/yr premium tier, kept
  server-side with a clean, honestly-disclosed 30-day free-tier lag
  rather than hidden gating logic inside the open-source client).

## Build decision

Checked `/builds/` first: `provider_breaker.py` (ai-system-design-toolkit)
is a closed/open/half-open circuit breaker with bounded retry/backoff —
a state machine, not a learned-preference bandit. `account-headroom-monitor`
compares account-level usage percentages for notify-never-auto-switch
alerts — no scoring, no learning. `jev-pattern-router` is a trained
classifier picking a *category*, not a multi-armed bandit ranking several
candidates by live performance. `token_budget_gateway.py` enforces hard
per-request/daily/monthly caps — a refusal, not a demotion ramp. None of
them implement a contextual bandit with Thompson sampling, decay-weighted
reliability, or multiplicative guardrails. This is a genuinely new
mechanism for this project.

## Proven

`test_bandit_router.py`, 51/51 passing on the real run, no bug found in
this build's own first draft:

- Every formula checked against its exact documented constants (the
  60%-at-60-tok/s throughput saturation point, the 300ms/5000ms TTFB
  boundaries, the tier-dominance property, the headroom ramp's midpoint
  and floor, the rate-limit factor's 40%-at-max-penalty value, the
  penalty decay's exact 2-minute step).
- A real **statistical correctness check** on the independently
  reimplemented Gamma sampler — not just "the code looks like the
  formula" — confirming 20,000+ Beta-distributed samples match the
  textbook theoretical mean and variance within tolerance.
- **The central proof this build exists to make**, the same
  "does the mechanism actually work" discipline this project applied to
  `active-falsification-harness`'s CEM-vs-uniform-sampling demonstration:
  simulating 1,000 rounds of real routing decisions between a genuinely
  reliable provider (95% success) and a genuinely flaky one (55%), the
  Thompson-sampling bandit converges to routing over 85% of its last 200
  requests to the better provider, after automatically exploring both
  early on with no information. A second simulation proves the bandit
  isn't permanently frozen on an early read: when the leading provider
  suddenly degrades to 5% success and the laggard recovers to 95%,
  traffic shifts to the recovered provider within 200 further rounds.

## Round 2: the per-key bandit (`per_key_bandit.py`)

The within-a-week follow-up named in round 1's own "deliberately not
built" list. Re-cloned the repo fresh (same commit, `dc8228c` — unchanged)
specifically to read Section 8 ("In-Model Key Selection (Bandit per Key)")
of `docs/en/architecture/01-routing-and-bandit-scoring.md` and the real
`server/src/services/declarative-config.ts`-driven "Key Selection
Strategy" table in Section 12.1, then verified both against the real
behavioral tests in `server/src/__tests__/services/router-key-bandit.test.ts`
and `server/src/__tests__/routes/routing-semantics.test.ts` before writing
anything — same discipline as round 1.

This is a genuinely **separate, finer-grained** bandit from the
provider/model-level one above — the real docs state this explicitly
("model ranking and key selection are independent choices, and folding
this into the strategy enum would make switching key policy also switch
the model bandit"). When one provider has several free-tier API keys
(several accounts, several regions), `per_key_bandit.py` picks which key
to use, reusing `bandit_router.py`'s already-proven `reliability_posterior`,
`sample_beta` and `speed_score` rather than duplicating them:

```
keyReliability = sampleBeta(alpha_key + community_alpha, beta_key + community_beta)
keySpeed       = speedScore(keyStats.tokPerSec, keyStats.avgTtfbMs)
keyScore       = 0.75 * keyReliability + 0.25 * keySpeed
```

Three key-selection strategies, all read from the real source: `auto`
(bandit-ranked when any available key has data, else round-robin),
`least-remaining` (re-ranks that same existing order by observed
remaining quota, roomiest first, with ties falling back to the order that
was already there), and `round-robin` (strict rotation, ignoring every
score, with cooldown/rate-limit/disabled gates still applied).

**One real design choice this module makes that the source doc never
specifies**, stated plainly rather than silently assumed: every real test
read for `least-remaining` shows either "no key has a quota observation at
all" (both `None`) or "both keys tie exactly" (a shared account-wide
pool) — never one key with a *known* remaining fraction against one with
an *unknown* one. This module ranks "unknown" behind "known" rather than
guessing it means full or empty — this build's own choice, not confirmed
from the real source.

Proven via `test_per_key_bandit.py`, 17/17 passing on the first real run,
no bug found: eight of the seventeen are direct reproductions of the real
source's own named test scenarios (prefers the better-success-rate key by
>3x; still explores a key with zero data, at the same 3000-draw scale the
real test's own comment explains is needed to avoid Thompson-sampling
flakiness; a gated key is excluded regardless of score; a single key
always wins trivially; two keys with zero data split exactly evenly;
`round-robin` ignores scores entirely even with strong history and still
skips a gated key while rotating the rest; `least-remaining` reorders a
drained key behind a roomy one even though rowid order would pick the
drained key first; `least-remaining` with *no* quota observation anywhere
reproduces the real source's own exact three-pick sequence,
`[first, second, first]`, proving the fallback-to-round-robin rule holds
char-for-char) — the rest exercise the tied-known-quota case, the
quota-ties-fall-back-to-*bandit*-order case (not just insertion order),
the unknown-vs-known design choice above, and an invalid-strategy error.
Re-ran the flake-prone exploration test under 20 different seeds with
zero flakes, and confirmed the pre-existing 51 `bandit_router.py` tests
are still unaffected (51/51, unchanged).

## Round 3: the failure-classification table (`failure_classifier.py`)

The "two-week" move from round 1's own "Deliberately not built" list.
Re-cloned the repo a third time (same commit `dc8228c`, unchanged) to
read Section 9 ("Fallback Loop & Exhaustion Diagnostics") of
`docs/en/architecture/01-routing-and-bandit-scoring.md` in full,
transcribed verbatim into the module's own docstring before writing any
code.

Implements the real 10-row dispatch table (which error gets which skip
scope — key only / model / platform / model+key / key-and-every-model-
on-platform-plus-platform — which cooldown, which model penalty, and
whether it counts toward rate-limit learning), plus the two bookkeeping
rules around it: model-level failure benching (3 qualifying failures
across keys within 15 minutes benches the model on all its keys for 10
minutes) and the empty-completion streak exemption (3 consecutive
reasoning-truncated completions on one model+key lifts the normal
"exempt" treatment).

Two real, precise distinctions this round checked rather than
conflated, each with its own dedicated discrimination test: the
footnote's `*` ("only when no other usable key remains") covers four
rows (403 model forbidden, 429 daily-exhausted, 429 transient, 5xx/
timeout/transport), while the separate "provider-moment attribution"
exemption covers a **different, narrower** set — 429/5xx/timeout/
transport only, explicitly excluding 403 model forbidden. A module that
conflated these two would wrongly suppress the model-forbidden penalty
under provider-moment attribution; `TestProviderMomentAttributionExemption.
test_model_forbidden_is_NOT_exempted_by_provider_moment_attribution`
locks in the correct, narrower reading.

Two places where the real source text under-specifies a detail, stated
plainly rather than silently resolved: the exact escalation-ladder
cooldown schedule beyond "90s / escalation ladder" (this module's own
90/180/360/720/1440-second doubling, not sourced), and whether "3
retryable failures across keys" requires 3 distinct keys or just 3
qualifying events regardless of key (this module takes the more
conservative latter reading).

**A real bug found and fixed in this module's own first draft**, caught
on the very first test run, not by inspection: the non-Gemini
"Retry-After, else next UTC midnight" cooldown computation applied the
Gemini-only "never shorter than midnight" floor unconditionally, so a
plain (non-Gemini) `Retry-After: 60` was silently overridden by the next
UTC midnight instead of being honored — the floor is a Gemini-specific
property, not a general rule, and the real doc's own parenthetical makes
that explicit on a careful read. Fixed by restructuring the function so
the floor-vs-candidate `max()` only ever runs inside the Gemini branch.

42/42 tests pass on the real run (after that one fix), including every
row of the real table reproduced exactly, both exemption sets tested
with their precise boundary distinguished, the escalation ladder's
clamp-at-top-rung behavior, and the model-bench tracker's single-probe-
per-cycle mechanism.

## Round 4: decision routing (`decision_routing.py`)

The "three-week" move from the same list. Section 12.1 ("Decision
Routing") and the Section 12 "Strategy Presets" weight table, read and
transcribed the same way. No live decision-model API exists in this
sandbox — the same standing restriction as every model-dependent build
in this project — so the actual judgment call is a pluggable `Decider`
protocol; everything real and testable around it (excerpting, the
30-minute judged-text cache, the four documented when-in-doubt-Balanced
triggers, and the four fixed strategy-preset weight triples) is real,
tested logic reusing `bandit_router.py`'s own `RoutingWeights` dataclass
rather than a parallel one.

Each of the real doc's four named Balanced triggers gets its own test,
reproduced with a deterministic fake clock rather than real sleeping
(same convention as `ai-system-design-toolkit`'s `provider_breaker.py`):
confidence below the 0.5 floor, a decision call that takes longer than
1.5s (simulated by having the fake decider itself advance the shared
clock), no usable decision-model key (`DecisionUnavailable`), and an
unexpected exception from the decider — which must fall back to
Balanced rather than ever propagating, since "the call fails" is one of
the four documented triggers, not an error condition for the router
itself. A fifth, closely related case this module also guards against —
the decider returning a choice outside the four real presets — is
treated the same way. The pinned/sticky-session skip ("never asked
about") is modeled as a parameter that short-circuits before the
decider is ever called, proven by asserting zero calls.

19/19 tests pass on the real run, including the exact 400/1600-character
excerpt lengths, all four strategy-preset weight triples matching the
real table and each summing to 1.0, and the 30-minute cache TTL (a
second call on identical judged text hits the cache; the same call after
the TTL elapses calls the decider again) — proven with a fake clock
advancing by an exact, deterministic amount rather than a flaky real
sleep. No bug found in this module's own logic on the real run.

## Round 5: wired into `/builds/trading-jarvis/`

`bandit_router.py` and `failure_classifier.py` are copied in unmodified
there as `jarvis_model_router.py`'s mechanics, governing which Anthropic
model answers `ask_jarvis()`'s one API call. Trading-jarvis has exactly
one provider and one shared API key across every candidate model —
collapsing several of the real table's distinctions, all stated plainly
in that build's own module docstring rather than silently assumed (only
`MODEL`/`MODEL_AND_KEY`-scoped failures trigger a real fallback; a
`KEY`/`PLATFORM`-scoped one re-raises immediately since a different
candidate model would hit the identical shared-key problem). Ranking
there uses only the reliability axis — no fabricated speed/intelligence
inputs for models this build has no real telemetry for. See
`/builds/trading-jarvis/README.md`'s "Model-level fallback router"
section and `/builds/trading-jarvis/test_jarvis_model_router.py`
(43/43 assertions) for the full account, including a real bug this
round's own test suite caught and fixed (an unconditional streak-reset
call was erasing the very empty-completion streak it had just
incremented, so a model could never actually reach its real 3-in-a-row
threshold).

## Deliberately not built

- The per-key LLM-based strategy-picker overlap — none; `decision_
  routing.py` closed the one item that was left open after round 2.
- A live check of the `freellmapi.co` catalog's headline counts — blocked
  from this sandbox, stated plainly above rather than guessed at. This
  remains the only item from any round's "not built" list still open,
  and it is blocked by network access rather than scope.
