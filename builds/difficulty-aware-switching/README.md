# difficulty-aware-switching

A standalone, dependency-free Python reimplementation of the
**Difficulty-Aware Switching** pattern from "7 Agentic AI Design
Patterns for Building Reliable, Autonomous Multi-Agent Systems"
(DhanushKumar, Medium) — the sixth of seven patterns named in the
article, and the one genuinely new, narrowly-scoped mechanism this
round's analysis decided to build. Full write-up, including why the
other six patterns weren't rebuilt (most already have a real
implementation somewhere in this project's `/builds/`), is in
`/notes/agentic-design-patterns-7-analysis.md`.

## What it does

The source article computes a **Task Difficulty Index** (TDI) from
four normalized signals — how many steps likely remain (horizon), how
strong the current evidence is (evidence confidence), how much of the
available context budget is used (context utilization), and how
similar tasks have performed historically (historical success) — and
picks one of three execution strategies from the score:

- `TDI < 0.3` → **depth_first**: commit to the one most promising
  approach.
- `TDI > 0.7` → **breadth_first**: fan out several independent
  approaches (the article's own earlier "Fan-Out" pattern).
- otherwise → **llm_assisted_decision**: the ambiguous middle, where a
  model gets to weigh in.

`calculate_tdi()` and `select_strategy()` reproduce the article's own
exact formula and boundary behavior, including a detail easy to get
wrong by eye: a TDI landing *exactly* on 0.3 or 0.7 falls into the
ambiguous band, not the adjacent category (`<` and `>`, not `<=`/`>=`,
in the source's own code).

## What's added beyond the literal reproduction

The article states two real engineering needs but gives no mechanism
for either:

1. **"Difficulty is not static... TDI should be recalculated after
   meaningful execution steps."** `TaskDifficultyTracker` stores every
   evaluation for a task in order and `EvaluationHistory.
   strategy_switches()` reports the exact pairs of evaluations where
   the *selected strategy itself* changed — the concrete signal the
   article's own "engineering considerations" section asks to track
   ("unnecessary fan-outs," "unsuccessful deep explorations").

2. **"Track false difficulty estimates... calibrate [the weights]
   using historical task outcomes."** `CalibrationLog` records
   (strategy, TDI, outcome) per completed task and reports the
   observed failure rate per strategy via `false_difficulty_rate()`.
   This is deliberately a **measurement layer, not an auto-tuner** —
   it tells a human whether, say, `depth_first` tasks are failing more
   often than expected (suggesting the weights under-estimate
   difficulty), but it never reweights anything itself. The article
   never specifies a calibration *algorithm*, only the discipline of
   tracking outcomes — building a sophisticated auto-tuner on top of
   that would be inventing a mechanism the source doesn't describe,
   not extracting one. `false_difficulty_rate()` returns `None`, never
   `0.0`, when no records exist for a strategy — a bare `0.0` would
   misread as "perfectly calibrated" when nothing was ever measured.

## Deliberately kept distinct from `contextual-bandit-router`

`/builds/contextual-bandit-router/` is a genuine self-updating
Thompson-sampling bandit over a Beta posterior — it learns and adjusts
its own routing weights automatically from observed outcomes. TDI is
the opposite kind of mechanism: a fixed, human-readable weighted
formula with fixed thresholds, explicitly meant to be hand-calibrated
by a person reading `CalibrationLog`'s reports, never a self-adjusting
model. Conflating the two would misrepresent what the source article
actually proposes.

## Proven

28/28 tests pass (`test_difficulty_aware_switching.py`), including:

- the article's own exact formula reproduced against two hand-computed
  signal sets (TDI = 0.86 → breadth_first; TDI = 0.1 → depth_first)
- the exact boundary behavior at 0.3 and 0.7 (both land in the
  ambiguous band, not the adjacent strategy)
- weight-sum and signal-range validation
- a direct reproduction of the article's own named scenario — a task
  that starts in `breadth_first` territory (low evidence confidence,
  long horizon) and, after a simulated "discovery" (evidence
  confidence rises, remaining horizon shrinks, historical success
  improves), re-evaluates into `depth_first`, with
  `strategy_switches()` correctly reporting exactly one switch
- `CalibrationLog.false_difficulty_rate()` returning the correct
  fraction per strategy, `None` for an unrecorded strategy, and
  tracking multiple strategies independently

**One real bug found and fixed on the first test run, in this round's
own test fixture, not the module**: the first draft of the
"discovery" scenario only changed `evidence_confidence` (0.1 → 0.95)
while leaving `horizon` and `historical_success` unchanged, which
wasn't actually enough to cross the 0.3 depth-first threshold — the
recomputed TDI (0.4175) landed back in the ambiguous band instead of
`depth_first`, failing the test. Caught immediately by running the
suite rather than assuming the hand-picked numbers would work; fixed
by making the simulated discovery change all three relevant signals
together (a more realistic effect of actually finding the right
approach — remaining work shrinks too, not just confidence), which
correctly lands the re-evaluation at TDI = 0.1075.

## Deliberately not built this round

- **Fan-Out, Disposable Workers, External State Store, Event-Driven
  Wake**: see the analysis note for why each is either generic
  infrastructure already covered by this project's own conventions, a
  partial overlap with an existing build, or large enough to warrant
  its own future round rather than a rushed add-on here.
- **Cross-Agent Verification**: already fully built, from a closely
  related article by the same author, as
  `/builds/test-integrity-guard/independent_verification_check.py`
  (plus its same-day/within-a-week/2-3-week extensions). Not rebuilt.
- **Episodic Memory**: a real, genuinely distinct gap from
  `/builds/agent-memory-layer/`'s existing preference-memory mechanism
  (see the note for why), named as the strongest next-move but left
  unbuilt this round in favor of testing one mechanism well.
