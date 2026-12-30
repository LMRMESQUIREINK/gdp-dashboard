import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from evaluator_optimizer import Evaluation, run_evaluator_optimizer
from robust_verification_gate import SandboxResult, gate_before_llm_judgment, run_sandboxed


class TestRunSandboxedIsRealExecution(unittest.TestCase):
    """Proves run_sandboxed() actually runs the code in a real, fresh
    subprocess -- not a string classifier pretending to."""

    def test_passing_code_reports_exit_zero_and_real_stdout(self):
        result = run_sandboxed("print('hello from the sandbox')")
        self.assertEqual(result.exit_code, 0)
        self.assertFalse(result.crashed)
        self.assertIn("hello from the sandbox", result.stdout)
        self.assertEqual(result.stack_trace, "")

    def test_crashing_code_reports_a_real_stack_trace_not_a_fabricated_one(self):
        result = run_sandboxed("raise ValueError('something specific went wrong')")
        self.assertTrue(result.crashed)
        self.assertNotEqual(result.exit_code, 0)
        self.assertFalse(result.timed_out)
        # a REAL Python traceback, naming the real exception and message --
        # not a canned "it crashed" string.
        self.assertIn("ValueError", result.stack_trace)
        self.assertIn("something specific went wrong", result.stack_trace)
        self.assertIn("Traceback (most recent call last)", result.stack_trace)

    def test_a_hang_times_out_and_has_no_fabricated_stack_trace(self):
        result = run_sandboxed("import time; time.sleep(10)", timeout=0.3)
        self.assertTrue(result.timed_out)
        self.assertTrue(result.crashed)
        # a hang has no real traceback to show -- never invented one.
        self.assertEqual(result.stack_trace, "")

    def test_isolated_from_this_process_real_sandbox_boundary(self):
        """A real in-process exec() would see this test file's own
        imports/globals; a real subprocess must not."""
        result = run_sandboxed("print('robust_verification_gate' in dir())")
        self.assertIn("False", result.stdout)


