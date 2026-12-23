# design-system-guard

A real, dependency-free Python checker that a rendered design artifact
(HTML/CSS) actually obeys a **declared** brand spec — not a generic
AI-tell rubric. Built from a pasted Artificial Corner guide, "I Made
Claude Design On-Brand, Every Single Time," plus two of the real
Anthropic Claude Help Center articles it describes, fetched and read
directly rather than taken on the guide's word. Full write-up:
`/notes/claude-design-on-brand-analysis.md`.

## What was verified, and what wasn't

Fetched both real help-center pages this round names:

- **Confirmed**: the standalone `claude.ai/design` site really did
  close — on December 14, 2026, per the real article's own text ("we
  closed claude.ai/design on December 14, 2026"). Today is Dec 23,
  2026, so that date has already passed by the time this round ran —
  the guide's own "closes on" framing reads as upcoming but is already
  past tense. Claude Design is now a menu on Claude's own Artifacts
  page with a "View design systems" option, confirmed real and current.
  A design system is real and "captures colors, typography,
  components, and layout patterns," built from uploaded logos/fonts/
  decks/Figma files/connected apps, with a documented tip to "include
  real examples, not just specs" — closely matching the guide's own
  "3 or 4 designs you like" point.
- **Not confirmed** against either real help article (checked
  directly, not assumed either way): the "never recolour or redraw"
  logo instruction, the "a few nearby shades" colour-substitution idea,
  client/partner logo handling, selfie background removal, the guide's
  specific example rules ("never use emoji", "at most two text sizes",
  "keep text away from the edges"), the literal quoted template prompt,
  and "brand book" as a term. None of these appear in either real
  article read for this round. They may be real, first-hand workflow
  detail the (fairly thin) official docs just don't spell out — or they
  may not be — reported as unconfirmed, not disputed.
