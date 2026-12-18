"""Checks whether a tool's own install/setup instructions carry a
command or path signature specific to a DIFFERENT platform than the one
the surrounding text claims the tool is for.

Built from a real finding in "9 Must-Have Skills for Codex in 2026"
(unicodeveloper, Medium): item #8, "Superpowers," is presented as one of
nine OpenAI Codex skills to install, but its own given install steps --
"Open the plugin search interface `/plugins`... Search for Superpowers...
Select Install Plugin" -- are Claude Code's plugin-marketplace mechanism
(confirmed directly: `obra/superpowers` is a real Claude Code plugin,
installed via `claude plugin install superpowers@claude-plugins-official`
or `npx skills add obra/superpowers`; Codex has no `/plugins` command and
no "Install Plugin" UI anywhere in its own documented interface). Every
OTHER entry in the same article gives Codex-appropriate install steps
(a `~/.agents/skills/` or `~/.codex/skills/` path, a `config.toml` MCP
block, or a `$skill-installer` call) -- so this is a real, isolated,
checkable instance of a listicle recommending the wrong tool's install
flow for the platform it claims to be writing about, not a pattern
across the whole piece.

This module never infers which platform a tool is "really" for -- it
only checks whether the install text contains a KNOWN signature
belonging to a platform other than the one claimed, per this project's
standing "the caller supplies what it already knows, the module never
guesses" discipline (assessment.AssessmentRequest.gate_declined_scopes,
pitch_cost_disclosure_check's caller-supplied feature keyword,
partial_capture_check.CaptureEvidence).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum


class Platform(str, Enum):
    CODEX = "codex"
    CLAUDE_CODE = "claude_code"


@dataclass(frozen=True)
class PlatformSignature:
    platform: Platform
    pattern: re.Pattern
    description: str


# Signatures are deliberately narrow and literal -- each one is a command
# or path that genuinely belongs to exactly one platform's own documented
# interface, not a word that merely tends to co-occur with it. A new
# signature should be added only when it's this specific.
_SIGNATURES: tuple[PlatformSignature, ...] = (
    PlatformSignature(
        Platform.CODEX,
        re.compile(r"~/\.agents/skills/|~/\.codex/|codex mcp add|\$skill-installer|config\.toml"),
        "a Codex-specific skills path, config file, or installer command",
    ),
    PlatformSignature(
        Platform.CLAUDE_CODE,
        re.compile(r"/plugins\b|claude plugin install|claude mcp add|\bCLAUDE\.md\b|\.claude/skills/"),
        "a Claude Code-specific plugin/skill command or path",
    ),
)


@dataclass(frozen=True)
class ToolEntry:
    name: str
    claimed_platform: Platform
    install_text: str


@dataclass(frozen=True)
class MismatchFinding:
    tool_name: str
    claimed_platform: Platform
    found_platform: Platform
    matched_text: str
    description: str


def check_entry(entry: ToolEntry) -> list[MismatchFinding]:
    """Return every signature match for a platform OTHER than the one
    claimed -- one finding per OTHER platform whose signature matches at
    least once, not one finding per individual matched marker. With only
    two platforms currently defined, that means at most one finding per
    entry today; the list return type is kept for whenever a third
    platform's signature is added, at which point an entry mixing
    commands from two different wrong platforms would carry two
    findings."""
    findings: list[MismatchFinding] = []
    for sig in _SIGNATURES:
        if sig.platform == entry.claimed_platform:
            continue  # a matching signature for the CLAIMED platform is expected, not a finding
        match = sig.pattern.search(entry.install_text)
        if match:
            findings.append(
                MismatchFinding(
                    tool_name=entry.name,
                    claimed_platform=entry.claimed_platform,
                    found_platform=sig.platform,
                    matched_text=match.group(0),
                    description=sig.description,
                )
            )
    return findings


def check_entries(entries: list[ToolEntry]) -> dict[str, list[MismatchFinding]]:
    """Check every entry; returns only entries with at least one finding."""
    results: dict[str, list[MismatchFinding]] = {}
    for entry in entries:
        findings = check_entry(entry)
        if findings:
            results[entry.name] = findings
    return results