class TestGateBeforeLlmJudgmentStructurallyBlocksTheLlmCall(unittest.TestCase):
    """The central property this module exists for: on a deterministic
    failure, the semantic evaluator is never reached at all -- proven
    with a real call counter, not just read off the control flow."""

    def test_crashing_candidate_never_reaches_the_llm_evaluator(self):
        calls = []

        def llm_evaluate_fn(task, candidate, sandbox_result):
            calls.append((task, candidate, sandbox_result))
            return Evaluation(accepted=True, feedback="should never run")

        evaluation = gate_before_llm_judgment(
            task="write a function that adds two numbers",
            candidate="raise RuntimeError('deliberately broken candidate')",
            extract_code_fn=lambda c: c,
            llm_evaluate_fn=llm_evaluate_fn,
        )
        self.assertEqual(calls, [])  # structurally unreachable, not just unused
        self.assertFalse(evaluation.accepted)
        self.assertIn("DETERMINISTIC FAILURE", evaluation.feedback)
        self.assertIn("RuntimeError", evaluation.feedback)
        self.assertIn("deliberately broken candidate", evaluation.feedback)
        self.assertIn("never consulted", evaluation.feedback)

    def test_passing_candidate_reaches_the_llm_evaluator_exactly_once(self):
        calls = []

        def llm_evaluate_fn(task, candidate, sandbox_result):
            calls.append(sandbox_result.stdout)
            return Evaluation(accepted=True, feedback="semantically correct")

        evaluation = gate_before_llm_judgment(
            task="print 42",
            candidate="print(42)",
            extract_code_fn=lambda c: c,
            llm_evaluate_fn=llm_evaluate_fn,
        )
        self.assertEqual(len(calls), 1)
        self.assertIn("42", calls[0])  # the semantic evaluator really saw the real stdout
        self.assertTrue(evaluation.accepted)
        self.assertEqual(evaluation.feedback, "semantically correct")

    def test_llm_evaluator_can_still_reject_a_candidate_that_ran_cleanly(self):
        """Running without crashing is necessary, not sufficient -- a
        candidate that runs but produces the wrong answer must still be
        rejected by the semantic stage, never auto-accepted just because
        it didn't crash."""
        def llm_evaluate_fn(task, candidate, sandbox_result):
            return Evaluation(accepted=False, feedback="ran fine but printed the wrong value")

        evaluation = gate_before_llm_judgment(
            task="print 42", candidate="print(41)",
            extract_code_fn=lambda c: c, llm_evaluate_fn=llm_evaluate_fn,
        )
        self.assertFalse(evaluation.accepted)
        self.assertEqual(evaluation.feedback, "ran fine but printed the wrong value")

    def test_timeout_also_blocks_the_llm_evaluator(self):
        calls = []

        def llm_evaluate_fn(task, candidate, sandbox_result):
            calls.append(1)
            return Evaluation(accepted=True, feedback="should never run")

        evaluation = gate_before_llm_judgment(
            task="t", candidate="import time; time.sleep(10)",
            extract_code_fn=lambda c: c, llm_evaluate_fn=llm_evaluate_fn,
            timeout=0.3,
        )
        self.assertEqual(calls, [])
        self.assertFalse(evaluation.accepted)
        self.assertIn("timed out", evaluation.feedback)

    def test_a_custom_run_fn_is_honored_instead_of_the_real_sandbox(self):
        """A caller can substitute a different execution strategy
        entirely (e.g. a different language's interpreter) -- the gate
        itself doesn't hardcode Python specifically, it hardcodes the
        ORDERING."""
        def fake_run_fn(code, stdin_text="", timeout=5.0):
            return SandboxResult(exit_code=1, stdout="", stderr="fake crash", timed_out=False)

        calls = []

        def llm_evaluate_fn(task, candidate, sandbox_result):
            calls.append(1)
            return Evaluation(accepted=True, feedback="x")

        evaluation = gate_before_llm_judgment(
            task="t", candidate="whatever", extract_code_fn=lambda c: c,
            llm_evaluate_fn=llm_evaluate_fn, run_fn=fake_run_fn,
        )
        self.assertEqual(calls, [])
        self.assertIn("fake crash", evaluation.feedback)


class TestEndToEndThroughTheRealEvaluatorOptimizerLoop(unittest.TestCase):
    """The gate wired in as a real evaluate_fn for
    run_evaluator_optimizer() -- proving it composes with the existing
    Evaluator-optimizer feedback-threading property, not just that the
    gate works in isolation."""

    def test_a_generator_that_first_crashes_then_fixes_itself_from_the_real_stack_trace(self):
        """Attempt 1 proposes code that raises; the gate's own real
        stack trace becomes the feedback evaluator_optimizer threads
        back in. Attempt 2's generator parses the exception type out of
        that real feedback and emits code that no longer raises it --
        proof the deterministic gate's feedback is genuinely usable,
        not just a pass/fail bit."""
        def generate_fn(task, feedback):
            if feedback is None:
                return "raise KeyError('missing_field')"
            if "KeyError" in feedback:
                return "print('fixed')"
            return "raise RuntimeError('unexpected feedback shape')"

        def llm_evaluate_fn(task, candidate, sandbox_result):
            return Evaluation(accepted=True, feedback=f"semantically fine: {sandbox_result.stdout!r}")

        def evaluate_fn(task, candidate):
            return gate_before_llm_judgment(
                task, candidate, extract_code_fn=lambda c: c, llm_evaluate_fn=llm_evaluate_fn,
            )

        result = run_evaluator_optimizer("print fixed", generate_fn, evaluate_fn, max_attempts=3)
        self.assertTrue(result.accepted, result.reason)
        self.assertEqual(result.final_output, "print('fixed')")
        self.assertEqual(len(result.attempts), 2)
        self.assertFalse(result.attempts[0].evaluation.accepted)
        self.assertIn("DETERMINISTIC FAILURE", result.attempts[0].evaluation.feedback)
        self.assertIn("KeyError", result.attempts[0].evaluation.feedback)
        self.assertTrue(result.attempts[1].evaluation.accepted)


if __name__ == "__main__":
    unittest.main()
