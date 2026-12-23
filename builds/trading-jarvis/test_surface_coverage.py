"""Standing cross-surface coverage test for trading-jarvis's prop-firm
operations.

Built from /builds/surface-coverage-guard/coverage_map.py (copied in
unmodified below this file, same cross-build convention as
memory_layer.py/persistence.py/okf_navigator.py already in this directory).
That build extracted a generalized checker from vincanger/linkly-api-mcp-cli's
own test suite (src/mcp/parity.test.ts, tests/cliParity.test.ts) and proved
it once against this project's own real, already-deliberate three-way
asymmetry across jarvis_orchestrator.py's Claude tools,
prop-firm-mcp-server's MCP tools, and run_strategy.py's CLI flags.

This file turns that one-off proof into a standing test: every real source
list below is read from the live artifact (an actual Python import, a real
`--help` subprocess call, or a grep of the sibling build's own test
assertion) rather than retyped by hand, the same "measure the real source,
never trust memory" discipline linkly-api-mcp-cli's own parity.test.ts
applies to its own waspOperationNames(). If a future round adds a Claude
tool, an MCP tool, or a CLI flag without updating the map below, this fails.

Run directly: python3 test_surface_coverage.py
"""
import re
import subprocess
import sys
from pathlib import Path

import jarvis_orchestrator as jo
from coverage_map import audit_coverage, check_mapped_targets_exist, check_source_coverage

passed = 0
failed = 0


def check(condition, description, detail=None):
    global passed, failed
    if condition:
        passed += 1
        print(f"ok   - {description}")
    else:
        failed += 1
        print(f"FAIL - {description}")
        if detail is not None:
            print(f"       {detail}")


HERE = Path(__file__).resolve().parent


def real_claude_prop_firm_tools() -> list[str]:
    """Live-imported, not grepped: the real TOOLS list this process just loaded."""
    return sorted(name for name in (t["name"] for t in jo.TOOLS) if name.startswith("prop_firm_"))


def real_mcp_prop_firm_tools() -> list[str]:
    """Grepped from the sibling build's own real test assertion -- the same
    'read the real source, never retype it' discipline this checker's own
    source (linkly-api-mcp-cli's waspOperationNames()) uses on itself."""
    mcp_test = HERE.parent / "prop-firm-mcp-server" / "test_client.py"
    text = mcp_test.read_text()
    match = re.search(r"names == \{(.*?)\}", text, re.DOTALL)
    if not match:
        raise RuntimeError(
            "couldn't find the real tool-set assertion in "
            "prop-firm-mcp-server/test_client.py -- that file's own shape "
            "has changed; update the regex, don't hardcode a list instead."
        )
    return sorted(re.findall(r'"(prop_firm_[a-z_]+)"', match.group(1)))


def real_cli_prop_firm_action_flags() -> list[str]:
    """A live subprocess --help call against the real argparse parser, since
    run_strategy.py builds it inline under `if __name__ == '__main__'`, not
    in an importable function -- the real, current CLI surface, not a
    remembered one."""
    result = subprocess.run(
        [sys.executable, str(HERE / "run_strategy.py"), "--help"],
        capture_output=True, text=True, timeout=30,
    )
    all_flags = sorted(set(re.findall(r"^\s{2}(--prop-[a-z-]+)\b", result.stdout, re.MULTILINE)))
    source = (HERE / "run_strategy.py").read_text()
    action_flags = []
    for flag in all_flags:
        # Only the action-selector flags (action="store_true") count as
        # "operations" here; --prop-tier/--prop-symbol/etc. are parameters,
        # not a fourth surface's exposed operation list.
        if re.search(re.escape(flag) + r'["\'][^\n]*?action="store_true"', source):
            action_flags.append(flag)
    return sorted(action_flags)


# --- The hand-maintained coverage map, exactly like Linkly's own
# OPERATION_COVERAGE/MCP_ONLY_TOOLS/TOOL_TO_CLI -- source id -> target id,
# or an explained exclusion requiring real reasoning text.

CLAUDE_TO_MCP = {
    "prop_firm_size_check": "prop_firm_size_check",
    "prop_firm_session_report": "prop_firm_session_report",
    "prop_firm_pass_probability": "prop_firm_pass_probability",
}

