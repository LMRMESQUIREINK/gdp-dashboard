"""Check an MCP server's Python source for the two beginner mistakes named
in "What Is an MCP Server? Build Your First One in 15 Minutes" (Medium,
beyond-localhost, analyzed in /notes/mcp-beginner-guide-analysis.md):

1. A stray `print()` call while running over stdio transport. The article
   states this plainly: "when a server runs over stdio, standard output is
   the communication channel. A stray print() will corrupt the messages and
   the connection will silently fail." stdio is also the real, documented
   default transport for the official MCP Python SDK's `FastMCP.run()`
   (confirmed against modelcontextprotocol.io's own debugging docs), so a
   server that never sets `transport=` explicitly is still at risk.

2. A vague `@mcp.tool()` docstring. The article states this is "the single
   most common beginner mistake": "the model chooses tools based on the
   words you write in that description. A vague description gets a tool
   that's never used." The model only ever sees the tool's name, docstring,
   and input schema -- never the function body -- so a thin docstring is a
   silent failure with no error message anywhere.

Both checks reuse this project's own established "does it state a trigger
condition" heuristic from /builds/skill-md-validator/skill_md_validator.py
(TRIGGER_WORDS), copied here rather than cross-imported, per this
project's standing convention for reusing logic across build directories
-- this is a genuinely different artifact (a Python docstring on an
`@mcp.tool()`-decorated function, parsed with `ast`) from that module's
YAML-frontmatter `description` field, so a fresh, adapted copy is more
honest than importing across unrelated build directories.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# Copied from skill-md-validator's TRIGGER_WORDS (coreyhaines31/
# marketingskills' real trigger-accuracy convention), adapted for
# a decorated-function docstring rather than a YAML `description:` field.
TRIGGER_WORDS = (
    "use when", "use this", "use it", "use while", "use during",
    "triggers on", "trigger", "when the user", "use before", "use after",
    "use for", "use to", "before calling",
)

# A docstring shorter than this many words is treated as too thin to
# reliably describe when a tool applies, even if it happens to contain a
# trigger phrase (e.g. "Use this." is 2 words and says nothing concrete).
MIN_DOCSTRING_WORDS = 6


class ToolDescriptionFinding(str, Enum):
    MISSING_DOCSTRING = "missing-docstring"
    TOO_SHORT = "description-too-short"
    NO_TRIGGER_CONDITION = "no-trigger-condition"


@dataclass(frozen=True)
class ToolDescriptionReport:
    func_name: str
    lineno: int
    word_count: int
    findings: tuple
    is_good: bool = field(init=False)

    def __post_init__(self):
        object.__setattr__(self, "is_good", len(self.findings) == 0)


@dataclass(frozen=True)
class StdoutPollutionFinding:
    lineno: int
    snippet: str


@dataclass(frozen=True)
class QualityReport:
    tool_descriptions: tuple
    stdout_pollution: tuple
    stdout_check_applicable: bool
    transport: Optional[str]
    # True iff an explicit `.run(...)` call was actually found in the
    # source; False means "stdio" is the real SDK default, assumed
    # because no `.run()` call exists in this file at all (e.g. the
    # real entry point lives in a different file) -- stated honestly
    # rather than presented as read off a call that isn't there.
    transport_observed: bool


def _is_tool_decorator(dec: ast.expr) -> bool:
    """True for `@mcp.tool()`, `@mcp.tool`, `@server.tool(...)` -- any
    decorator whose attribute name is `tool`, regardless of the object
    it's called on (different servers name their FastMCP instance
    differently -- `mcp`, `server`, `app` are all real, seen conventions)."""
    target = dec.func if isinstance(dec, ast.Call) else dec
    return isinstance(target, ast.Attribute) and target.attr == "tool"


def _states_trigger_condition(docstring: str) -> bool:
    lowered = docstring.lower()
    return any(phrase in lowered for phrase in TRIGGER_WORDS)


def check_tool_descriptions(source: str) -> tuple:
    """Scan every `@mcp.tool()`-decorated function in `source` and report
    whether its docstring is missing, too short, or states no condition
    for when to use it."""
    tree = ast.parse(source)
    reports = []

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if not any(_is_tool_decorator(d) for d in node.decorator_list):
            continue

        docstring = ast.get_docstring(node)
        findings = []

        if docstring is None or not docstring.strip():
            findings.append(ToolDescriptionFinding.MISSING_DOCSTRING)
            word_count = 0
        else:
            word_count = len(docstring.split())
            if word_count < MIN_DOCSTRING_WORDS:
                findings.append(ToolDescriptionFinding.TOO_SHORT)
            if not _states_trigger_condition(docstring):
                findings.append(ToolDescriptionFinding.NO_TRIGGER_CONDITION)

        reports.append(ToolDescriptionReport(
            func_name=node.name,
            lineno=node.lineno,
            word_count=word_count,
            findings=tuple(findings),
        ))

    return tuple(reports)


def _find_run_transport(tree: ast.Module) -> tuple:
    """Look for a `<name>.run(...)` call and read its `transport=` keyword,
    if any. Returns (transport_or_None, call_found: bool). FastMCP's real
    documented default when `transport=` is omitted, or when no `.run()`
    call is found at all, is stdio -- so both cases resolve to "stdio"
    for the purpose of this check, with `call_found=False` meaning that
    default was assumed rather than read off an explicit call."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if not (isinstance(node.func, ast.Attribute) and node.func.attr == "run"):
            continue
        for kw in node.keywords:
            if kw.arg == "transport" and isinstance(kw.value, ast.Constant):
                return kw.value.value, True
        return "stdio", True  # .run() called with no transport= -> real default
    return "stdio", False  # no .run() call found at all -> assume the real default


