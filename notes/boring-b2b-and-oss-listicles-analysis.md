# Analysis: a three-article PDF bundle — "5 Boring B2B, Dev & E-Commerce
Micro-SaaS Utilities Clearing $10K/Month," "Exploring 5 Trending Open Source
Projects on GitHub," "7 Open-Source Agent Skills for Infrastructure Devs"

## Source and measurement

A single bare PDF upload, no accompanying instruction — per this project's
standing convention, that is itself the instruction to run the deep-
analysis-and-ship loop.

- File: `062f1c05-r_5_Boring_B2B_Dev__E-Commerce_Micro-SaaS_Utilities_Clearing________mm.pdf`
- 22 pages, Letter size, PDF 1.7, Producer "PDFTron built-in office
  converter" — a print-to-PDF export, not an original PDF — CreationDate/
  ModDate both `2026-12-04T19:58:35Z` (freshly generated the same day as
  this analysis).
- SHA-256: `2ef740e2e484a9ca8cd5cfada9a27197d8513a26c6a9673b879cba1491b58852`
- `pdftotext -layout` extraction: 806 lines, 5,542 words, 37,374 characters.

The PDF is not one article — it's **three distinct Medium pieces concatenated
into one export**, the same multi-article-PDF-bundle pattern this project has
hit before (the five-article OKF bundle, three separate Cloudera bundles).
Confirmed by reading past where the first article's own closing question
("Share your pick in the responses below.") appears, followed immediately by
a new title and a different author's voice:

