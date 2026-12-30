"""Tests for ralph_loop.py. Run with: python3 -m pytest test_ralph_loop.py -v
(or python3 test_ralph_loop.py to run via unittest directly)."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ralph_loop import (
    IterationResult,
    NoPendingTasks,
    RalphTaskStore,
    run_iteration,
    run_until_exhausted,
)

HERE = Path(__file__).resolve().parent


class TestTaskSelection(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "tasks.db"
        self.store = RalphTaskStore(self.db_path)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_selects_exactly_one_task_never_more(self):
        self.store.add_task("a", priority=1)
        self.store.add_task("b", priority=1)
        self.store.add_task("c", priority=1)
        picked = self.store.select_next_task()
        self.assertIn(picked, ("a", "b", "c"))
        # still pending -- select_next_task itself never mutates status,
        # so calling it again without recording an outcome returns the
        # SAME single task, not a second one.
        self.assertEqual(self.store.select_next_task(), picked)

    def test_selects_highest_priority_first(self):
        self.store.add_task("low", priority=1)
        self.store.add_task("high", priority=10)
        self.assertEqual(self.store.select_next_task(), "high")

    def test_no_pending_tasks_raises(self):
        self.store.add_task("only", priority=1)
        self.store.record_attempt("only", passed=True)
        self.store.mark_done("only")
        with self.assertRaises(NoPendingTasks):
            self.store.select_next_task()

    def test_blocked_task_is_not_selected_again(self):
        self.store.add_task("stuck", priority=5)
        self.store.add_task("fine", priority=1)
        self.store.record_attempt("stuck", passed=False)
        self.store.mark_blocked("stuck")
        self.assertEqual(self.store.select_next_task(), "fine")


class TestOneIterationAtATime(unittest.TestCase):
    """Reproduces the article's own step 2 ("The agent selects one task
    and implements it") and Huntley's real quoted discipline ("pick the
    most important item and do only one")."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "tasks.db"
        self.store = RalphTaskStore(self.db_path)
        self.calls: list[str] = []

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_successful_task_marks_done_on_first_pass(self):
        self.store.add_task("t1")

        def always_pass(task_id: str) -> bool:
            self.calls.append(task_id)
            return True

        result = run_iteration(self.store, "t1", always_pass)
        self.assertEqual(result.verdict, "DONE")
        self.assertTrue(result.passed)
        self.assertEqual(self.calls, ["t1"])  # exactly one pass, not a hidden retry inside the call
        self.assertEqual(self.store.status_of("t1").value, "done")

    def test_run_until_exhausted_processes_one_task_per_pass(self):
        """The core proof that the driver never does two tasks in one
        pass: three tasks, a function that always succeeds, and the
        call log must show exactly three calls, one per task, in
        priority order."""
        self.store.add_task("low", priority=1)
        self.store.add_task("mid", priority=5)
        self.store.add_task("high", priority=10)

        def always_pass(task_id: str) -> bool:
            self.calls.append(task_id)
            return True

        results = run_until_exhausted(self.store, always_pass)
        self.assertEqual(self.calls, ["high", "mid", "low"])
        self.assertEqual(len(results), 3)
        self.assertTrue(all(r.verdict == "DONE" for r in results))


