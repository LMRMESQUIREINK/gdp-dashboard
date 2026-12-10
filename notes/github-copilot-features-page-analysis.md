# Analysis: GitHub Copilot features page (github.com/features/copilot)

Source: a bare link, `https://github.com/features/copilot`, given with no
accompanying instruction — per this project's standing convention, the
link itself is the instruction to run the deep-analysis-and-ship loop.

## Measured first

Fetched the live page directly (HTTP 200, text/html, 57,096 characters)
rather than described from memory. Structure: a hero ("Your AI coding
agent"), product download/install cards (Desktop App, CLI, VS Code), a
"More ways to get started" IDE/editor logo row, a "task to merge"
section, model-selection section ("Use the right model for each task"),
an "Extend Copilot" section (repository instructions/skills, Copilot
Connectors, MCP servers), a pricing table, and a tabbed FAQ (General /
Plans & pricing / Privacy / Responsible AI).

**Pricing** (verbatim from the page): Free $0, Pro $10/user/month, Pro+
$39/user/month, Max $100/user/month. Monthly credit allowances: $15
(Pro), $70 (Pro+, stated "4x+" over Pro — $70/$15 ≈ 4.67x, consistent),
$200 (Max, stated "2.9x+" over Pro+ — $200/$70 ≈ 2.86x, consistent). 1 AI
credit = $0.01.

## Verified

**Pricing structure — confirmed real and current.** Cross-checked
against ten independent pricing-guide sites via web search: $0/$10/$39/
$100 and the credit allotments (1,500/7,000/20,000 credits ≈ $15/$70/
$200) are the consensus figure across all of them, dated as current for
late 2026.

**"Copilot Fusion" — initially flagged as unverified, then confirmed
real on a more targeted search.** The page's banner ("30% off Copilot
Fusion usage until Dec 31") and feature tiers ("Copilot Fusion Standard,
High, and Max") weren't corroborated by the first, generic pricing-guide
search — worth recording as an honest false start rather than silently
dropped. A second, specifically-targeted search found multiple
independent, dated sources (VentureBeat, Digg, Artificial Analysis-based
reporting, GitHub's own changelog per secondary coverage) confirming
Copilot Fusion is a real feature, announced at GitHub Universe (Oct 28,
2026) and made generally available (per one source, Dec 7, 2026): a
routing system that picks the model, workflow, and reasoning effort per
step of an agentic task, with exactly the three effort levels the page
names (Standard/High/Max) and the same 30% temporary discount the page's
own banner states. GitHub's own benchmark claim (ranked #1 of 17 agents
on the Artificial Analysis Coding Agent Index, "$4.13 per task") is
reported by third parties but is a GitHub-sourced figure, not
independently reproduced here.

**The round's central finding: a real, directly-confirmed internal
contradiction on GitHub's own plans page**, found by fetching the page
specifically to check it, not inferred from a secondary summary alone.
`github.com/features/copilot/plans`'s top-level Pro-tier summary lists,
with no qualifier: "Access to 3rd party agents (Claude Code and
Codex)." The same page's own detailed feature-comparison table, further
down, has a row reading "Delegate tasks to third-party coding agents
like Claude by Anthropic and OpenAI Codex (Preview)" — and marks it
**"Not included"** for both Free and Pro, with only Pro+ and Max marked
"Included." Confirmed via a second, independent direct fetch of the
page specifically to rule out a secondary-source artifact; both values
were read verbatim from the live page text, not summarized.

This is distinct from a separate, correctly-matching row on the same
page ("Delegate tasks to coding agents" under "Copilot CLI," which Pro
genuinely does show as "Included") — that row covers Copilot's own
first-party cloud agent, not the third-party Claude/Codex capability the
summary bullet and the mismatched table row both describe. The two rows
are easy to conflate at a glance precisely because of how similarly
they're worded.

**A related, worth-stating precision point, web-verified via GitHub's
own Feb 26, 2026 changelog post**: third-party Claude and Codex agent
access genuinely did roll out to Copilot Business and Pro (not just
Pro+/Enterprise, as some earlier, now-stale reviews state) — but what's
actually granted is a Copilot-hosted Claude agent running inside
GitHub's own cloud workflow, in public preview, not the standalone
Claude Code CLI with the user's own API key and local rules. A reader
skimming "Access to 3rd party agents (Claude Code and Codex)" on the
summary bullet could easily read this as "Copilot Pro gives you the real
Claude Code CLI for free" — which this precision point, and the page's
own mismatched detail table, both argue against.

**The page's own self-disclosed statistic** ("In rare instances (less
than 1% based on GitHub's research), suggestions from GitHub may match
examples of code used to train GitHub's AI model") carries no linked
source on the page itself — recorded as `source-is-silent`, not
disputed; this is a long-standing Copilot disclosure, not a new claim
introduced by this page.

No adoption figures, productivity multiples, or named customer
statistics appear anywhere in the fetched page text.

## Checked `/builds/` before deciding whether to build

`/builds/self-pitch-fact-check/`'s `check_completeness_claims()` — built
from an earlier round's SARA/S.C.A.L.A. pitch finding (a claimed
"pre-configured, out of the box" module list checked against the same
author's own repo's per-item status table) — is an exact, unmodified fit
for this round's central finding: the Pro-tier summary bullet is the
"pitch" claiming a feature as included, and the page's own detailed
comparison table is the authoritative per-item status source. No new
build was warranted; this is the third genuinely independent real-world
case this one mechanism has now been proven against (after the original
SARA pitch and an unrelated DeepSeek-R1 reward-function reproduction
round), each on a different axis — a pitch vs. a separate repo, a
reproduction vs. a primary paper, and now a page's own summary vs. its
own detailed table.

Added `TestCompletenessClaimsGitHubCopilotPlans` to
`/builds/self-pitch-fact-check/tests/test_pitch_fact_check.py` (and the
real fixture data to `fixtures.py`), reproducing the finding as a
permanent regression test, plus a discrimination case proving the
identical claimed feature does **not** get flagged when checked against
Pro+/Max's own real "Included" table value — confirming this is a
real, Pro-specific finding and not an artifact of how the check itself
is wired. 19/19 tests pass across the whole suite (up from 17). No bug
found in the existing mechanism — it generalized cleanly to a new,
same-page-contradiction shape with zero modification.