1. **"5 Boring B2B, Dev & E-Commerce Micro-SaaS Utilities Clearing
   $10K/Month: What I'd Build as a Solo Founder in December 2026"**
   (bruteforceartist, Medium — named via the embedded "Get bruteforceartist's
   stories in your inbox" subscription prompt) — five business-idea pitches.
2. **"Exploring 5 Trending Open Source Projects on GitHub: Agentic Workflows
   and DevOps"** — covers `obra/superpowers`, `dream-num/univer`,
   `ag-ui-protocol/ag-ui`, `alibaba/open-code-review`, `getarcaneapp/arcane`.
3. **"7 Open-Source Agent Skills for Infrastructure Devs, from Docker to
   Terraform"** — covers `hashicorp/agent-skills`, `docker/skills`,
   `wshobson/agents`, `getsentry/skills`, `trailofbits/skills`,
   `NotHarshhaa/devops-skills`, `awslabs/agent-plugins`.

Articles 2 and 3 both state plainly, up front, that they are overviews built
from each repo's own README/docs rather than hands-on reviews — a real,
credited instance of a source disclosing its own verification limits before
being asked.

## Finding 1 (the headline): all five "$10K/Month" opportunities' own title
figures contradict their own worked math — and always in the same direction

Each of article 1's five opportunities states a dollar figure in its section
heading, then a *separate* fully-worked computation a few lines later. Every
worked total was independently recomputed from the article's own stated
price and customer count, not trusted from the article's own prose number:

| # | Title figure | Stated price × count | Recomputed total | Ratio (title ÷ worked) |
|---|---|---|---|---|
| 1 | $26,400/mo | 165 merchants × $62 ARPU | **$10,230** | 2.581× |
| 2 | $19,800/mo | 260 builders × $39 avg. | **$10,140** | 1.953× |
| 3 | $18,200/mo | 425 closers × $24/mo | **$10,200** | 1.784× |
| 4 | $23,600/mo | 165 startups × $62 ARPU | **$10,230** | 2.307× |
| 5 | $11,500/mo | 350 licenses × ~$29 implied | **$10,150** | 1.133× |

Every one of the five worked totals clears to within ~1% of the article's
own "$10K/Month" headline theme, the opposite of the title figures, which
range from $11,500 to $26,400 with no stated price × count anywhere in the
piece that produces any of them. The ratios are not constant (1.13× to
2.58×) — this isn't a single doubling bug — and the mismatch runs in exactly
one direction across all five: the title figure always **overstates** the
worked math, never understates it. Likely explanation, stated as such rather
than asserted as fact: the parenthetical title figures read like leftover
numbers from an earlier draft or a different calculation basis (e.g. a
different, larger assumed customer count) that never got reconciled once
the body math was revised down to match the "$10K/Month" framing — the piece
itself never discloses or explains the gap.

A second, separate oddity: opportunities #1 and #4 — two unrelated products
(a supplier-price margin radar and a churn-risk renewal bridge) — share the
*identical* figures: 165 customers, $62 blended ARPU, $10,230 MRR. Two
distinct SaaS ideas landing on exactly the same three numbers is consistent
with a templated generation process rather than two independently reasoned
unit-economics models.

Opportunity #5 is the loosest-connected of the five even on its own terms:
its implied per-unit price ($10,150 ÷ 350 = $29.00 exactly) doesn't match
either of its two stated prices ("$24 One-Time or $49/year Pro") — so even
the *worked* total's own internal basis is unclear, on top of the title
mismatch.

## Finding 2: "BuildersOfX," the article's self-cited data source, could not
be located

The article grounds its credibility claim ("I started tracking the exact
revenue mechanics behind more than 1,000 solo-founder apps... on
BuildersOfX") and two specific comparison figures ("a $1,969/month Figma
plugin," "a $14,044/month book-marketing engine like Sonder") in a named
tracker, BuildersOfX. A targeted web search turned up several real,
comparable solo-founder revenue trackers (SoloPro, ClariWeek, IndieMetrics,
MVPTrackr) but zero mentions of "BuildersOfX" itself anywhere searchable.
Recorded `source-is-silent`, not disputed as false — a very new or
deliberately private tool, or a typo for an existing one, both remain
possible; the honest state is that it couldn't be checked.

## Finding 3: articles 2 and 3's GitHub repo claims held up well under direct
verification

Unlike article 1's internal arithmetic, articles 2 and 3 make claims about
real, named, independently checkable external repositories. A sample of the
most load-bearing, most specific claims were checked directly rather than
trusted on the articles' own paraphrase:

- **`obra/superpowers`**: the article's exact install command,
  `/plugin install superpowers@claude-plugins-official`, matches the real
  repo's own README verbatim — confirmed via web search against multiple
  independent mirrors of the same README.
- **`alibaba/open-code-review`**: the article's "roughly one ninth of the
  tokens" benchmark claim, framed with the hedge "come from the project
  team's own tests," matches the real README's self-reported figure
  exactly. Worth noting, found in the same search but not itself a flaw in
  this article: at least one independent secondary source (Gigazine)
  reports a conflicting "one-fifth" figure for the same comparison, and a
  third-party critique (InfoQ) reports reproducibility problems (one
  reviewer's independent run measured ~12% precision, disputed by the
  maintainer as a tool-call anomaly, with no independently re-verified
  fix) — the article's own "Treat the tool as a first-pass filter rather
  than a replacement for your own judgment" framing is appropriately
  cautious given what's actually out there.
- **`getarcaneapp/arcane`**: all three of the article's specific v2.2.0
  claims — a GitOps pre-deploy hook for project syncs, support for a remote
  Trivy server, and an option to show only CVEs that already have a fix —
  matched the real GitHub v2.2.0 release notes verbatim (`add pre-deploy
  hook for GitOps project syncs`; `allow use of remote trivy server, and
  only show fixable cves`).
- **`hashicorp/agent-skills`**: the article's "20 skills grouped under two
  plugins" claim, and all four specific skill names it cites
  (`terraform-style-guide`, `terraform-test`, `refactor-module`,
  `terraform-search-import`), all matched the real repo's `SKILLS.md`
  exactly — the real split is 16 Terraform skills + 4 Packer skills,
  totaling 20, exactly as stated.

No repo claim checked in this round turned up a contradiction — a genuinely
clean verification result, stated plainly rather than manufactured, the
same honest-negative-result discipline this project applied to the Week 25
newsletter round.

## Checked `/builds/` first, extended rather than duplicated

`/builds/pdf-bundle-auditor/` already generalizes exactly the mechanism
Finding 1 needs — a document's own headline claim checked by recomputation
against its own body — via `reconcile()` (weighted-average reconciliation)
and `check_claimed_multiple()` (before/after ratio against a named
multiplier). Finding 1 is a third, distinct shape: a flat headline dollar
figure checked against a separately worked total (count × price), not a
weighted average or a named ratio. Extended `breakdown_reconciler.py` with
`unit_economics_total()` and `check_headline_against_worked_total()` rather
than starting a new build — see that build's own README for the full
writeup, including the module's updated docstring recording this round's
finding directly.

Nothing in `/builds/` does external-repo-claim verification as a standalone
mechanism (that's inherently a web-search task, not a checkable algorithm),
so Finding 3 was done directly rather than built into a tool.

## Proven

`/builds/pdf-bundle-auditor` now passes 59/59 tests (up from 49), including
all five of this round's real title-vs-worked-math mismatches as permanent
regression fixtures, a sixth test asserting all five run the same direction
(overstatement), and discrimination tests proving the new check correctly
reports `matches` when a headline is within tolerance and correctly reports
the *opposite* direction (`claim_below_worked`) when a headline understates
rather than overstates — a case this round's own real source never
exhibited, so it had to be proven with a constructed example rather than a
second real one. No bug found in this round's extension, stated plainly
rather than manufactured.

## Deliberately not built

- A general claim-extraction layer parsing an arbitrary PDF's prose into
  structured `(title_figure, unit_count, unit_price)` triples automatically
  — every check in this round's extension takes its figures as explicit
  caller input, the same "the caller supplies what it already knows, the
  module never guesses" discipline already applied throughout this
  project's other checker builds.
- Independent verification of every claim in articles 2 and 3 (12 repos
  total) — a representative, most-load-bearing sample was checked instead,
  consistent with this project's established practice on prior multi-repo
  newsletter rounds (e.g. the Week 19–25 series) of checking the sharpest
  claims per source rather than exhaustively re-deriving every detail.
- A live re-check of "BuildersOfX" beyond a web search — no further avenue
  exists from this sandbox to confirm or rule it out.
