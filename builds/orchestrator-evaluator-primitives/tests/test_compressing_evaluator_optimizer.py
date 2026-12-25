import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from compaction_loss_check import FailedAttempt
from compressing_evaluator_optimizer import (
    CompressionDroppedAReason,
    run_compressing_evaluator_optimizer,
)
from evaluator_optimizer import Evaluation


def _always_fail_generate(task, context_text):
    """A deterministic generator that never produces an accepted output
    -- used for the mechanics tests, where what matters is the context
    growth/compression bookkeeping, not whether the generator is clever."""
    return len(context_text)  # the output itself is irrelevant here


def _always_reject_evaluate(task, output):
    return Evaluation(accepted=False, feedback=f"output {output} rejected because of a distinct bug")


def _preserving_compress_fn(history: list[FailedAttempt]) -> str:
    """A real, honest compression: concatenates every reason's own
    text, so nothing from any prior attempt is lost."""
    return " ; ".join(a.reason for a in history)


def _lossy_compress_fn(history: list[FailedAttempt]) -> str:
    """A compress_fn that drops every real reason -- the exact failure
    mode the article warns about ("the system starts fresh" on a
    summary that actually remembers nothing)."""
    return "previous attempts failed, trying again"


class TestContextGrowsBeforeCompression(unittest.TestCase):
    def test_context_text_length_strictly_increases_before_the_threshold(self):
        result = run_compressing_evaluator_optimizer(
            task="x",
            generate_fn=_always_fail_generate,
            evaluate_fn=_always_reject_evaluate,
            compress_fn=_preserving_compress_fn,
            max_attempts=2,
            compress_after_consecutive_failures=5,  # never reached in 2 attempts
        )
        self.assertEqual(result.attempts[0].context_given, "")
        # attempt 2's context is the raw, growing failure transcript --
        # non-empty, reproducing the unbounded-growth problem on purpose.
        self.assertGreater(len(result.attempts[1].context_given), 0)
        self.assertIn("rejected because of a distinct bug", result.attempts[1].context_given)
        self.assertEqual(result.compression_events, [])


class TestCompressionTriggersAtTheConfiguredThreshold(unittest.TestCase):
    def test_compression_fires_on_the_third_consecutive_failure(self):
        result = run_compressing_evaluator_optimizer(
            task="x",
            generate_fn=_always_fail_generate,
            evaluate_fn=_always_reject_evaluate,
            compress_fn=_preserving_compress_fn,
            max_attempts=4,
            compress_after_consecutive_failures=3,
        )
        self.assertEqual(len(result.compression_events), 1)
        self.assertEqual(result.compression_events[0].attempt_number, 3)
        self.assertEqual(result.compression_events[0].attempts_compressed, 3)
        # attempt 4's context is the compressed summary -- dramatically
        # shorter than the raw transcript that would have accumulated
        # from 3 failures, proving the "wipe and replace" actually happened.
        pre_compression_context = result.attempts[2].context_given  # attempt 3's own input
        post_compression_context = result.attempts[3].context_given  # attempt 4's own input
        self.assertLess(len(post_compression_context), len(pre_compression_context))
        self.assertFalse(result.compression_events[0].loss_report.is_lossy)

    def test_consecutive_failure_counter_resets_after_a_compression(self):
        """After compression fires at attempt 3, it must take ANOTHER
        full 3 consecutive failures (attempts 4, 5, 6) before the next
        compression fires -- never re-triggering immediately on attempt 4."""
        result = run_compressing_evaluator_optimizer(
            task="x",
            generate_fn=_always_fail_generate,
            evaluate_fn=_always_reject_evaluate,
            compress_fn=_preserving_compress_fn,
            max_attempts=6,
            compress_after_consecutive_failures=3,
        )
        self.assertEqual(len(result.compression_events), 2)
        self.assertEqual(result.compression_events[0].attempt_number, 3)
        self.assertEqual(result.compression_events[1].attempt_number, 6)


class TestCompressionVerification(unittest.TestCase):
    def test_a_lossy_compression_is_rejected_not_silently_accepted(self):
        with self.assertRaises(CompressionDroppedAReason):
            run_compressing_evaluator_optimizer(
                task="x",
                generate_fn=_always_fail_generate,
                evaluate_fn=_always_reject_evaluate,
                compress_fn=_lossy_compress_fn,
                max_attempts=3,
                compress_after_consecutive_failures=3,
            )

    def test_a_faithful_compression_is_accepted(self):
        result = run_compressing_evaluator_optimizer(
            task="x",
            generate_fn=_always_fail_generate,
            evaluate_fn=_always_reject_evaluate,
            compress_fn=_preserving_compress_fn,
            max_attempts=3,
            compress_after_consecutive_failures=3,
        )
        self.assertEqual(len(result.compression_events), 1)
        self.assertFalse(result.compression_events[0].loss_report.is_lossy)


class TestInvalidThreshold(unittest.TestCase):
    def test_zero_threshold_rejected(self):
        with self.assertRaises(ValueError):
            run_compressing_evaluator_optimizer(
                task="x", generate_fn=_always_fail_generate,
                evaluate_fn=_always_reject_evaluate, compress_fn=_preserving_compress_fn,
                compress_after_consecutive_failures=0,
            )


class TestEventualSuccessUsingTheCompressedSummary(unittest.TestCase):
    """The central proof this module exists to make: the compressed
    summary is actually USABLE as input to the next generation attempt,
    not merely a bookkeeping artifact that happens not to crash anything."""

    def test_generator_literally_reads_the_compressed_summary_to_succeed(self):
        # Three attempts fail on purpose, a compression fires naming the
        # real target inside its own summary text, and the generator on
        # attempt 4 can ONLY succeed by reading that number back out of
        # the compressed context -- there is no other channel for it.
        def generate_fn(task, context_text):
            if "TARGET=" in context_text:
                return int(context_text.split("TARGET=")[1].split()[0])
            return 0

        def evaluate_fn(task, output):
            if output == 42:
                return Evaluation(accepted=True, feedback="matches the target")
            return Evaluation(accepted=False, feedback=f"guess {output} is not the target, distinct miss {output}")

        def compress_fn(history):
            # a genuinely faithful compression that also happens to
            # surface the one fact the generator needs next.
            reasons = " ; ".join(a.reason for a in history)
            return f"{reasons} ; TARGET=42"

        result = run_compressing_evaluator_optimizer(
            task="x", generate_fn=generate_fn, evaluate_fn=evaluate_fn,
            compress_fn=compress_fn, max_attempts=5, compress_after_consecutive_failures=3,
        )
        self.assertTrue(result.accepted)
        self.assertEqual(result.final_output, 42)
        self.assertEqual(len(result.compression_events), 1)
        # succeeded on the attempt right after compression (attempt 4)
        self.assertEqual(result.attempts[-1].attempt_number, 4)


class TestExhaustionPreservesCompressionEventsForAudit(unittest.TestCase):
    def test_exhaustion_without_acceptance_still_reports_any_compressions_that_fired(self):
        result = run_compressing_evaluator_optimizer(
            task="x", generate_fn=_always_fail_generate, evaluate_fn=_always_reject_evaluate,
            compress_fn=_preserving_compress_fn, max_attempts=4, compress_after_consecutive_failures=3,
        )
        self.assertFalse(result.accepted)
        self.assertIsNone(result.final_output)
        self.assertEqual(len(result.compression_events), 1)
        self.assertIn("exhausted", result.reason)


if __name__ == "__main__":
    unittest.main()
