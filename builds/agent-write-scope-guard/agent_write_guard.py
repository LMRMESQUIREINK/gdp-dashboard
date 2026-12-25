"""
A real Claude Code PreToolUse hook enforcing "only one named agent may write
to a protected set of paths" -- as a hard DENY, not merely a warning.

This closes a specific gap found while analyzing a Medium article ("Spec-
Driven, Agentic UI Automation with Playwright and Claude Code," Selvaganesan
Thangavelu): the article states, as an "honest limit," that "a hook can't
tell which agent called it," and therefore restricts its own hooks to
warning rather than blocking for anything but a hard-coded secret-guard
case -- the article's stated rule "Only one agent can create or change a
spec" is consequently enforced only by a rule in an agent's own
instructions plus a human stop-and-ask, with the hook itself only a
"backstop" that warns.

Checked directly against Claude Code's real, current hook documentation
(code.claude.com/docs/en/hooks) rather than taken on the article's word:
the claim is false. A PreToolUse hook's input DOES carry `agent_id` and
`agent_type`, identifying the specific subagent (if any) that is making the
tool call. This script is the real, working counter-example: a PreToolUse
hook that reads `agent_type` and genuinely DENIES a Write/Edit under a
protected path unless the call came from an explicitly authorized agent --
using the real, current, non-deprecated hook decision contract
(`hookSpecificOutput.permissionDecision`), not the deprecated top-level
`decision`/`reason` fields.

Scope, stated plainly:
- Only Write and Edit are covered (both have a real, documented, always-
  absolute `tool_input.file_path`, confirmed directly against the docs).
  NotebookEdit's own file-path field was not confirmed from the same
  documentation pass and is deliberately left out rather than guessed at.
- This script only ever emits a `deny` decision. It never emits `allow`,
  which would actively skip Claude Code's own normal permission prompt --
  a stronger, more invasive effect than this guard is meant to have. For
  every call it isn't specifically denying, it stays silent (exit 0, no
  output), which the docs confirm means "the tool call continues through
  the normal [permission] flow" -- exactly as if this hook weren't
  installed at all.
- Path matching is intentionally narrow: a pattern ending in "/**" matches
  anywhere under that directory (substring match against the normalized,
  always-absolute real path); anything else is matched with `fnmatch`
  against the path's final segment. This is not a general-purpose glob
  engine.
- The docs do not state whether `agent_id`/`agent_type` are present or
  absent for a tool call made directly by the main session (as opposed to
  a subagent). This script treats "no agent_type at all" the same as "the
  wrong agent_type": denied, since a direct main-session edit to a
  protected path is exactly as much a violation of "only one agent may
  change a spec" as a different subagent doing it.
"""

from __future__ import annotations

import fnmatch
import json
import sys
from dataclasses import dataclass, field as dataclass_field
from typing import Dict, List, Optional, Set

DEFAULT_PROTECTED_TOOLS = ("Write", "Edit")


@dataclass
class ScopeConfig:
    protected_patterns: List[str]
    authorized_agent_types: Set[str]
    protected_tools: tuple = DEFAULT_PROTECTED_TOOLS


def _normalize(path: str) -> str:
    return path.replace("\\", "/")


def path_matches(file_path: str, pattern: str) -> bool:
    """A pattern ending in '/**' matches anywhere under that directory
    (substring match, since the real hook path is always absolute and the
    project root isn't known in advance). Anything else is matched against
    the final path segment with fnmatch."""
    normalized = _normalize(file_path)
    if pattern.endswith("/**"):
        prefix = pattern[: -len("/**")].strip("/")
        return f"/{prefix}/" in f"/{normalized.strip('/')}/"
    return fnmatch.fnmatch(normalized.rsplit("/", 1)[-1], pattern)


def path_matches_any(file_path: str, patterns: List[str]) -> bool:
    return any(path_matches(file_path, p) for p in patterns)


def decide(payload: Dict, config: ScopeConfig) -> Optional[Dict]:
    """Return a hookSpecificOutput dict to deny the call, or None to defer
    to Claude Code's normal permission flow (the hook stays silent)."""
    tool_name = payload.get("tool_name")
    if tool_name not in config.protected_tools:
        return None

    tool_input = payload.get("tool_input") or {}
    file_path = tool_input.get("file_path")
    if not file_path:
        return None

    if not path_matches_any(file_path, config.protected_patterns):
        return None

    agent_type = payload.get("agent_type")
    if agent_type in config.authorized_agent_types:
        return None

    who = f"agent_type={agent_type!r}" if agent_type else "the main session (no agent_type present)"
    reason = (
        f"{file_path} is a protected path; only "
        f"{sorted(config.authorized_agent_types)} may write there via {tool_name}, "
        f"but this call came from {who}."
    )
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def default_config() -> ScopeConfig:
    """Matches the article's own stated rule: 'Only one agent can create or
    change a spec, so every change goes through one set of rules.'"""
    return ScopeConfig(
        protected_patterns=["workspace/specs/**", "workspace/selectors/**"],
        authorized_agent_types={"spec-writer"},
    )


def run(stdin_text: str, config: Optional[ScopeConfig] = None) -> int:
    config = config or default_config()
    try:
        payload = json.loads(stdin_text)
    except json.JSONDecodeError as exc:
        sys.stderr.write(f"agent_write_guard: invalid JSON on stdin: {exc}\n")
        return 0  # fail open: never block on a malformed/unexpected payload

    output = decide(payload, config)
    if output is not None:
        print(json.dumps(output))
    return 0


if __name__ == "__main__":
    raw = sys.stdin.read()
    sys.exit(run(raw))
