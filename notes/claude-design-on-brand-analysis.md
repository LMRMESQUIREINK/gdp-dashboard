# Deep analysis: "I Made Claude Design On-Brand, Every Single Time"

Source: a pasted Substack article (Artificial Corner,
`artificialcorner.com/p/claude-design`), no accompanying instruction —
per this project's convention, the article itself is the instruction to
run the deep-analysis-and-ship loop. Unlike the earlier NotebookLM-
second-brain round from the same publication, this one carries no
explicit guest byline ("Over to [name]") — the first-person voice ("I
set this up for my own brand") reads as the publication's own author,
not a guest post, though that wasn't independently confirmed beyond the
text itself.

A paywalled piece, same structure as the NotebookLM round: the free
portion covers the real product's migration, how to build a "design
system," how to generate and pick a design variant, and the fact that
you can "turn the winner into a skill." The paid "Second Brain Starter
Kit"-style teaser list (the prompt that turns a favourite deck into a
skill, a portable brand-guide template, and scheduling designs to
generate automatically) is never shown — not analyzed, nothing here is
derived from it.

## What was measured and verified first

Checked `/notes/` and `CLAUDE.md` first: this exact article hasn't been
analyzed before (confirmed by grep — `CLAUDE.md`'s only prior "Claude
Design" mention is a passing aside in an unrelated Higgsfield-skill
round, not an analysis of this product). Genuinely new source.

Rather than trust the article's paraphrase, fetched both real Anthropic
Claude Help Center articles it effectively describes:

1. **"Move from standalone Claude Design to Claude"**
   (`support.claude.com/en/articles/17440474-...`) — confirms the move
   is real: "Claude Design is now built into Claude. You can start a
   design in any conversation, in Claude Code, or from the Artifacts
   page." The real article states "we closed claude.ai/design on
   December 14, 2026" — in the past tense, since the article is dated
   after that closure. **Today is December 23, 2026**, so by the time
   this round ran, that migration deadline has already passed — the
   pasted guide's own "the old site closes on December 14, 2026"
   framing reads as still-upcoming, a small dating mismatch rather than
   a factual error (the guide was presumably written before the close
   date). "Claude Design" is confirmed to be a menu on the Artifacts
   page ("Your library" on Free/Pro/Max/Ultra) with a "View design
   systems" option — the guide's exact click path ("Claude app →
   Artifacts → Claude Design → View design systems") is a reasonable
   paraphrase of this, not a verbatim quote from the real docs.
2. **"Set up your design system in Claude Design"**
   (`support.claude.com/en/articles/14604397-...`) — confirms the core
   mechanism: a design system "captures colors, typography,
   components, and layout patterns," built from "connected apps,
   uploaded files, Figma files, decks, logos, and fonts," with a real
   documented tip: "Include real examples, not just specs. A finished
   landing page or marketing site tells Claude more about your brand's
   feel than a color palette alone" — closely matching the guide's own
   "3 or 4 designs you like... Claude copies examples much better than
   it follows descriptions" point. Also confirms `/design` and
   `/design-sync` are real Claude Code commands (the latter needing
   Claude Code 2.1.329+), and that the feature is beta, on by default
   for Pro/Max/Ultra/Team, off-by-default for Enterprise until an owner
   enables it.

## The real gap: several specific claims aren't in either real article

Checked directly, not assumed either way — **none of the following
appear in either of the two real help articles read for this round**:

- The "never recolour or redraw [the logo]" instruction.
- "A few nearby shades Claude is allowed to use when the exact colour
  clashes with a photo or background."
- Attaching other companies' real logo files for client/partner
  mentions.
- Uploading a facing-camera photo so "Claude cuts you out of the
  background."
- The three specific plain-English example rules: "never use emoji,"
  "at most two text sizes," "keep the text away from the edges."
- The literal quoted template prompt ("Create a design system for
  [your brand]...").
- The term "brand book" for the design system's own summary page.

This is a real, checkable gap, stated plainly rather than resolved
either way: these could be genuine first-hand workflow behaviours a
real user discovered that the (fairly thin) official help docs simply
don't spell out — beta features frequently have UI nuance docs lag
behind — or they could be the author's own invented framing layered
over a real but less granular feature. No live claude.ai access exists
from this sandbox to settle it directly, the same standing restriction
as every other build here needing a live product session.

## Credited

The guide's three worked example rules ("never use emoji," "at most two
text sizes," "keep the text away from the edges") are a genuinely
sound, concrete anti-generic-design discipline — independently
convergent with this project's own `design-rules.md` and with the
`claude-artifacts` MCP server's own built-in design guidance (read
directly this round via its `guide` tool), which separately warns
against "emoji as section markers" and other generic-AI-design tells.
Two unrelated sources landing on the same concrete rules, arrived at
independently, is the same kind of convergent finding this project has
credited before.

