# PDF Bundle Auditor

A small, dependency-free Python toolkit for sanity-checking a bundle of
PDFs uploaded together with no accompanying note — the exact situation this
project hit four times now: first with three Cloudera/Microsoft PDFs
(`/notes/cloudera-pdf-bundle-analysis.md`), then with three more Cloudera
ebooks that extended the tool rather than duplicating it
(`/notes/cloudera-second-pdf-bundle-analysis.md`), then a third bundle of
three more Cloudera/Kyndryl/AWS ebooks
(`/notes/cloudera-third-pdf-bundle-analysis.md`), then a fourth round on a
PDF export of three Medium listicle articles — a different genre entirely
(content-marketing, not vendor research), proving the mechanism generalizes
beyond consulting PDFs
(`/notes/boring-b2b-and-oss-listicles-analysis.md`).

Three independent checks, each built from a real finding, and extended by
two further rounds' real findings:

## `vintage_check.py`

Flags a bundle whose PDFs span suspiciously far apart in creation date, or
whose own forward-looking forecast year has already passed. The three
uploaded PDFs turned out to span **2019, 2022, and 2026** — confirmed from
each file's own `CreationDate` metadata via `pdfinfo`, not guessed from
content — with the 2019 ebook's own "30 billion connected devices by 2020"
forecast already 6 years lapsed as of today.

## `breakdown_reconciler.py`

Recomputes a weighted average from a document's own stated regional/segment
breakdown and sample sizes, and compares it against a headline figure. Used
to confirm two of Cloudera's "The Great AI Re-Architecture" headline stats
reconstruct cleanly from its own regional table (72% overhaul-needed, 55%
canceled-6+-projects) — and, more interestingly, to recover a **73%**
governance-complexity figure that independent press (Campus Technology)
reported for the same underlying question, which the report's own body text
never states directly (it states only a narrower "29% strongly agree"
figure for that question). Recomputing the weighted average from the
report's own regional "agree" breakdown and its own stated sample sizes
gives 72.7% — matching the press figure almost exactly, and correctly
*failing* to match the report's own "29%" when checked against that instead
(proof the tool can tell two differently-worded questions apart rather than
forcing a reconciliation).

## `citation_tracker.py`

Tracks per-claim citation confidence, forcing a status and a one-line reason
on every claim — no claim can carry a "confirmed" status without a reason
and a source URL. Applied to the four footnoted quantitative claims in
Cloudera's "Empowering Innovation" (2022) ebook, checking each one against
what's actually findable produced four genuinely different outcomes, not a
uniform verdict:

| Claim | Status | Why |
|---|---|---|
| 17.9% revenue uptick, "mature" data science | `CONFIRMED_APPROXIMATE` | Real 2021 DataIQ/Mango Solutions survey of 103 practitioners; the ebook's own "could lead to" hedge already matches the stat's real nature as a self-reported expectation |
| $2.01B Fortune 1000 revenue from 10% usability gain | `UNCONFIRMED` | Named source (datascienceassn.org) is blocked by this sandbox's egress proxy; no independent source repeats the figure |
| 87% of executives say frontline staff would benefit | `CONFIRMED_APPROXIMATE` | Real 2020 HBR Analytic Services/ThoughtSpot report, 464 executives, confirmed via independent coverage |
| IQVIA/pharma CDO quote (preclinical trials 8mo→2mo, trial success 5%→10%) | `SOURCE_LOCATED_UNVERIFIED` | A real Forrester TEI study for CDP Public Cloud exists at the cited URL, but de.cloudera.com is blocked here, so the exact figures inside weren't independently read |

