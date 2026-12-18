"""
Copied from /builds/test-integrity-guard/evidence_collector.py
unmodified except for import paths (adjusted to this package's
`policy.` namespace) -- same cross-build-reuse convention as every
other copied-in module in this project.

Closes a gap left deliberately open when independent_verification_check.py
shipped: that module takes a hand-built `VerificationRecord` of
`EvidenceItem`s, matching this project's standing "caller supplies what
it already knows" discipline -- but in a real pipeline, nobody hand-
builds that record; they have a transcript of commands an agent actually
ran. This module bridges that gap: given a list of real shell command
strings, it classifies each one into an `EvidenceItem` automatically.

Deliberately narrow, same discipline as every other scope note in this
build: this is a small, curated set of recognized tool-invocation
patterns (pytest, mypy, ruff, flake8, bandit, pylint), not a general
shell-command parser. A command this module doesn't recognize as a
known checker is NOT silently dropped or guessed at -- it's recorded as
a CLAIM-kind item (the weakest evidence tier), so an unrecognized
command never accidentally counts as independent evidence just because
it ran. That is a deliberate, safety-biased default: when in doubt,
under-credit the evidence rather than over-credit it.
"""

from __future__ import annotations

import re
import shlex
from typing import List, Optional, Tuple

from policy.independent_verification_check import EvidenceItem, EvidenceKind

# Each entry: (tool name, a regex matching the command's own invocation,
# a function extracting the target path from the parsed argv, or None
# meaning "ran against the whole repo/suite, no single target").
_TOOL_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("pytest", re.compile(r"^(?:python3?\s+-m\s+)?pytest\b")),
    ("mypy", re.compile(r"^(?:python3?\s+-m\s+)?mypy\b")),
    ("ruff", re.compile(r"^ruff\s+check\b")),
    ("flake8", re.compile(r"^(?:python3?\s+-m\s+)?flake8\b")),
    ("bandit", re.compile(r"^(?:python3?\s+-m\s+)?bandit\b")),
    ("pylint", re.compile(r"^(?:python3?\s+-m\s+)?pylint\b")),
]

# File-reading commands count as ARTIFACT_READ (inspecting something
# that already exists), never EXECUTED_CHECK -- reading a diff doesn't
# generate new evidence about whether the code is correct.
_ARTIFACT_READ_PATTERNS: List[re.Pattern] = [
    re.compile(r"^cat\b"),
    re.compile(r"^less\b"),
    re.compile(r"^head\b"),
    re.compile(r"^tail\b"),
    re.compile(r"^git\s+(diff|show|log)\b"),
]

_FLAG_PREFIXES = ("-",)


def _extract_target(argv: List[str], tool: str) -> Optional[str]:
    """First non-flag, non-subcommand-looking argument after the tool
    name itself (skipping a leading "python3 -m <tool>" prefix, the
    tool name wherever it appears -- e.g. after "-m" -- and known
    non-path subcommands like ruff's "check")."""
    skip_words = {"python", "python3", "-m", "check", "-r", tool}
    for tok in argv[1:]:
        if tok in skip_words:
            continue
        if tok.startswith(_FLAG_PREFIXES):
            continue
        return tok
    return None


def classify_command(command: str) -> EvidenceItem:
    """Classifies a single real shell command string into an
    EvidenceItem. `id` is left for the caller to assign (this function
    is pure and stateless); set it via the returned item's replacement
    in collect_evidence_from_commands, or construct directly."""
    try:
        argv = shlex.split(command)
    except ValueError:
        argv = command.split()
    if not argv:
        return EvidenceItem(id="", kind=EvidenceKind.CLAIM, description=command)

    joined = " ".join(argv)
    for tool, pattern in _TOOL_PATTERNS:
        if pattern.match(joined):
            target = _extract_target(argv, tool)
            return EvidenceItem(
                id="", kind=EvidenceKind.EXECUTED_CHECK, tool=tool, target=target,
                description=command,
            )

    for pattern in _ARTIFACT_READ_PATTERNS:
        if pattern.match(joined):
            return EvidenceItem(id="", kind=EvidenceKind.ARTIFACT_READ, description=command)

    # Unrecognized command: the safety-biased default is CLAIM, not a
    # guess at EXECUTED_CHECK or ARTIFACT_READ.
    return EvidenceItem(id="", kind=EvidenceKind.CLAIM, description=command)


def collect_evidence_from_commands(commands: List[str], id_prefix: str) -> List[EvidenceItem]:
    """Classifies a whole transcript of real commands, assigning each a
    stable, ordered id (`<id_prefix>-0`, `<id_prefix>-1`, ...)."""
    items = []
    for i, command in enumerate(commands):
        item = classify_command(command)
        items.append(
            EvidenceItem(
                id=f"{id_prefix}-{i}", kind=item.kind, tool=item.tool,
                target=item.target, description=item.description,
            )
        )
    return items
