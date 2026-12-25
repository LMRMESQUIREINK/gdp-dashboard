"""
A second extractor for `model_roster_checker.py`'s staleness check, for a
genuinely different model-naming convention than the one `extract_mentions`
(in that module) was built for.

`extract_mentions` is a curated set of regexes for human-prose model names
("Claude Sonnet 5", "GPT 6 Sol", "Kimi K3"). LiteLLM's widely-used
`provider/model` identifier convention -- lowercase, hyphen-separated,
no spaces (e.g. `anthropic/claude-sonnet-5`, `openai/gpt-6-luna`,
`gemini/gemini-3.5-flash-lite`) -- is a different string shape those
patterns do not recognize at all. Confirmed directly, not assumed: running
`extract_mentions()` against the real `DEFAULT_MODELS`/`DEFAULT_JUDGE_MODELS`
dict literals in `MarinaWyss/evaluating-ai-systems`'s `beefcake/llm.py`
(https://github.com/MarinaWyss/evaluating-ai-systems) returns zero mentions.

This module adds `extract_litellm_mentions()`, scoped to exactly the three
vendor conventions evidenced in that real source (Anthropic, OpenAI, Gemini)
-- not a general LiteLLM-identifier parser for every vendor the catalog
covers, since no real source using those other vendors' LiteLLM identifiers
was available to test against this round. It returns the same `ModelMention`
objects `check_staleness()` already consumes, so no change is needed there.

Two honestly-flagged limitations, found while building this against the real
source text:

1. OpenAI's LiteLLM identifiers here (`gpt-6-sol`, `gpt-6-luna`) carry no
   minor-version digit at all, unlike Anthropic's `claude-<family>-<major>-
   <minor>` convention. Whether an identifier with no minor digit means
   "version <major>.0 specifically" (which this module's literal reading
   assumes) or simply "the model line, independent of the live dot-release
   behind it" could not be resolved from the identifier string alone -- no
   OpenAI LiteLLM-identifier documentation was available to check against.
   Any SUPERSEDED finding for an OpenAI mention through this extractor should
   be read with that ambiguity attached, not as a confirmed fact the way the
   Anthropic findings below are.

2. The real `llm.py` also names two Gemini models (`gemini-3.5-flash-lite`,
   `gemini-3.8-flash`). `CURRENT_CATALOG` (catalog.py) has no `google/gemini`
   entry at all -- only `google/gemma`, a different Google model family --
   so both report NOT_ASSESSABLE, not a false match against Gemma's entry.
   This module deliberately keeps "gemini" and "gemma" as distinct families
   for exactly this reason.

By contrast, the Anthropic finding this module produces is well-evidenced,
not speculative: this session's own system-prompt reference table lists the
real, current Anthropic model IDs, including `claude-sonnet-5-5` for the
current Sonnet and, separately, `claude-sonnet-5` for the prior, superseded
Sonnet generation (not an alias for the latest 5.x snapshot -- a distinct,
real, now-superseded model ID with its own row in that table). BeefCake's
own `llm.py` names `anthropic/claude-sonnet-5` as its default **judge**
model for Anthropic users -- the model meant to grade every other model's
output in this repo's whole Module 5 (TPR/TNR, Rogan-Gladen correction,
swap test) -- which this module's literal parsing correctly reads as
version (5, 0), a real, concrete SUPERSEDED finding against the existing
catalog's `anthropic/sonnet -> (5, 5)` entry.
"""

from __future__ import annotations

import re
from typing import List

from model_roster_checker import ModelMention

_LITELLM_PATTERNS = [
    # Anthropic: claude-<family>-<major>[-<minor>]
    (
        re.compile(r"\bclaude-(opus|sonnet|haiku|fable)-(\d+)(?:-(\d+))?\b", re.IGNORECASE),
        "anthropic",
    ),
    # OpenAI: gpt-<major>[-<minor>]-<line>. The minor-digit form is a
    # defensive extension, not evidenced by any real source seen this
    # round -- see limitation 1 in the module docstring.
    (
        re.compile(r"\bgpt-(\d+)(?:-(\d+))?-(sol|luna|astra)\b", re.IGNORECASE),
        "openai",
    ),
    # Google Gemini: gemini-<major>.<minor>[-<variant>]. Kept as its own
    # family ("gemini"), distinct from "gemma" -- see limitation 2.
    (
        re.compile(r"\bgemini-(\d+)\.(\d+)(?:-([a-z][a-z-]*))?\b", re.IGNORECASE),
        "google",
    ),
]


def extract_litellm_mentions(text: str) -> List[ModelMention]:
    """Finds LiteLLM `provider/model`-style identifiers in `text` for the
    three vendor conventions evidenced this round (Anthropic/OpenAI/Gemini).
    Returns the same `ModelMention` type `extract_mentions()` does, so
    `check_staleness()` works unchanged on the combined results."""
    mentions: List[ModelMention] = []
    for pattern, vendor in _LITELLM_PATTERNS:
        for m in pattern.finditer(text):
            if vendor == "anthropic":
                family_raw, major, minor = m.groups()
                version = (int(major), int(minor) if minor else 0)
                mentions.append(
                    ModelMention(
                        vendor="anthropic",
                        family=family_raw.lower(),
                        version=version,
                        variant=None,
                        raw_name=m.group(0),
                    )
                )
            elif vendor == "openai":
                major, minor, line = m.groups()
                version = (int(major), int(minor) if minor else 0)
                mentions.append(
                    ModelMention(
                        vendor="openai",
                        family=line.lower(),
                        version=version,
                        variant=None,
                        raw_name=m.group(0),
                    )
                )
            else:  # google / gemini
                major, minor, variant_raw = m.groups()
                version = (int(major), int(minor))
                mentions.append(
                    ModelMention(
                        vendor="google",
                        family="gemini",
                        version=version,
                        variant=variant_raw.lower() if variant_raw else None,
                        raw_name=m.group(0),
                    )
                )
    return mentions


if __name__ == "__main__":
    import sys

    from catalog import CURRENT_CATALOG
    from model_roster_checker import check_staleness, format_findings

    if len(sys.argv) != 2:
        print("usage: python3 litellm_extractor.py <text-file>")
        raise SystemExit(2)
    with open(sys.argv[1], "r", encoding="utf-8") as fh:
        content = fh.read()
    mentions = extract_litellm_mentions(content)
    findings = check_staleness(mentions, CURRENT_CATALOG)
    print(format_findings(findings))
