"""
Generic discrimination-test harness for shell-command blocklist scripts, the
kind a Claude Code PreToolUse hook uses to decide whether to block a Bash
command (e.g. "block destructive git commands").

Built from a real bug found in `mattpocock/skills`' real
`skills/misc/git-guardrails-claude-code/scripts/block-dangerous-git.sh`
(cloned 2026-12-27, commit c00d7366b3): its "git checkout \\." /
"git restore \\." patterns have no end anchor, so they match any command
sharing that literal prefix, not just the dangerous "discard everything"
form. A real, demonstrated false positive: `git checkout .env` (a safe,
narrow checkout of one dotfile) is blocked by the same rule meant to catch
`git checkout .` (wipe every uncommitted change in the working tree).

This module doesn't fix that script (no write access to the external
repo) or rebuild a destructive-git-command detector (this project already
has one, correctly anchored: /builds/claude-code-mods/blast-radius). It
generalizes the finding into a reusable harness: given any blocklist rule
set and a list of commands the caller already knows should or shouldn't be
blocked, report which rules are over-broad (false positives) or
under-broad (false negatives) -- the same "caller supplies what it
already knows" discipline this project uses throughout (e.g.
pitch_cost_disclosure_check's feature keyword), since there is no way to
know from a bare regex alone which commands a hook author intended to
allow.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


@dataclass(frozen=True)
class BlocklistRule:
    """One entry in a blocklist: a regex and the reason it blocks a match."""

    pattern: str
    reason: str
    case_sensitive: bool = True

    def _compiled(self) -> re.Pattern:
        flags = 0 if self.case_sensitive else re.IGNORECASE
        return re.compile(self.pattern, flags)

    def matches(self, command: str) -> bool:
        return self._compiled().search(command) is not None


def run_blocklist(rules: list[BlocklistRule], command: str) -> BlocklistRule | None:
    """Run every rule against `command` in order; return the first match, or
    None if nothing matches -- the same first-match-wins semantics
    `block-dangerous-git.sh`'s own for-loop uses."""
    for rule in rules:
        if rule.matches(command):
            return rule
    return None


@dataclass(frozen=True)
class DiscriminationCase:
    """A command plus what the caller already knows the correct outcome is."""

    command: str
    should_block: bool
    label: str


class Verdict(Enum):
    TRUE_POSITIVE = "true_positive"  # dangerous, correctly blocked
    TRUE_NEGATIVE = "true_negative"  # safe, correctly allowed
    FALSE_POSITIVE = "false_positive"  # safe, wrongly blocked
    FALSE_NEGATIVE = "false_negative"  # dangerous, wrongly allowed


@dataclass(frozen=True)
class CaseResult:
    case: DiscriminationCase
    verdict: Verdict
    matched_rule: BlocklistRule | None


def run_discrimination(
    rules: list[BlocklistRule], cases: list[DiscriminationCase]
) -> list[CaseResult]:
    results: list[CaseResult] = []
    for case in cases:
        matched = run_blocklist(rules, case.command)
        blocked = matched is not None
        if case.should_block and blocked:
            verdict = Verdict.TRUE_POSITIVE
        elif not case.should_block and not blocked:
            verdict = Verdict.TRUE_NEGATIVE
        elif not case.should_block and blocked:
            verdict = Verdict.FALSE_POSITIVE
        else:
            verdict = Verdict.FALSE_NEGATIVE
        results.append(CaseResult(case=case, verdict=verdict, matched_rule=matched))
    return results


@dataclass(frozen=True)
class DiscriminationSummary:
    results: list[CaseResult]

    def count(self, verdict: Verdict) -> int:
        return sum(1 for r in self.results if r.verdict == verdict)

    @property
    def is_clean(self) -> bool:
        """True iff the ruleset made zero mistakes against the supplied
        cases -- no false positive (an over-broad pattern blocking a safe
        command) and no false negative (a gap letting a dangerous one
        through)."""
        return self.count(Verdict.FALSE_POSITIVE) == 0 and self.count(Verdict.FALSE_NEGATIVE) == 0

    def false_positives(self) -> list[CaseResult]:
        return [r for r in self.results if r.verdict == Verdict.FALSE_POSITIVE]

    def false_negatives(self) -> list[CaseResult]:
        return [r for r in self.results if r.verdict == Verdict.FALSE_NEGATIVE]


def summarize(results: list[CaseResult]) -> DiscriminationSummary:
    return DiscriminationSummary(results=results)