MCP_TO_CLAUDE = {
    "prop_firm_size_check": "prop_firm_size_check",
    "prop_firm_session_report": "prop_firm_session_report",
    "prop_firm_pass_probability": "prop_firm_pass_probability",
    "prop_firm_compare_sizes": "claude-tool-excluded: deliberately CLI-only (CLAUDE.md), its "
        "{contracts:(avg_pnl,pnl_std)} input shape fits a CLI's repeated-flag list better than one NL tool call",
    "prop_firm_refresh_compare_sizes": "claude-tool-excluded: app-only tool (visibility=[\"app\"]), "
        "never shown to the model's tool list at all",
}

MCP_TO_CLI = {
    "prop_firm_size_check": "--prop-size-check",
    "prop_firm_session_report": "--prop-session",
    "prop_firm_pass_probability": "--prop-pass-prob",
    "prop_firm_compare_sizes": "--prop-compare",
    "prop_firm_refresh_compare_sizes": "cli-excluded: exists only to back the MCP Apps UI resource's "
        "own refresh button, no standalone CLI use",
}


if __name__ == "__main__":
    claude_tools = real_claude_prop_firm_tools()
    mcp_tools = real_mcp_prop_firm_tools()
    cli_flags = real_cli_prop_firm_action_flags()

    check(claude_tools == ["prop_firm_pass_probability", "prop_firm_session_report", "prop_firm_size_check"],
          "jarvis_orchestrator.py really exposes exactly 3 real prop_firm_* Claude tools",
          claude_tools)
    check(mcp_tools == ["prop_firm_compare_sizes", "prop_firm_pass_probability",
                        "prop_firm_refresh_compare_sizes", "prop_firm_session_report", "prop_firm_size_check"],
          "prop-firm-mcp-server really exposes exactly 5 real MCP tools",
          mcp_tools)
    check(cli_flags == ["--prop-compare", "--prop-pass-prob", "--prop-session", "--prop-size-check"],
          "run_strategy.py really exposes exactly 4 real --prop-* action flags",
          cli_flags)

    claude_to_mcp_findings = (
        check_source_coverage(claude_tools, CLAUDE_TO_MCP)
        + check_mapped_targets_exist(CLAUDE_TO_MCP, mcp_tools, "claude-tool-excluded: ")
    )
    check(claude_to_mcp_findings == [],
          "Claude tools -> MCP tools: every real Claude prop_firm tool maps to a real MCP tool, no drift",
          claude_to_mcp_findings)

    mcp_to_claude_findings = audit_coverage(
        source_ids=mcp_tools,
        mapping=MCP_TO_CLAUDE,
        target_ids=claude_tools,
        exclusion_prefix="claude-tool-excluded: ",
    )
    check(mcp_to_claude_findings == [],
          "MCP tools -> Claude tools: every real MCP tool is mapped or explained, no drift",
          mcp_to_claude_findings)

    mcp_to_cli_findings = audit_coverage(
        source_ids=mcp_tools,
        mapping=MCP_TO_CLI,
        target_ids=cli_flags,
        exclusion_prefix="cli-excluded: ",
    )
    check(mcp_to_cli_findings == [],
          "MCP tools -> CLI flags: every real MCP tool is mapped or explained, no drift",
          mcp_to_cli_findings)

    # Prove the checker actually fires on a real-shaped regression, not just
    # that it stays quiet on data that's already correct -- the same
    # planted-drift discipline surface-coverage-guard's own test suite uses.
    drifted_mapping = dict(CLAUDE_TO_MCP)
    drifted_mapping["prop_firm_size_check"] = "prop_firm_check_size"  # pretend it got renamed, map not updated
    drift_findings = check_mapped_targets_exist(drifted_mapping, mcp_tools, "claude-tool-excluded: ")
    check(any(f.kind == "missing_target" for f in drift_findings),
          "planted drift (a renamed tool with a stale map entry) is actually caught, not silently passed")

    print(f"\n{passed} passed, {failed} failed.")
    if failed:
        sys.exit(1)
