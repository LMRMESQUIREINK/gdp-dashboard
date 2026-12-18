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

## Scope, stated plainly

- No live LLM calls anywhere — every test uses hand-constructed,
  hand-verified fixture data. No sandbox network access to OpenAI/
  Anthropic/Gemini.
- `groundedness()` (claim-by-claim grounding against retrieved context)
  was surveyed but not built — it needs a live LLM call to split an
  answer into claims.
- Retrieval metrics (`hit_rate`/`recall`/`precision`/`reciprocal_rank`/
  `ndcg`), Cohen's kappa, Wilson intervals, and the source's CI gate
  (`gate(results, suite_threshold, per_check)`) were all surveyed and
  found genuinely new to this project, but left as named next-moves
  rather than rushed into this round alongside everything above.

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

1. **Same-day** — build `beefcake/retrieval_metrics.py`'s five metrics
   (`hit_rate`, `recall`, `precision`, `reciprocal_rank`, `ndcg`) the same
   way: independent reimplementation, hand-verified fixtures.
2. **Within a week** — Cohen's kappa + Wilson interval for inter-rater
   agreement, extending this same kit.
3. **2-3 weeks (advanced)** — the source's CI gate
   (`gate(results, suite_threshold, per_check)`, suite-wide + mandatory
   per-check thresholds), genuinely distinct from this project's existing
   `gate_floor_checker` (FAIL_IMPROVABLE/FAIL_STRUCTURAL), wired into a
   real governance pipeline such as `policy-control-plane`.
