# orchestrator-evaluator-primitives

Generalized implementations of the two remaining named workflow patterns
from Anthropic's "Building Effective Agents"
(`anthropic.com/research/building-effective-agents`, see
`/notes/building-effective-agents-analysis.md`) that this project's
`/builds/` portfolio didn't yet have as standalone, reusable
mechanisms — **Orchestrator-workers** and **Evaluator-optimizer**, built
as the "within a week" and "2-3 weeks" next-moves from the
Parallelization round (`/builds/parallel-aggregation-primitives/`), then
both wired into one real existing pipeline
(`/builds/policy-control-plane/`), matching the discipline the first
("same-day") next-move established by wiring `majority_vote()` into
`defender-loop-verifier` in place of its inline rule.

## Orchestrator-workers (`orchestrator.py`)

> "a central LLM dynamically breaks down tasks, delegates them to worker
> LLMs, and synthesizes their results ... the key difference from
> parallelization is its flexibility — subtasks aren't pre-defined, but
> are determined by the orchestrator based on the specific input."

The one property that separates this from Parallelization's sectioning
is that the subtasks are **derived from the input itself**, not fixed in
advance. Once the orchestrator has decided what the subtasks are,
everything after that — dispatch each independently, combine their
results — is literally sectioning. So `orchestrate()` reuses
`run_sections()`/`combine_sections()` from `aggregation.py` (copied in
unmodified from `/builds/parallel-aggregation-primitives/`) rather than
reimplementing dispatch/combine a second time; the only genuinely new
piece is the dynamic `breakdown_fn` step.

`orchestrate(task, breakdown_fn, worker_fn, synthesize_fn, require_all)`
raises `EmptyBreakdownError` rather than silently treating "the
orchestrator produced zero subtasks" as a trivially-combined empty
result.

## Evaluator-optimizer (`evaluator_optimizer.py`)

> "one LLM call generates a response while another provides evaluation
> and feedback in a loop ... This workflow is particularly effective
> when we have clear evaluation criteria, and when iterative refinement
> provides measurable value."

The load-bearing property this module enforces: the evaluator's feedback
from attempt N must actually reach `generate_fn` on attempt N+1, never be
computed and silently discarded. `run_evaluator_optimizer()` stops as
soon as `evaluate_fn` reports acceptance, and on exhausting
`max_attempts` returns `accepted=False` with the full attempt history —
never the last (possibly still bad) output disguised as a success.

Deliberately a different shape from this project's existing
`gate_floor_checker` (judges an EXTERNAL, already-recorded trial history
across separate runs over time) and `test_integrity_guard` (checks
whether a diff quietly weakened its own tests) — both of those are
after-the-fact judgments on existing records, not a live loop that
actively drives generation.

## Proof

- **`tests/test_orchestrator.py`** (5/5) — a real dynamic-breakdown test
  (the same `breakdown_fn` produces 2 subtasks for a 2-word input and 5
  for a 5-word input), an empty-breakdown refusal, and two tests
  confirming the underlying sectioning behavior really is reused (one
  failing subtask never blocks the others; `require_all=True` refuses to
  synthesize at all when any subtask failed).
- **`tests/test_evaluator_optimizer.py`** (4/4) — a generator that is
  LITERALLY UNABLE to produce a passing output without reading the prior
  feedback (proving the threading is real, not merely plausible), an
  honest exhaustion case, a `max_attempts < 1` rejection, and a
  structural proof that `Evaluation.feedback` can't be omitted even on
  acceptance.

9/9 tests pass on the real run. No bug found in this build's own first
draft, stated plainly rather than manufactured.

## Wired into a real pipeline, not left as a standalone demo

Both mechanisms were copied into `/builds/policy-control-plane/` and
wired against that build's own real `PolicyEvaluator`/`demo_policies.
POLICIES` — `policy/audit_orchestrator.py` (dynamically audits however
many distinct operations are currently registered) and
`policy/payload_optimizer.py` (finds a payload that clears to ALLOW, or
honestly reports exhaustion, against the real unmocked evaluator). Full
details and test results in that build's own README, under "Extended
again: Orchestrator-workers and Evaluator-optimizer."

## Deliberately not built this round

- A live multi-model demo of either pattern — this sandbox has no live
  model access (the standing restriction documented throughout this
  project); both mechanisms are model-agnostic by design, so they work
  on whatever a caller's `worker_fn`/`generate_fn`/`evaluate_fn` actually
  does, live-model or not.
- Wiring either mechanism into a second real pipeline (e.g.
  `trading-jarvis`) — one real wiring per mechanism is enough to prove
  the extraction is faithful; a second wiring would mostly repeat the
  same proof in a different domain.
