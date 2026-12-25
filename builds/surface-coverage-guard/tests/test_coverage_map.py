import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from coverage_map import (
    audit_coverage,
    check_mapped_targets_exist,
    check_property_agreement,
    check_property_agreement_batch,
    check_source_coverage,
    check_target_accounting,
)
import fixtures as F


class TestCheckSourceCoverage(unittest.TestCase):
    def test_exact_match_is_clean(self):
        self.assertEqual(check_source_coverage(["a", "b"], {"a": "x", "b": "y"}), [])

    def test_missing_source_is_reported(self):
        findings = check_source_coverage(["a", "b"], {"a": "x"})
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "missing_source_mapping")
        self.assertEqual(findings[0].identifier, "b")

    def test_stale_mapping_is_reported(self):
        findings = check_source_coverage(["a"], {"a": "x", "ghost": "y"})
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "stale_source_mapping")
        self.assertEqual(findings[0].identifier, "ghost")

    def test_both_directions_at_once(self):
        findings = check_source_coverage(["a", "b"], {"a": "x", "ghost": "y"})
        kinds = sorted(f.kind for f in findings)
        self.assertEqual(kinds, ["missing_source_mapping", "stale_source_mapping"])


class TestCheckMappedTargetsExist(unittest.TestCase):
    PREFIX = "excluded: "

    def test_real_target_passes(self):
        findings = check_mapped_targets_exist({"a": "x"}, ["x", "y"], self.PREFIX)
        self.assertEqual(findings, [])

    def test_missing_target_is_reported(self):
        findings = check_mapped_targets_exist({"a": "z"}, ["x", "y"], self.PREFIX)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "missing_target")

    def test_excluded_with_real_reason_passes(self):
        findings = check_mapped_targets_exist(
            {"a": "excluded: this is a real, long enough explanation"}, ["x"], self.PREFIX,
        )
        self.assertEqual(findings, [])

    def test_excluded_with_thin_reason_is_reported(self):
        findings = check_mapped_targets_exist({"a": "excluded: nope"}, ["x"], self.PREFIX, min_reason_len=10)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "thin_exclusion_reason")

    def test_excluded_value_is_never_checked_against_target_list(self):
        # A real exclusion should never be mistaken for a missing target,
        # even if its reason text happens to not resemble any target id.
        findings = check_mapped_targets_exist(
            {"a": "excluded: nothing here resembles a target id at all"}, ["x", "y"], self.PREFIX,
        )
        self.assertEqual(findings, [])


class TestCheckTargetAccounting(unittest.TestCase):
    PREFIX = "excluded: "

    def test_fully_accounted_is_clean(self):
        mapping = {"a": "x", "b": "excluded: a real reason this has no source mapping"}
        findings = check_target_accounting(["x", "y"], mapping, self.PREFIX, {"y": "a real reason y stands alone"})
        self.assertEqual(findings, [])

    def test_unaccounted_target_is_reported(self):
        findings = check_target_accounting(["x", "y"], {"a": "x"}, self.PREFIX, {})
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "unaccounted_target")
        self.assertEqual(findings[0].identifier, "y")

    def test_stale_exception_is_reported(self):
        findings = check_target_accounting(
            ["x"], {"a": "x"}, self.PREFIX, {"ghost": "a real reason that is long enough"},
        )
        self.assertEqual([f.kind for f in findings], ["stale_exception"])

    def test_thin_exception_reason_is_reported(self):
        findings = check_target_accounting(["x", "y"], {"a": "x"}, self.PREFIX, {"y": "nope"})
        self.assertEqual([f.kind for f in findings], ["thin_exclusion_reason"])


class TestCheckPropertyAgreement(unittest.TestCase):
    def test_agreement_is_clean(self):
        self.assertIsNone(check_property_agreement("op", {"rest": True, "mcp": True, "cli": True}))

    def test_disagreement_is_reported(self):
        finding = check_property_agreement("op", {"rest": True, "mcp": False, "cli": True})
        self.assertIsNotNone(finding)
        self.assertEqual(finding.kind, "property_mismatch")
        self.assertIn("rest=True", finding.detail)
        self.assertIn("mcp=False", finding.detail)

    def test_none_surface_is_skipped_not_treated_as_false(self):
        # A surface that doesn't define the operation at all (None) must never
        # be read as "this surface says it's not destructive" - that would be
        # a coverage gap, not a genuine disagreement about destructiveness.
        self.assertIsNone(check_property_agreement("op", {"rest": None, "mcp": True, "cli": True}))

    def test_single_defined_surface_cannot_disagree_with_itself(self):
        self.assertIsNone(check_property_agreement("op", {"rest": None, "mcp": None, "cli": True}))

    def test_batch_reports_only_mismatches(self):
        table = {
            "clean_op": {"rest": True, "mcp": True},
            "bad_op": {"rest": False, "mcp": True},
        }
        findings = check_property_agreement_batch(table)
        self.assertEqual([f.identifier for f in findings], ["bad_op"])


