"""
Design-system compliance checker.

Built from reading a pasted Artificial Corner guide, "I Made Claude
Design On-Brand, Every Single Time" (artificialcorner.com/p/claude-design),
and from checking the real Anthropic product it describes directly
against its own help-center docs (support.claude.com) rather than
trusting the guide's paraphrase.

What's real and confirmed (fetched live, not assumed): the standalone
claude.ai/design site really did close on December 14, 2026, folding
into Claude's own Artifacts page under a "Claude Design" menu with a
"View design systems" option -- the guide's click path is a reasonable
paraphrase of that, not a word-for-word quote. The real, current help
docs confirm a design system "captures colors, typography, components,
and layout patterns" and can be built from uploaded logos/fonts/decks,
with a documented tip to "include real examples, not just specs" --
that much matches the guide closely.

What's NOT confirmed against the primary docs (checked directly, not
assumed either way): the specific "never recolour the logo," "a few
nearby shades for when the exact colour clashes," client/partner logo
handling, selfie background-removal, the exact plain-English example
rules ("never use emoji", "at most two text sizes", "keep text away
from the edges"), the literal template prompt text, and the "brand
book" terminology. None of these appear in the two real help articles
read for this round. They may be real first-hand workflow behaviour
the thin official docs simply don't spell out -- or they may not be --
reported here as unconfirmed, not disputed.

This module doesn't reimplement Claude Design itself (no live claude.ai
access from this sandbox, the same standing restriction as every other
build here needing a live product). It builds the one piece that's
genuinely missing from this project's own portfolio: a mechanical
checker that a generated design artifact (an HTML/CSS page, which is
what Claude Design's own slides/pages ultimately render as) actually
obeys a DECLARED brand spec -- the exact palette (with a stated
tolerance for "nearby shades," reusing the guide's own named idea), a
font pair (with an allowed named stand-in), and the guide's own three
worked example rules (no emoji, a maximum count of distinct text
sizes, and that a page's own logo image is never recoloured via CSS
filters) -- not a generic AI-tell rubric like `/builds/ten-k-website-
grader/`'s colour pillar (which only flags default-framework blues
against no particular brand at all).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class DesignSystem:
    """A declared brand spec: the thing a design is checked against."""

    palette: tuple[str, ...]              # hex strings, e.g. ("#0B2545", "#1C3F6E")
    shade_tolerance: float = 40.0         # max RGB distance to count as an allowed "nearby shade"
    fonts: tuple[str, ...] = ()           # declared font-family names/stand-ins (case-insensitive)
    no_emoji: bool = False
    max_text_sizes: int | None = None     # max distinct font-size literals allowed
    min_edge_margin_px: int | None = None # min margin/padding expected on the outermost container
    logo_src_hint: str | None = None      # a substring identifying the logo <img src="...">


@dataclass(frozen=True)
class Finding:
    check: str
    passed: bool
    detail: str


_GENERIC_FONT_KEYWORDS = {
    "sans-serif", "serif", "monospace", "system-ui", "ui-sans-serif",
    "ui-serif", "ui-monospace", "cursive", "fantasy", "inherit", "initial",
}

# Emoji blocks worth checking in practice -- not exhaustive of every
# Unicode emoji codepoint, but covers the blocks a generated design is
# actually likely to use for a decorative icon or section marker.
_EMOJI_PATTERN = re.compile(
    "["
    "\U0001F300-\U0001F5FF"
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA70-\U0001FAFF"
    "\U00002600-\U000026FF"
    "\U00002700-\U000027BF"
    "]"
)

# The trailing negative lookahead, not a plain \b, matters: a CSS ID
# selector like `form#add-contact-form` is hex-digit-shaped for its
# first few characters ("add") and a bare \b still ends right before
# the hyphen -- so a word-boundary-only pattern misreads a real
# selector as the colour #aadddd. Requiring the next character be
# neither a hex digit nor a hyphen rejects that continuation while
# still matching a real colour literal, which is always terminated by
# whitespace or CSS punctuation (; , ) }), never a hyphen.
_HEX_PATTERN = re.compile(
    r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})(?![0-9a-fA-F-])"
)
_RGB_PATTERN = re.compile(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*(?:,\s*([0-9.]+))?\s*\)")
_CUSTOM_PROP_DEF_PATTERN = re.compile(r"(--[a-zA-Z0-9_-]+)\s*:\s*([^;{}]+);")
_FONT_FAMILY_PATTERN = re.compile(r"font-family\s*:\s*([^;{}]+)", re.IGNORECASE)
_FONT_SIZE_PATTERN = re.compile(r"font-size\s*:\s*([0-9.]+(?:px|rem|em|pt|%))", re.IGNORECASE)
_FILTER_PATTERN = re.compile(r"filter\s*:\s*([^;{}]+)", re.IGNORECASE)
_MIX_BLEND_PATTERN = re.compile(r"mix-blend-mode\s*:\s*([a-z-]+)", re.IGNORECASE)
_TAG_PATTERN = re.compile(r"<[^>]+>")


_LOW_ALPHA_THRESHOLD = 0.9  # a colour this translucent or more is almost always a
                             # shadow/overlay effect, not a deliberate brand choice --
                             # design-rules.md's own shared "Shadows & depth" rule
                             # calls for "layered, low-opacity shadows" on every brand


def _hex_to_rgb(hex_str: str) -> tuple[int, int, int] | None:
    """Returns None for a near-transparent 4/8-digit hex -- see _LOW_ALPHA_THRESHOLD."""
    h = hex_str.lstrip("#")
    if len(h) == 4:
        alpha = int(h[3] * 2, 16) / 255.0
        if alpha < _LOW_ALPHA_THRESHOLD:
            return None
        h = "".join(c * 2 for c in h[:3])
    elif len(h) == 8:
        alpha = int(h[6:8], 16) / 255.0
        if alpha < _LOW_ALPHA_THRESHOLD:
            return None
        h = h[:6]
    elif len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _color_distance(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def extract_colors(css_text: str) -> list[tuple[int, int, int]]:
    """Every distinct *solid* (non-translucent) literal colour found in the CSS.

    A near-transparent rgba()/8-digit-hex colour is skipped on purpose --
    those are almost always a shadow or overlay effect (design-rules.md's
    own shared "layered, low-opacity shadows" rule applies to every
    brand regardless of its own palette), not a deliberate brand colour
    choice, and checking one against the palette produced a real false
    positive the first time this module was run against a shipped page
    (a `box-shadow: ... rgba(0,0,0,0.4)` read as a solid-black
    off-brand colour).
    """
    colors: list[tuple[int, int, int]] = []
    for m in _HEX_PATTERN.finditer(css_text):
        rgb = _hex_to_rgb(m.group(0))
        if rgb is not None:
            colors.append(rgb)
    for m in _RGB_PATTERN.finditer(css_text):
        alpha_str = m.group(4)
        if alpha_str is not None and float(alpha_str) < _LOW_ALPHA_THRESHOLD:
            continue
        r, g, b = (int(m.group(i)) for i in (1, 2, 3))
        colors.append((r, g, b))
    # de-dupe while preserving order
    seen: set[tuple[int, int, int]] = set()
    unique: list[tuple[int, int, int]] = []
    for c in colors:
        if c not in seen:
            seen.add(c)
            unique.append(c)
    return unique


def _custom_properties(css_text: str) -> dict[str, str]:
    """Every `--name: value;` declaration, last one wins (later rules override)."""
    props: dict[str, str] = {}
    for m in _CUSTOM_PROP_DEF_PATTERN.finditer(css_text):
        props[m.group(1).strip()] = m.group(2).strip()
    return props


def _resolve_primary_font(value: str, custom_props: dict[str, str], depth: int = 0) -> str | None:
    """The one font name a font-family declaration actually asks for first.

    Only the first comma-separated entry is checked -- everything after
    it is a fallback chain (system fonts, generic keywords), which is
    normal CSS and never itself a second brand decision. A `var(--x)`
    reference is resolved against this same stylesheet's own `:root`-
    style custom-property definitions before taking its first token;
    an unresolvable reference returns None (skipped, never flagged --
    safer to miss a check than to flag the literal string "var(--x)"
    as an undeclared font name, which is not a font name at all).
    """
    if depth > 5:  # guard against a circular var() reference
        return None
    first = value.split(",")[0].strip()
    var_match = re.match(r"var\(\s*(--[a-zA-Z0-9_-]+)\s*(?:,\s*(.+))?\)", first, re.IGNORECASE)
    if var_match:
        prop_name, inline_fallback = var_match.group(1), var_match.group(2)
        resolved = custom_props.get(prop_name)
        if resolved is not None:
            return _resolve_primary_font(resolved, custom_props, depth + 1)
        if inline_fallback is not None:
            return _resolve_primary_font(inline_fallback, custom_props, depth + 1)
        return None
    name = first.strip("'\"").lower()
    if not name or name in _GENERIC_FONT_KEYWORDS:
        return None
    return name


def extract_font_families(css_text: str) -> list[str]:
    """The primary declared font name from every `font-family` rule.

    Resolves `var(--x)` custom-property references and only checks the
    first entry in each comma-separated fallback chain -- see
    `_resolve_primary_font`'s own docstring for why.
    """
    custom_props = _custom_properties(css_text)
    names: list[str] = []
    for m in _FONT_FAMILY_PATTERN.finditer(css_text):
        resolved = _resolve_primary_font(m.group(1), custom_props)
        if resolved:
            names.append(resolved)
    seen: set[str] = set()
    unique: list[str] = []
    for n in names:
        if n not in seen:
            seen.add(n)
            unique.append(n)
    return unique


def extract_font_sizes(css_text: str) -> list[str]:
    """Every distinct literal font-size value used."""
    sizes = [m.group(1) for m in _FONT_SIZE_PATTERN.finditer(css_text)]
    seen: set[str] = set()
    unique: list[str] = []
    for s in sizes:
        if s not in seen:
            seen.add(s)
            unique.append(s)
    return unique


def check_palette_compliance(css_text: str, system: DesignSystem) -> Finding:
    """Every colour literal used must be exact or within tolerance of a declared palette colour."""
    palette_rgb = [_hex_to_rgb(c) for c in system.palette]
    used = extract_colors(css_text)
    offenders: list[str] = []
    for c in used:
        best = min((_color_distance(c, p) for p in palette_rgb), default=float("inf"))
        if best > system.shade_tolerance:
            offenders.append(f"#{c[0]:02x}{c[1]:02x}{c[2]:02x} (nearest palette distance {best:.1f}, tolerance {system.shade_tolerance})")
    if offenders:
        return Finding(
            "palette_compliance", False,
            f"{len(offenders)} colour(s) outside the declared palette + tolerance: " + "; ".join(offenders),
        )
    return Finding("palette_compliance", True, f"all {len(used)} colour(s) used are within the declared palette/tolerance")


def check_font_compliance(css_text: str, system: DesignSystem) -> Finding:
    """Every font-family used must match a declared font/stand-in (case-insensitive substring match)."""
    declared = [f.lower() for f in system.fonts]
    used = extract_font_families(css_text)
    offenders = [name for name in used if not any(d in name or name in d for d in declared)]
    if offenders:
        return Finding(
            "font_compliance", False,
            f"{len(offenders)} undeclared font-family value(s): {', '.join(offenders)}",
        )
    return Finding("font_compliance", True, f"all {len(used)} font-family value(s) match the declared fonts")


def check_emoji_rule(html_text: str, system: DesignSystem) -> Finding:
    if not system.no_emoji:
        return Finding("emoji_rule", True, "no-emoji rule not declared; skipped")
    visible_text = _TAG_PATTERN.sub(" ", html_text)
    hits = _EMOJI_PATTERN.findall(visible_text)
    if hits:
        return Finding("emoji_rule", False, f"{len(hits)} emoji character(s) found in visible text: {', '.join(hits[:10])}")
    return Finding("emoji_rule", True, "no emoji found in visible text")


def check_max_text_sizes(css_text: str, system: DesignSystem) -> Finding:
    if system.max_text_sizes is None:
        return Finding("max_text_sizes", True, "max-text-sizes rule not declared; skipped")
    sizes = extract_font_sizes(css_text)
    if len(sizes) > system.max_text_sizes:
        return Finding(
            "max_text_sizes", False,
            f"{len(sizes)} distinct font-size value(s) used (max {system.max_text_sizes} declared): {', '.join(sizes)}",
        )
    return Finding("max_text_sizes", True, f"{len(sizes)} distinct font-size value(s) used, within the declared max of {system.max_text_sizes}")


def check_logo_untouched(html_text: str, css_text: str, system: DesignSystem) -> Finding:
    """The declared logo image must carry no recolouring CSS (filter/mix-blend-mode).

    A real, checkable proxy for the guide's own stated rule, "never
    recolour or redraw [the logo]" -- this can't see whether the logo
    file itself was redrawn, only whether the rendered page applies a
    colour-altering CSS effect to it. Stated as a proxy, not a full check.
    """
    if not system.logo_src_hint:
        return Finding("logo_untouched", True, "no logo hint declared; skipped")
    img_pattern = re.compile(
        r'<img\b[^>]*\bsrc="[^"]*' + re.escape(system.logo_src_hint) + r'[^"]*"[^>]*>',
        re.IGNORECASE,
    )
    img_matches = img_pattern.findall(html_text)
    if not img_matches:
        return Finding("logo_untouched", True, f"no <img> referencing '{system.logo_src_hint}' found; nothing to check")

    offenders: list[str] = []
    for img_tag in img_matches:
        class_match = re.search(r'class="([^"]*)"', img_tag)
        id_match = re.search(r'id="([^"]*)"', img_tag)
        style_match = re.search(r'style="([^"]*)"', img_tag)
        inline_style = style_match.group(1) if style_match else ""
        if _FILTER_PATTERN.search(inline_style) or _MIX_BLEND_PATTERN.search(inline_style):
            offenders.append(f"inline style on logo <img>: {inline_style}")
        for selector_text in filter(None, [class_match.group(1) if class_match else None,
                                            id_match.group(1) if id_match else None]):
            for selector in selector_text.split():
                rule_pattern = re.compile(
                    r"[.#]" + re.escape(selector) + r"\s*\{([^}]*)\}", re.IGNORECASE
                )
                for rule_body in rule_pattern.findall(css_text):
                    if _FILTER_PATTERN.search(rule_body) or _MIX_BLEND_PATTERN.search(rule_body):
                        offenders.append(f"CSS rule for .{selector}/#{selector} recolours the logo: {rule_body.strip()}")
    if offenders:
        return Finding("logo_untouched", False, "; ".join(offenders))
    return Finding("logo_untouched", True, "logo <img> carries no recolouring filter/mix-blend-mode")


def audit(html_text: str, css_text: str, system: DesignSystem) -> list[Finding]:
    """Run every applicable check and return the full finding list."""
    return [
        check_palette_compliance(css_text, system),
        check_font_compliance(css_text, system),
        check_emoji_rule(html_text, system),
        check_max_text_sizes(css_text, system),
        check_logo_untouched(html_text, css_text, system),
    ]


def overall_pass(findings: list[Finding]) -> bool:
    return all(f.passed for f in findings)
