# pitch-cost-disclosure-check

A real, dependency-free Python checker generalizing a real finding from
`/notes/contentskills-pitch-analysis.md`: "Claude Code Just Changed
Video Editing Forever" (Sabrina Ramonov, Medium) frames its whole
seven-step video pipeline as "Unlimited & Free (except tokens)," but
step 7 — posting, via Blotato, a separate product the same author
founded — needs a real paid plan ($29/month minimum, no free-tier API/
MCP access), stated plainly in the real linked repo's own
`skills/post-scheduler/SKILL.md`, never in the article's own cost
framing, and never in the repo's own top-level README either.

## The one thing this checks

Given a **pitch** (marketing copy, a tutorial, a README's own cost
claim), a **setup doc** (the real, authoritative instructions for one
named feature), and a **feature keyword** supplied by the caller — never
auto-detected, the same discipline `/builds/dsh-thread-mandate/
assessment.py`'s `AssessmentRequest.gate_declined_scopes` already
applies to a different mechanism, since guessing which product a
prerequisite is "about" with NLP entity extraction would be exactly the
kind of fabricated-intelligence shortcut this project avoids elsewhere —
`check_disclosure()` returns one of four verdicts:

- `NO_PAID_PREREQUISITE_FOUND` — the setup doc never states a real paid
  cost for this feature. Nothing to check.