class TestRealLinklyWaspToMcp(unittest.TestCase):
    """Reproduces src/mcp/parity.test.ts's real OPERATION_COVERAGE / MCP_ONLY_TOOLS
    exactly, cloned fresh from github.com/vincanger/linkly-api-mcp-cli. The real
    TypeScript test suite passes on this data; this Python reimplementation must
    reach the identical clean verdict on the identical real data, not merely on a
    synthetic stand-in."""

    def test_clean_on_real_linkly_data(self):
        findings = audit_coverage(
            source_ids=F.LINKLY_WASP_OPERATIONS,
            mapping=F.LINKLY_OPERATION_COVERAGE,
            target_ids=F.LINKLY_MCP_TOOLS,
            exclusion_prefix="dashboard-only: ",
            extra_exceptions=F.LINKLY_MCP_ONLY_TOOLS,
        )
        self.assertEqual(findings, [], f"unexpected findings against real, passing Linkly data: {findings}")

    def test_planted_drift_is_actually_caught(self):
        """Prove the detector fires before trusting the clean result above:
        rename one real MCP tool (as if a developer renamed list_links without
        updating the coverage map) and confirm the checker catches it."""
        drifted_mapping = dict(F.LINKLY_OPERATION_COVERAGE)
        drifted_mapping["getLinks"] = "list_all_links"  # renamed tool, map not updated
        findings = audit_coverage(
            source_ids=F.LINKLY_WASP_OPERATIONS,
            mapping=drifted_mapping,
            target_ids=F.LINKLY_MCP_TOOLS,  # "list_links" still the real tool name
            exclusion_prefix="dashboard-only: ",
            extra_exceptions=F.LINKLY_MCP_ONLY_TOOLS,
        )
        kinds = [f.kind for f in findings]
        self.assertIn("missing_target", kinds)  # "list_all_links" doesn't exist
        self.assertIn("unaccounted_target", kinds)  # real "list_links" now orphaned
        # restore (fixtures module-level data is shared across tests; defensive)
        self.assertEqual(F.LINKLY_OPERATION_COVERAGE["getLinks"], "list_links")

    def test_planted_missing_operation_is_caught(self):
        """Simulate a new Wasp operation added with no coverage-map entry at all."""
        findings = audit_coverage(
            source_ids=F.LINKLY_WASP_OPERATIONS + ["bulkImportLinks"],
            mapping=F.LINKLY_OPERATION_COVERAGE,
            target_ids=F.LINKLY_MCP_TOOLS,
            exclusion_prefix="dashboard-only: ",
            extra_exceptions=F.LINKLY_MCP_ONLY_TOOLS,
        )
        self.assertEqual([f.identifier for f in findings], ["bulkImportLinks"])
        self.assertEqual(findings[0].kind, "missing_source_mapping")


class TestRealLinklyMcpToCli(unittest.TestCase):
    """Reproduces tests/cliParity.test.ts's real TOOL_TO_CLI. Deliberately uses
    only the two directional checks that test actually asserts - the CLI's
    real "auth login"/"auth logout" commands (manifest.ts: tool: null) have no
    MCP-tool backing at all, and the real test suite never requires full
    reverse accounting of CLI commands, so check_target_accounting is not
    applied here. Applying it anyway would be a false positive this module
    must not manufacture."""

    def test_clean_on_real_linkly_data_two_directions(self):
        source_findings = check_source_coverage(F.LINKLY_MCP_TOOLS, F.LINKLY_TOOL_TO_CLI)
        target_findings = check_mapped_targets_exist(F.LINKLY_TOOL_TO_CLI, F.LINKLY_CLI_COMMANDS, "no-cli: ")
        self.assertEqual(source_findings, [])
        self.assertEqual(target_findings, [])

    def test_full_target_accounting_would_false_positive_on_auth_commands(self):
        """Demonstrates directly why the third check is skipped for this pair:
        "auth login"/"auth logout" are real, legitimate CLI commands with no
        backing tool and no exception entry, so forcing target_accounting here
        produces exactly 2 findings for behavior the real Linkly test suite
        considers correct, not a bug."""
        findings = check_target_accounting(F.LINKLY_CLI_COMMANDS, F.LINKLY_TOOL_TO_CLI, "no-cli: ", {})
        identifiers = sorted(f.identifier for f in findings)
        self.assertEqual(identifiers, ["auth login", "auth logout"])


