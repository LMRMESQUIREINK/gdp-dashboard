# Hallmark design skill — analysis

**Source**: a bare repo link, `github.com/NutLope/hallmark`, no
accompanying instruction — treated as the implicit instruction per
this project's established "bare upload/link is the instruction"
convention.

## What it is

Hallmark is a real, current Claude Code/Codex/Cursor/OpenCode design
skill from Together AI, MIT licensed, confirmed via `git ls-remote`
and a fresh `git clone --depth 1` (commit
`04977e15f3dfd6ee4b74c887dac3eb52665d6c92`, dated Nov 11 2026). Its
own pitch: "refuses to look AI-generated." It deals one of 50 named
material themes for a prompt, builds the page around the visitor's
actual job (a booking page books, a shop sells), and lints the result
in a real browser against a long, named list of tells that read as
machine-made.

Two headline numbers checked directly against the real repo's own data
files rather than trusted from the README's prose: "fifty themes"
(50 entries in `references/themes/index.json`, 50 matching `.md`
files, each confirmed under the README's own claimed 8KB cap) and
"755 openly licensed photos" (`scripts/photos.json`'s own `count`
field reads `755`, and `len(photos)` on its own `photos` array is
`755` — exact match, not an approximation). The photo source metadata
(`"source": "Wikimedia Commons; every file CC0, public domain, CC BY
or CC BY-SA.... Files re-uploaded from stock sites (Unsplash, Pexels,
Pixabay) are excluded."`) matches the README's claim verbatim, and a
sample entry carries real author/license/page-link fields consistent
with the README's "credits every one it uses" claim.

## A real lineage this project has already partly vendored

Hallmark's own README names eight inspirations: Impeccable,
`anthropics/claude-code`'s `frontend-design`, Open Design, Kami,
taste-skill, huashu-design, UI UX Pro Max, Emil Kowalski's skills, and
Vercel's Web Interface Guidelines. Four of those eight are sources
this project has already analyzed and partly vendored in earlier
rounds (`impeccable`, `design-taste-frontend` from taste-skill,
`emil-design-eng`, and `frontend-design` referenced via the Motion
Sites Method round) — so this isn't an isolated source, it's a later
entry in a lineage this project already has real, tested material
from.

## The mechanism read in full: gate 54, "the eyebrow"

`skills/hallmark/scripts/sloplint.mjs` (4,426 lines, zero dependencies,
Node 18+) is Hallmark's real static+render checker. `references/
gates.md` names its own tier system (Floor/Reflex/Finish/Ledger) and
states plainly that only four gates — 54 (the eyebrow), 58 (the screen
budget), 63 (template punctuation), 67 (the tracked-caps label) — are
"house rules," where the skill is deliberately "stricter than the
field."

Gate 54 was read in full (the real `EYEBROW_*` regex vocabulary, the
`eyebrowHit`/`eyebrowHeadingBearing`/`check54` control flow) rather
than summarized, because it's the one gate with real, committed test
fixtures proving the hard part of the problem: telling a generic
announce-label ("Features" before "What it does") apart from a real
label that happens to sit in the identical spot but carries new
information (a figcaption naming a plate number, a dateline, a live
visitor count, a code filename). `scripts/fixtures/eyebrow-fail/
index.html` (MUST FAIL, 6 cases) and `eyebrow-pass/index.html` (MUST
NOT FAIL, 10 cases) are both real, carefully-engineered regression
fixtures — the fail fixture's own header comment documents exactly
which false negatives an earlier, weaker version of the detector had
("invisible to the pre-1.3 detector, which keyed on
`grid-template-columns`... and so only ever saw one geometry").

This sandbox's auto-mode classifier denies running the cloned repo's
own code directly — the same restriction already hit in this project
for `morluto/rea`, `vercel-labs/zerolang` and `p10node/scene` — so
`sloplint.mjs` was never executed here. Confirmed via `node --version`
(v22.23.4 is present) that the restriction is the classifier, not a
missing runtime.

## Checked `/builds/` first

Grepped this project's existing checkers before building anything:
`/builds/ten-k-website-grader/` flags Inter-font usage and default-
framework-blue hex colours, both informational and non-failing — it
has no eyebrow-heading detection at all. `design-rules.md`'s own
shared "Generic-AI tells to avoid" list states the rule in one line
("Tracked-out ALL-CAPS eyebrow text above headings") but has no
mechanical check behind it anywhere in this project. Confirmed via
grep: "eyebrow" appears nowhere in `/builds/` or `.claude/skills/` as
a detected pattern before this round (one hit, in an unrelated
fixture HTML file, plus one unrelated prose mention in `recovery-
desk/README.md`).

## Built: `/builds/eyebrow-heading-detector/`

An independent Python reimplementation of gate 54, built from reading
the real source, not copied from or executed against it. Ported
directly: the skip-tag/ancestor-skip/container vocabulary, the blocky-
inner check, the `href`/`for`/`aria-live`/`aria-hidden` exemptions,
the word-count/length limits, the filename-like and standalone-number
exemptions, the leading-number-strip-then-digit-count rule (the real
mechanism behind "a fact with digits in it isn't an eyebrow"), the
ordered-list rule, the class-name vocabulary, the five-signal CSS
heuristic (text-transform/tracking/font-size/font-family/small-caps,
requiring at least two of five), and the announce-phrase vocabulary.
Deliberately simplified and stated plainly: a "CSS lite" resolver
(flat class-selector declarations + a `:root` token map, last-
declaration-wins, no cascade specificity, no Tailwind utility
parsing) in place of the real tool's full cascade resolution.

Proven against the real, unmodified Hallmark fixtures (copied in as
`fixtures/hallmark/`, MIT licensed, attributed): all 6 real FAIL cases
reproduced exactly, all 10 real PASS cases correctly stay quiet — a
genuinely faithful port, not just a plausible-looking approximation.
25/25 tests pass, including 10 planted discrimination cases proving
every exemption rule actually discriminates rather than always firing
or always staying quiet.

## Two real findings in this project's own shipped work

Run against this project's own real sales pages — not only the
bundled synthetic fixtures — the detector found genuine, previously
undetected instances:

- **`/builds/recovery-desk/sales-page/index.html`** had four generic
  `<div class="tag">` section openers — "How it works," "Pricing,"
  "Is this for you?," "FAQ" — each a textbook eyebrow by Hallmark's own
  vocabulary, undetected by `ten-k-website-grader`'s own earlier pass
  over this same page (that tool only checks Inter/default-blue, never
  an eyebrow label). **Fixed**: all four removed, per Hallmark's own
  prescribed remedy ("Cut it; the heading already says this"),
  re-screenshotted at 1280px and 375px via Playwright/Chromium — clean,
  no orphan gap, no visual regression.
- **`/builds/prop-firm-dashboard/sales-page/index.html`** had one:
  `<div class="kicker">THE ONE THING WORTH UNDERSTANDING</div>` above
  its "Win rate isn't the whole story" teaching-beat heading — "kicker"
  is literally in Hallmark's own named class vocabulary. **Fixed** the
  same way, re-screenshotted clean on both widths.
- A **third, deliberately left as-is**: Recovery Desk's hero carries
  `<div class="tag">For Oura &amp; Whoop owners</div>`, which also
  trips the detector (the bare word "tag" is in the vocabulary), but
  its text names the real audience, not a redundant announce-word —
  none of the pass fixture's ten named exemption categories cover this
  exact case precisely. Reported as a genuine borderline call, not
  forced to either verdict.

## A real, honestly-disclosed limitation found in gate 54 itself

`/builds/prop-firm-dashboard/sales-page/index.html`'s FAQ section
(`<h2>Questions</h2>` followed by sibling `<div class="faq-item">`s,
each containing its own nested `<h3>`) also trips the detector — but
this is a real, narrow limitation of the algorithm, not a bug in this
port. Gate 54's heading-bearing check tests the WHOLE markup of a
sibling element for any nested heading anywhere inside it, not just
whether the sibling itself is a heading, and nothing in its skip-tag
set exempts a heading element from being checked as the candidate
eyebrow. Since "Questions" matches the real announce vocabulary
literally, the faithfully-ported algorithm reports the page's own
`<h2>Questions</h2>` as if it were an eyebrow for an unrelated nested
heading three containers below it. Confirmed by tracing the exact
regex and control flow against the real source — a genuine, narrow
false-positive risk in the gate's own generality. Locked in as a
permanent discrimination-test case; nothing in the page needed fixing
("Questions" is the section's real heading, not a label above one).

## Vendored: `.claude/skills/hallmark/`

The real installable skill directory (7.2MB — a proportionate size to
copy in full, unlike the repo's separate 57MB `site/` marketing demo,
which was not copied), MIT licensed, commit hash recorded in its own
`ATTRIBUTION.md`. Checked with this project's own `skill-md-
validator`: 3 broken-reference hits, all to `.hallmark/*.json` paths —
read in context and confirmed these are the skill's own documented,
git-ignored runtime-state directory created in whatever project
Hallmark is actually run on, never a file meant to ship with the
skill. Same false-positive class this validator already reports,
unfixed, for `design-taste-frontend`'s own `.taste-skill/waivers.json`
reference — left as the validator's honest, correct output for
consistency with that precedent, rather than patched with a new
exemption. `skill-md-validator`'s own test suite updated (18 → 19
skills; three, not two, deliberately-partial vendor copies) and
re-run clean (37/37).

## Deliberately not built

A full CSS cascade/specificity engine or Tailwind utility-class
resolver (the fixtures this round verified against didn't need one —
stated honestly as a scope limit, not silently assumed away), and the
other ~80 gates `gates.md` documents — each a separate, real
mechanism (colour/gradient bans, motion rules, contrast, the screen-
budget and template-punctuation gates sitting alongside 54 as the
other three "house rules"), out of proportion to the one gate this
round set out to extract and prove against real material.