- `NOT_MENTIONED_IN_PITCH` — a real prerequisite exists, but the pitch
  never talks about this feature at all. Informational, not a finding
  against the pitch (the article's own walkthrough never touches
  `kie.ai`'s optional paid AI-footage feature, for instance).
- `DISCLOSED` — the pitch mentions the feature, and at least one of
  those mentions itself carries a paid-cost signal.
- `UNDISCLOSED` — the pitch mentions the feature, and none of those
  mentions discloses its real cost. `is_contradiction` is additionally
  `True` when the pitch ALSO makes a blanket free-cost claim elsewhere —
  the sharpest, most checkable version of the finding.

## Checked `/builds/` first

`content-provenance-check` detects textual/code reuse between two
corpora; `listicle-integrity-checker` detects self-referential ranking,
link collisions, and cross-snapshot metric drift. Neither checks
whether a pitch's own cost claim is contradicted by a feature's real,
separately-stated paid prerequisite — a genuinely new gap.

## Verification

```bash
python3 test_pitch_cost_check.py
```

21/21 checks pass, against **real** material committed under
`fixtures/` — the actual pasted article text, and the real
`blotato/contentskills` repo's own `README.md` and
`skills/post-scheduler/SKILL.md` — not synthetic stand-ins for the core
finding:

1. `(article, Blotato)` → `UNDISCLOSED`, flagged as a real contradiction
   (the article does make a blanket free-cost claim).
2. `(contentskills' own README, Blotato)` → `UNDISCLOSED` too — the
   sharper finding: this gap isn't an artifact of the Medium paraphrase,
   it's in the project's own top-level README.
3. `(contentskills' own README, kie.ai)` → `DISCLOSED` — a genuine,
   correctly-labeled exception, proving this module doesn't just flag
   everything.
4. `(article, kie.ai)` → `NOT_MENTIONED_IN_PITCH` — the article's own
   walkthrough never uses AI-generated footage at all, so there's
   nothing to disclose in *this* pitch; correctly not a finding.
5. `(article, ffmpeg)` → `NO_PAID_PREREQUISITE_FOUND` — ffmpeg really is
   free; the skill file never states a cost for it.
6. A small synthetic pair (a fictional "WidgetSync" integration),
   proving the mechanism generalizes beyond Blotato's exact wording
   rather than being a pattern match overfit to this one source.
7. A real CLI subprocess round trip against the fixtures on disk, both
   the plain-text and `--json` output shapes.

## A real bug found and fixed on the first run

The first draft of `_split_units()` split text on every literal `.`,
which silently destroyed the one feature keyword this build needed to
find: `kie.ai` split into `kie` and `ai` across the cut, so no resulting
fragment ever contained the literal string `kie.ai` again — a real,
correctly-worded disclosure line (`Optional paid AI footage through
kie.ai`) was invisibly missed on the very first real test run. Fixed by
only treating a period as a sentence boundary when it's followed by
whitespace or the end of the text (so `.` inside a domain-shaped token
never splits), confirmed directly against both the broken and fixed
behavior before trusting the suite.

## Using it

```bash
python3 cli.py cost fixtures/sabrina-ramonov-article.txt fixtures/contentskills-post-scheduler-SKILL.md Blotato
python3 cli.py cost fixtures/contentskills-README.md fixtures/contentskills-README.md kie.ai --json
python3 cli.py limitation fixtures/vijayasekhardeepak-ai-stack-article.txt fixtures/mem0-README-excerpt.md Mem0
```

(The CLI gained an explicit `cost`/`limitation` subcommand this round —
a breaking change to its own argument shape, made because a bare
positional call could no longer tell which of the two checks was
wanted. Both the original cost-disclosure mechanism and this round's
limitation-disclosure mechanism behind one argument parser, matching
`price_drift_check.py`'s own convention of staying a small, separate
module rather than growing `pitch_cost_check.py` past what one file
should hold — this round's addition is a second function in the SAME
file instead, since it reuses so much of the existing unit-splitting/
verdict-shape machinery that a separate module would just be
copy-paste.)

## Limitation disclosure, and disclosure CONSISTENCY across named tools (this round's addition)

Built from a pasted article, "Build Your Own AI Architecture From
Scratch" (blog.vijayasekhardeepak.com) — see
`/notes/build-your-own-ai-stack-analysis.md`. The article recommends
six "open-source" components. Three of them — Mem0, Firecrawl,
Braintrust — have a real, documented open-core/proprietary split,
confirmed by cloning each project's own primary repo (never taken on
the article's word):

- **Mem0's own README** states plainly that its Self-Hosted Server's
  "Advanced Features" are "Teasers" against the paid Cloud Platform's
  "All included," and that its own published benchmark scores
  "reflect Mem0's managed platform, which includes proprietary
  optimizations not available in the open-source SDK."
- **Firecrawl's own `SELF_HOST.md`** states the production-grade
  Fire-engine scraping backend is excluded from self-hosting
  ("Connect and configure a separate engine such as Fire-engine only
  when you need it"), and, separately, that the self-hosted API ships
  with `USE_DB_AUTHENTICATION=false` by default — "The default API is
  unauthenticated."
- **Braintrust** is a managed, proprietary platform (its SDKs and
  `autoevals` are open source; the platform and its proprietary trace
  database, Brainstore, are not) — a fact the article itself discloses.
- **Qdrant**, the fourth self-hostable component named, has no such
  split at all in its own README — the clean control case, confirmed
  by grepping the whole file for open-core-limitation language and
  finding only its plain Apache-2.0 license section.

The real finding: the article's own disclosure of these three
structurally similar gaps is inconsistent, with no stated reason.
Braintrust gets an **explicit** caveat naming the actual gap ("not a
fully self-hosted open-source replacement... evaluate its deployment
and data-handling options"). Firecrawl gets a **vague** hedge that
never names what's actually withheld ("check the licensing and
deployment requirements of the specific components you use") — and
that same vague hedge is still vague even when checked against the
*different*, more safety-relevant fact (the unauthenticated-by-default
API) rather than the licensing one it reads as being about. Mem0 gets
**no** caveat at all ("Mem0's open-source implementation can be
self-hosted, giving developers control over their memory
infrastructure") — even though Mem0's own README is at least as
explicit about its split as Braintrust's self-description is.

`check_limitation_disclosure(pitch_text, authoritative_text,
feature_keyword)` reuses the existing module's "caller supplies the
feature keyword, never guesses" discipline, matched against a
paragraph (not sentence) of the pitch — a real test-driven correction,
not an assumption: a first pass used the existing sentence-level
`_split_units`, and it missed Firecrawl's real hedge entirely, because
the article phrases it as a trailing sentence referring back to the
tool without repeating its name ("Firecrawl also has an open-source
codebase. However, check the licensing...") — caught by the first real
run against the real article text disagreeing with what the check
should have found, fixed with a new paragraph-level `_split_paragraphs`
used only by this function (the original `check_disclosure` is
unchanged, since its own existing fixtures already pass at sentence
granularity). Five verdicts: `NO_LIMITATION_FOUND`,
`LIMITATION_NOT_MENTIONED_IN_PITCH`, `DISCLOSURE_EXPLICIT`,
`DISCLOSURE_VAGUE`, `DISCLOSURE_NONE`.

`check_disclosure_consistency(results)` takes several such checks and
flags when the comparable ones (excluding the two "nothing to compare"
verdicts) show more than one disclosure level — the generalized version
of the real finding above.

A second real bug, caught the same way, before it ever shipped: the
Qdrant control fixture's own closing source note originally *quoted*
the six limitation keywords it was checking for ("enterprise",
"proprietary", "closed-source", ...), which made the fixture
self-match its own detector — the same "a detector that scans its own
file cannot spell its own pattern" class this project's `ruthless-gate`
skill documents for test suites, here hitting a *fixture* file instead.
Fixed by describing the keywords obliquely instead of quoting them.

Proven with 19 new checks (40/40 total in this build now, up from 21):
the four real per-tool verdicts above (Mem0/Firecrawl/Braintrust/
Qdrant, each against a primary-sourced excerpt — Braintrust's is
secondary-sourced and kept in its own fixture, distinct from the
article's text, so the check never uses the pitch as its own
authority), the consistency check correctly flagging all three levels
present, a discrimination pair proving a pitch that discloses every
real limitation explicitly and consistently is correctly read as
*not* inconsistent, and two real CLI subprocess round trips through
the new `limitation` subcommand.

## What's deliberately not built here

No automatic "find every product name in this pitch and check all of
them" mode — the caller names the feature explicitly, by design (see
above).

## Price drift check (`price_drift_check.py`)

A scoped follow-up, not a scheduled crawler: `extract_prices()`/
`check_price_drift()` compare a previously-recorded price claim
(`BLOTATO_CLAIM` — "$29/month", recorded during the original analysis)
against freshly-fetched pricing-page text, reporting `CONFIRMED`,
`DRIFTED` (a different price now appears), or `NOT_FOUND` (no $/month
statement on the page at all — the structure changed, or it wasn't the
pricing page). It deliberately reports **every** price found rather
than guessing which plan is "the floor" — that judgment needs reading
plan-name context around each number, which stays a human/future-round
decision, not something this module fabricates from text alone.

`fetch_page_text()` tries a real HTTP GET and raises a typed
`FetchUnavailable` on any failure — checked directly, not assumed: as
of this module's own writing, this sandbox's egress proxy refuses
`blotato.com` outright (a 403 at the CONNECT-tunnel level via `curl`,
and a separate DNS-level `ENOTFOUND` failure via the WebFetch path,
both confirmed live in this same round) — the same restriction class as
EODHD/FMP/Hugging Face/arXiv/agentskills.io documented throughout this
project, now extended to Blotato. `python3 price_drift_check.py
--try-fetch` demonstrates this real, currently-failing path rather than
mocking around it. 19/19 tests pass, including that real blocked-fetch
attempt running live against the real host and a bogus unreachable host
as a second confirmation, plus CONFIRMED/DRIFTED/NOT_FOUND all proven
against real fixture text (including a real multi-plan page, proving
the "report every price, pick none" design choice rather than assuming
it). To actually re-check the live Blotato price: fetch
`https://www.blotato.com/pricing` from an environment where it's
reachable, save the text to a file, then run
`python3 price_drift_check.py blotato <that-file>`.
