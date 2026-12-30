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

6. **A new mechanism this round, `check_module_description_overlap`**
   — the ReStructure AI / Jev newsletter round (`/notes/
   jev-restructure-marketing-system-analysis.md`). The real finding
   isn't a count mismatch, it's a described-mechanism mismatch: the
   earlier `/builds/restructure-ai-gate/` article's own "Module 1:
   Marketing" describes Jev scoring the business's OWN ad performance
   ("is this ad producing real leads, yes or no") to reallocate spend
   by lead quality. A separately-published piece from the same
   apparent source — a newsletter walkthrough literally titled "Jev AI
   Inside a Marketing System" — never once describes that mechanism;
   instead it describes Jev tagging *competitor* ads for content
   research, a pre-publish content gate, and inbox-message triage
   (which much more closely matches the earlier article's separate
   Module 2: Sales). Given two or more `ModuleMechanismClaim`s naming
   the same `module_name`, the function reports whether they share
   ANY described mechanism at all (`shared_mechanisms`) and, per
   surface, which mechanisms are unique to it (`surface_only`) — never
   inferring a contradiction from style or emphasis differences, only
   from an actual empty intersection.

7. **Extended again this round** (same `check_completeness_claims`,
   zero code changes needed — a fifth domain the existing mechanism
   fit exactly, same as the GitHub Copilot round above). The earlier
   `/builds/restructure-ai-gate/` round read a secondary article's own
   embedded diagram directly and found six fully-labeled department
   boxes presented as parts of one already-functioning system:
   Marketing, Sales, Customer Success, Operations, Finance, Risk &
   Legal. This round, the user pasted the actual content of three
   `re-structure.ai` capability pages (`box`, `marketing`, `m1`) —
   the domain itself stayed blocked, confirmed again this round
   (`403 connect_rejected`, with `web.archive.org` also blocked the
   same way), so the user pasted the page text directly, giving real
   **primary-source** text from the apparent operator's own site for
   the first time, rather than only a secondary article about it. The
   product on these pages is branded "Reese," not "ReStructure AI" or
   "Jev" — a real, open naming question left unresolved rather than
   assumed either way. The `m1` page's own "The lineup" table gives
   the real, current product roadmap: **Reese M1 · Marketing —
   Available now** (36 agents), **Reese M1 · Sales — Next**, **Reese
   M1 · Ops — Planned**. Checking the earlier round's six claimed
   departments against this real table: only Marketing is documented
   as actually shipped; Sales and Operations are overstated (only
   "Next"/"Planned"); and Customer Success, Finance, and Risk & Legal
   — three of the six departments the earlier diagram showed as
   fully-labeled, already-functioning boxes with their own sub-flow
   diagrams — don't appear anywhere on this real roadmap table at all,
   not even as a fourth "Planned" row. Full write-up (Addendum 1) in
   `/notes/jev-restructure-marketing-system-analysis.md`.

