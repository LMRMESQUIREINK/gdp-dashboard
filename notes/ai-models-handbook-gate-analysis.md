# Deep analysis: "The AI Models Handbook for Developers" (2026 Edition), via `ruthless-gate`

Source: an uploaded PDF, "The AI Models Handbook for Developers" (2026
Edition), Vijayasekhar Deepak — 600 pages, with the standard four-level
gate trigger phrase and an explicit follow-up ask to build a real app
from the gate's own credited findings. Same author/byline this project
has already analyzed many times via individual articles (the "Week 19"
through "Week 28" newsletter-survey series, "My Practical Guide to
Choosing Between Closed and Open AI Models," "Karpathy's Agentic
Engineering Lifecycle Explained," "What Is Zerolang?," "You Don't Need
Long Context" / its follow-up, "AI Engineer vs AI Forward Deployed
Engineer," "5 Beginner AI Projects") — confirmed via the PDF's own
Author metadata field, not assumed from the title alone. This is the
first four-level gate run on this author, and the first time this
specific 600-page compilation, rather than one of the author's
individual articles, has been read. The full audit — every finding with
its evidence, a locked test suite, and a real self-contained page —
lives at `/builds/ai-models-handbook-gate/`; this file is the
project-convention summary pointer.

## The headline finding: the book names the exact mistake it commits, in its own pages

The book states its own staleness-risk principle three separate times —
at its opening ("Even some articles will be outdated in few weeks or
days"), as a named "Mistake #5" in Chapter 5 ("Thinking today's best
model will always remain the best"), and in its own closing line ("Then
replace it when a better option appears. Because the model is
disposable."). Running this project's own pre-existing
`/builds/model-roster-staleness-checker/` against the book's full
extracted text found that GLM 5.3 — Zhipu/Z.ai's real, independently
confirmed August 14, 2026 release — predates the Handbook's own stamped
PDF `CreationDate` of August 16, 2026 by two confirmed days, yet the
book names "GLM 5.2" ten times and "GLM 5.3" zero times anywhere in 600
pages. Not a hypothetical risk the book warns readers about in the
abstract — a measured instance of its own named mistake, present at the
moment of its own creation.

## A real bug found and fixed in this project's own pre-existing tool

Running the staleness checker against the Handbook's real text surfaced
a genuine extraction bug, not a Handbook fault: `\bKimi\s+K(\d+)\b`
truncated "Kimi K2.7" to "K2" (a literal `.` is a valid word-boundary
transition right after a digit), conflating the book's own distinctly
branded coding product ("Kimi K2.7 Code," named with that exact suffix
in its own chapter-6 title) with the general "kimi-k" family the catalog
tracks. Fixed, with 4 new regression tests using the Handbook's own real
sentences as fixtures (that tool's suite: 16 → 20, all passing).

## Direction checked before any finding was named

Of the tool's 13 raw "SUPERSEDED" results, only 1 is a genuine
pre-publication miss (GLM 5.2 above, plus a second, tool-independent
miss — bare "Qwen 3" vs. the real Qwen3.8, released 13 days before the
Handbook — found separately since the tool's own regex requires a
decimal). 10 are fully explained by the catalog's own tracked "latest
version" postdating the Handbook's creation date (Opus 5.5/Fable
5.2/Sonnet 5.5 dated Nov 3; GPT 5.6 Luna's successor launched Sept 22;
DeepSeek V4.1 Flash released Sept 10) — none of these could have been
known to the author in August, so none is counted as a fault. 1 (Grok
4.5 vs 4.6) is a genuine same-day coincidence: xAI shipped Grok 4.6 the
exact same date the book's own "Last reviewed" box states. The last 1
(Kimi K2.7 Code) turned out, on checking Moonshot's real K3 launch date
(July 16, 2026 — over a month before the Handbook), to be an
apples-to-oranges product-identity mismatch rather than a staleness
fault at all.

## A clean, unworked arithmetic gap — not a wrong answer, an unfinished one

The book's own "cost per successful outcome" teaching device appears
four separate times across three chapters, each asserting "the cheaper
option might actually cost more once you account for failures."
Recomputed by hand from the book's own stated figures in all four
cases: one (image generation) computes to an exact tie ($1.00/usable
output for both options), and the other three (agents, model selection,
systems) all leave the headline-cheaper option still cheaper per
success under the book's own stated metric — in the sharpest case, the
retry/intervention cost per failure would need to exceed roughly $0.28
for the book's own implied reversal to hold, a number it never supplies
anywhere. The underlying principle is sound and independently credited;
only its four illustrations never carry the math through.

## What else the audit found

16 findings across all four levels (11 credit, 5 stop) — credit-heavy,
reflecting a source that is genuinely disciplined about avoiding
benchmark-score fabrication (109 mentions of "benchmark," zero cited
industry benchmark scores anywhere, every numeric worked example
explicitly labeled hypothetical), has a clean, correctly summing Model
Scorecard framework (7 weights summing to exactly 100%), and carries
zero self-promotional CTA or paywall language anywhere in 600 pages.

## The app built from the gate's credited findings

`/builds/model-decision-toolkit/` — a real, zero-dependency, local
HTML/CSS/JS app operationalizing the two mechanisms above: a Model
Scorecard tab (the book's own weighted-criteria framework, live-validated
to sum to exactly 100) and a Cost Per Success tab (computes the real
cost-per-successful-outcome for any two candidates, plus the exact
breakeven retry-cost number the book's own four worked examples always
imply exists but never state). 22/22 pure-logic tests (reproducing all
four of the book's worked examples correctly) and 17/17 real-Chromium
UI tests pass, screenshots clean at 1280px and 375px on the first real
run.

## A real self-correction made mid-build

The first draft of the 13-way staleness breakdown (10 postdates / 2
genuine misses / 1 same-day) summed to 14, not 13 — caught by the gate's
own test suite, not assumed correct. Tracing it down found the Qwen3.8
case had been wrongly folded into "genuine misses within the tool's own
13 findings," when it was actually found entirely outside that set.
Separately, checking Kimi K3's real launch date (not done in the first
draft) surfaced that it predates the Handbook by over a month,
reclassifying that finding from an assumed "genuine miss" into the
apples-to-oranges product-mismatch case above. Both corrections are now
the published breakdown — recorded in `data.js`/`test.js` and this
file, not silently absorbed into a rounder-sounding earlier draft.
