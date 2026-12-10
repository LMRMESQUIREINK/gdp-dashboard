# self-pitch-fact-check

A standalone, dependency-free Python toolkit for checking a commercial
pitch's specific, checkable claims against the SAME project's own
more-authoritative technical documentation and other self-published
surfaces — built from a real pattern found reading a Medium article
("14 Industries, 1 Platform: Why We Built an AI Operating System
Instead of Another CRM," Alessandro Binda) against the real,
already-cloned open-source repo it shares branding and domain with
(`github.com/Alessandro114/sara`). Full write-up in
`/notes/scala-sara-pitch-analysis.md`.

## What it checks

1. **Architecture claim vs. documented mechanism**
   (`check_architecture_claim`) — the pitch states its AI "runs on a
   self-hosted LLaMA model — no per-token API costs, no data leaving
   our servers." The real SARA repo's own README documents the actual
   primary LLM chain as `Groq -> Cerebras -> SambaNova -> Mistral` —
   third-party cloud APIs — with Ollama appearing only as an optional
   **local embedding** provider, never the primary chat/reasoning
   engine. That's a direct, checkable contradiction of the pitch's
   central privacy/cost claim, not merely an unverifiable one.

2. **Completeness claim vs. authoritative per-item status**
   (`check_completeness_claims`) — the pitch presents "14 vertical
   modules, each pre-configured for its industry... Vertical tools
   work out of the box" uniformly. The real repo's own vertical table
   marks each one's status explicitly (`Yes` = has a dedicated brain,
   `Definition only` = schema only, no brain). 3 of the pitch's 14
   claimed modules — ShopOS, WellnessOS, ServiceOS — are marked
   `Definition only` there, not actually complete.

3. **Cross-surface count reconciliation**
   (`check_cross_surface_counts`) — the same author states a different
   headline vertical/module count across (at least) four of his own
   self-published surfaces, with none cross-referencing another: the
   GitHub README ("20" verticals defined), this Medium article ("14"
   vertical modules), a Product Hunt listing (web-search summary:
   "roughly 20 tools"), and a Malt freelance profile (web-search
   summary: "11 vertical AI deployments"). None of these figures is
   provably the "lie" — the finding is that nothing reconciles them,
   the same "no cross-reference exists" shape this project has found
   before (the NocoBase listicle series' own un-reconciled star-count
   snapshots).