8. **A new mechanism this round, `diff_roadmap_snapshots`** (Addendum
   2) — while chasing the still-open "Reese" vs. "ReStructure AI"/"Jev"
   naming question via web search, found a real page title,
   "The AI company system · ReStructure AI Europe," on the `/eu/en/`
   locale of `re-structure.ai` itself — corroborating (though not
   independently fetched; `WebFetch` also failed with
   `getaddrinfo ENOTFOUND re-structure.ai` against this domain this
   round) that "ReStructure AI" is likely the real company name behind
   the "Reese" product line, partially resolving the open question
   rather than settling it outright. The same search also surfaced two
   more ReStructure newsletter posts with their own, differently-
   claimed agent counts: "Meet Reese Marketing: The AI Marketing System
   That Runs on Four Agents" (4 agents — against the `m1` page's own
   36) and "How 137 AI Agents Run an Entire Company" (137 agents across
   a *seven*-department blueprint — Sales, deals, marketing, operations,
   intelligence, customer, back office — against the original gate
   round's 41 agents across six visible departments). Both are genuine,
   clean `check_cross_surface_counts` applications (same named claim,
   two self-published surfaces, no cross-reference between them) — a
   32-count spread for "how many agents does Reese Marketing have" and
   a 96-count spread for "how many agents run the whole company," each
   confirmed with its own real test. `diff_roadmap_snapshots` itself
   generalizes beyond a one-shot comparison: given two timestamped
   snapshots of the same status table, it reports a status moving, an
   entry appearing for the first time, or one disappearing entirely —
   so a second real paste of the `m1` page later (if one ever arrives)
   can show real product movement over time rather than only another
   isolated comparison against the original claim.

9. **A ninth real case, `check_cross_surface_counts` again, zero code
   changes needed** — "The Complete DevOps Learning Hub"
   (devopslesson.com, Medium, Aug 15 2026, see
   `/notes/devops-learning-hub-analysis.md`) headlines "200+ Practical
   Guides," dated. A web-search summary (the domain itself is blocked
   from this sandbox — 403 `connect_rejected` via direct `curl`, and a
   dedicated `web-fetch` agent dispatch failed with
   `getaddrinfo ENOTFOUND`) reports the site's own current homepage
   states "250+ in-depth guides," undated — a real, unreconciled
   50-count spread between the article's own dated snapshot and the
   live site. Deliberately excludes a third figure the same search
   surfaced (the site's `/tutorials` index page showing "8 tutorials —
   6 in progress"), since that reads as a different content type (a
   structured course-series count, not the flat guide count the
   article and homepage both describe) — forcing a metric mismatch
   into this check would misuse it.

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

- The `re-structure.ai` domain itself (the Jev newsletter round's
  source) could not be independently corroborated as a real company or
  confirmed as the same source as the earlier `/builds/
  restructure-ai-gate/` article's "ReStructure AI" brand — a direct
  fetch returned 403 `connect_rejected` from this sandbox, two tried
  mirror routes (`web.archive.org`, `cache.google.com`) were also
  blocked the same way, and a dedicated web search found zero results
  for the domain under any name. The domain-name match to the
  "ReStructure AI" brand is suggestive but not provable from here —
  reported as `source-is-silent`, not disputed, same treatment as every
  other unverifiable-but-plausible brand identity this project has
  flagged (Factory.ai's white paper, REA's star count before
  independent corroboration).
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
- The `re-structure.ai` domain itself stayed blocked this round too —
  a direct `curl` returned `403 connect_rejected` for all three
  capability URLs, and `web.archive.org` (tried as a mirror route) was
  blocked the identical way — so the fixture text for finding 7
  (`RESTRUCTURE_M1_LINEUP_STATUS`, `RESTRUCTURE_GATE_CLAIMED_DEPARTMENTS`)
  is reconstructed from the page content as the user pasted it into
  this session, not from an independently re-fetched copy of the live
  page. The specific quoted figures (the three "Available now"/"Next"/
  "Planned" roadmap rows, the 36-agents figure) were given with enough
  precision in the pasted text to treat as a reliable quote; this is
  noted as a limitation on provenance, not a reason to doubt the
  figures themselves. Whether "Reese" (this round's primary-source
  branding) and "ReStructure AI"/"Jev" (the earlier rounds' branding,
  from secondary coverage) name the same product is also left as a
  real, open question — not resolved either way.
- The "Operations" claimed-department name is mapped to the real
  roadmap table's own "Ops" label as the obvious short form — a
  reasonable, stated mapping choice, not an exact string match that
  happened by coincidence.
- Finding 8's three new figures (the "ReStructure AI Europe" page
  title, the 4-agent Reese Marketing count, the 137-agent/seven-
  department company-wide count) all came from a **web-search-
  generated summary**, not an independently fetched copy of either
  newsletter page — a dedicated `web-fetch` agent dispatch this round
  tried all three URLs directly and failed identically
  (`getaddrinfo ENOTFOUND re-structure.ai`), confirming the domain is
  unreachable from this sandbox by every route tried so far (direct
  `curl`, the Wayback Machine, and now `WebFetch`). Used here as "what
  a source reports," the same discipline this project already applies
  to the Product Hunt/Malt figures above — not claimed as independently
  re-verified primary text.
