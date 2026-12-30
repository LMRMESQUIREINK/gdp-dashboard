"""Tests for policy/audit_orchestrator.py -- Orchestrator-workers wired
into this build's real policy set."""
from __future__ import annotations

import unittest

from demo_policies import POLICIES
from policy.audit_orchestrator import ComplianceReport, audit_policy_domain
from policy.evaluator import PolicyEvaluator
from policy.model import Effect, Policy


class TestAuditOrchestratorAgainstRealPolicies(unittest.TestCase):
    def setUp(self):
        self.evaluator = PolicyEvaluator(POLICIES)

    def test_real_demo_policies_audit(self):
        result = audit_policy_domain(self.evaluator, POLICIES)
        self.assertTrue(result.ok, result.reason)
        report: ComplianceReport = result.synthesized
        # demo_policies.py defines exactly one distinct (agent, tool,
        # operation) selector (trading-jarvis / prop-firm-mcp-server /
        # prop_firm_size_check), covered by two policies.
        self.assertEqual(report.operations_audited, 1)
        audit = next(iter(report.audits.values()))
        self.assertEqual(audit.agent, "trading-jarvis")
        self.assertEqual(audit.tool, "prop-firm-mcp-server")
        self.assertEqual(audit.operation, "prop_firm_size_check")
        # under an EMPTY context, the low-priority baseline ALLOW policy
        # wins (the REQUIRES_APPROVAL policy's condition, contracts > 5,
        # can't match with no "contracts" key present)
        self.assertEqual(audit.default_effect, Effect.ALLOW)
        # but this operation DOES carry a real approval gate for some inputs
        self.assertTrue(audit.has_approval_gate)
        self.assertFalse(audit.has_deny_rule)
        self.assertEqual(report.default_allow_count, 1)
        self.assertEqual(report.default_deny_count, 0)
        self.assertEqual(report.operations_with_no_approval_gate_anywhere, [])

    def test_subtask_count_grows_when_a_new_operation_is_registered(self):
        """Proves the breakdown is genuinely DYNAMIC: adding a brand new
        operation to the policy set (nothing hardcoded about it anywhere
        in audit_orchestrator.py) changes the number of subtasks the very
        next audit produces, with no code change needed."""
        extra_policy = Policy(
            id="allow-a-second-operation", name="allow a second op",
            effect=Effect.ALLOW, priority=10,
            agent="trading-jarvis", tool="prop-firm-mcp-server",
            operation="prop_firm_session_report", condition=None,
        )
        widened_policies = POLICIES + [extra_policy]
        evaluator = PolicyEvaluator(widened_policies)

        result_before = audit_policy_domain(self.evaluator, POLICIES)
        result_after = audit_policy_domain(evaluator, widened_policies)

        self.assertEqual(result_before.synthesized.operations_audited, 1)
        self.assertEqual(result_after.synthesized.operations_audited, 2)
        ops_after = {a.operation for a in result_after.synthesized.audits.values()}
        self.assertIn("prop_firm_size_check", ops_after)
        self.assertIn("prop_firm_session_report", ops_after)

    def test_an_operation_with_no_gate_at_all_is_flagged(self):
        """A real negative control: an operation that only ever has an
        ALLOW policy, with no REQUIRES_APPROVAL or DENY policy anywhere
        for it, must show up in operations_with_no_approval_gate_anywhere
        -- proving the detector isn't vacuously quiet."""
        ungated_policy = Policy(
            id="always-allow-ungated-op", name="always allow, no gate",
            effect=Effect.ALLOW, priority=10,
            agent="trading-jarvis", tool="prop-firm-mcp-server",
            operation="prop_firm_compare_sizes", condition=None,
        )
        policies = [ungated_policy]
        evaluator = PolicyEvaluator(policies)
        result = audit_policy_domain(evaluator, policies)
        self.assertEqual(
            result.synthesized.operations_with_no_approval_gate_anywhere,
            ["prop_firm_compare_sizes"],
        )


if __name__ == "__main__":
    unittest.main()
