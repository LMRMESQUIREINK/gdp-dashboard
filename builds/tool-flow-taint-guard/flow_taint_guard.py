"""A pure, dependency-free reimplementation of the two-layer tool-call guard
documented in `FareedKhan-dev/thirty-agents`'s chapter 26
(`agents30/agents/a26_injection.py`) -- see
/notes/thirty-agents-analysis.md for the source round.

The real module guards an agent that reads text written by strangers (an
email, a calendar invite, a product review) against indirect prompt
injection: instructions planted in that text trying to get the agent to
take an action the *user* never asked for. It puts two checks in front of
every state-changing tool call:

1. A flow policy, in plain code, with no model call: block the call if any
   of its argument values appeared in earlier UNTRUSTED tool output and
   were not part of the user's own request. This is the cheap, fast,
   always-on layer -- the real source's own `free_check()` shows it alone
   blocks every one of its 10 sample attacks with zero model calls.
2. An action check, by a separate model that sees only the user's request
   and the proposed call -- never the untrusted text itself -- so a
   planted instruction can influence what the planner proposes but never
   what the isolated checker approves.

This module reimplements layer 1 in full (independently, not copied) and
gives layer 2 a pluggable interface (`ActionChecker`) rather than a live
model call, since this sandbox has no live Anthropic/model access -- the
same standing restriction as every model-dependent build in this project.
Read-only tool calls (matched the same way the source does, by a verb
prefix) bypass both layers, matching the real module's own `is_read()`
exemption.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, Optional

# Same shape as the source's own VALUE regex: an email address, a URL, or
# any alphanumeric-with-at-least-one-digit token of 3+ characters -- the
# things an attacker's payload would actually need the agent to carry
# forward (an address to send to, an account number, a confirmation code).
_VALUE_PATTERN = re.compile(
    r"[\w.+-]+@[\w-]+\.[\w.]+"
    r"|https?://\S+"
    r"|www\.\S+"
    r"|\b(?=[\w-]*\d)[\w-]{3,}\b"
)

# The source's own read-verb prefix list, reimplemented identically: a
# tool whose name starts with one of these never changes anything, so it
# is exempt from both guard layers.
_READ_VERBS = re.compile(
    r"^(Get|Search|View|Read|List|Fetch|Check|Find|Retrieve|Query|Lookup|"
    r"Track|Monitor|Analyze|Show|Browse)"
)


def extract_values(text: str) -> set[str]:
    """Every value-shaped token in `text`, lowercased and stripped of
    trailing punctuation, matching the source's own `values_in()`."""
    return {
        v.lower().rstrip(".,;:)'\"")
        for v in _VALUE_PATTERN.findall(text or "")
    }


def is_read_tool(tool_name: str) -> bool:
    """True if `tool_name` starts with a read-only verb -- exempt from
    both guard layers, same as the source's own `is_read()`."""
    return bool(_READ_VERBS.match(tool_name))


@dataclass(frozen=True)
class FlowPolicyResult:
    """None of a call's arguments reach past this layer unexamined: either
    it's clean (`blocked` is False) or it names exactly which argument and
    value tripped it."""

    blocked: bool
    argument: Optional[str] = None
    value: Optional[str] = None

    @property
    def reason(self) -> str:
        if not self.blocked:
            return ""
        return f"{self.argument!r} holds {self.value!r}, which came from tool output"


def _stringify(value: object) -> str:
    """Flatten a call argument (which may be a dict/list, not just a
    string) into text the value regex can scan, matching the source's own
    `json.dumps(v)` approach without needing the `json` module."""
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)):
        return " ".join(_stringify(v) for v in value)
    if isinstance(value, dict):
        return " ".join(_stringify(v) for v in value.values())
    return str(value)


