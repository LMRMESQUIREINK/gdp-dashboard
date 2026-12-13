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

## Deliberately not built

- The full fallback-loop/failure-classification table (401/402/403/429/
  5xx-specific cooldown durations and model-penalty weights) — a real,
  useful mechanism, but a dispatch table around network calls rather than
  a scoring algorithm; closer in kind to `provider_breaker.py`'s existing
  domain than to this round's bandit-scoring finding.
- The per-key bandit (Section 8 of the doc) and the LLM-based "decision
  routing" strategy-picker (Section 12.1) — both real, documented
  mechanisms, but each reuses this same `sample_beta`/`combine_score`
  machinery at a different granularity rather than introducing a new
  algorithm; left as named next moves rather than restated.
- A live check of the `freellmapi.co` catalog's headline counts — blocked
  from this sandbox, stated plainly above rather than guessed at.
