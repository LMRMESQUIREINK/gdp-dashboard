"""
Hand-maintained registry of this project's own real locked brands,
transcribed directly from `design-rules.md` (not auto-parsed from its
prose) -- same "a human writes the map, drift is a signal, never
infer it" discipline as `/builds/surface-coverage-guard/`'s own
coverage map.

Only `palette_compliance` and `font_compliance` are wired from this
registry into `sales-page-engine`'s self-check, because those are the
only two `DesignSystem` rules with a real basis in `design-rules.md`
itself ("palette, fonts... come from design-rules.md's locked values,
not invented fresh per page"). `shade_tolerance` is set low (a few RGB
units, for trivial rounding) rather than the demo module's wide
default -- `design-rules.md`'s own convention is explicit named
variants per role (brand/bright/muted/background/surface/elevated/
text), not a fuzzy "a few nearby shades" substitution rule. That
fuzzier idea came from the pasted Claude Design guide this round
analyzed, and this round's own research found it unconfirmed against
Anthropic's real help-center docs -- so it isn't assumed true of this
project's own brands either.

`no_emoji` is NOT set here. `design-rules.md` and `sales-page-engine`'s
own SKILL.md were both grepped before this wiring and neither states an
emoji rule anywhere -- the "avoid emoji as section markers" idea is
credited in this round's own analysis note as convergent with the
`claude-artifacts` MCP guide's built-in design advice, but promoting it
into an enforced check here would be inventing a brand rule this
project never actually locked, which is exactly what `sales-page-
engine`'s own "never invent a guarantee... Stage 4's offer didn't
actually specify" discipline warns against doing elsewhere. Add it
here (and to `design-rules.md`'s own shared tells list) only if the
project decides to adopt it as a real rule, not as a side effect of
wiring a checker in.

Update this file by hand whenever a brand's locked palette/fonts in
`design-rules.md` change -- an out-of-date entry here is a real,
checkable drift, not a cosmetic staleness.
"""

from __future__ import annotations

from design_system_guard import DesignSystem

_TOLERANCE = 6.0  # trivial rounding only -- this project's locked hexes are exact, not fuzzy

BRANDS: dict[str, DesignSystem] = {
    "solo-claude-bot-business": DesignSystem(
        palette=(
            "#1C7C74", "#2EA89C", "#134D48",   # brand, bright, muted
            "#0B1412", "#121C1A", "#1A2826",   # background, surface, elevated
            "#E9F2F0", "#93A8A4",              # text primary, secondary
            "#D9A441",                          # functional accent (pipeline-stage warning)
            "#04120F",                          # button text on brand-colour background
            "#E2534C",                          # form error/validation state
        ),
        shade_tolerance=_TOLERANCE,
        fonts=("IBM Plex Sans", "Source Sans 3", "JetBrains Mono"),
    ),
    "the-pass-line": DesignSystem(
        palette=(
            "#0A0A0A", "#141414", "#1C1C1C",   # background, card, elevated
            "#C9A84C", "#F0C040", "#8B7333",   # gold, bright, muted
            "#E8E8E8", "#A0A0A0",              # text primary, secondary
            "#22c55e", "#ef4444",              # status green, status red
        ),
        shade_tolerance=_TOLERANCE,
        fonts=("Cinzel Decorative", "Cormorant Garamond", "IBM Plex Mono"),
    ),
    "creator-empire-ai": DesignSystem(
        palette=(
            "#FF4D3D", "#FF8A5B", "#A8392D",   # brand, bright, muted
            "#110B14", "#1B1420", "#241A2B",   # background, surface, elevated
            "#F2EDEE", "#A79AA0",              # text primary, secondary
            "#3FE0D0",                          # functional accent (beat-drop moments)
            "#342A3A",                          # rule/divider colour
            "#1B0806",                          # button text on ember-accent background
            "#0C0810",                          # sunken/"engrave" elevated-surface variant
        ),
        shade_tolerance=_TOLERANCE,
        fonts=("Sora", "Manrope", "JetBrains Mono"),
    ),
    "recovery-desk": DesignSystem(
        palette=(
            "#3E7C5C",                          # brand
            "#101210", "#1B1E1B",              # background, surface
            "#F0F0EC", "#9A9A94",              # text primary, secondary
            "#D98B3E", "#C24B3F",              # status amber, status red (product UI only --
                                                 # design-rules.md states these never appear on
                                                 # the marketing/sales page, but they're still
                                                 # part of the brand's locked set, not an
                                                 # off-brand colour if they did)
            "#4E9871",                          # bright/highlight variant of the brand green
            "#2A2E2A",                          # card border colour
            "#5A5D58",                          # dimmer tertiary text (footer/disclaimer)
        ),
        shade_tolerance=_TOLERANCE,
        fonts=("Space Grotesk", "Inter"),
    ),
}


def get_brand(name: str) -> DesignSystem:
    """Look up a locked brand by its design-rules.md slug.

    Raises KeyError with the full list of known brands on a typo,
    rather than silently returning None -- the same "fail loud on an
    unknown name" discipline test_surface_coverage.py's own
    RuntimeError message uses in trading-jarvis.
    """
    try:
        return BRANDS[name]
    except KeyError:
        known = ", ".join(sorted(BRANDS))
        raise KeyError(f"Unknown brand '{name}'. Known brands: {known}") from None
