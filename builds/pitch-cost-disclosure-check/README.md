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
python3 cli.py fixtures/sabrina-ramonov-article.txt fixtures/contentskills-post-scheduler-SKILL.md Blotato
python3 cli.py fixtures/contentskills-README.md fixtures/contentskills-README.md kie.ai --json
```

## What's deliberately not built here

No automatic "find every product name in this pitch and check all of
them" mode — the caller names the feature explicitly, by design (see
above). No crawling of the live `blotato.com/pricing` page at check
time (pricing was web-verified once, by hand, for this round's own
analysis; a tool that re-fetches live pricing on every run would need
real, ongoing network access this sandbox's egress policy doesn't
guarantee, and would turn a text-comparison tool into a pricing-scraper,
a different and much larger scope).