class TestRealLinklyDestructiveAgreement(unittest.TestCase):
    """Reproduces tests/destructiveFlags.test.ts's real cross-surface agreement
    table: OpenAPI x-destructive, MCP destructiveHint, CLI --yes requirement."""

    def test_clean_on_real_destructive_flags_table(self):
        findings = check_property_agreement_batch(F.LINKLY_DESTRUCTIVE_AGREEMENT)
        self.assertEqual(findings, [])

    def test_planted_disagreement_is_caught(self):
        """Simulate a developer marking a tool destructiveHint=true in the MCP
        registry without updating the OpenAPI document or the CLI's --yes
        requirement - exactly the drift destructiveFlags.test.ts exists to
        catch."""
        drifted = dict(F.LINKLY_DESTRUCTIVE_AGREEMENT)
        drifted["updateLink"] = {"openapi": False, "mcp": True, "cli": False}
        findings = check_property_agreement_batch(drifted)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].identifier, "updateLink")
        self.assertEqual(findings[0].kind, "property_mismatch")


class TestRealTradingJarvisThreeSurfaceAsymmetry(unittest.TestCase):
    """This project's own real, deliberate three-way asymmetry across
    builds/trading-jarvis/jarvis_orchestrator.py (3 Claude tools),
    builds/prop-firm-mcp-server/server.py (5 MCP tools), and
    builds/trading-jarvis/run_strategy.py (4 CLI action flags) - confirmed by
    direct grep of the real files, not assumed from CLAUDE.md's prose. Proves
    this module correctly reads a real, intentional design decision as clean,
    not as drift."""

    def test_claude_tools_to_mcp_tools_is_clean(self):
        # All 3 Claude tools exist verbatim on the MCP surface; the MCP
        # surface is a strict superset here, so full target accounting
        # would be wrong in this direction too (2 real MCP tools have no
        # Claude-tool counterpart by design) - same asymmetry class as
        # Linkly's MCP->CLI pair, just in the opposite direction.
        source_findings = check_source_coverage(F.JARVIS_CLAUDE_TOOLS, F.JARVIS_CLAUDE_TO_MCP)
        target_findings = check_mapped_targets_exist(F.JARVIS_CLAUDE_TO_MCP, F.JARVIS_MCP_TOOLS, "claude-tool-excluded: ")
        self.assertEqual(source_findings, [])
        self.assertEqual(target_findings, [])

    def test_mcp_tools_to_claude_tools_full_accounting_is_clean(self):
        # Here the MCP tool list is the source and every one of its 5 tools
        # must be accounted for - either mapped to a real Claude tool, or
        # excluded with the real, CLAUDE.md-documented reason.
        findings = audit_coverage(
            source_ids=F.JARVIS_MCP_TOOLS,
            mapping=F.JARVIS_MCP_TO_CLAUDE,
            target_ids=F.JARVIS_CLAUDE_TOOLS,
            exclusion_prefix="claude-tool-excluded: ",
        )
        self.assertEqual(findings, [])

    def test_mcp_tools_to_cli_flags_is_clean(self):
        findings = audit_coverage(
            source_ids=F.JARVIS_MCP_TOOLS,
            mapping=F.JARVIS_MCP_TO_CLI,
            target_ids=F.JARVIS_CLI_FLAGS,
            exclusion_prefix="cli-excluded: ",
        )
        self.assertEqual(findings, [])

    def test_planted_fourth_claude_tool_without_mcp_backing_is_caught(self):
        """If someone added a 4th Claude tool that was never wired into the
        real MCP server, this must fire - the exact drift class this module
        exists to catch before it ships, demonstrated against this project's
        own real surface set rather than only Linkly's."""
        drifted_claude_tools = F.JARVIS_CLAUDE_TOOLS + ["prop_firm_margin_check"]
        drifted_mapping = dict(F.JARVIS_CLAUDE_TO_MCP)
        findings = check_source_coverage(drifted_claude_tools, drifted_mapping)
        self.assertEqual([f.identifier for f in findings], ["prop_firm_margin_check"])
        self.assertEqual(findings[0].kind, "missing_source_mapping")


if __name__ == "__main__":
    unittest.main()
