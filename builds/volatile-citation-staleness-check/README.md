# Volatile Citation Staleness Check

A standalone, dependency-free Python module checking whether content
citing a live, volatile external metric (revenue, MRR, a user count —
anything that legitimately fluctuates, unlike a count that only ever
grows) discloses a snapshot date, and how far the metric has drifted by
the time someone actually re-checks the primary source. Full analysis:
`/notes/reverse-engineer-startup-notebooklm-analysis.md`.

## Built from two real findings in one source

Source: "I Reverse Engineered a $60K MRR AI Startup with NotebookLM and
Claude Code" (learnwithmeai.com). The article's central credibility
pitch is finding SEOBOT on TrustMRR (a real, Stripe-verified revenue
directory — confirmed via web search) and citing its MRR as proof the
reverse-engineered target is real money, not a toy example.

1. **A real title-vs-body numeric mismatch.** The article's own title,
   as indexed by search engines, reads "$50K MRR" — the pasted article
   text consistently says "$60K" throughout, including in its own
   quoted TrustMRR screenshot figures ($60,098 MRR). Reproduced with
   `/builds/partial-capture-count-check/`'s **pre-existing, unmodified**
   `check_metric_value_consistency()` (copied in here, same cross-build
   convention as every other shared primitive in this project) — zero
   new code needed for this finding, a clean fourth real-world
   application of that function.
2. **A genuinely new finding: an undated, dramatically stale live-metric
   citation.** The article gives no "as of" date for its TrustMRR
   screenshot anywhere. Re-checking the real, live TrustMRR profile
   (`trustmrr.com/startup/seobot`) found MRR at **$26,319** as of a Dec
   22, 2026 sync — a real **56% drop** from the claimed $60,098, just
   five days before this analysis. This is a different shape of finding
   from `/builds/listicle-integrity-checker/`'s cross-snapshot star-
   count check: a star count decreasing is itself the anomaly (stars
   essentially never go down); MRR legitimately rises and falls, so the
   drop by itself proves nothing fraudulent — what makes the citation
   misleading is presenting a volatile number as current evidence with
   no snapshot date, so a reader checking the primary source has no way
   to know the figure was ever accurate or when.

## `staleness_check.py`

`check_staleness(claim, current, tolerance=0.15)` computes signed drift
and returns one of five verdicts, direction always stated explicitly
(the "check which way an error runs before naming it" discipline):
`CURRENT` (within tolerance — not a finding), `DRIFTED_UNDATED` (a real
drop, beyond tolerance, with no snapshot date — the real risk),
`DRIFTED_DISCLOSED` (the identical drop, but the claim disclosed its own
snapshot date, so a reader isn't misled about *when* the figure
applied), `IMPROVED_UNDATED` (the current value is higher than claimed —
an understatement, never framed as misleading the same way a drop is),
and `NOT_ASSESSABLE` (the current source couldn't be reached at all — a
genuinely different condition from confirming no drift, never collapsed
into a false `CURRENT`).

## Proof

**19/19 checks pass**, including the real SEOBOT case reproduced exactly
(claimed $60,098, current $26,319, drift ≈ -56.2%, correctly
`DRIFTED_UNDATED`), a discrimination control showing the identical
numbers with a disclosed snapshot date reach a different verdict
(`DRIFTED_DISCLOSED`), ordinary fluctuation within tolerance correctly
producing no finding, and growth/unreachable-source edge cases each
producing their own distinct, non-collapsed verdict.

**One real bug found and fixed, in this build's own first test draft,
not the module**: a tolerance-sensitivity test first used a 10%
*increase* and expected `DRIFTED_UNDATED` — but growth and drops
correctly route through different branches (growth is `IMPROVED_UNDATED`,
never `DRIFTED_UNDATED`), so the test's own expectation was wrong, not
the module's logic. Caught by the suite's own first run; fixed by using
a drop instead of a rise for that specific tolerance-boundary test,
per this project's "fix the value, never silently adjust the module to
match a wrong test" rule.

## Deliberately not built

- A general claim-extraction layer that reads raw article text and
  auto-identifies which numbers describe "the same metric" — both
  `VolatileMetricClaim` and `partial_capture_check.MetricClaim` take that
  judgment as explicit caller input, the same "the caller supplies what
  it already knows" discipline as `pitch_cost_disclosure_check`'s
  feature keyword.
- Automated re-checking of the live TrustMRR page — this sandbox has no
  standing mechanism to poll an external site on a schedule; the current
  reading here is a one-time web-search-sourced snapshot, not a live
  feed.
