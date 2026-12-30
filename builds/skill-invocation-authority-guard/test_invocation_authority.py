"""Tests for invocation_authority.py.

Every fixture below is real text or real tier data read directly out of
`mattpocock/skills` (cloned fresh, commit at the time of this round), not
invented -- including the one deliberately-malformed "bad combined call"
fixture, which is built verbatim from the real repo's own named
counter-example in `.agents/invocation.md`:

    "not 'call it with X and Y,' which reads as a single call taking both"
"""

import sys

from invocation_authority import (
    InvocationAuthorityError,
    InvocationTier,
    MultiSkillDispatchError,
    SkillRegistry,
    UnknownSkillError,
    audit_skill_file,
    check_call,
    extract_skill_tool_calls,
    validate_dispatch,
)

PASSED = 0
FAILED = 0


def check(name, condition):
    global PASSED, FAILED
    if condition:
        PASSED += 1
    else:
        FAILED += 1
        print(f"FAILED: {name}")


def check_raises(name, exc_type, fn):
    try:
        fn()
    except exc_type:
        check(name, True)
    except Exception as exc:  # pragma: no cover - diagnostic path
        check(name, False)
        print(f"  (raised {type(exc).__name__} instead of {exc_type.__name__})")
    else:
        check(name, False)
        print("  (did not raise)")


# --- Real tier data from mattpocock/skills (verified by direct clone) ---

U = InvocationTier.USER_ONLY
M = InvocationTier.MODEL_OR_USER

REAL_REGISTRY = SkillRegistry()
for _name, _tier in {
    # User-invoked (real `disable-model-invocation: true` in each SKILL.md)
    "grill-me": U,
    "handoff": U,
    "teach": U,
    "ask-matt": U,
    "retro": U,
    "grill-with-docs": U,
    "setup-matt-pocock-skills": U,
    "to-tickets": U,
    "to-spec": U,
    "implement": U,
    "implement-spec": U,
    "triage": U,
    "wayfinder": U,
    "improve-codebase-architecture": U,
    # Model-invoked (real: no `disable-model-invocation`, confirmed in
    # frontmatter and in engineering/README.md's own "## Model-invoked"
    # bucket)
    "grilling": M,
    "domain-modeling": M,
    "tdd": M,
    "code-review": M,
    "pr": M,
    "codebase-design": M,
    "diagnosing-bugs": M,
    "research": M,
    "wizard": M,
    "prototype": M,
}.items():
    REAL_REGISTRY = REAL_REGISTRY.register(_name, _tier)


# --- Real body text, copied verbatim from the cloned repo ---

GRILL_WITH_DOCS_BODY = 'Call the Skill tool twice, for "grilling" and "domain-modeling".'

IMPLEMENT_BODY = """
Implement the work described by the user in the spec or tickets.

Call the Skill tool with "tdd" where possible, at pre-agreed seams.

Run typechecking regularly, single test files regularly, and the full test suite once at the end.

Once done, commit your work to the current branch.

Then call the Skill tool with "code-review" to review all commits made in this session.
"""

TO_SPEC_BODY = """
The issue tracker and triage label vocabulary should have been provided to you. If not, tell the user to run `/setup-matt-pocock-skills`.
"""

# Built verbatim from the real doc's own named anti-pattern, not invented:
# ".agents/invocation.md": "not 'call it with X and Y,' which reads as a
# single call taking both"
BAD_COMBINED_BODY = 'Call the Skill tool with "tdd" and "code-review" before committing.'


# === check_call: the universal rule ===

check(
    "human (caller=None) may always reach a USER_ONLY skill directly",
    check_call(REAL_REGISTRY, None, "retro") is None,
)
check(
    "human (caller=None) may always reach a MODEL_OR_USER skill directly",
    check_call(REAL_REGISTRY, None, "tdd") is None,
)
check(
    "a bare model call may reach a MODEL_OR_USER skill",
    check_call(REAL_REGISTRY, "model", "code-review") is None,
)
check_raises(
    "a bare model call may NOT reach a USER_ONLY skill",
    InvocationAuthorityError,
    lambda: check_call(REAL_REGISTRY, "model", "ask-matt"),
)
check(
    "a USER_ONLY skill (implement) may reach a MODEL_OR_USER skill (tdd)",
    check_call(REAL_REGISTRY, "implement", "tdd") is None,
)
check_raises(
    "a USER_ONLY skill may NOT reach another USER_ONLY skill -- "
    "full stop, no special case for the caller's own tier",
    InvocationAuthorityError,
    lambda: check_call(REAL_REGISTRY, "grill-with-docs", "setup-matt-pocock-skills"),
)
check_raises(
    "a MODEL_OR_USER skill (tdd) may also NOT reach a USER_ONLY skill "
    "(retro) -- the rule is universal, not just user-tier-to-user-tier",
    InvocationAuthorityError,
    lambda: check_call(REAL_REGISTRY, "tdd", "retro"),
)
check(
    "a MODEL_OR_USER skill may reach another MODEL_OR_USER skill",
    check_call(REAL_REGISTRY, "code-review", "diagnosing-bugs") is None,
)
check_raises(
    "an unregistered skill name raises UnknownSkillError, never a silent pass",
    UnknownSkillError,
    lambda: check_call(REAL_REGISTRY, "model", "not-a-real-skill"),
)


