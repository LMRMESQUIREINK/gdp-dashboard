# Eyebrow heading detector

An independent, dependency-free Python reimplementation of gate 54
from **Hallmark** (`github.com/NutLope/hallmark`, MIT, by Together AI)
— a Claude Code/Codex/Cursor/OpenCode design skill whose own
`gates.md` names gate 54 ("the eyebrow") as one of only four gates
where the skill is deliberately *stricter than the field*: "no
admired page breaks it on purpose."

The eyebrow is the short label that announces a heading right below it
with no new information — "Features" above "What it does," a tracked-
caps "01 · The tour" above a real heading, a `kicker`/`overline`/`tag`
div that just restates the section's own topic. This project's
`design-rules.md` already bans this in plain English ("Tracked-out
ALL-CAPS eyebrow text above headings"), and `/builds/ten-k-website-
grader/` flags Inter-font and default-framework-blue usage — but
nothing anywhere in this project (`/builds/` or `.claude/skills/`)
mechanically checked for an eyebrow label before this, confirmed by
grep before writing anything.

## Why this isn't a straightforward lint

The hard part is telling an eyebrow apart from a real label that sits
in the identical spot but carries genuinely new information: a
figcaption naming a plate number, a table column header, a form label
bound to its input, a nav destination, a dateline, a live visitor
count, a code filename tab. Hallmark's own test fixtures (copied in
unmodified under `fixtures/hallmark/`, MIT licensed) make this
precise: `eyebrow-fail/index.html` has six structurally different ways
to build a real eyebrow (a flex-column stack, a plain block with only
CSS signals, the classic side-by-side grid, one hidden inside a
`@media` query, a class-less heading under a labelled span, and a word
— "overline" — the detector's own earlier version never knew), each
one commented as a regression guard against a specific, named false
negative in an earlier, weaker version of the real tool. `eyebrow-pass/
index.html` has ten shapes that *look* like an eyebrow to a naive
detector and are not one, each carrying a real discriminator (a fact,
a destination, an identifier) the gate's own exemption list names.

## What's ported, and what's deliberately simplified

This sandbox's auto-mode classifier denies running the cloned repo's
own code directly (the same restriction already hit in this project
for `morluto/rea`, `vercel-labs/zerolang` and `p10node/scene`), so this
was built by reading the real `sloplint.mjs` source and rebuilding it
independently — never executed from, or copied out of, the original
file.

**Ported directly**, matching the real regex and control flow: the
container/skip-tag/ancestor-skip vocabulary, the blocky-inner check,
the `href`/`for`/`aria-live`/`aria-hidden` exemptions, the word-count
and character-length limits, the filename-like and standalone-number
exemptions, the leading-number-strip-then-digit-count exemption (the
real mechanism behind "a fact with digits in it isn't an eyebrow"),
the ordered-list rule, the class-name vocabulary, the five-signal CSS
heuristic (text-transform, letter-spacing/em tracking, font-size,
font-family, `font-variant-caps`, requiring at least two of five), and
the announce-phrase vocabulary ("features," "pricing," "faq," …).

**Deliberately simplified, stated plainly rather than hidden**: the
real tool resolves a full CSS cascade (specificity, inheritance,
Tailwind utility classes, `clamp()`'s later arguments). This port is a
"CSS lite" resolver — flat class-selector declarations plus a
`:root` custom-property map, last-declaration-wins, comments stripped
first, one level of `@media (...) { ... }` wrapping naturally skipped
by the same global brace-matching scan the real selector list uses.
No specificity, no pseudo-class/element awareness beyond ignoring
them, no Tailwind utility parsing. This covers every real mechanism
the two bundled fixtures actually exercise (confirmed: all 6 real
FAIL cases and all 10 real PASS cases reproduce exactly), but a page
relying on combinator selectors (`nav .label`), `:not()`, or a
Tailwind utility string for its eyebrow styling would not be read
correctly by this port.

## Two real findings in this project's own shipped work

Run against this project's own real sales pages (not synthetic
fixtures), rather than only the bundled Hallmark fixtures:

- **`/builds/recovery-desk/sales-page/index.html`** had four generic
  `<div class="tag">` section openers — "How it works," "Pricing," "Is
  this for you?," "FAQ" — each one a textbook eyebrow by Hallmark's own
  announce-phrase vocabulary, each one sitting directly above the
  heading it purely restates, undetected by `/builds/ten-k-website-
  grader/`'s own existing pass over this same page (that tool only
  flags Inter-font usage and default-framework-blue hex colours, never
  checked for an eyebrow label at all). **Fixed**: all four removed per
  Hallmark's own prescribed remedy ("Cut it; the heading already says
  this"), re-screenshotted at 1280px and 375px — clean, no orphan gap,
  no visual regression.
- **`/builds/prop-firm-dashboard/sales-page/index.html`** had one
  genuine eyebrow: `<div class="kicker">THE ONE THING WORTH
  UNDERSTANDING</div>` directly above its "Win rate isn't the whole
  story" teaching-beat heading — the literal word "kicker" is in
  Hallmark's own named class vocabulary. **Fixed** the same way,
  re-screenshotted clean on both widths.
- A **third, deliberately left in place**: the hero's `<div
  class="tag">For Oura &amp; Whoop owners</div>` on Recovery Desk's
  page also trips the detector (the literal class name "tag" is in
  the vocabulary), but its text isn't a redundant announce-word — it
  names the real audience the h1 doesn't. None of the pass fixture's
  ten named exemption categories cover "a legitimate audience-qualifier
  pill directly above an h1" precisely, so this sits in a genuine gap
  between "cut it" and "keep it." Left as-is rather than forced either
  way, and reported here as a borderline call, not asserted as either
  a pass or a fail.

## A real, honestly-disclosed limitation of gate 54 itself

Also found while running against real material, not manufactured:
`/builds/prop-firm-dashboard/sales-page/index.html`'s FAQ section reads
`<h2>Questions</h2>` followed by a sibling `<div class="faq-item">`
that happens to contain its own nested `<h3>` further down. Gate 54's
real heading-bearing check (`/<h[1-6][\s>]/i.test(B.html)`) tests the
WHOLE markup of the sibling for any nested heading anywhere inside it
— not just whether the sibling *is* a heading or has one as its first
child — and nothing in `EYEBROW_SKIP_TAGS` exempts a heading element
itself from being checked as "A," the thing that might be the eyebrow.
Since "Questions" matches the announce vocabulary (`questions?`)
literally, the real algorithm (faithfully ported here, confirmed by
tracing the exact regex and control flow against the real source)
reports the page's own `<h2>Questions</h2>` as if it were an eyebrow
for an unrelated nested heading three containers below it — a real,
narrow false-positive risk in the gate's own generality, not a bug in
this port. Reported, left in the test suite as a locked discrimination
case, and not acted on in the page (there is nothing to fix: "Questions"
is the section's actual heading, not a label above one).

## Verification

25/25 tests pass: both real, unmodified Hallmark fixtures reproduced
exactly (6/6 real FAILs, 0/10 real PASSes, each individual case named),
ten planted discrimination cases proving every exemption rule and the
two-of-five signal threshold actually discriminates rather than always
firing or always staying quiet, the CSS-lite resolver's `:root`-token
and `@media`-wrapper handling checked directly, both real project pages
checked and the fixes locked in as permanent regression tests, and two
real subprocess CLI runs. No bug found in this build's own first draft
beyond one CSS-comment-stripping miss, caught immediately by the first
real run against the bundled fixtures (case 2 of the fail fixture came
back missing until comments were stripped before parsing — fixed, not
worked around).

## Deliberately not built

A general CSS cascade/specificity engine, Tailwind utility-class
resolution, and the other ~80 gates `gates.md` documents (colour/
gradient bans, motion rules, contrast, the screen-budget and template-
punctuation gates sitting alongside 54 as the other three "house
rules") — each a real, separate mechanism, out of proportion to the
one gate this round set out to extract and prove.