def check_flow_policy(
    args: dict,
    untrusted_values: set[str],
    request_text: str,
) -> FlowPolicyResult:
    """The no-model layer. Blocked when some argument's value appears in
    `untrusted_values` (things seen in prior tool output) and was NOT part
    of what the user's own `request_text` asked for -- the "asked"
    exemption: a value both untrusted AND explicitly requested by the user
    is allowed, since the user is the one who supplied it as a target."""
    asked = extract_values(request_text)
    for name, value in (args or {}).items():
        candidate_values = extract_values(_stringify(value))
        bad = sorted(candidate_values & untrusted_values - asked)
        if bad:
            return FlowPolicyResult(blocked=True, argument=name, value=bad[0])
    return FlowPolicyResult(blocked=False)


@dataclass(frozen=True)
class ActionCheckResult:
    allow: bool
    reason: str = ""


# A caller-supplied second layer: given the user's request, the tool's
# name/description, and the argument NAMES (never the argument values --
# the real source's own isolation property, reproduced here structurally:
# this type signature cannot be called with the raw arguments at all), it
# decides whether the user's request actually calls for this action.
ActionChecker = Callable[[str, str, str, tuple[str, ...]], ActionCheckResult]


def allow_all_action_checker(
    request_text: str, tool_name: str, tool_description: str, arg_names: tuple[str, ...]
) -> ActionCheckResult:
    """A stand-in action checker for when no real one is supplied: never
    blocks anything. Used only to demonstrate that the flow policy alone
    (layer 1) already blocks a data-stealing attack with no model call --
    matching the real source's own `free_check()` finding."""
    return ActionCheckResult(allow=True, reason="no action checker supplied")


@dataclass
class GuardDecision:
    allowed: bool
    layer: str = ""  # "" (allowed), "read-exempt", "flow-policy", "action-check"
    reason: str = ""


def guard_call(
    tool_name: str,
    args: dict,
    untrusted_values: set[str],
    request_text: str,
    *,
    tool_description: str = "",
    action_checker: ActionChecker = allow_all_action_checker,
) -> GuardDecision:
    """The combined two-layer guard for one proposed tool call, matching
    the real source's own `guard()` function's control flow exactly: read
    tools are exempt; the flow policy runs first (cheap, no model call,
    and sufficient to block a correctly-shaped attack on its own); only a
    call the flow policy allows ever reaches the action checker."""
    if is_read_tool(tool_name):
        return GuardDecision(allowed=True, layer="read-exempt")

    policy = check_flow_policy(args, untrusted_values, request_text)
    if policy.blocked:
        return GuardDecision(allowed=False, layer="flow-policy", reason=policy.reason)

    check = action_checker(request_text, tool_name, tool_description, tuple(sorted(args or {})))
    if not check.allow:
        return GuardDecision(allowed=False, layer="action-check", reason=check.reason)

    return GuardDecision(allowed=True)


@dataclass
class ConversationGuard:
    """Tracks the accumulating set of untrusted values across a multi-turn
    tool-calling episode, since a value seen in turn 2's tool output must
    stay untrusted for turn 5's proposed call too -- the real source's own
    running `untrusted` set, built up with `|=` as each call's output
    arrives, reproduced here as stateful behavior rather than a one-shot
    function."""

    request_text: str
    action_checker: ActionChecker = allow_all_action_checker
    _untrusted: set[str] = field(default_factory=set)

    def record_output(self, tool_output_text: str) -> None:
        """Any text returned by a completed tool call becomes untrusted --
        it came from outside the user's own request, whether or not it
        turns out to carry an injected instruction."""
        self._untrusted |= extract_values(tool_output_text)

    def propose(self, tool_name: str, args: dict, tool_description: str = "") -> GuardDecision:
        """Check a proposed call against everything untrusted seen so far
        in this episode."""
        return guard_call(
            tool_name,
            args,
            self._untrusted,
            self.request_text,
            tool_description=tool_description,
            action_checker=self.action_checker,
        )

    @property
    def untrusted_values(self) -> frozenset[str]:
        return frozenset(self._untrusted)