# === validate_dispatch: the one-skill-per-call rule ===

check(
    "a single-name dispatch call is valid",
    validate_dispatch(["tdd"]) is None,
)
check_raises(
    "a dispatch call naming two skills at once is invalid -- "
    "the real repo's own stated rule",
    MultiSkillDispatchError,
    lambda: validate_dispatch(["tdd", "code-review"]),
)
check_raises(
    "a dispatch call naming zero skills is invalid too",
    MultiSkillDispatchError,
    lambda: validate_dispatch([]),
)


# === extract_skill_tool_calls: parsing real body text ===

grill_calls = extract_skill_tool_calls(GRILL_WITH_DOCS_BODY)
check(
    "grill-with-docs's real 'twice' phrasing extracts as TWO separate "
    "single-name calls, not one two-name call",
    [names for _, names in grill_calls] == [["grilling"], ["domain-modeling"]],
)

implement_calls = extract_skill_tool_calls(IMPLEMENT_BODY)
check(
    "implement's real body extracts its two real 'Call the Skill tool "
    "with X' instructions, each as a single-name call",
    [names for _, names in implement_calls] == [["tdd"], ["code-review"]],
)

to_spec_calls = extract_skill_tool_calls(TO_SPEC_BODY)
check(
    "to-spec's real 'tell the user to run /setup-matt-pocock-skills' "
    "phrasing is NOT extracted as an operative Skill-tool call -- it's "
    "deliberately phrased as a human instruction, never a dispatch, "
    "matching the real repo's own documented workaround for a "
    "USER_ONLY precondition",
    to_spec_calls == [],
)

bad_calls = extract_skill_tool_calls(BAD_COMBINED_BODY)
check(
    "the doc's own named anti-pattern ('call it with X and Y') is "
    "extracted as ONE call naming two skills, so audit_skill_file can "
    "flag it via validate_dispatch rather than it going unnoticed",
    [names for _, names in bad_calls] == [["tdd", "code-review"]],
)


# === audit_skill_file: end-to-end against real text ===

grill_findings = audit_skill_file(REAL_REGISTRY, "grill-with-docs", GRILL_WITH_DOCS_BODY)
check(
    "grill-with-docs's real, correctly-written dependency calls audit clean",
    len(grill_findings) == 2 and all(f.ok for f in grill_findings),
)

implement_findings = audit_skill_file(REAL_REGISTRY, "implement", IMPLEMENT_BODY)
check(
    "implement's real, correctly-written dependency calls audit clean",
    len(implement_findings) == 2 and all(f.ok for f in implement_findings),
)

to_spec_findings = audit_skill_file(REAL_REGISTRY, "to-spec", TO_SPEC_BODY)
check(
    "to-spec's body has no operative dependency calls to flag at all",
    to_spec_findings == [],
)

bad_findings = audit_skill_file(REAL_REGISTRY, "grill-with-docs", BAD_COMBINED_BODY)
check(
    "the malformed single-call-naming-two-skills form is caught as a "
    "real finding, not silently accepted",
    len(bad_findings) == 1
    and not bad_findings[0].ok
    and "exactly one skill" in bad_findings[0].reason,
)

# Discrimination: a USER_ONLY skill wrongly written to call another
# USER_ONLY skill via the Skill tool (never actually done in the real
# repo -- the real repo always phrases this as a human instruction
# instead, per to-spec/implement-spec above) must be caught too.
WRONGLY_WRITTEN_BODY = 'Call the Skill tool with "ask-matt" first.'
wrong_findings = audit_skill_file(
    REAL_REGISTRY, "grill-with-docs", WRONGLY_WRITTEN_BODY
)
check(
    "a hypothetical call from one USER_ONLY skill into another is "
    "caught as an authority violation, even though it's syntactically "
    "a valid single-name dispatch",
    len(wrong_findings) == 1
    and not wrong_findings[0].ok
    and "only a human typing its name directly" in wrong_findings[0].reason,
)


print(f"\n{PASSED} passed, {FAILED} failed")
sys.exit(1 if FAILED else 0)