- The paywalled "turn the winner into a skill, run on a schedule" half
  of the guide was never seen (same treatment this project gave the
  earlier NotebookLM-second-brain round's own paywalled Starter Kit) —
  nothing here is derived from it.

## What this build does

Checked `/builds/` first: `ten-k-website-grader`'s colour pillar only
flags known default-framework blues (Tailwind/Bootstrap) against no
particular brand at all — it has no concept of a user's own declared
palette. Nothing in this project checks a rendered artifact against a
*custom*, declared design system. This build does exactly that, using
the guide's own three worked example rules as the concrete rule set to
implement (since those are the guide's own content, not reimported from
the unverified official docs):

```python
from design_system_guard import DesignSystem, audit, overall_pass

system = DesignSystem(
    palette=("#0B2545", "#1C3F6E", "#FFFFFF"),
    shade_tolerance=40.0,           # the guide's own "a few nearby shades" idea
    fonts=("Playfair Display", "Source Sans Pro"),
    no_emoji=True,
    max_text_sizes=4,
    logo_src_hint="logo.svg",
)
findings = audit(html_text, css_text, system)
overall_pass(findings)  # True/False
```

Five checks, each independently skippable if the corresponding rule
isn't declared:

| Check | What it does |
|---|---|
| `palette_compliance` | Every colour literal (hex or `rgb()`) used must be exact or within `shade_tolerance` RGB distance of a declared palette colour — honours the guide's own "near shade" idea rather than requiring an exact match. |
| `font_compliance` | Every `font-family` value used must match a declared font or stand-in (generic fallback keywords like `sans-serif` are always allowed). |
| `emoji_rule` | If `no_emoji` is set, scans visible text (tags stripped) for real emoji Unicode ranges. |
| `max_text_sizes` | Counts distinct literal `font-size` values against a declared maximum. |
| `logo_untouched` | A proxy for "never recolour the logo": flags a `filter`/`mix-blend-mode` CSS rule applied to the `<img>` the logo hint matches. Stated plainly as a proxy — it can't see whether the logo file itself was redrawn, only whether the rendered page applies a colour-altering CSS effect to it. |

## Tested

22/22 tests pass on the real run, including a genuine discrimination
pair: a compliant fixture (declared navy palette, declared font pair,
no emoji, 4 distinct text sizes, an untouched logo) passes every check,
and a deliberately off-brand fixture built from the same brand spec
(an undeclared blue/magenta, `Inter` instead of the declared fonts, two
planted emoji, 6 distinct text sizes, a `grayscale`+`hue-rotate` filter
on the logo) fails every single one of the five real checks — not a
one-sided demonstration. A near-shade test (a colour a few RGB units
off the declared navy) confirms the tolerance mechanism actually works,
not just exact-match. No bug found in this build's own first draft,
stated plainly rather than manufactured.

## Wired into `sales-page-engine`, and four real bugs found doing it

Done the same day this build shipped, per direct request. `.claude/
skills/sales-page-engine/SKILL.md`'s self-check gained a new step: run
`audit()` against the brand's registered `DesignSystem`
(`brand_registry.py`, a new hand-maintained module transcribing this
project's own four real locked brands directly from `design-rules.md`
— same "a human writes the map, drift is a signal" discipline as
`/builds/surface-coverage-guard/`'s coverage map) before shipping any
sales page for one of the four locked brands.

Proving this against this project's own four real, already-shipped
sales pages (`recovery-desk`, `prop-firm-dashboard` aka The Pass Line,
`creator-empire-ai`, `solo-claude-bot-business`) — not synthetic
fixtures alone — found **four real bugs in `design_system_guard.py`
itself** on the very first run, each confirmed by reading the actual
flagged line before trusting the tool's own output:

1. A `box-shadow: ... rgba(0,0,0,0.4)` read as a solid off-brand black.
   Fixed: a translucent colour (alpha below 0.9) is now skipped from
   palette checking — a shadow's tint isn't a brand colour choice,
   and `design-rules.md`'s own shared "layered, low-opacity shadows"
   rule applies regardless of brand hue.
2. `font-family: 'Cormorant Garamond', Georgia, serif;` read the
   fallback font `Georgia` as a second, undeclared font. Fixed: only
   the first, primary font in a comma-separated chain is checked now —
   everything after it is a normal fallback, never a second brand
   decision.
3. `font-family: var(--font-display);` read the literal string
   `"var(--font-display)"` as an undeclared font name. Fixed: a CSS
   custom-property reference is now resolved against the stylesheet's
   own `:root` definitions before checking.
4. `form#add-contact-form` — a plain CSS ID selector — read `#add` as
   the 3-digit hex colour `#aadddd`, since a bare `\b` word boundary
   still ends right before the hyphen. Fixed: a real colour literal
   must not be followed by another hex digit or a hyphen; a CSS
   selector almost always is.

After those four fixes, three of the four real pages still showed
genuine, legitimate colours `design-rules.md` had never documented (a
bright/highlight variant of Recovery Desk's green, a card border
colour, a dimmer footer-text tone; Creator Empire AI's rule/divider
colour, button text on its ember accent, and a sunken "engrave"
surface variant; Solo Claude Bot Business's button text and a form
error-state red) — not tool bugs this time. Rather than loosen the
checker's tolerance or leave `design-rules.md` silently incomplete,
`design-rules.md` was updated to record these as real, already-shipped
shades (dated 2026-12-23 in the file itself), `brand_registry.py` was
updated to match, and `test_brand_registry.py` now locks in the end
state: all four real brands' real sales pages read fully compliant
against their own documented brand, run as a permanent regression test
rather than a one-off check. 31/31 tests pass across the whole build.

## Extended to `launch-pad`, narrowly

Per direct request, the same day. Checked `launch-pad`'s own real
history first (`builds/*/launch/ad-copy.md`,
`builds/launch-kit-writer/recovery-desk-launch-kit.md`) — every real
output that stage has ever produced is plain Markdown ad copy, never a
rendered HTML/CSS page. `design_system_guard`'s five checks all need
CSS/HTML (palette, fonts, text-size count, a logo `<img>`) or don't
apply without an established text rule (no-emoji, which neither
`design-rules.md` nor either skill states as a rule) — so wiring it
into plain ad-copy text would be a no-op, not a real check.

`launch-pad`'s own SKILL.md already names the one case this genuinely
fits: "If real visual ad creative (not just copy) is wanted," built
locally as a rendered page rather than handed to Canva — the same
situation `sales-page-engine` already covers. The wiring was added
there, narrowly, with the no-op case stated plainly in the skill file
itself rather than silently wired in everywhere. No new code or test
was needed — this is the same `audit()`/`get_brand()` call
`sales-page-engine` already uses, not a second implementation.

## Deliberately not built

- A live Claude Design integration — no claude.ai account/session
  access from this sandbox, the same standing restriction as every
  other build here needing a live product.
- A real "cut the logo recolouring proxy to catch raster-level edits" —
  would need actual image-diffing (pixel comparison against a reference
  logo file), not CSS-rule inspection; this proxy only catches the
  rendered-page-level recolouring technique, stated as its limit.
- `min_edge_margin_px` is declared on `DesignSystem` but has no check
  implemented yet — a real "text stays away from the edges" rule needs
  either a live-rendered layout (actual computed positions, which this
  dependency-free module can't get without a browser) or a much
  stronger heuristic than a container padding guess; left unbuilt
  rather than shipped as a weak approximation.
- Client/partner-logo handling and selfie background-removal checks —
  neither is confirmed against the real official docs, and neither has
  a static-HTML-checkable mechanism to build against even if it were.
