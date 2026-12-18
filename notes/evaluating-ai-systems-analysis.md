# Analysis: `MarinaWyss/evaluating-ai-systems`

**Source:** a bare zip upload, `evaluating-ai-systems-main.zip` (62 files,
3.9M), no accompanying instruction text — per this project's "bare upload
is the implicit instruction" convention, treated as a request to run the
standard deep-analysis-and-ship loop.

## What this is

The real, public companion repository for Marina Wyss's "AI Evals Full
Course" — confirmed via web search: a real GitHub repo under a real
author profile ("AI Educator"), with active PRs merged as recently as
Nov 21 2026, and a real associated YouTube course, "AI Evals Full Course:
2027's Most In-Demand AI Skill." Not a fabricated or AI-slop upload.

Built around a fictional "BeefCake Fitness" customer-support bot (products:
Row, Bell, Pulse, Coach), run in three progressively more capable versions
(v1 a RAG bot, v2 a single tool-using agent, v3 a router to two
sub-agents), used as the running example across a seven-notebook AI-evals
curriculum (00 through 06: error analysis, rubrics, component evals, LLM
judges, agents, production). Traces are real history/retrieval but
hand-curated correct answers, stated plainly in the repo's own README.

## Checked `/builds/` first

Grepped the whole `/builds/` tree for every mechanism named in the
repo's `beefcake/judge.py` and `beefcake/evals.py` before writing any
code:

```
grep -rliE "wilson.interval|mcnemar|cohen.*kappa|rogan.*gladen|swap_test|hit_rate|ndcg|reciprocal_rank" builds/
```

Three hits, all confirmed to be mere prose mentions of *other, unrelated*
analyzed sources' own mechanisms — not real implementations of any of
these six statistics/metrics anywhere in this project. Genuinely new
territory.

## What was built, and why this scope

Deliberately scoped to the "can you trust this LLM judge" theme — the
repo's own Module 5 — rather than attempting all six surveyed mechanisms
in one round, per this project's "one well-tested mechanism beats several
rushed partial ones" discipline. Built: `/builds/llm-judge-trust-kit/`.

Read `beefcake/judge.py` (282 lines) and `beefcake/evals.py` (127 lines)
in full before writing anything, then independently reimplemented five
real functions as a standalone, dependency-free Python module (plain
lists/dicts — the source uses `pandas.Series`, this project's convention
is dependency-free standalone modules):

- **`tpr_tnr(human, judge)`** — the judge's true-positive/true-negative
  rate against human-labeled ground truth. "PASS is the positive class
  (Wengrow's convention)."
- **`rogan_gladen(observed_pass_rate, tpr, tnr)`** — the real
  epidemiological-statistics correction formula for recovering a true
  underlying pass rate from a judge's observed rate, given the judge's
  own TPR/TNR. Requires `tpr + tnr > 1` (the judge must beat chance).
- **`corrected_pass_rate(...)`** — a bootstrap-resampled 95% confidence
  interval around the Rogan-Gladen-corrected rate, reproducing (per the
  source's own docstring) "the idea behind the judgy library." A subtle
  fidelity detail was deliberately preserved rather than "improved": the
  real function feeds `rogan_gladen()` the already-rounded-to-3-decimals
  TPR/TNR from `tpr_tnr()` on every bootstrap resample, not a raw
  unrounded rate — documented plainly in both docstrings as a reproduction
  choice.
- **`mcnemar_exact(before, after)`** — an exact, paired, two-sided
  binomial significance test on *flipped* cases only (FAIL→PASS =
  "fixed", PASS→FAIL = "broke"); unchanged cases (PASS→PASS, FAIL→FAIL)
  never dilute the result.
- **`swap_test(pairs, judge_fn)`** plus a new addition,
  **`position_bias_rate(rows)`** (the source's own `swap_test()` returns
  only raw per-pair rows with no summary statistic — this project added
  one): judges the same pairwise comparison in both orders and reports
  what fraction of *decided* pairs picked a different answer depending on
  which slot it was shown in — the standard LLM-judge position-bias check.

For every formula, the exact arithmetic was hand-verified via a standalone
`python3 -c` script *before* writing the corresponding test assertion —
never trusted on sight.

## Proof

22/22 tests pass on the first run (no bug found in this module, stated
plainly rather than manufactured), including:

- A hand-computed mixed-case TPR/TNR/judge-errors scenario.
- `tpr + tnr == 1.0` exactly still raising (the real rule is strictly
  `> 1`, not `>= 1`).
- The bootstrap point estimate matching a direct `rogan_gladen()` call on
  the rounded rates, the interval bracketing it, and determinism under a
  fixed seed.
- A hand-computed McNemar case, a no-flips case, a lopsided-significant
  case, and unchanged cases proven not to dilute the p-value.
- A position-biased judge stub (always picks slot 1) correctly flagged
  100% inconsistent; a content-based judge stub (picks the longer reply
  regardless of slot) correctly flagged 100% consistent; an "unclear"
  judge's gibberish correctly excluded from the inconsistency-rate
  denominator rather than miscounted as a disagreement.

## A secondary, smaller finding: the judge-model default is itself stale

While investigating whether BeefCake's own `llm.py` default-model
configuration contained a checkable staleness instance (on-theme for a
repo about trusting judges), found that `llm.py` names its models via
LiteLLM's `provider/model` convention (`anthropic/claude-sonnet-5`,
`openai/gpt-6-luna`, `gemini/gemini-3.5-flash-lite`) — a string shape
this project's existing `/builds/model-roster-staleness-checker/`
completely failed to recognize (confirmed directly: zero mentions
extracted from the real text by its prose-oriented regexes).

Extended that build with `litellm_extractor.py`
(`extract_litellm_mentions()`), scoped to the three vendor conventions
evidenced in this one real source. Full findings in that build's own
README; the headline one: BeefCake's own default **judge** model for
Anthropic users — the model that grades every other model's answers in
this whole repo's trust-the-judge module — is `claude-sonnet-5`, a real
but superseded Anthropic model ID (confirmed via this session's own
system-prompt model table, which lists it as a distinct, real,
now-replaced generation, not an alias for the current `claude-sonnet-5-5`).

## Deliberately not built this round

- **Retrieval metrics** (`hit_rate`, `recall`, `precision`, `reciprocal_
  rank`, `ndcg` — `beefcake/retrieval_metrics.py`, read in full, 50
  lines) — a real, careful, section-ID-based implementation. A genuine
  next-move candidate.
- **Cohen's kappa + Wilson interval** (`beefcake/evals.py`) — inter-rater
  agreement helpers, surveyed but not implemented.
- **The CI gate** (`beefcake/checks.py`'s `gate(results, suite_threshold,
  per_check)`) — combines a suite-wide pass-rate threshold with mandatory
  per-check thresholds. Checked against this project's existing
  `gate_floor_checker` (FAIL_IMPROVABLE/FAIL_STRUCTURAL distinction) and
  confirmed genuinely different — not duplicated or rebuilt this round.
- **`groundedness()`** (claim-splitting + context-matching) — needs a
  live LLM call; no sandbox access.

## Sandbox limitation, stated plainly

No live network access from this sandbox to any of OpenAI/Anthropic/
Gemini's APIs — every function here is proven against hand-constructed,
hand-verified fixture data, not a live model call, consistent with every
other build in this project that touches a live LLM.
