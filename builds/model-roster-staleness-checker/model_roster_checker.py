"""
A standalone, dependency-free tool for checking whether a document naming
specific LLM model versions (a personal "model stack" writeup, a project's
own model-selection config, an onboarding doc) references a model that has
since been superseded by a newer version in the same vendor family --
operationalizing a principle stated in prose, with no mechanism given, by
"My Practical Guide to Choosing Between Closed and Open AI Models"
(vijayasekhardeepak.com): "Reevaluate your choices regularly... I prefer
evaluating models based on actual tasks instead of sticking with a model
simply because I have used it for a long time."

This is NOT a live staleness oracle. No single API aggregates every named
vendor's (Anthropic/OpenAI/xAI/Zhipu/Alibaba/DeepSeek/Google/MiniMax/
Moonshot) current model lineup, and this sandbox can't reach most of their
sites directly. The catalog of "latest known version per vendor family" is
explicit, caller-supplied, time-stamped data (same "the caller supplies
what it already knows, the module never guesses" discipline as this
project's other caller-fed checks) -- built here from real, independently
web-verified facts dated the day this tool was built, not invented.

Scope, stated plainly:
- Model-name extraction (`extract_mentions`) is a small, curated set of
  regexes for the specific naming conventions actually seen in the two
  real texts this tool is tested against. It is not a general LLM-name
  recognizer and will miss any vendor/naming convention not in its list.
- Comparing version numbers within a family (e.g. DeepSeek's V4 -> V4.1,
  GLM's 5.2 -> 5.3) is the whole mechanism. A same-version TIER retirement
  (e.g. DeepSeek retiring the V4-Pro variant in favor of V4.1-Flash, a
  real event confirmed while building this) is a different kind of
  staleness this tool does not check -- variant/tier is recorded on each
  mention but never used to flag anything.
- A vendor/family combination absent from the catalog is reported as
  `NOT_ASSESSABLE`, never silently treated as current.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import List, Optional, Tuple


def _pad(version: Tuple[int, ...], length: int) -> Tuple[int, ...]:
    return version + (0,) * (length - len(version))


def version_lt(a: Tuple[int, ...], b: Tuple[int, ...]) -> bool:
    """Compares version tuples of possibly different lengths, treating a
    missing trailing component as 0 (so (4,) < (4, 1))."""
    n = max(len(a), len(b))
    return _pad(a, n) < _pad(b, n)


@dataclass(frozen=True)
class ModelMention:
    vendor: str
    family: str
    version: Tuple[int, ...]
    variant: Optional[str] = None
    raw_name: str = ""


@dataclass(frozen=True)
class CatalogEntry:
    vendor: str
    family: str
    latest_version: Tuple[int, ...]
    as_of: date
    source_note: str


@dataclass
class StalenessFinding:
    mention: ModelMention
    status: str  # "SUPERSEDED" or "NOT_ASSESSABLE"
    catalog_entry: Optional[CatalogEntry] = None


# --- Extraction -----------------------------------------------------------

_PATTERNS = [
    # Anthropic, with or without a leading "Claude"
    (re.compile(r"(?:Claude\s+)?(Opus|Sonnet|Haiku)\s+(\d+)(?:\.(\d+))?"),
     "anthropic", lambda m: m.group(1).lower()),
    (re.compile(r"(?:Claude\s+)?(Fable|Mythos)\s+(\d+)(?:\.(\d+))?"),
     "anthropic", lambda m: m.group(1).lower()),
    # OpenAI: GPT <gen> <Line>, where Line is a distinctly-named model line
    (re.compile(r"GPT[\s-]?(\d+)(?:\.(\d+))?\s+(Sol|Luna|Astra)\b"),
     "openai", lambda m: m.group(3).lower()),
    # xAI
    (re.compile(r"\bGrok\s+(\d+)\.(\d+)\b"), "xai", lambda m: "grok"),
    # Moonshot AI. The decimal group is optional (Moonshot ships both
    # whole-number releases like "Kimi K3" and point releases like
    # "Kimi K2.7") -- an earlier version of this pattern had no decimal
    # group at all, so `\d+` + a trailing `\b` matched just "K2" out of
    # "K2.7" (a `.` is a valid word-boundary transition), silently
    # truncating the minor version. Found against a real 600-page PDF
    # ("The AI Models Handbook for Developers") that names a distinct,
    # separately-branded coding product, "Kimi K2.7 Code", which the
    # truncated bug reported as a bare, decimal-free "Kimi K2".
    # "Code" is captured as a variant (same treatment as DeepSeek's
    # Flash/Pro below) because the same source names a separately
    # branded coding product, "Kimi K2.7 Code", every single time
    # alongside a general-purpose "Kimi K3" with no suffix at all --
    # recorded so a human reading the findings can tell the two apart,
    # never used by this tool to decide what's stale (see module
    # docstring: variant/tier is not part of the staleness mechanism).
    (re.compile(r"\bKimi\s+K(\d+)(?:\.(\d+))?(?:\s+(Code))?\b"), "moonshot", lambda m: "kimi-k"),
    # Zhipu / Z.ai
    (re.compile(r"\bGLM[\s-]?(\d+)\.(\d+)(?:\s+(Flash))?\b"), "zhipu", lambda m: "glm"),
    # Alibaba
    (re.compile(r"\bQwen[\s-]?(\d+)\.(\d+)\b"), "alibaba", lambda m: "qwen"),
    # DeepSeek
    (re.compile(r"\bDeepSeek\s+V(\d+)(?:\.(\d+))?(?:\s+(Flash|Pro))?\b"), "deepseek", lambda m: "v"),
    # Google
    (re.compile(r"\bGemma\s+(\d+)\b"), "google", lambda m: "gemma"),
    # MiniMax
    (re.compile(r"\bMiniMax\s+M(\d+)\b"), "minimax", lambda m: "minimax-m"),
]


def extract_mentions(text: str) -> List[ModelMention]:
    """Finds every known model-name pattern in `text`. Deliberately narrow
    (see module docstring) -- a curated list, not a general NER."""
    mentions: List[ModelMention] = []
    for pattern, vendor, family_fn in _PATTERNS:
        for m in pattern.finditer(text):
            groups = m.groups()
            # Every pattern above has its numeric version as the first
            # one or two numeric-looking groups; non-numeric groups
            # (Sol/Luna/Astra, Flash/Pro) are handled per-pattern below.
            if vendor == "openai":
                major, minor, _line = groups
                version = (int(major), int(minor) if minor else 0)
                variant = None
            elif vendor == "moonshot":
                major, minor, variant_raw = groups
                version = (int(major), int(minor) if minor else 0)
                variant = variant_raw.lower() if variant_raw else None
            elif vendor in ("google", "minimax"):
                (n,) = groups
                version = (int(n), 0)
                variant = None
            elif vendor == "xai":
                major, minor = groups
                version = (int(major), int(minor))
                variant = None
            elif vendor == "zhipu" or vendor == "alibaba":
                major, minor = groups[0], groups[1]
                version = (int(major), int(minor))
                variant = groups[2].lower() if len(groups) > 2 and groups[2] else None
            elif vendor == "deepseek":
                major, minor, variant_raw = groups
                version = (int(major), int(minor) if minor else 0)
                variant = variant_raw.lower() if variant_raw else None
            else:  # anthropic
                major, minor = groups[1], groups[2]
                version = (int(major), int(minor) if minor else 0)
                variant = None

            mentions.append(
                ModelMention(
                    vendor=vendor,
                    family=family_fn(m),
                    version=version,
                    variant=variant,
                    raw_name=m.group(0),
                )
            )
    return mentions


# --- Staleness check --------------------------------------------------------

def check_staleness(
    mentions: List[ModelMention], catalog: List[CatalogEntry]
) -> List[StalenessFinding]:
    """Returns one finding per mention: SUPERSEDED when the catalog records
    a strictly newer version for the same vendor+family, NOT_ASSESSABLE
    when no catalog entry covers that vendor+family at all. A mention at or
    ahead of the catalog's recorded latest produces no finding."""
    by_key = {(c.vendor, c.family): c for c in catalog}
    findings: List[StalenessFinding] = []
    for mention in mentions:
        entry = by_key.get((mention.vendor, mention.family))
        if entry is None:
            findings.append(StalenessFinding(mention=mention, status="NOT_ASSESSABLE"))
            continue
        if version_lt(mention.version, entry.latest_version):
            findings.append(StalenessFinding(mention=mention, status="SUPERSEDED", catalog_entry=entry))
    return findings


def format_findings(findings: List[StalenessFinding]) -> str:
    if not findings:
        return "No staleness found: every assessable model mention matches or leads the catalog."
    lines = []
    for f in findings:
        if f.status == "SUPERSEDED":
            lines.append(
                f"SUPERSEDED: {f.mention.raw_name!r} ({f.mention.vendor}/{f.mention.family} "
                f"{f.mention.version}) -- catalog records {f.catalog_entry.latest_version} as "
                f"current as of {f.catalog_entry.as_of} ({f.catalog_entry.source_note})."
            )
        else:
            lines.append(
                f"NOT_ASSESSABLE: {f.mention.raw_name!r} ({f.mention.vendor}/{f.mention.family}) "
                f"-- no catalog entry for this vendor/family."
            )
    return "\n".join(lines)


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("usage: python3 model_roster_checker.py <text-file>")
        raise SystemExit(2)
    with open(sys.argv[1], "r", encoding="utf-8") as fh:
        text = fh.read()
    mentions = extract_mentions(text)
    from catalog import CURRENT_CATALOG  # local import so the CLI works standalone

    findings = check_staleness(mentions, CURRENT_CATALOG)
    print(format_findings(findings))
