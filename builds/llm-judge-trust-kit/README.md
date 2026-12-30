# LLM Judge Trust Kit

A standalone, dependency-free Python reimplementation of five real
statistical mechanisms for deciding whether an LLM-as-judge is actually
trustworthy enough to act on — not just "does it agree with a human
sometimes."

Full analysis: `/notes/evaluating-ai-systems-analysis.md`

## Where this came from

Built while analyzing a bare zip upload, the companion repository for
Marina Wyss's "AI Evals Full Course," `MarinaWyss/evaluating-ai-systems`
(confirmed real via web search). Its `beefcake/judge.py` and
`beefcake/evals.py` implement real epidemiological/statistical techniques
for an LLM-judge-reliability module (Module 5) in a 7-notebook AI-evals
curriculum. Checked `/builds/` first — none of these six mechanisms
existed anywhere in this project before this round.

## What's here

- **`tpr_tnr(human, judge)`** — a judge's true-positive and true-negative
  rate against human-labeled ground truth. PASS is the positive class.
  Any verdict that isn't PASS/FAIL (an error, a malformed response) counts
  as wrong and is surfaced separately as `judge_errors`, never silently
  dropped.
- **`rogan_gladen(observed_pass_rate, tpr, tnr)`** — corrects a judge's
  observed pass rate for its own known TPR/TNR, recovering an estimate of
  the *true* pass rate. Requires `tpr + tnr > 1` strictly (the judge must
  beat chance) — raises otherwise, including on NaN (a sample with no
  FAIL labels at all).
