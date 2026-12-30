"""Independent reimplementation of Hallmark's gate 54 ("the eyebrow").

Hallmark (github.com/NutLope/hallmark, MIT, by Together AI) is a Claude
Code/Codex/Cursor/OpenCode design skill whose mechanical linter,
`skills/hallmark/scripts/sloplint.mjs`, enforces a "Floor" of rules no
build may waive. Gate 54 is one of only four gates the skill's own
`gates.md` names as a deliberate "house rule... stricter than the
field": never an eyebrow line (a short label that only restates the
heading right after it, styled or worded to announce a section) above
a heading.

This project already states the same rule in plain English
(`design-rules.md`'s shared "Generic-AI tells to avoid" list: "Tracked-
out ALL-CAPS eyebrow text above headings") but has no mechanical check
for it anywhere in `/builds/` or `.claude/skills/` — confirmed by grep
before writing this. Hallmark's real version is a genuinely harder
problem than that one-line rule suggests: it has to tell an eyebrow
("Features" before "What it does", a styled "01 · The tour" before a
heading) apart from a real label carrying new information (a
figcaption, a table header, a dateline, a destination link, a live
counter) that happens to sit in the identical spot.

This sandbox's auto-mode classifier denies running the cloned repo's
own code directly (the same restriction already hit for
`morluto/rea`, `vercel-labs/zerolang` and `p10node/scene` in this
project), so this is read from the real `sloplint.mjs` source and
rebuilt independently, not executed from or copied out of it. It is
deliberately scoped down from the real implementation in one place,
stated here rather than silently assumed away: the real gate resolves
Tailwind utility classes and a full CSS cascade (specificity,
inheritance, `clamp()` second/third arguments); this port is a "CSS
lite" resolver — flat class-selector declarations plus a `:root`
custom-property map, last-declaration-wins, no specificity and no
pseudo-class/element awareness beyond ignoring them. Every other piece
of gate 54's real discriminating logic (skip tags, ancestor skip,
blocky-inner skip, `href`/`for`/`aria-live` exemptions, the
numeric-standalone and digit-count exemptions, the ordered-list rule,
the signal-counting heuristic, the class-name and announce-phrase
vocabularies) is ported directly from the real regex and control flow.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# --- Vocabulary, ported directly from sloplint.mjs's own regex -------------

EYEBROW_CONTAINER = re.compile(
    r"^(div|header|footer|section|article|aside|hgroup|li|main|figure|a|body|blockquote)$"
)
EYEBROW_SKIP_TAGS = re.compile(
    r"^(figcaption|label|legend|caption|th|dt|summary|option|code|kbd|button|select|nav|time)$"
)
EYEBROW_ANCESTOR_SKIP = re.compile(
    r"^(form|fieldset|table|thead|tbody|nav|menu|dl|select|figcaption|label|button)$"
)
EYEBROW_BLOCKY = re.compile(
    r"<(p|ul|ol|hr|h[1-6]|img|table|figure|section|article|blockquote|form|dl)\b", re.I
)
EYEBROW_CLASS = re.compile(
    r"\b(eyebrow|kicker|overline|superhead|suphead|rubric|strap(line)?|pre-?(title|head(ing)?)"
    r"|section-?label|num-?label|chapter|ordinal|topic|category|dept)\b"
    r"|__(num|label|tag|kicker|chip|badge|meta|index|caps|micro)\b"
    r"|\b(tag|chip|badge|meta|caps|micro|label|index)\b",
    re.I,
)
EYEBROW_ANNOUNCE = re.compile(
    r"^(features?|benefits?|introducing|new|how it works?|the (process|tour)"
    r"|our (process|story|work|team|approach|values?)|why (us|choose|we)|pricing|plans?"
    r"|faq|questions?|testimonials?|reviews?|trusted by|as seen in|what we do|about( us)?"
    r"|services?|solutions?|use cases?|get started|contact|team|work|projects?|gallery|blog"
    r"|news|resources?|examples?|overview)$",
    re.I,
)

_HEADING_BEARING_CLASS = re.compile(r"__(title|display|head(line)?|h\d)\b|hero__", re.I)
_LEADING_NUMBER = re.compile(r"^\s*(?:no\.?\s*)?\d{1,3}(?:\s*[\u00b7./\u2014\u2013-]\s*|\s+|$)", re.I)
_STANDALONE_NUMBER = re.compile(r"^[\d.,]+\s*(?:[%\u00b0+]|[a-z]{1,3})$", re.I)
_FILENAME_LIKE = re.compile(r"[\w/-]+\.[a-z]{1,4}$", re.I)


# --- Tag tokenizer -----------------------------------------------------------


@dataclass
class Tag:
    name: str
    open: str       # raw text of the opening tag, e.g. '<p class="x">'
    pos: int         # start offset of '<'
    end: int         # offset just past the matching '>'
    close: bool
    self_closing: bool
    line: int


_TAG_RE = re.compile(r"<(/?)([a-zA-Z][\w-]*)((?:[^>\"']|\"[^\"]*\"|'[^']*')*?)(/?)>")


def _mask_raw_text(src: str) -> str:
    """Blank out <style>/<script> inner text so the tag tokenizer can't
    misfire on CSS/JS content, while keeping every offset and newline
    stable for later line-number lookups."""
    out = list(src)
    for m in re.finditer(r"<(style|script)\b[^>]*>(.*?)</\1\s*>", src, re.I | re.S):
        start, end = m.span(2)
        for i in range(start, end):
            if out[i] != "\n":
                out[i] = " "
    return "".join(out)


_VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}


def tokenize(src: str) -> list[Tag]:
    masked = _mask_raw_text(src)
    tags: list[Tag] = []
    line = 1
    last = 0
    for m in _TAG_RE.finditer(masked):
        line += masked.count("\n", last, m.start())
        last = m.start()
        is_close = m.group(1) == "/"
        name = m.group(2).lower()
        self_closing = bool(m.group(4)) or (not is_close and name in _VOID_TAGS)
        tags.append(
            Tag(
                name=name,
                open=src[m.start():m.end()],
                pos=m.start(),
                end=m.end(),
                close=is_close,
                self_closing=self_closing,
                line=line,
            )
        )
    return tags


def line_of(src: str, pos: int) -> int:
    return src.count("\n", 0, pos) + 1


def get_attr(open_tag: str, name: str) -> str | None:
    m = re.search(
        rf"(?:^|\s){re.escape(name)}\s*=\s*(\"([^\"]*)\"|'([^']*)'|([^\s>/]+))",
        open_tag,
        re.I,
    )
    if not m:
        return None
    return next((g for g in (m.group(2), m.group(3), m.group(4)) if g is not None), "")


def plain_text(html: str) -> str:
    text = re.sub(r"<[^>]*>", " ", html)
    text = re.sub(r"&middot;|&#0?183;|&#x0?b7;", "\u00b7", text, flags=re.I)
    text = re.sub(r"&bull;|&#8226;|&#x2022;", "\u2022", text, flags=re.I)
    text = re.sub(r"&mdash;|&#8212;|&#x2014;", "\u2014", text, flags=re.I)
    text = re.sub(r"&ndash;|&#8211;|&#x2013;", "\u2013", text, flags=re.I)
    text = re.sub(r"&nbsp;|&#160;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    text = re.sub(r"&#\d+;|&[a-z]+;", " ", text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip()


@dataclass
class Child:
    name: str
    open: str
    html: str
    idx: int


def direct_children(tags: list[Tag], idx: int) -> list[Child]:
    open_tag = tags[idx]
    if open_tag.close or open_tag.self_closing:
        return []
    children: list[Child] = []
    depth = 1
    child_start = -1
    child_open: Tag | None = None
    child_idx = -1
    i = idx + 1
    while i < len(tags):
        t = tags[i]
        if t.close:
            depth -= 1
            if depth == 0:
                break
            if depth == 1 and child_open is not None:
                children.append(Child(child_open.name, child_open.open, _slice(tags, child_start, t.end), child_idx))
                child_open = None
            i += 1
            continue
        if depth == 1:
            if t.self_closing:
                children.append(Child(t.name, t.open, t.open, i))
            else:
                child_start = t.pos
                child_open = t
                child_idx = i
        if not t.self_closing:
            depth += 1
        i += 1
    return children


def _slice(tags: list[Tag], start: int, end: int) -> str:
    # html text is sliced from the shared source via a module-level ref set
    # by the caller; see Document below.
    return _ACTIVE_SRC[0][start:end]


_ACTIVE_SRC: list[str] = [""]


def ancestor_map(tags: list[Tag]) -> dict[int, list[str]]:
    out: dict[int, list[str]] = {}
    stack: list[str] = []
    for i, t in enumerate(tags):
        if t.close:
            if stack:
                stack.pop()
            continue
        out[i] = list(stack)
        if not t.self_closing:
            stack.append(t.name)
    return out


# --- CSS-lite resolver -------------------------------------------------------


@dataclass
class CssEntry:
    tag: str | None
    classes: tuple[str, ...]
    decls: list[tuple[str, str]]


_SIMPLE_SELECTOR = re.compile(r"^([a-zA-Z][\w-]*)?((?:\.[\w-]+)+)$")


def parse_css(css_text: str) -> tuple[dict[str, str], list[CssEntry]]:
    """Returns (root custom-property tokens, simple class-selector entries).

    Deliberately simple: a global `([^{}]+)\\{([^{}]*)\\}` scan, which
    naturally skips one level of `@media (...) { ... }` wrapper (the
    wrapper's own opening brace can never find a matching close before
    hitting the nested rule's own brace, so the regex engine advances
    past it and matches the inner rule directly) but gives up on a
    selector shaped as anything other than an optional tag name
    followed by one or more `.class` parts — no combinators, no
    pseudo-classes, no attribute selectors, no specificity.
    """
    css_text = re.sub(r"/\*.*?\*/", " ", css_text, flags=re.S)
    tokens: dict[str, str] = {}
    entries: list[CssEntry] = []
    for sel_text, decl_text in re.findall(r"([^{}]+)\{([^{}]*)\}", css_text, re.S):
        decls = _parse_decls(decl_text)
        for raw_sel in sel_text.split(","):
            sel = raw_sel.strip()
            if sel == ":root":
                for prop, value in decls:
                    if prop.startswith("--"):
                        tokens[prop] = value
                continue
            m = _SIMPLE_SELECTOR.match(sel)
            if not m:
                continue
            tag = (m.group(1) or "").lower() or None
            classes = tuple(c for c in m.group(2).split(".") if c)
            if not classes and not tag:
                continue
            entries.append(CssEntry(tag=tag, classes=classes, decls=decls))
    return tokens, entries


def _parse_decls(decl_text: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for part in decl_text.split(";"):
        if ":" not in part:
            continue
        prop, _, value = part.partition(":")
        prop = prop.strip().lower()
        value = value.strip()
        if prop and value:
            out.append((prop, value))
    return out


_VAR_RE = re.compile(r"var\(\s*(--[\w-]+)\s*(?:,\s*([^()]*))?\)")


def resolve_vars(value: str, tokens: dict[str, str]) -> str:
    def sub(m: re.Match) -> str:
        name, fallback = m.group(1), m.group(2)
        return tokens.get(name, fallback if fallback is not None else m.group(0))

    prev = None
    out = value
    # Two passes is enough for the real fixtures (no var-of-var chains
    # deeper than one level have been observed), stated as a limit.
    for _ in range(2):
        if out == prev:
            break
        prev = out
        out = _VAR_RE.sub(sub, out)
    return out


def style_for(entries: list[CssEntry], class_attr: str | None, tag_name: str) -> list[tuple[str, str]]:
    have = set((class_attr or "").split())
    decls: list[tuple[str, str]] = []
    for e in entries:
        if e.tag and e.tag != tag_name:
            continue
        if not all(c in have for c in e.classes):
            continue
        decls.extend(e.decls)
    return decls


def decl_value(decls: list[tuple[str, str]], prop: str, tokens: dict[str, str]) -> str | None:
    value = None
    for p, v in decls:
        if p == prop:
            value = v
    return None if value is None else resolve_vars(value, tokens)


_PX_RE = re.compile(r"^(-?\d+(?:\.\d+)?)(px|rem|em)$")


def px_of(value: str) -> float | None:
    m = _PX_RE.match(value.strip())
    if not m:
        return None
    n = float(m.group(1))
    return n if m.group(2) == "px" else n * 16


def font_px_of(decls: list[tuple[str, str]], tokens: dict[str, str]) -> float | None:
    v = decl_value(decls, "font-size", tokens)
    if not v:
        return None
    clamped = re.match(r"clamp\(\s*([^,]+),", v)
    return px_of(clamped.group(1).strip() if clamped else v)


def tracking_em_of(decls: list[tuple[str, str]], tokens: dict[str, str], font_px: float | None) -> float | None:
    v = decl_value(decls, "letter-spacing", tokens)
    if not v:
        return None
    m = re.match(r"^(-?\d*\.?\d+)em$", v.strip())
    if m:
        return float(m.group(1))
    px = px_of(v)
    if px is None or not font_px:
        return None
    return px / font_px


def caps_ratio(s: str) -> float:
    letters = re.sub(r"[^A-Za-z]", "", s)
    if not letters:
        return 0.0
    return len(re.findall(r"[A-Z]", letters)) / len(letters)


# --- The gate itself ---------------------------------------------------------


@dataclass
class Finding:
    line: int
    text: str
    heading_tag: str


def eyebrow_heading_bearing(
    css_entries: list[CssEntry], tokens: dict[str, str], b_name: str, b_html: str, b_open: str, a_px: float | None
) -> bool:
    if re.match(r"^h[1-6]$", b_name):
        return True
    if re.search(r"<h[1-6][\s>]", b_html, re.I):
        return True
    cls = get_attr(b_open, "class") or ""
    if not _HEADING_BEARING_CLASS.search(cls):
        return False
    b_decls = style_for(css_entries, cls, b_name)
    b_px = font_px_of(b_decls, tokens)
    return b_px is not None and a_px is not None and b_px >= 1.5 * a_px


def eyebrow_hit(
    css_entries: list[CssEntry],
    tokens: dict[str, str],
    a: Child,
    b: Child,
    in_ordered_list: bool,
) -> dict | None:
    if EYEBROW_SKIP_TAGS.match(a.name):
        return None
    if re.search(r"(^|\s)for\s*=", a.open, re.I):
        return None
    if re.search(r'role\s*=\s*["\']status|aria-live|aria-current|aria-hidden\s*=\s*["\']true', a.open, re.I):
        return None

    inner = a.html[len(a.open):]
    if EYEBROW_BLOCKY.search(inner) or re.search(r"<br\b", inner, re.I):
        return None
    if re.search(r"<time\b[^>]*\sdatetime\s*=", a.html, re.I):
        return None
    if re.search(r"""<img\b[^>]*\salt\s*=\s*["'][^"']+""", a.html, re.I):
        return None

    own_href = get_attr(a.open, "href") if a.name == "a" else None
    if own_href is not None and not re.match(r"^#?$", own_href.strip()):
        return None
    inner_href = re.search(r"""<a\b[^>]*\shref\s*=\s*["']([^"']*)["']""", inner, re.I)
    if inner_href and not re.match(r"^#?$", inner_href.group(1).strip()):
        return None

    text = plain_text(a.html)
    if not text:
        return None
    words = [w for w in re.split(r"[\s\u00b7/|\u2014\u2013]+", text) if w]
    if len(words) > 7 or len(text) > 56:
        return None
    if _FILENAME_LIKE.search(text):
        return None

    if _STANDALONE_NUMBER.match(text):
        return None
    stripped = _LEADING_NUMBER.sub("", text, count=1).strip()
    if len(re.findall(r"\d", stripped)) >= 2:
        return None

    if in_ordered_list and stripped and not EYEBROW_ANNOUNCE.match(stripped):
        return None

    cls = get_attr(a.open, "class") or ""
    a_decls = style_for(css_entries, cls, a.name)

    pos = decl_value(a_decls, "position", tokens)
    if pos and re.search(r"absolute|fixed", pos):
        return None
    a_px = font_px_of(a_decls, tokens)
    if not eyebrow_heading_bearing(css_entries, tokens, b.name, b.html, b.open, a_px):
        return None

    if EYEBROW_CLASS.search(cls):
        return {"text": text}

    signals = 0
    tt = decl_value(a_decls, "text-transform", tokens)
    if (tt and "uppercase" in tt) or (caps_ratio(text) >= 0.6 and re.search(r"[A-Z]", text)):
        signals += 1
    tr = tracking_em_of(a_decls, tokens, a_px or 16)
    if tr is not None and tr >= 0.04:
        signals += 1
    if a_px is not None and a_px <= 15:
        signals += 1
    ff = decl_value(a_decls, "font-family", tokens)
    if ff and re.search(r"mono|--font-label", ff, re.I):
        signals += 1
    fv = decl_value(a_decls, "font-variant-caps", tokens)
    if fv and "small-caps" in fv:
        signals += 1
    if signals >= 2:
        return {"text": text}
    if EYEBROW_ANNOUNCE.match(stripped):
        return {"text": text}
    return None


def check54(src: str) -> list[Finding]:
    """Runs gate 54 against one HTML document's full source text."""
    _ACTIVE_SRC[0] = src
    tokens, css_entries = parse_css(_extract_style_text(src))
    tags = tokenize(src)
    anc = ancestor_map(tags)

    findings: list[Finding] = []
    for i, t in enumerate(tags):
        if t.close or t.self_closing or not EYEBROW_CONTAINER.match(t.name):
            continue
        ancestors = anc.get(i, [])
        if any(EYEBROW_ANCESTOR_SKIP.match(n) for n in ancestors):
            continue
        in_ol = "ol" in ancestors
        kids = direct_children(tags, i)
        for k in range(len(kids) - 1):
            a = kids[k]
            b = None
            for j in range(k + 1, min(len(kids), k + 3)):
                c = kids[j]
                if c.name == "hr" or re.search(r'aria-hidden\s*=\s*["\']true', c.open, re.I):
                    continue
                b = c
                break
            if b is None:
                continue
            hit = eyebrow_hit(css_entries, tokens, a, b, in_ol)
            if hit:
                findings.append(Finding(line=tags[a.idx].line, text=hit["text"], heading_tag=b.name))
                break
    return findings


def _extract_style_text(src: str) -> str:
    return "\n".join(m.group(1) for m in re.finditer(r"<style\b[^>]*>(.*?)</style\s*>", src, re.I | re.S))
