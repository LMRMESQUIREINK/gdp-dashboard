"""Check a claimed skill-install source repo against a known-canonical registry.

Generalizes a real, repeated finding from this project's "deep-analysis-and-ship"
rounds on Claude/Codex skill listicles: an article gives an install command that
names the WRONG repository for a real skill (e.g. telling the reader to run
`npx skills add anthropics/claude-code --skill frontend-design` when the real,
only-ever-correct repo is `anthropics/skills`).

A second, distinct failure mode generalized here: an article frames a skill as
something you must "install" from an external repo at all, when the real skill
is actually BUNDLED into the agent/CLI itself and needs no install step -- e.g.
Claude Code's own built-in `/simplify` command. Confusing "wrong repo" with
"this doesn't need a repo at all" would produce a misleading finding, so these
are kept as two separate verdicts rather than folded into one MISMATCH.

Caller supplies what it already knows: the registry is built from direct,
dated verification (a real clone, a real docs page, a real session's own
skill listing) -- never guessed or auto-derived from the claimed text itself.
This matches this project's standing "the caller supplies what it already
knows, the module never guesses" discipline (AssessmentRequest.gate_declined_scopes,
pitch_cost_disclosure_check's caller-supplied feature keyword).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Verdict(Enum):
    MATCH = "match"
    MISMATCH = "mismatch"
    BUNDLED_NO_INSTALL_NEEDED = "bundled_no_install_needed"
    UNKNOWN_SKILL = "unknown_skill"


@dataclass(frozen=True)
class CanonicalEntry:
    """What is actually, verifiably true about a skill's real install source.

    `canonical_repos` is a frozenset of "owner/repo" strings -- more than one
    is allowed when a skill genuinely has several legitimate install paths
    (e.g. browser-use's official repo plus a documented harness fork).

    `bundled_no_install` marks a skill that ships inside the agent/CLI binary
    itself and needs no external repo at all. When true, `canonical_repos`
    may be empty -- there is no "right" repo to compare against, only the
    fact that no repo should have been named in the first place.
    """

    skill_name: str
    canonical_repos: frozenset[str] = field(default_factory=frozenset)
    bundled_no_install: bool = False
    note: str = ""

    def __post_init__(self) -> None:
        if not self.bundled_no_install and not self.canonical_repos:
            raise ValueError(
                f"CanonicalEntry for {self.skill_name!r} has no canonical_repos "
                "and is not marked bundled_no_install -- nothing to check against"
            )


@dataclass(frozen=True)
class InstallReference:
    """A claimed install source, as stated by some external article/source."""

    skill_name: str
    claimed_repo: str
    source_location: str = ""


@dataclass(frozen=True)
class CheckResult:
    verdict: Verdict
    explanation: str
    canonical_repos: frozenset[str] = field(default_factory=frozenset)


class Registry:
    """A collection of CanonicalEntry objects, keyed by skill_name."""

    def __init__(self, entries: list[CanonicalEntry] | None = None) -> None:
        self._by_name: dict[str, CanonicalEntry] = {}
        for entry in entries or []:
            self.add(entry)

    def add(self, entry: CanonicalEntry) -> None:
        self._by_name[entry.skill_name] = entry

    def lookup(self, skill_name: str) -> CanonicalEntry | None:
        return self._by_name.get(skill_name)

    def __len__(self) -> int:
        return len(self._by_name)

    def __contains__(self, skill_name: str) -> bool:
        return skill_name in self._by_name


def check_install_reference(ref: InstallReference, registry: Registry) -> CheckResult:
    """Check one claimed install reference against the registry.

    Returns UNKNOWN_SKILL (an honest "can't check", not an error) when the
    registry has no verified entry for this skill name -- never fabricates
    a canonical answer for a skill nobody has actually confirmed yet.
    """
    entry = registry.lookup(ref.skill_name)
    if entry is None:
        return CheckResult(
            verdict=Verdict.UNKNOWN_SKILL,
            explanation=(
                f"No verified canonical entry exists for skill "
                f"{ref.skill_name!r}; this cannot be checked, not confirmed clean."
            ),
        )

    if entry.bundled_no_install:
        return CheckResult(
            verdict=Verdict.BUNDLED_NO_INSTALL_NEEDED,
            explanation=(
                f"{ref.skill_name!r} is bundled into the agent/CLI itself and "
                f"needs no external install at all. The claimed repo "
                f"{ref.claimed_repo!r} names a step that shouldn't exist, "
                f"distinct from naming the wrong repo for a real install step."
                + (f" ({entry.note})" if entry.note else "")
            ),
            canonical_repos=entry.canonical_repos,
        )

    if ref.claimed_repo in entry.canonical_repos:
        return CheckResult(
            verdict=Verdict.MATCH,
            explanation=f"{ref.claimed_repo!r} is a real, verified install source for {ref.skill_name!r}.",
            canonical_repos=entry.canonical_repos,
        )

    return CheckResult(
        verdict=Verdict.MISMATCH,
        explanation=(
            f"{ref.claimed_repo!r} is NOT a verified install source for "
            f"{ref.skill_name!r}. The real, confirmed repo(s): "
            f"{sorted(entry.canonical_repos)}."
            + (f" ({entry.note})" if entry.note else "")
        ),
        canonical_repos=entry.canonical_repos,
    )


def check_install_references(
    refs: list[InstallReference], registry: Registry
) -> dict[str, CheckResult]:
    """Check several claimed install references at once.

    Keyed by `source_location` when distinct (so two claims about the same
    skill name from two different articles don't collide); falls back to
    `skill_name` when `source_location` is blank or a duplicate.
    """
    results: dict[str, CheckResult] = {}
    for ref in refs:
        key = ref.source_location or ref.skill_name
        if key in results:
            key = f"{key} ({ref.skill_name})"
        results[key] = check_install_reference(ref, registry)
    return results
