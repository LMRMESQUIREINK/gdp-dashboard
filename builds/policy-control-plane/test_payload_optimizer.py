"""Tests for policy/payload_optimizer.py -- Evaluator-optimizer wired
into this build's real policy set, against the REAL PolicyEvaluator (no
stand-in for the evaluator; only the generator side is scripted)."""
from __future__ import annotations

import unittest

from demo_policies import POLICIES
from policy.evaluator import PolicyEvaluator
from policy.payload_optimizer import optimize_payload_for_allow, parse_payload_from_feedback


def _reduce_contracts_by_one(initial_payload, feedback):
    if feedback is None:
        return initial_payload
    current = parse_payload_from_feedback(feedback)
    return {**current, "contracts": current["contracts"] - 1}


class TestPayloadOptimizerAgainstRealPolicyEvaluator(unittest.TestCase):
    def setUp(self):
        self.evaluator = PolicyEvaluator(POLICIES)

    def test_optimizer_finds_an_allow_payload_by_reducing_contracts(self):
        """contracts > 5 trips the real REQUIRES_APPROVAL policy in
        demo_policies.py; starting at 8 and reducing by 1 on every
        rejection must land exactly on contracts=5 (the first value that
        is NOT > 5) to reach ALLOW."""
        result = optimize_payload_for_allow(
            self.evaluator,
            agent="trading-jarvis", tool="prop-firm-mcp-server",
            operation="prop_firm_size_check",
            initial_payload={"tier": "50K", "symbol": "ES", "contracts": 8},
            propose_fn=_reduce_contracts_by_one,
            max_attempts=6,
        )
        self.assertTrue(result.accepted, result.reason)
        self.assertEqual(result.final_output, {"tier": "50K", "symbol": "ES", "contracts": 5})
        # 8 -> 7 -> 6 -> 5: three rejected attempts, then the accepted one = 4 total
        self.assertEqual(len(result.attempts), 4)
        self.assertFalse(result.attempts[0].evaluation.accepted)
        self.assertIn("REQUIRES_APPROVAL", result.attempts[0].evaluation.feedback)
        self.assertTrue(result.attempts[-1].evaluation.accepted)

    def test_already_allowed_payload_accepts_on_first_attempt(self):
        result = optimize_payload_for_allow(
            self.evaluator,
            agent="trading-jarvis", tool="prop-firm-mcp-server",
            operation="prop_firm_size_check",
            initial_payload={"tier": "50K", "symbol": "ES", "contracts": 1},
            propose_fn=_reduce_contracts_by_one,
            max_attempts=3,
        )
        self.assertTrue(result.accepted)
        self.assertEqual(len(result.attempts), 1)

    def test_exhaustion_is_reported_honestly_not_silently_as_success(self):
        """Too few attempts to climb down from a very large contracts
        count must come back as a named failure, never a silent "success"
        on a payload that's still gated."""
        result = optimize_payload_for_allow(
            self.evaluator,
            agent="trading-jarvis", tool="prop-firm-mcp-server",
            operation="prop_firm_size_check",
            initial_payload={"tier": "50K", "symbol": "ES", "contracts": 100},
            propose_fn=_reduce_contracts_by_one,
            max_attempts=2,
        )
        self.assertFalse(result.accepted)
        self.assertIsNone(result.final_output)
        self.assertEqual(len(result.attempts), 2)
        self.assertIn("REQUIRES_APPROVAL", result.reason)

    def test_feedback_is_really_from_the_real_evaluator_not_fabricated(self):
        """The feedback text must name the real policy id that fired --
        proof this is the actual PolicyEvaluator deciding, not a stub
        standing in for it."""
        result = optimize_payload_for_allow(
            self.evaluator,
            agent="trading-jarvis", tool="prop-firm-mcp-server",
            operation="prop_firm_size_check",
            initial_payload={"tier": "50K", "symbol": "ES", "contracts": 8},
            propose_fn=_reduce_contracts_by_one,
            max_attempts=6,
        )
        self.assertIn("require-approval-large-size", result.attempts[0].evaluation.feedback)
        self.assertIn("allow-trading-jarvis-routine-size", result.attempts[-1].evaluation.feedback)


if __name__ == "__main__":
    unittest.main()