- `diff_roadmap_snapshots`'s "newer" snapshot in this round's own test
  is synthetic (no second real `m1` paste exists yet) — built only to
  exercise all three change kinds (status change, appearance,
  disappearance) at once for the discrimination test, not presented as
  a real observed update to the product.

## Tests

37/37 pass (up from 36), including the real reproduction of all nine
findings (`TestArchitectureClaimRealCase`, `TestCompletenessClaimsRealCase`,
`TestCompletenessClaimsDeepSeekR1RewardFunctions`,
`TestCompletenessClaimsGitHubCopilotPlans`,
`TestCompletenessClaimsRestructureRoadmapRealCase`,
`TestCrossSurfaceCountsRealCase`,
`TestCrossSurfaceCountsRestructureAddendum2`,
`TestCrossSurfaceCountsDevopsLearningHub`,
`TestModuleDescriptionOverlapRealCase`, `TestDiffRoadmapSnapshots`)
plus discrimination tests proving each check stays quiet on clean
input: a claim never made isn't flagged, a claim corroborated by the
authoritative source reads `CONSISTENT` not `CONTRADICTED`, an item
not in the authoritative source at all gets its own distinct verdict
rather than being folded into "overstated," a cross-surface
disagreement that one surface explicitly explains (`cross_references`)
is reported with a softer framing than one nobody explains, a
genuinely overlapping module-description pair reports its real shared
mechanism plus each surface's own unique one rather than always
reading "zero overlap" by construction (`TestModuleDescriptionOverlapDiscrimination`,
including a 3-way comparison and the two `ValueError` guards), and
`diff_roadmap_snapshots`'s own three change kinds — status-changed,
appeared, disappeared — are each independently asserted on the same
fixture pair so none could be silently mistaken for another. This
round's own tally (`test_overall_tally_is_one_matches_two_overstated_three_absent`)
locks in the exact 1-matches/2-overstated/3-absent split so it can't
drift silently if the fixture data is ever edited.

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

**A second real bug, found and fixed in this round's own first draft**:
the new `fixtures.py` entries for Addendum 2 were first written as
constructed `SurfaceClaim(...)` instances directly inside `fixtures.py`
— but that file imports nothing from the module under test anywhere
else (every other fixture there is plain data: strings, tuples,
dicts), so the real `SurfaceClaim` import was missing and the whole
test module failed to import at all (`NameError: name 'SurfaceClaim'
is not defined`) on the very first run. Fixed by keeping `fixtures.py`
to plain `(surface, count, evidence)` tuples, matching its existing
convention, and constructing `SurfaceClaim` only inside the test file
— the same place every other `SurfaceClaim` in this suite is already
built.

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

A generalized "near-miss numeric claim vs. a family of unrelated
precedent claims" checker — the Jev newsletter round's own specific
headline figures ("700 ads, 41 seconds, 2.7 cents"; "800 messages...
under two cents") didn't match any of four independently-found real
instances of this popular Jev-demo genre exactly (real instances found:
724 ads/40s/9¢; ~700 ads/40s/4¢; 4,367 ads/39s/27¢; 1,000 ads/<60s/<6¢),
despite the genre itself being well-corroborated. Unlike every other
check in this file, this isn't "claim vs. one authoritative source" —
it's "claim vs. several independent, differently-scaled precedents,
none of which is 'the same thing re-measured.'" That shape is
genuinely fuzzier to generalize safely without risking a false
"fabrication" verdict on what could just as easily be a real, fourth
independent demo run, so this round reported it as a plain, honest,
unresolved finding in `/notes/
jev-restructure-marketing-system-analysis.md` rather than forcing a
narrow mechanism into code.

A full, independent fetch of the two ReStructure newsletter pages
behind Addendum 2's 4-agent and 137-agent figures — tried this round
via a dedicated `web-fetch` agent dispatch against all three URLs,
which failed identically to the earlier direct `curl` attempts
(`getaddrinfo ENOTFOUND re-structure.ai`), confirming the domain stays
unreachable from this sandbox by every route tried so far. Resolving
the "Reese" vs. "ReStructure AI" naming question fully (right now it's
corroborated by one page title found via web search, not independently
read) — would need either a reachable route to the domain or the user
pasting the page content directly, the same resolution path every
other blocked finding in this build has used.
