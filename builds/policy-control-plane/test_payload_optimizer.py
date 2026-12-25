"""Tests for policy/payload_optimizer.py -- Evaluator-optimizer wired
into this build's real policy set, against the REAL PolicyEvaluator (no
stand-in for the evaluator; only the generator side is scripted)."""
from __future__ import annotations

import unittest

from compressing_evaluator_optimizer import CompressionDroppedAReason
from demo_policies import POLICIES
from policy.evaluator import PolicyEvaluator
from policy.payload_optimizer import (
    optimize_payload_for_allow,
    optimize_payload_for_allow_with_compression,
    parse_last_payload_from_context,
    parse_payload_from_feedback,
)


def _reduce_contracts_by_one(initial_payload, feedback):
    if feedback is None:
        return initial_payload
    current = parse_payload_from_feedback(feedback)
    return {**current, "contracts": current["contracts"] - 1}


def _reduce_contracts_by_one_from_context(initial_payload, context_text):
    if not context_text:
        return initial_payload
    current = parse_last_payload_from_context(context_text)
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


class TestCompressingModeAgainstRealPolicyEvaluator(unittest.TestCase):
    """The opt-in compressing mode, for a long negotiation that might
    otherwise grow unbounded -- same real PolicyEvaluator, same
    contracts > 5 gate, but a negotiation long enough to actually fire a
    real compression mid-run."""

    def setUp(self):
        self.evaluator = PolicyEvaluator(POLICIES)

    def test_a_long_negotiation_fires_a_real_compression_then_still_reaches_allow(self):
        """10 -> 9 -> 8 -> 7 -> 6 (five rejections) -> 5 (accepted). With
        compress_after_consecutive_failures=3, the third straight
        rejection (contracts=8) must fire a compression before the
        fourth attempt (contracts=7) is even proposed -- not after the
        whole negotiation finishes."""
        result = optimize_payload_for_allow_with_compression(
            self.evaluator,
            agent="trading-jarvis", tool="prop-firm-mcp-server",
            operation="prop_firm_size_check",
            initial_payload={"tier": "50K", "symbol": "ES", "contracts": 10},
            propose_fn=_reduce_contracts_by_one_from_context,
            max_attempts=6,
            compress_after_consecutive_failures=3,
        )
        self.assertTrue(result.accepted, result.reason)
        self.assertEqual(result.final_output, {"tier": "50K", "symbol": "ES", "contracts": 5})
        self.assertEqual(len(result.attempts), 6)
        # exactly one compression, firing right after the 3rd rejection
        # (attempt 3, contracts=8) -- not zero, not two.
        self.assertEqual(len(result.compression_events), 1)
        self.assertEqual(result.compression_events[0].attempt_number, 3)
        self.assertEqual(result.compression_events[0].attempts_compressed, 3)
        self.assertFalse(result.compression_events[0].loss_report.is_lossy)
        # the 4th attempt's own context must be the compressed summary,
        # not the raw (now-wiped) transcript -- proof the wipe really
        # happened, not just that a CompressionEvent got recorded.
        self.assertEqual(result.attempts[3].context_given, result.compression_events[0].summary)
        self.assertIn("tried:", result.attempts[3].context_given)
        # distinguishing phrase only the compressed summary carries --
        # the raw transcript format never says this.
        self.assertIn("payload(s) tried and rejected against the real policy set", result.attempts[3].context_given)

    def test_exhaustion_in_compressing_mode_is_still_reported_honestly(self):
        result = optimize_payload_for_allow_with_compression(
            self.evaluator,
            agent="trading-jarvis", tool="prop-firm-mcp-server",
            operation="prop_firm_size_check",
            initial_payload={"tier": "50K", "symbol": "ES", "contracts": 100},
            propose_fn=_reduce_contracts_by_one_from_context,
            max_attempts=2,
            compress_after_consecutive_failures=3,
        )
        self.assertFalse(result.accepted)
        self.assertIsNone(result.final_output)
        self.assertEqual(len(result.attempts), 2)
        self.assertEqual(len(result.compression_events), 0)  # too few rejections to trigger one
        self.assertIn("REQUIRES_APPROVAL", result.attempts[-1].evaluation.feedback)

    def test_feedback_in_compressing_mode_is_really_from_the_real_evaluator(self):
        result = optimize_payload_for_allow_with_compression(
            self.evaluator,
            agent="trading-jarvis", tool="prop-firm-mcp-server",
            operation="prop_firm_size_check",
            initial_payload={"tier": "50K", "symbol": "ES", "contracts": 10},
            propose_fn=_reduce_contracts_by_one_from_context,
            max_attempts=6,
            compress_after_consecutive_failures=3,
        )
        self.assertIn("require-approval-large-size", result.attempts[0].evaluation.feedback)
        self.assertIn("allow-trading-jarvis-routine-size", result.attempts[-1].evaluation.feedback)
        # the compression itself must carry the real policy id too --
        # not a generic placeholder summary.
        self.assertIn("require-approval-large-size", result.compression_events[0].summary)

    def test_a_lossy_custom_compress_fn_is_rejected_not_silently_trusted(self):
        """Proof the verification is real: a compress_fn that throws
        away every reason (the article's own named failure mode) must
        raise CompressionDroppedAReason rather than let the negotiation
        continue on an amnesiac summary."""
        def amnesiac_compress_fn(_failed_attempts):
            return "Payload is failing."

        with self.assertRaises(CompressionDroppedAReason):
            optimize_payload_for_allow_with_compression(
                self.evaluator,
                agent="trading-jarvis", tool="prop-firm-mcp-server",
                operation="prop_firm_size_check",
                initial_payload={"tier": "50K", "symbol": "ES", "contracts": 10},
                propose_fn=_reduce_contracts_by_one_from_context,
                max_attempts=6,
                compress_after_consecutive_failures=3,
                compress_fn=amnesiac_compress_fn,
            )

    def test_default_compress_fn_dedupes_identical_reasons_across_distinct_payloads(self):
        """A direct, isolated check of the default summarizer: several
        distinct payloads rejected by the SAME real policy (identical
        `policy {id!r} ... matched` CORE reason text, since the policy's
        own reason never mentions the payload value) must collapse into
        ONE line naming every payload tried, not one line per attempt --
        real compression, not a no-op that happens to pass the loss
        check only because nothing was ever deduplicated."""
        from policy.payload_optimizer import _default_payload_compress_fn
        from compaction_loss_check import FailedAttempt

        same_core_reason = "REQUIRES_APPROVAL: policy 'require-approval-large-size' (priority=50) matched"
        attempts = [
            FailedAttempt(action="{'contracts': 8}", reason=f"{same_core_reason} | payload was {{'contracts': 8}}"),
            FailedAttempt(action="{'contracts': 7}", reason=f"{same_core_reason} | payload was {{'contracts': 7}}"),
            FailedAttempt(action="{'contracts': 6}", reason=f"{same_core_reason} | payload was {{'contracts': 6}}"),
        ]
        summary = _default_payload_compress_fn(attempts)
        self.assertEqual(summary.count("require-approval-large-size"), 1)  # one grouped line, not three
        for a in attempts:
            self.assertIn(a.action, summary)  # every distinguishing payload still named verbatim


if __name__ == "__main__":
    unittest.main()