A fifth claim, from the companion edge/IoT ebook ("440x more data than
2006"), is recorded as `CONTRADICTED`: the closest real IDC "Digital
Universe" figure found is a 300x growth **from 2005** (not 2006) — a
different base year and a different multiplier from the same family of IDC
studies.

**Extended in round two** with `find_cross_document_echoes()`: the exact
same `$2.01B`/`datascienceassn.org` claim above reappears nearly verbatim in
a second, separate Cloudera ebook ("7 Elements of a Winning Enterprise Data
Strategy," 2022) — the same unreachable source backing the same unverified
number in two documents from the same vendor. That's not independent
corroboration; it's one unconfirmed source copy-pasted. The function groups
claims by `source_url` across documents and flags any URL that backs a claim
in more than one document while never once reaching a `CONFIRMED` status —
and correctly leaves alone a source reused *within* one document, or a
source that's confirmed anywhere in its history. The same round also found
three claims from a different source (NewVantage Partners' real 2022 "Data
and AI Executive Survey") that check out exactly once actually located
(92.1% measurable results, 91.9%→92% culture-as-impediment, 26.5%→27%
data-driven organization) — proof the echo check isn't "vendor numbers are
always suspect," only that a repeated *unverified* one shouldn't gain
credibility from repetition.

`breakdown_reconciler.py` also gained `check_claimed_multiple()`: "7
Elements" states hybrid/multi-cloud adoption is "set to triple (from 12%
to 36%)" in the next 18 months — a self-contained before/after/multiplier
claim, recomputed directly (36 / 12 = 3.0 exactly) rather than a weighted
average. It checked out — included so the mechanism isn't only ever shown
catching a problem.

**Extended in round three** with `find_cross_document_text_echoes()`: a
third bundle ("Blueprint for Continuous Operations for Production Machine
Learning," 2021; "Achieving a Data-Driven Transformation," Kyndryl/Cloudera,
2022; "How to Take AI Applications from Concept to Reality with CML on AWS,"
2022) turned up a sharper version of round two's echo finding. The
exploratory-data-science ebook (round two) and the concept-to-reality ebook
(round three) — created the **same day**, per each PDF's own `CreationDate`
— both state a near-identical, bare, self-authored Globe Telecom claim
("manages 600PB of data with CML on AWS, driving [...] 66% year-over-year
growth in mobile data volume") with **no footnoted source_url at all**.
`find_cross_document_echoes()` (source_url-keyed) cannot catch this — there's
no shared URL to group on. `find_cross_document_text_echoes()` closes the
gap by grouping on the claim text itself instead. **A real bug was found and
fixed in this new function's own first draft**: it originally grouped by
exact normalized-string equality and missed its own motivating case on the
first real run, because the two Globe Telecom sentences aren't byte-identical
(one inserts "a strategy that supports" mid-sentence) — real-world repetition
is near-verbatim, not identical. Fixed by switching to a
`difflib.SequenceMatcher`-based similarity threshold (0.85) instead of exact
matching, confirmed against both the real catch case and a differently-worded
Globe Telecom sentence that correctly does *not* match.

This round also checked five more footnoted/cited claims across the three
new ebooks, landing on five different outcomes: Gartner's "80% ... will
fail" governance forecast and Algorithmia's "40% take 30+ days to deploy"
both `CONFIRMED_APPROXIMATE`; BT Group's "200-250% ROI" `SOURCE_LOCATED_
UNVERIFIED` (a real vendor-deck quote from BT's own chief data architect,
never independently audited); Western Union's blended case-study sentence
("29 transactions/second... 100 terabytes... 60X faster data loading")
split into three claims with three different outcomes, since the first two
numbers trace to two different, undated sources (Cloudera's own 2014 press
release; an unrelated InformationWeek estimate) stitched into one sentence,
and the third has no source found at all; and, the round's sharpest single
finding, McKinsey's own 2020 "state of AI" report pairs "a clear data
strategy supports and enables AI" with **44% vs. 31%**, not the ebook's
claimed **44% vs. 21%** — recorded as `CONTRADICTED`, since the wrong
comparison figure inflates the apparent gap from a real 13 points to a
claimed 23, nearly double.

**Extended in round four** with `unit_economics_total()` and
`check_headline_against_worked_total()`, from a real finding in a Medium
listicle, "5 Boring B2B, Dev & E-Commerce Micro-SaaS Utilities Clearing
$10K/Month" (bruteforceartist): each of its five "opportunities" states a
dollar figure in its own section title (e.g. "($26,400/mo Model)"), then
works out a *different* total a few lines later in a "Business Model &
Revenue Math" section (e.g. "165 merchants on a $62 blended ARPU clears
$10,230 MRR" — 165 × 62 = 10,230 exactly, recomputed, not trusted from the
article's own prose). All five titles **overstate** their own worked math —
never understate — by five different ratios (1.13× to 2.58×), consistent
with the worked totals all independently landing close to $10,140–$10,230
(matching the piece's own "$10K/Month" headline theme) while the title
figures connect to no price × count shown anywhere in the piece. Two
opportunities (#1 and #4, two unrelated products) also share the identical
165-merchant / $62-ARPU / $10,230-MRR figures — a second, separate oddity
suggesting templated rather than bespoke per-item math. This is a different
check from both existing functions: `reconcile()` checks a weighted average
against several weighted segments, `check_claimed_multiple()` checks a
before/after ratio against a named multiplier, and this checks a flat
headline dollar claim against a separately worked total stated elsewhere in
the same document. The same round's two companion listicles ("Exploring 5
Trending Open Source Projects on GitHub," "7 Open-Source Agent Skills for
Infrastructure Devs") were checked a different way — their claims are about
real external GitHub repos, not internal arithmetic — and held up well on
direct verification: `obra/superpowers`'s exact install command, three of
`getarcaneapp/arcane`'s v2.2.0 release-note claims (a GitOps pre-deploy
hook, remote Trivy server support, fixable-CVEs-only filtering), and
`hashicorp/agent-skills`'s 20-skill/16-Terraform/4-Packer split with all
four named skill IDs, all confirmed verbatim against the real repos. One
claim, "BuildersOfX" (the article's self-described tracker of "1,000+
verified products"), could not be located anywhere on the web and is
recorded `source-is-silent` rather than taken on faith.

## Checked `/builds/` first

`manifest-drift-guard` checks file-hash drift against a manifest, not PDF
vintage. `content-provenance-check` checks textual/binary reuse between two
corpora, not citation reliability. `curriculum-link-auditor` and
`readme-link-auditor` check a curated list's claims against a real repo's
README, not a vendor PDF's footnotes or a weighted regional recomputation.
`paired-bootstrap-ratchet` and `provisional-data-gate` check statistical
significance and provisional-data propagation — a different domain. None of
these cover a vendor-PDF-bundle's vintage spread, a regional-breakdown
reconciliation, or a per-claim citation-confidence gradient. Genuinely new.

## Proven

59/59 tests pass on the real run (`python3 -m unittest test_vintage_check.py
test_breakdown_reconciler.py test_citation_tracker.py`, up from 49), all
fixtures drawn from real, independently-checked findings across all four
rounds (not synthetic data alone), plus discrimination tests proving each
check stays quiet on clean input (PDFs created the same week, a
reconciliation that matches exactly, an all-confirmed claim set, a source
reused within one document, a source confirmed anywhere in its history, two
differently-worded claims about the same underlying fact, a headline that
matches its worked total within tolerance, and — the new check's own
opposite-direction case — a headline that *understates* a worked total
rather than overstating it, which round four's own real source never
exhibited). Round three found and fixed one real bug
(`find_cross_document_text_echoes()`'s exact-match first draft, detailed
above); rounds one, two, and four each passed on the first real run with no
bug found, stated plainly rather than manufactured.

## Deliberately not built

- Automatic PDF metadata extraction wired into the module itself — `pdfinfo`
  was run by hand this round; wiring it in would need a `pypdf`/`pdfplumber`
  dependency this toolkit deliberately stays free of, matching the
  dependency-free convention of `manifest-drift-guard` and
  `skill-md-validator`.
- A live fetcher for the blocked source domains (datascienceassn.org,
  de.cloudera.com, mckinsey.com) — all three are blocked by this sandbox's
  egress proxy, the same restriction class already documented across this
  project for medium.com, dev.to, nocobase.com, arxiv.org, Hugging Face,
  Substack, and several others.
- A fourth claim-matching mode generalizing both echo functions into one
  (source-keyed and text-keyed) — kept as two separate, narrower functions
  since they catch genuinely different failure shapes (a shared external
  citation vs. a bare self-authored sentence) and merging them would make
  the "why did this fire" answer less legible for no real gain.
