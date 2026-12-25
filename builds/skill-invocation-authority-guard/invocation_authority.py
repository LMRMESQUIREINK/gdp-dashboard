"""Skill invocation-authority guard.

Generalizes one real, directly-verified mechanism from `mattpocock/skills`
(cloned fresh, `.agents/invocation.md`): a skill/tool registry that splits
its entries into two reachability tiers --

- USER_ONLY  ("user-invoked"): reachable only by a human typing its name.
  No other skill -- of any tier -- may invoke it, full stop.
- MODEL_OR_USER ("model-invoked"): reachable by the model (autonomously,
  or on an explicit instruction from another skill) or by a human.

The real repo's own `.agents/invocation.md` states the rule directly:

    "Each harness excludes a user-invoked skill from the model's reach in
    its own way, so nothing but the human can fire it: no other skill
    can. A user-invoked skill may invoke model-invoked skills, but it
    can never reach another user-invoked skill."

A second, independent rule from the same file governs how a dependency
is *expressed*, not who may hold it:

    "The Skill tool takes one skill per call. A step that needs two
    skills is two calls, not one call with two names."

Both rules are enforced here as code, not just read as prose -- proven
against real text from the actual repo (`grill-with-docs/SKILL.md`,
`implement/SKILL.md`, `to-spec/SKILL.md`) in the test suite.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum


class InvocationTier(Enum):
    USER_ONLY = "user_only"
    MODEL_OR_USER = "model_or_user"


class UnknownSkillError(Exception):
    """Raised when a name has no registered tier."""


class InvocationAuthorityError(Exception):
    """Raised when a proposed call would reach a USER_ONLY skill from
    anywhere other than a human typing its name directly."""


class MultiSkillDispatchError(Exception):
    """Raised when a single dispatch call names more than one skill."""


@dataclass(frozen=True)
class SkillRegistry:
    tiers: dict[str, InvocationTier] = field(default_factory=dict)

    def register(self, name: str, tier: InvocationTier) -> "SkillRegistry":
        return SkillRegistry({**self.tiers, name: tier})

    def tier_of(self, name: str) -> InvocationTier:
        try:
            return self.tiers[name]
        except KeyError:
            raise UnknownSkillError(
                f"{name!r} has no registered invocation tier"
            ) from None


def check_call(registry: SkillRegistry, caller: str | None, callee: str) -> None:
    """Validate one proposed call: `caller` invokes `callee`.

    `caller=None` means a human typed `callee`'s name directly -- always
    allowed, regardless of `callee`'s tier. Any other caller (the bare
    model, or a named skill currently executing) may reach `callee` only
    if `callee` is MODEL_OR_USER. Reaching a USER_ONLY skill from
    anywhere but direct human action raises `InvocationAuthorityError`,
    matching the real repo's own unqualified "no other skill can" rule --
    there is no special case for a USER_ONLY caller invoking another
    USER_ONLY callee; every caller except the human is denied equally.
    """
    if caller is None:
        return
    if registry.tier_of(callee) is InvocationTier.USER_ONLY:
        raise InvocationAuthorityError(
            f"{caller!r} attempted to invoke user-only skill {callee!r}; "
            "only a human typing its name directly may reach it"
        )


def validate_dispatch(skill_names: list[str]) -> None:
    """Validate the arity of one dispatch call: it must name exactly one
    skill. A step needing two skills is two separate calls, never one
    call naming both -- the real repo's own stated convention."""
    if len(skill_names) != 1:
        raise MultiSkillDispatchError(
            f"one dispatch call must name exactly one skill, got "
            f"{skill_names!r} -- issue {len(skill_names)} separate calls instead"
        )


@dataclass(frozen=True)
class Finding:
    call_text: str
    skill_names: list[str]
    ok: bool
    reason: str | None


def audit_skill_file(
    registry: SkillRegistry, caller: str, body_text: str
) -> list[Finding]:
    """Parse every `Call the Skill tool ...` dependency instruction out of
    a skill's own body text and check each one against both rules at
    once. Returns one Finding per extracted call (not raise-on-first),
    so a whole file's dependencies can be audited in a single pass."""
    findings: list[Finding] = []
    for call_text, names in extract_skill_tool_calls(body_text):
        reason = None
        ok = True
        try:
            validate_dispatch(names)
        except MultiSkillDispatchError as exc:
            ok = False
            reason = str(exc)
        else:
            for name in names:
                try:
                    check_call(registry, caller, name)
                except (InvocationAuthorityError, UnknownSkillError) as exc:
                    ok = False
                    reason = str(exc)
                    break
        findings.append(Finding(call_text, names, ok, reason))
    return findings


# Matches the real repo's two valid phrasings plus the one it explicitly
# calls out as wrong, so the wrong form is extracted (as a single call
# naming two skills) rather than silently skipped.
_SINGLE_CALL = re.compile(
    r'Call the Skill tool with "([^"]+)"(?!\s+and\b)', re.IGNORECASE
)
_TWICE_CALL = re.compile(
    r'Call the Skill tool twice,?\s*for\s*"([^"]+)"\s*and\s*"([^"]+)"',
    re.IGNORECASE,
)
_BAD_COMBINED_CALL = re.compile(
    r'Call the Skill tool with "([^"]+)"\s+and\s+"([^"]+)"', re.IGNORECASE
)


def extract_skill_tool_calls(body_text: str) -> list[tuple[str, list[str]]]:
    """Return (matched_text, skill_names) pairs for every dependency
    instruction found. The "twice" form yields two separate one-name
    calls (the correct shape); the bad combined form yields one
    two-name call (so `audit_skill_file` flags it via `validate_dispatch`
    rather than it going unnoticed)."""
    calls: list[tuple[str, list[str]]] = []
    consumed_spans: list[tuple[int, int]] = []

    for m in _TWICE_CALL.finditer(body_text):
        calls.append((m.group(0), [m.group(1)]))
        calls.append((m.group(0), [m.group(2)]))
        consumed_spans.append(m.span())

    for m in _BAD_COMBINED_CALL.finditer(body_text):
        if any(s <= m.start() < e for s, e in consumed_spans):
            continue
        calls.append((m.group(0), [m.group(1), m.group(2)]))
        consumed_spans.append(m.span())

    for m in _SINGLE_CALL.finditer(body_text):
        if any(s <= m.start() < e for s, e in consumed_spans):
            continue
        calls.append((m.group(0), [m.group(1)]))

    return calls
