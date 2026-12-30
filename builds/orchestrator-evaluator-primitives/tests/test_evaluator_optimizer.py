import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from evaluator_optimizer import Evaluation, run_evaluator_optimizer


class TestFeedbackIsActuallyThreadedThrough(unittest.TestCase):
    """The central property this module exists to guarantee: the
    evaluator's feedback from attempt N must reach generate_fn on attempt
    N+1. Built so generate_fn is LITERALLY UNABLE to produce a passing
    output without reading the feedback -- if the wiring ever dropped the
    feedback, this test would fail every time, not just sometimes."""

    def test_generator_that_needs_feedback_to_succeed(self):
        # generate_fn starts at 0 and can only know how much to raise its
        # guess by reading the previous feedback string -- there is no
        # other channel for that information.
        def generate_fn(task, feedback):
            if feedback is None:
                return 0
            # feedback is literally "too low by N" -- parse it back out
            too_low_by = int(feedback.split("too low by ")[1])
            # (this cheats by not tracking its own prior guess -- fine,
            # since the test only cares whether feedback reaches here)
            return too_low_by

        target = 42

        def evaluate_fn(task, output):
            if output >= target:
                return Evaluation(accepted=True, feedback="meets target")
            return Evaluation(accepted=False, feedback=f"too low by {target - output}")

        result = run_evaluator_optimizer(target, generate_fn, evaluate_fn, max_attempts=3)
        self.assertTrue(result.accepted)
        self.assertEqual(result.final_output, 42)
        self.assertEqual(len(result.attempts), 2)
        # attempt 1 has no prior feedback; attempt 2 received attempt 1's feedback
        self.assertIsNone(result.attempts[0].feedback_received_before_this_attempt)
        self.assertEqual(result.attempts[1].feedback_received_before_this_attempt,
                          "too low by 42")

    def test_accepted_on_first_attempt_needs_no_feedback(self):
        result = run_evaluator_optimizer(
            task="x",
            generate_fn=lambda task, feedback: "good output",
            evaluate_fn=lambda task, output: Evaluation(accepted=True, feedback="fine"),
            max_attempts=3,
        )
        self.assertTrue(result.accepted)
        self.assertEqual(len(result.attempts), 1)


class TestExhaustion(unittest.TestCase):
    def test_exhausting_max_attempts_reports_failure_not_the_bad_output(self):
        """A generator that NEVER improves must come back as a named
        failure with the full attempt history -- never silently returned
        as if its last (still-bad) output had been accepted."""
        result = run_evaluator_optimizer(
            task="x",
            generate_fn=lambda task, feedback: "always wrong",
            evaluate_fn=lambda task, output: Evaluation(accepted=False, feedback="still wrong"),
            max_attempts=3,
        )
        self.assertFalse(result.accepted)
        self.assertIsNone(result.final_output)
        self.assertEqual(len(result.attempts), 3)
        self.assertIn("still wrong", result.reason)

    def test_max_attempts_must_be_at_least_one(self):
        with self.assertRaises(ValueError):
            run_evaluator_optimizer(
                task="x", generate_fn=lambda t, f: None,
                evaluate_fn=lambda t, o: Evaluation(True, "ok"), max_attempts=0,
            )


class TestEvaluationRequiresFeedbackEvenOnAcceptance(unittest.TestCase):
    def test_evaluation_feedback_field_is_not_optional(self):
        # Evaluation is a frozen dataclass with no default for `feedback` --
        # constructing one without it must fail at the type level, matching
        # the module's own stated discipline ("never optional").
        with self.assertRaises(TypeError):
            Evaluation(accepted=True)  # missing feedback


if __name__ == "__main__":
    unittest.main()