def _print_is_safe(call: ast.Call) -> bool:
    """A print() call is safe under stdio only if it has an explicit
    `file=` keyword pointing somewhere other than stdout (the article's
    own fix: `file=sys.stderr`). No `file=` kwarg at all, or an explicit
    `file=sys.stdout`, both default to the real stdout stream."""
    for kw in call.keywords:
        if kw.arg == "file":
            if isinstance(kw.value, ast.Attribute) and kw.value.attr == "stdout":
                return False
            return True  # any other target (sys.stderr, an open file, ...) is safe
    return False


def check_stdout_pollution(source: str) -> QualityReport:
    """Scan `source` for `print()` calls that would corrupt an MCP
    server's stdio transport, and for the tool-description quality
    findings above, in one pass."""
    tree = ast.parse(source)
    transport, call_found = _find_run_transport(tree)
    applicable = transport == "stdio"

    findings = []
    if applicable:
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "print"
                and not _print_is_safe(node)
            ):
                findings.append(StdoutPollutionFinding(
                    lineno=node.lineno,
                    snippet=ast.unparse(node),
                ))

    return QualityReport(
        tool_descriptions=check_tool_descriptions(source),
        stdout_pollution=tuple(findings),
        stdout_check_applicable=applicable,
        transport=transport,
        transport_observed=call_found,
    )


def _main(argv=None) -> int:
    import argparse
    import json
    import sys as _sys

    parser = argparse.ArgumentParser(
        description="Check an MCP server's source for stdio stdout "
        "pollution and vague @mcp.tool() docstrings."
    )
    parser.add_argument("file", help="Path to the MCP server's Python source.")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    with open(args.file, "r", encoding="utf-8") as f:
        source = f.read()

    report = check_stdout_pollution(source)
    bad_tools = [t for t in report.tool_descriptions if not t.is_good]

    if args.json:
        print(json.dumps({
            "transport": report.transport,
            "transport_observed": report.transport_observed,
            "stdout_check_applicable": report.stdout_check_applicable,
            "stdout_pollution": [
                {"line": f.lineno, "snippet": f.snippet}
                for f in report.stdout_pollution
            ],
            "tool_descriptions": [
                {
                    "func": t.func_name,
                    "line": t.lineno,
                    "word_count": t.word_count,
                    "findings": [f.value for f in t.findings],
                }
                for t in report.tool_descriptions
            ],
        }, indent=2))
    else:
        observed_note = "" if report.transport_observed else " (assumed default, no .run() call found)"
        print(f"Transport: {report.transport!r}{observed_note} "
              f"(stdout check {'applies' if report.stdout_check_applicable else 'does not apply'})")
        if report.stdout_pollution:
            print(f"\n{len(report.stdout_pollution)} stdout-pollution risk(s):")
            for f in report.stdout_pollution:
                print(f"  line {f.lineno}: {f.snippet}")
        if bad_tools:
            print(f"\n{len(bad_tools)} tool description issue(s):")
            for t in bad_tools:
                names = ", ".join(f.value for f in t.findings)
                print(f"  {t.func_name} (line {t.lineno}): {names}")
        if not report.stdout_pollution and not bad_tools:
            print("\nClean: no stdout-pollution risk, all tool descriptions look usable.")

    return 1 if (report.stdout_pollution or bad_tools) else 0


if __name__ == "__main__":
    import sys as _sys

    raise SystemExit(_main(_sys.argv[1:]))