## Checked `/builds/` first

`/builds/ten-k-website-grader/`'s colour pillar only flags known
default-framework blue hexes (Tailwind/Bootstrap/indigo) against no
particular brand — it has no concept of checking a rendered page
against a user's own *declared* custom palette, font pair, or named
rules. `/builds/design-taste-frontend/`'s don't-say-list grep checks
prose copy, not visual/structural compliance. `/builds/hallmark/`'s
eyebrow-heading detector (`/builds/eyebrow-heading-detector/`) checks
one specific visual tell, not brand-spec compliance generally. Nothing
in this project does this.

## Built

**`/builds/design-system-guard/`** — a real, dependency-free Python
module checking a rendered HTML/CSS artifact against a declared
`DesignSystem` spec: palette compliance (exact or within a declared
RGB tolerance, honouring the guide's own "nearby shades" idea), font
compliance (declared font-family names/stand-ins, generic fallbacks
always allowed), the no-emoji rule (real Unicode emoji-block scanning
on stripped visible text), a max-distinct-text-sizes rule, and a
logo-untouched proxy check (flags a `filter`/`mix-blend-mode` CSS rule
applied to the logo `<img>` — a real, checkable proxy for "never
recolour the logo," not a full image-diff).

22/22 tests pass, including a genuine discrimination pair: a compliant
fixture passes every check, and a deliberately off-brand fixture built
from the identical brand spec (an undeclared blue/magenta, `Inter`
instead of the declared fonts, two planted emoji, six distinct text
sizes instead of four, a `grayscale`+`hue-rotate` filter on the logo)
fails every one of the five real checks — not a one-sided
demonstration. A near-shade test confirms the tolerance mechanism
works, not just exact colour matching. No bug found in this build's
own first draft, stated plainly rather than manufactured.

## Deliberately not built

- A live Claude Design integration — no claude.ai session access from
  this sandbox.
- A real image-diff-based logo-recolouring check — the shipped check is
  a CSS-rule proxy only, stated as its limit in the build's own README.
- `min_edge_margin_px` is declared on the `DesignSystem` dataclass for
  completeness but has no implemented check — a real "text stays away
  from the edges" rule needs actual rendered layout positions, which
  this dependency-free module can't get without a browser; left unbuilt
  rather than shipped as a weak guess.
- Client/partner-logo handling and selfie background-removal checks —
  neither is confirmed against the real official docs, and neither has
  an obvious static-HTML-checkable mechanism even if it were.

## Addendum 1: wired into `sales-page-engine`, found four real bugs

Per direct request the same day. `.claude/skills/sales-page-engine/
SKILL.md`'s self-check now runs `design-system-guard` against the
brand's registered `DesignSystem` (a new `brand_registry.py`, hand-
transcribed from `design-rules.md`'s four real locked brands) before
shipping a page.

Proving this against this project's own four real, already-shipped
sales pages — not synthetic fixtures alone — found four real bugs in
`design_system_guard.py` itself, each confirmed by reading the actual
flagged line first: a shadow's `rgba(0,0,0,0.4)` read as a solid
off-brand black; a font-family fallback (`Georgia`) read as a second,
undeclared font; a CSS custom-property reference
(`var(--font-display)`) read as a literal, undeclared font name; and a
CSS ID selector (`form#add-contact-form`) read `#add` as the hex
colour `#aadddd`. All four fixed — see `/builds/design-system-guard/
README.md` for the full account.

After those fixes, three brands' real pages still showed genuine,
legitimate colours `design-rules.md` had never documented. Rather than
loosen the checker or leave the documentation silently incomplete,
`design-rules.md` was updated in place (dated 2026-12-23) to record
these real, already-shipped shades, and a new permanent regression
test (`test_brand_registry.py`) now proves all four of this project's
own real brands' real sales pages read fully compliant against their
own locked design. 31/31 tests pass across the whole build.

## Addendum 2: extended to `launch-pad`, narrowly

Per direct request. Checked `launch-pad`'s own real history first —
every real output that stage has ever produced (`builds/*/launch/
ad-copy.md`, `builds/launch-kit-writer/recovery-desk-launch-kit.md`)
is plain Markdown ad copy, never a rendered HTML/CSS page, and
`design-system-guard`'s five checks all need CSS/HTML or an
established text rule (no-emoji) that neither `design-rules.md` nor
either skill states. Wired in anyway, narrowly, at the one place
`launch-pad`'s own SKILL.md already names this applies — "If real
visual ad creative (not just copy) is wanted," built locally as a
rendered page rather than handed to Canva — with the no-op case for
plain ad copy stated plainly in the skill file itself, not silently
wired in everywhere. No new code or test needed; this reuses the exact
`audit()`/`get_brand()` call `sales-page-engine` already uses.
