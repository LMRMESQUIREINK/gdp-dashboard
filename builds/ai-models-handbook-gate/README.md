# Gate: The AI Models Handbook for Developers (2026 Edition)

A `RUTHLESS GATE` audit of an uploaded PDF — **"The AI Models Handbook for
Developers," 2026 Edition** (Vijayasekhar Deepak), 600 pages, compiled
from the author's own stated "15-part daily series." Same author/byline
this project has already analyzed via many individual articles in earlier
rounds (the "Week 19" through "Week 28" newsletter-survey series, "My
Practical Guide to Choosing Between Closed and Open AI Models," "Karpathy's
Agentic Engineering Lifecycle Explained," "What Is Zerolang?," "You Don't
Need Long Context" / its own follow-up, "AI Engineer vs AI Forward
Deployed Engineer," "5 Beginner AI Projects") — but this is the first
four-level gate run on this author, and the first time this specific
600-page compilation, rather than one of the author's individual
articles, has been read.

Open `index.html` locally (served, not `file://`), or run the tests below.
`data.js` is the full ledger; `test.js` is the suite that locks it.

## Coverage, before the verdict

All 600 pages were extracted via `pdftotext -layout` (32,740 lines /
91,562 words / 760,106 chars) and grepped project-wide for every checkable
pattern used below. Read as prose, in full: Chapter 1's complete opening
(the book's own framing, "Mistakes" list, and staleness disclaimers), the
four worked cost-comparison passages in Chapters 7/13/15, the Model
Scorecard section, and the closing page. Chapters 2–6, 8–12 and 14 were
**sampled**, not read end to end — only at the specific sections their own
grep hits pointed to. No named industry benchmark (SWE-bench, MMLU,
HumanEval, GPQA, AIME, LMArena/Chatbot Arena, ARC-AGI, Terminal-Bench)
appears anywhere, confirmed by a direct grep, zero hits for all nine. 4 of
roughly 25 named closed/open models in the book's lists were individually
web-verified; the rest were **not**, named as an explicit gap rather than
silently assumed clean.

## The headline finding: the book names the exact mistake it commits, in its own pages

The book states its own staleness-risk principle three separate times —
at its opening ("Even some articles will be outdated in few weeks or
days"), as a named "Mistake #5" in Chapter 5 ("Thinking today's best
model will always remain the best"), and in its own closing line ("Then
replace it when a better option appears. Because the model is
disposable."). Running this project's own pre-existing
`/builds/model-roster-staleness-checker/` against the book's full
extracted text found that **GLM 5.3** — Zhipu/Z.ai's real, independently
confirmed August 14, 2026 release — predates the Handbook's own stamped
PDF `CreationDate` of **August 16, 2026** by two confirmed days, yet the
book names "GLM 5.2" ten times and "GLM 5.3" zero times anywhere in 600
pages. A second, tool-independent miss (Qwen3.8, released August 3,
2026, against the book's exclusive bare "Qwen 3") was found by direct
web-search cross-check, since the tool's own regex requires a decimal
and never matched the bare mention. This is not a hypothetical risk the
book warns readers about in the abstract — it's a measured instance of
the book's own named mistake, present in its own pages at the moment of
its own creation.

## A real bug found and fixed in this project's own pre-existing tool

Running `model_roster_checker.py` against the Handbook's real text
surfaced a genuine extraction bug, not a Handbook fault: `\bKimi\s+K(\d+)\b`
truncated "Kimi K2.7" to "K2" (a literal `.` is a valid word-boundary
transition right after a digit), conflating the book's own distinctly
branded coding product ("Kimi K2.7 Code," named with that exact suffix in
its own chapter-6 title) with the general "kimi-k" family the catalog
tracks. Fixed to `\bKimi\s+K(\d+)(?:\.(\d+))?(?:\s+(Code))?\b`, which now
also records "Code" as a distinct, recorded-but-never-flag-deciding
variant — 4 new regression tests added using the Handbook's own real
sentences as fixtures (that tool's suite: 16 → 20, all passing).

## Direction checked before any finding was named

Of the tool's 13 raw "SUPERSEDED" results, only **1** is a genuine
pre-publication miss (GLM 5.2 above). **10** are fully explained by the
catalog's own tracked "latest version" postdating the Handbook's August
16 creation date (Opus 5.5 / Fable 5.2 / Sonnet 5.5 dated Nov 3; GPT 5.6
Luna's real successor launched Sept 22; DeepSeek V4.1 Flash released Sept
10) — none of these could have been known to the author in August, so
none is counted as a fault. **1** (Grok 4.5 vs 4.6) is a genuine same-day
coincidence: xAI shipped Grok 4.6 the exact same date the book's own
"Last reviewed" box states, so it's recorded as neither a pass nor a
fault. The last **1** (Kimi K2.7 Code) turned out, on checking Moonshot's
real K3 launch date (July 16, 2026 — over a month before the Handbook),
to be an apples-to-oranges product-identity mismatch rather than a
staleness fault at all: the book correctly uses "Kimi K3" as the current
general flagship and "K2.7 Code" as a genuinely separate, specifically
branded coding product (alongside Devstral/LongCat/Core 3 Coder Next in
the same list), not an outdated reference to the tracked flagship.

## A clean, unworked arithmetic gap — not a wrong answer, an unfinished one

The book's own "cost per successful outcome" teaching device appears four
separate times across three chapters, each time asserting "the cheaper
option might actually cost more once you account for failures." Recomputed
by hand from the book's own stated figures in all four cases: one (the
image-generation example) computes to an **exact tie** ($1.00/usable
output for both options), not the implied reversal; the other three
(agents, model selection, systems) all leave the headline-cheaper option
still cheaper per success under the book's own stated metric — in the
sharpest case, the retry/intervention cost per failure would need to
exceed roughly **$0.28** for the book's own implied reversal to hold, a
number it never supplies anywhere. The underlying principle (judge by
cost-per-success, not sticker price) is sound and independently credited;
only its four illustrations never carry the math through.

## What else the audit found

16 findings across all four levels (**11 credit, 5 stop**) — an honest,
credit-heavy ratio reflecting a source that is genuinely disciplined
about avoiding benchmark-score fabrication (109 mentions of "benchmark,"
zero cited industry benchmark scores anywhere, every numeric worked
example explicitly labeled as hypothetical), has a clean, correctly
summing Model Scorecard framework (7 weights summing to exactly 100%),
and carries zero self-promotional CTA or paywall language in 600 pages —
whose main gap, as above, is unworked (not wrong) illustrative arithmetic.

## Rights

No license, copyright notice, or rights statement of any kind was found
anywhere in the extracted text (grepped for "copyright"/"license"/"all
rights reserved" — zero hits). A minimal rights table is included on the
page: one grey row (no license text exists to grant a permission from),
one forbids row describing this build's own non-redistribution practice.
Consistent with this project's standing practice: nothing from the PDF's
own extracted prose is committed wholesale — only short, individually
cited phrases and this round's own independently-derived measurements
live in `source/measurements.json` — checked directly in `test.js` (the
measurements file is under 10KB, nowhere near the 760,106-character full
extraction, and neither the PDF nor its full-text extraction is committed).

## Proven

```bash
node test.js
```

**196/196 assertions pass**, including:

- Every finding carries real evidence, a valid provenance state
  (arithmetic/inference findings labelled `computed`, never `sourced`),
  and a valid level.
- The sha256 hash is independently re-verified as exactly 64 hex
  characters (a transcription concern raised and then directly resolved,
  not left unchecked).
- The Model Scorecard's 7 weights are recomputed to sum to exactly 100.
- All four cost-per-success worked examples are recomputed by hand from
  the book's own stated prices/success-rates, including the exact
  breakeven retry-cost threshold (~$0.28) for the one case where a
  reversal is arithmetically close.
- The Kimi regex bug is reproduced directly (the original buggy pattern
  really does truncate the real sentence to "Kimi K2" ) and the fix is
  proven to capture the full decimal and "Code" variant correctly.
- The 13-way staleness breakdown (10 postdates / 1 genuine miss / 1
  same-day / 1 product mismatch) is required to sum to exactly 13, with
  a planted counterexample (one count deliberately corrupted) confirmed
  to make the suite fail before being restored.
- METAL HEAVY palette contrast (WCAG, independently recomputed) and ≥30°
  hue separation between go/caution/stop.
- A real Chromium render at 1280px and 375px (`review/screenshots/`):
  zero console errors, zero overflow, coverage renders above the verdict
  by real `getBoundingClientRect`, `--stop` never appears as a text
  colour on any rendered element.

**A real self-correction made mid-build, caught by the suite itself, not
assumed correct**: the first draft of the 13-way staleness breakdown
(10/2/1) summed to 14, not 13 — tracing it down found the Qwen3.8 case
had been wrongly folded into "genuine misses within the tool's own 13
findings," when it was actually found entirely outside that set (the
tool's regex never matches a bare, undotted "Qwen 3"). Separately,
checking Kimi K3's real launch date (which the first draft hadn't done)
surfaced that it predates the Handbook by over a month, reclassifying
that finding from an assumed "genuine miss" into the apples-to-oranges
product-mismatch case above — both corrections are now the published
breakdown, not silently absorbed into a rounder-sounding earlier draft.