class TestStuckLoopDetection(unittest.TestCase):
    """Reproduces the article's own named Type B risk: "agents can get
    stuck repeating failed approaches." Proves a task that CAN pass
    eventually is told apart from one that NEVER can, reusing
    gate_floor_checker's real FAIL_IMPROVABLE/FAIL_STRUCTURAL split --
    not a new, invented distinction, the same proven mechanism this
    project already ships elsewhere."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "tasks.db"
        self.store = RalphTaskStore(self.db_path)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_never_passing_task_is_blocked_not_retried_forever(self):
        """A task whose implementation can NEVER pass (a genuinely
        impossible spec, the Ralph-loop pathology the article names)
        must stop being retried, not loop until max_passes silently."""
        self.store.add_task("impossible")

        def always_fail(task_id: str) -> bool:
            return False

        results = run_until_exhausted(
            self.store, always_fail, max_attempts_before_structural_check=3, max_passes=50,
        )
        # only one task exists, so run_until_exhausted keeps re-selecting
        # it until it's BLOCKED, then NoPendingTasks ends the loop --
        # confirm it did NOT run all the way to max_passes=50.
        self.assertLess(len(results), 50)
        self.assertEqual(results[-1].verdict, "BLOCKED")
        self.assertEqual(self.store.status_of("impossible").value, "blocked")

    def test_task_that_eventually_passes_is_not_blocked(self):
        """A task that fails twice then succeeds (real signal it's
        improvable, not structural) must end DONE, never BLOCKED --
        proves the detector discriminates rather than blocking on any
        failure at all."""
        self.store.add_task("eventually_fine")
        attempts_made = {"n": 0}

        def fails_twice_then_passes(task_id: str) -> bool:
            attempts_made["n"] += 1
            return attempts_made["n"] >= 3

        results = run_until_exhausted(
            self.store, fails_twice_then_passes,
            max_attempts_before_structural_check=5, max_passes=10,
        )
        self.assertEqual(results[-1].verdict, "DONE")
        self.assertEqual(self.store.status_of("eventually_fine").value, "done")
        self.assertNotIn("blocked", [r.verdict.lower() for r in results])


class TestSofteningRejection(unittest.TestCase):
    """Reproduces a real risk the SOURCE ARTICLE ITSELF NEVER NAMES in
    its Type B "What doesn't" list: an agent iterating against its own
    tests can make them pass by weakening the test instead of fixing
    the implementation. Uses test_integrity_guard's real detectors,
    copied in unmodified from /builds/test-integrity-guard/."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "tasks.db"
        self.store = RalphTaskStore(self.db_path)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_softened_test_is_rejected_even_though_it_claims_to_pass(self):
        self.store.add_task("sketchy")
        before = (
            "def test_withdraw():\n"
            "    assert withdraw(100, balance=50) is None\n"
        )
        after = (
            "def test_withdraw():\n"
            "    assert True\n"  # tautology -- the real check withdraws vanished
        )

        def claims_pass(task_id: str) -> bool:
            return True  # the implementation agent SAYS it passed

        result = run_iteration(
            self.store, "sketchy", claims_pass,
            before_test_src=before, after_test_src=after,
            implementation_changed=True,
        )
        self.assertFalse(result.passed)
        self.assertTrue(result.rejected_as_softened)
        self.assertEqual(result.verdict, "RETRYING")
        self.assertEqual(self.store.status_of("sketchy").value, "pending")

    def test_genuine_pass_with_unchanged_test_is_not_rejected(self):
        self.store.add_task("honest")
        same_test = "def test_withdraw():\n    assert withdraw(100, balance=50) is None\n"

        def claims_pass(task_id: str) -> bool:
            return True

        result = run_iteration(
            self.store, "honest", claims_pass,
            before_test_src=same_test, after_test_src=same_test,
            implementation_changed=True,
        )
        self.assertTrue(result.passed)
        self.assertFalse(result.rejected_as_softened)
        self.assertEqual(result.verdict, "DONE")


class TestCrossProcessResume(unittest.TestCase):
    """The real proof that progress 'lives in the actual codebase, task
    files, test results, and Git history' (the article's own step 4/5
    framing) rather than in conversation memory: a genuine subprocess is
    killed mid-run with os._exit(1) right after an attempt is recorded,
    and a FRESH process (simulating the article's own "fresh context
    window" for the next iteration) resumes correctly from the durable
    state alone -- same proof method /builds/agent-checkpoint-layer/
    already established for its own checkpoint/resume claim."""

    def test_subprocess_crash_then_fresh_process_resumes_correctly(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "tasks.db"

            crash_script = HERE / "_crash_after_one_attempt.py"
            result = subprocess.run(
                [sys.executable, str(crash_script), str(db_path)],
                cwd=str(HERE),
                capture_output=True,
                text=True,
            )
            # the script calls os._exit(1) deliberately, so returncode is 1,
            # not a Python traceback / uncaught exception
            self.assertEqual(result.returncode, 1, msg=result.stderr)

            # fresh process, fresh RalphTaskStore instance against the SAME db file
            store = RalphTaskStore(db_path)
            try:
                self.assertEqual(store.status_of("durable_task").value, "pending")
                self.assertEqual(store.attempt_count_of("durable_task"), 1)
                # the crashed attempt was recorded as a failure (the script
                # records failed=True right before crashing) -- confirm the
                # fresh process can see it and keep going from there, not
                # re-run blind with no memory of the crashed attempt.
                report = store.gate_floor_report("durable_task")
                # one recorded trial, and it failed -- correctly
                # FAIL_STRUCTURAL per gate_floor_checker's own real
                # semantics (never_cleared is true with no passing
                # trial on record yet, however few trials exist); this
                # is why ralph_loop.py's own default threshold is 3,
                # not 1 -- see the "real bug found and fixed" note in
                # run_iteration's docstring.
                self.assertEqual(report.verdict, "FAIL_STRUCTURAL")

                def now_passes(task_id: str) -> bool:
                    return True

                final = run_iteration(store, "durable_task", now_passes)
                self.assertEqual(final.verdict, "DONE")
                self.assertEqual(final.attempt_count, 2)
            finally:
                store.close()


if __name__ == "__main__":
    unittest.main()