- **`corrected_pass_rate(test_human, test_judge, production_judge,
  n_boot=2000, seed=0)`** — a bootstrap-resampled 95% confidence interval
  around the corrected rate, reproducing (per the source's own docstring)
  the idea behind the `judgy` library. Deliberately feeds
  `rogan_gladen()` the already-rounded TPR/TNR from `tpr_tnr()` on every
  resample, matching the source exactly rather than "improving" it.
- **`mcnemar_exact(before, after)`** — an exact, paired, two-sided
  binomial significance test comparing two runs of the same cases,
  counting only cases that flipped (fixed vs. broke); unchanged cases
  never dilute the p-value.
- **`swap_test(pairs, judge_fn)`** + **`position_bias_rate(rows)`** — judges
  a pairwise comparison in both orders and reports what fraction of
  *decided* pairs picked a different answer depending on slot — the
  standard LLM-judge position-bias check. `position_bias_rate()` is a new
  addition beyond the source, which only returns raw per-pair rows.

## Proof

22/22 tests pass on the first real run — no bug found, stated plainly
rather than manufactured. Every formula's expected value was hand-verified
via a standalone script before the test assertion was written, never
trusted on sight. See `/notes/evaluating-ai-systems-analysis.md` for the
full list of what each test proves.

## All three suggested next-moves, done in one follow-up round

Extended with the three mechanisms the first round surveyed but deferred
— `retrieval_metrics.py`, `agreement_stats.py`, `ci_gate.py` — each an
independent reimplementation of the real `beefcake/retrieval_metrics.py`
and `beefcake/evals.py`/`checks.py` functions, read in full again before
writing anything (not from memory of the first round's summary).

- **`retrieval_metrics.py`** — `hit_rate`, `recall`, `precision`,
  `reciprocal_rank`, `ndcg`, each scoring one question's ranked retrieval
  list against a human-labeled relevant set (or, for `ndcg`, a graded
  relevance dict). A retrieved section is deduped to its first position
  *before* the top-k window is taken — the same convention the source
  uses for sections split into several chunks.
- **`agreement_stats.py`** — `wilson_interval()` (a failure rate's 95%
  confidence interval) and `cohens_kappa()`/`raw_agreement()` (inter-
  rater agreement, corrected and uncorrected for chance), reworked over
  plain Python lists instead of `pandas.Series`. `failure_rate()`
  generalizes the source's own per-column `failure_rates()` table to one
  column at a time, since the source iterates a dataframe's named
  failure-mode columns and this module doesn't carry that frame.
- **`ci_gate.py`** — the real `gate(results, suite_threshold,
  per_check)` CI deploy gate: a suite-wide pass-rate threshold combined
  with *mandatory* per-check thresholds, so "the suite is healthy
  overall" can never silently cover for one check that fails every
  single time. Checked against this project's existing
  `gate_floor_checker` first and confirmed genuinely distinct — that
  build tracks one named check's own trial history across repeated runs
  of *one* candidate (FAIL_IMPROVABLE vs. FAIL_STRUCTURAL); this module
  tracks several *different* checks' pass rates within *one* run.

### Proof

38 new tests (60/60 total across the whole build, up from 22) — no bug
found in any of the three modules' own logic, stated plainly rather than
manufactured. Every formula's expected value was hand-verified via a
standalone script before the corresponding assertion was written,
including the real CI-gate scenario the source's own docstring names:
a suite passing its 0.7 threshold overall (7/10) while one named check
(`tool_schema`) fails every single time still correctly reports
`deploy=False`, and a check listed in `per_check` but never seen in any
result at all defaults to a 0.0 pass rate — "no evidence this check ran"
fails its gate, never silently passes an unevaluated one.

**One real bug found and fixed — in this round's own test prediction,
not either module**: a first-draft `hit_rate` test assumed a retrieved
list's duplicate entry would consume two slots of the top-k window
before being deduped, predicting a miss at k=2 — but the real
(faithfully reimplemented) behavior dedups *before* slicing to k, so the
duplicate collapses to one slot and correctly promotes the next distinct
section into the window. Caught by the first real test run disagreeing
with the hand-written prediction; fixed the test's own expected value,
not the module, after confirming the module's actual behavior directly.

## Scope, stated plainly

- No live LLM calls anywhere — every test uses hand-constructed,
  hand-verified fixture data. No sandbox network access to OpenAI/
  Anthropic/Gemini.
- `groundedness()` (claim-by-claim grounding against retrieved context)
  was surveyed but not built — it needs a live LLM call to split an
  answer into claims.
- `failure_rates()`'s whole-dataframe, multi-column convenience wrapper
  wasn't reproduced — `failure_rate()` does the same computation for one
  column, and a caller loops over failure modes themselves, matching
  this project's dependency-free, no-pandas convention.

## Usage

```python
from judge_trust import tpr_tnr, rogan_gladen, corrected_pass_rate, mcnemar_exact, swap_test, position_bias_rate

rates = tpr_tnr(human=["PASS", "FAIL", "PASS"], judge=["PASS", "FAIL", "FAIL"])
true_rate = rogan_gladen(observed_pass_rate=0.7, tpr=rates["TPR"], tnr=rates["TNR"])

result = corrected_pass_rate(test_human, test_judge, production_judge)
print(result.observed, result.corrected, result.interval_95)

flips = mcnemar_exact(before=["FAIL", "PASS"], after=["PASS", "PASS"])
rows = swap_test(pairs_df, judge_fn=my_pairwise_judge)
print(position_bias_rate(rows))
```

## Next moves

1. **Same-day** — wire `ci_gate.gate()` into a real tool-dispatch loop
   (e.g. `trading-jarvis`'s `jarvis_orchestrator.py`) so a batch of real
   tool-call checks produces a live deploy/no-deploy verdict, not just a
   standalone demo.
2. **Within a week** — extend `policy-control-plane/policy/review_gate.py`
   (which already composes `test-integrity-guard`'s independence/
   softening checks) with this build's `ci_gate.gate()` as one more input
   to `guard_code_change_write()`'s combined verdict.
3. **2-3 weeks (advanced)** — build `groundedness()` for real against a
   live Anthropic key (outside this sandbox): claim-split an answer,
   check each claim against retrieved context, and feed the result
   straight into `tpr_tnr()`/`corrected_pass_rate()` as a genuinely
   automated judge, closing the one mechanism this kit has always left
   out for lack of a live model call.
