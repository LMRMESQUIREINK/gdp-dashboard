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

## Extended: failure-triggered context compression (`compressing_evaluator_optimizer.py`)

From a pasted article, "The $800k AI Skill Stanford Just Open-Sourced
And Why Your Agents Still Crash" (levelup.gitconnected.com) — see
`/notes/stanford-cs329a-reflection-circuit-analysis.md`. The article
brands this project's exact Evaluator-optimizer mechanism a "reflection
circuit" (confirmed independently from a completely different source —
Stanford's real CS329A, not this project's own earlier "Building
Effective Agents" round), then names one genuine gap in the plain
version: `run_evaluator_optimizer()` only ever threads the single most
recent feedback string forward, so it was never actually at risk of the
article's own described failure mode — "you have dumped forty thousand
tokens of failures into the prompt... the model gets confused by its
own bad code." The article's own fix, named explicitly: compress the
accumulated failure history into one dense summary after enough
consecutive failures, wipe the raw history, and start the generator
fresh from the summary.

`run_compressing_evaluator_optimizer()` builds exactly that, with one
real addition the article's own prose doesn't specify a mechanism for:
the compression step's output is VERIFIED, not just trusted, against
`/builds/managed-session-log/`'s own real
`check_compaction_preserves_failure_reasons()` (copied in unmodified as
`compaction_loss_check.py`) — a compression that silently drops the
reason an approach failed for is worse than no compression at all, since
it invites the generator to repeat a mistake the loop already ruled out.
A lossy `compress_fn` raises `CompressionDroppedAReason` rather than
proceeding.

8 new tests pass (17/17 across the whole build, up from 9), including a
real proof the raw context genuinely grows before the threshold fires
(reproducing the article's own described problem on purpose, so the
compression step has something real to fix), compression firing exactly
on the configured consecutive-failure count, the consecutive-failure
counter correctly resetting after a compression (so it takes a full new
run of failures before the next one fires, never re-triggering
immediately), a lossy compression rejected and a faithful one accepted,
and — the central proof this module exists to make — a generator that
can ONLY succeed by reading a fact back out of the compressed summary
text, proving the summary is genuinely usable as input, not just a
bookkeeping artifact that happens not to crash. No bug found in this
round's extension, stated plainly rather than manufactured.

## Extended again: the "robust verification" unit as its own mechanism (`robust_verification_gate.py`)

Also from the Stanford CS329A article: its own worked Evaluator, "Node
2," checks two things in a fixed order — does the candidate's code
actually RUN, in a real sandbox, and only then does an LLM judge it for
semantic correctness: "The Evaluator checks the stack trace, not just
the vibe." Nothing in `evaluator_optimizer.py`/
`compressing_evaluator_optimizer.py` enforced that ordering — an
`evaluate_fn` is whatever a caller supplies, so nothing stopped a
caller from wiring up an LLM-only evaluator that never actually ran the
candidate at all. Distinct from `/builds/defender-loop-verifier/`
(real subprocess detonation too, but only for compiled ASan binaries
being checked for a known crash signature, not for gating a live
generate-evaluate loop's semantic judgment behind a prior deterministic
execution check).

`run_sandboxed()` is a real subprocess execution (a fresh Python
process, not an in-process `exec()` sharing this process's own
state/imports with the candidate) reporting a real exit code,
stdout/stderr, and whether it timed out. `gate_before_llm_judgment()`
composes it with a caller-supplied semantic evaluator so the semantic
evaluator is STRUCTURALLY unreachable on a deterministic failure — the
function returns on the failure branch before the line that would call
it, not merely skipped by a flag the semantic evaluator could ignore.

27 tests pass (17 prior + 10 new), including: a real crashing candidate
producing a real Python traceback (the actual exception type and
message, never a fabricated "it crashed" string) versus a real timeout
producing no fabricated trace at all; a call-counter proof the semantic
evaluator is called exactly zero times on a crash/timeout and exactly
once on a clean run, receiving the real captured stdout; a semantic
evaluator still allowed to reject code that ran cleanly but printed the
wrong value (running isn't sufficient, only necessary); and — wiring the
gate in as a real `evaluate_fn` for `run_evaluator_optimizer()` — a
generator that first proposes code that raises a `KeyError`, reads the
real stack trace threaded back as feedback, and fixes itself on the
second attempt, proving the deterministic gate's feedback genuinely
composes with the pre-existing feedback-threading property rather than
only working in isolation. No bug found in this round's extension,
stated plainly rather than manufactured.