4. **Extended this round** (same `check_completeness_claims`, a
   different domain entirely) — checking a technical reproduction's
   claimed methodology against the primary source it reproduces,
   rather than a commercial pitch's claimed modules. The real,
   official `deepseek-ai/DeepSeek-R1` tech report (cloned fresh and
   `pdftotext`'d directly this round) states its Reward Modeling
   section (2.2.2) uses exactly two rule-based rewards for R1-Zero
   ("Accuracy rewards... Format rewards...") and adds exactly one
   more, language-consistency, for R1's own reasoning-oriented RL
   stage (2.3.2) — three total, never five. An already-analyzed
   reproduction (Fareed Khan's "Building DeepSeek R1 from Scratch,"
   `/notes/deepseek-r1-from-scratch-analysis.md`) implements five named
   reward functions (`accuracy`, `format`, `reasoning_steps`,
   `cosine_scaled`, `repetition_penalty`). Grepped the paper's full
   extracted text directly for `cosine`, `repetition`, and
   `reasoning_steps`/`reasoning step` as reward mechanisms — zero hits
   for any of the three anywhere in the real paper. A second, smaller
   finding in the opposite direction: the paper's own real third
   reward, language consistency, is never one of the reproduction's
   five claimed functions at all — the reproduction doesn't just add
   extra rewards beyond the paper, it also omits a real one the paper
   documents.

5. **Extended again this round** (same `check_completeness_claims`, a
   fourth domain: not a pitch vs. a separate repo, and not a
   reproduction vs. a primary paper, but a **same-page** internal
   contradiction). GitHub's own `github.com/features/copilot/plans`
   page claims, in its Pro-tier summary bullet, "Access to 3rd party
   agents (Claude Code and Codex)" with no qualifier — but the SAME
   page's own detailed feature-comparison table, further down, marks
   the identical capability "Not included" for Pro (only Pro+ and Max
   show "Included"), confirmed via a second, independent direct fetch
   of the live page specifically to rule out a secondary-source
   summarization artifact; both values were read verbatim, not
   inferred. Full write-up in
   `/notes/github-copilot-features-page-analysis.md`. The check
   generalized with zero modification: the "pitch" and the
   "authoritative source" are just two different sections of one page
   instead of two different documents.

Each check compares a pitch's claim against a **named, authoritative
source's own documented facts** — never against web opinion, inference,
or a guess at what "should" be true. The caller supplies the
authoritative facts (what a README actually says, what a per-item
status table actually marks); this module only applies the correct
comparison logic, the same "the caller supplies what it already knows,
the module never guesses" discipline this project applies elsewhere
(`assessment.AssessmentRequest.gate_declined_scopes`,
`pitch_cost_disclosure_check`'s caller-supplied feature keyword).

## Honest limits

- The Product Hunt and Malt figures came from web-search result
  summaries, not a full independent fetch of either page (both domains
  weren't directly fetched this round) — used here as "what a source
  reports," consistent with this project's own discipline for
  secondary-source figures, not claimed as independently re-verified
  primary text the way the GitHub README and the pasted Medium article
  both are.
- This module can't prove the commercial SCALA **cloud** platform's
  actual production LLM stack is identical to the open-source SARA
  repo's documented one — it's possible (though neither source states
  this) that the paid cloud tier runs a genuinely different, truly
  self-hosted model via Ollama for its own customers' traffic, while
  the public repo defaults to free-tier cloud providers for
  self-hosters. What's provable, and what this module proves: the
  **documented** mechanism in the project's own most-authoritative
  public source contradicts the pitch's absolute claim, and the same
  README's "Self-hosted vs Cloud" table states the **AI chat engine is
  identical ("Yes") across both tiers** — which, if taken at face
  value, would mean the cloud tier runs the same documented chain too.

## Tests

19/19 pass (up from 17), including the real reproduction of all five
findings (`TestArchitectureClaimRealCase`, `TestCompletenessClaimsRealCase`,
`TestCompletenessClaimsDeepSeekR1RewardFunctions`,
`TestCompletenessClaimsGitHubCopilotPlans`,
`TestCrossSurfaceCountsRealCase`) plus discrimination tests proving
each check stays quiet on clean input: a claim never made isn't
flagged, a claim corroborated by the authoritative source reads
`CONSISTENT` not `CONTRADICTED`, an item not in the authoritative
source at all gets its own distinct verdict rather than being folded
into "overstated," and a cross-surface disagreement that one surface
explicitly explains (`cross_references`) is reported with a softer
framing than one nobody explains.

**One real bug found and fixed in this build's own test suite, not the
module** — the same false-positive class this project has hit before
(Recovery Desk's "diagnose"/"treat," the solo-bot-business-gate's
"guaranteed pass"): a first-draft assertion checked for the literal
absence of the word "unreconciled" in a cross-referenced case's
explanation, which failed immediately because the module's own
*correct* sentence for that case ends "...rather than leave it
unreconciled" — a negated use of the word, not a false claim that the
disagreement is unreconciled. Fixed by asserting the actual
distinguishing phrase (`"may explain"` vs. `"a real, unreconciled
disagreement"`) instead of a bare substring check.

```
python3 -m unittest tests.test_pitch_fact_check -v
```

## Deliberately not built

A live re-fetch of the Product Hunt and Malt pages (both domains
weren't tried directly this round — the honest-limits section above
states exactly what's resolved from a full primary text versus a
web-search summary, rather than papering over the difference); a
general NLP-based completeness-claim extractor that reads a pitch's
prose and infers which items it implicitly claims as complete (this
module takes the claimed item list as explicit caller input, the same
"never guess" discipline applied throughout this project).
