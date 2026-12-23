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

_HEX_PATTERN = re.compile(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b")
_RGB_PATTERN = re.compile(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})")
_FONT_FAMILY_PATTERN = re.compile(r"font-family\s*:\s*([^;{}]+)", re.IGNORECASE)
_FONT_SIZE_PATTERN = re.compile(r"font-size\s*:\s*([0-9.]+(?:px|rem|em|pt|%))", re.IGNORECASE)
_FILTER_PATTERN = re.compile(r"filter\s*:\s*([^;{}]+)", re.IGNORECASE)
_MIX_BLEND_PATTERN = re.compile(r"mix-blend-mode\s*:\s*([a-z-]+)", re.IGNORECASE)
_TAG_PATTERN = re.compile(r"<[^>]+>")


def _hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    h = hex_str.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    elif len(h) == 4:
        h = "".join(c * 2 for c in h[:3])  # drop short-form alpha
    elif len(h) == 8:
        h = h[:6]  # drop alpha channel
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _color_distance(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def extract_colors(css_text: str) -> list[tuple[int, int, int]]:
    """Every distinct literal colour found in the CSS, as RGB tuples."""
    colors: list[tuple[int, int, int]] = []
    for m in _HEX_PATTERN.finditer(css_text):
        colors.append(_hex_to_rgb(m.group(0)))
    for m in _RGB_PATTERN.finditer(css_text):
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


def extract_font_families(css_text: str) -> list[str]:
    """Every distinct declared font-family name, generic fallback keywords dropped."""
    names: list[str] = []
    for m in _FONT_FAMILY_PATTERN.finditer(css_text):
        for raw in m.group(1).split(","):
            name = raw.strip().strip("'\"").lower()
            if name and name not in _GENERIC_FONT_KEYWORDS:
                names.append(name)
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
