import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from handoff import (  # noqa: E402
    BlockingHandoff,
    JobStore,
    Recovery,
    RESTART_INTERRUPTED_MESSAGE,
    notice_id,
    resume_at_boot,
    start_detached,
)

FIXTURES = Path(__file__).parent / "fixtures"


class FastWork:
    """An in-process stand-in for the detached subprocess, used by tests
    that don't need a real crash -- writes its own done marker on a
    timer so BlockingHandoff's watcher thread behaves identically to the
    real subprocess case."""

    def __init__(self, delay_seconds: float, done_marker: Path, outcome: dict):
        self.recovery = Recovery(pid=os.getpid(), done_marker=str(done_marker))
        import json
        import threading

        def write_later():
            time.sleep(delay_seconds)
            done_marker.write_text(json.dumps(outcome))

        threading.Thread(target=write_later, daemon=True).start()


class TestBlockThenBackground(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store_path = os.path.join(self.tmp.name, "jobs.db")
        self.store = JobStore(self.store_path)
        self.handoff = BlockingHandoff(store=self.store)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def marker(self, name="done.json"):
        return Path(self.tmp.name) / name

    def test_finishes_within_timeout_returns_directly(self):
        marker = self.marker()
        work = FastWork(delay_seconds=0.05, done_marker=marker, outcome={"status": "completed", "output": "fast"})
        self.handoff.start("job_1", work.recovery)
        kind, result = self.handoff.block("job_1", timeout_seconds=2.0)
        self.assertEqual(kind, "finished")
        self.assertEqual(result["output"], "fast")
        # No background-and-notify path was ever taken.
        self.assertEqual(self.store.notices_for("job_1"), [])
        self.assertEqual(self.store.get_job("job_1")["status"], "completed")

    def test_timeout_backgrounds_with_dont_poll_message(self):
        marker = self.marker()
        work = FastWork(delay_seconds=2.0, done_marker=marker, outcome={"status": "completed", "output": "slow"})
        self.handoff.start("job_2", work.recovery)
        kind, message = self.handoff.block("job_2", timeout_seconds=0.1)
        self.assertEqual(kind, "backgrounded")
        self.assertIn("job_2", message)
        self.assertIn("moved to the background", message)
        self.assertIn("Don't poll, sleep, or run it again", message)
        self.assertEqual(self.store.get_job("job_2")["status"], "backgrounded")

    def test_background_completion_delivers_one_notice(self):
        marker = self.marker()
        work = FastWork(delay_seconds=0.15, done_marker=marker, outcome={"status": "completed", "output": "done-later"})
        self.handoff.start("job_3", work.recovery)
        kind, _ = self.handoff.block("job_3", timeout_seconds=0.02)
        self.assertEqual(kind, "backgrounded")
        deadline = time.monotonic() + 2.0
        while not self.store.notices_for("job_3") and time.monotonic() < deadline:
            time.sleep(0.01)
        notices = self.store.notices_for("job_3")
        self.assertEqual(len(notices), 1)
        self.assertIn("done-later", notices[0]["body"])
        self.assertEqual(self.store.get_job("job_3")["status"], "completed")

    def test_quiet_teardown_suppresses_notice(self):
        marker = self.marker()
        work = FastWork(delay_seconds=0.1, done_marker=marker, outcome={"status": "completed", "output": "x"})
        self.handoff.start("job_4", work.recovery)
        self.handoff.block("job_4", timeout_seconds=0.02)
        # The owning session was torn down before the work finished.
        self.handoff.cancel("job_4", caller=False)
        time.sleep(0.3)
        # The job's own completion (from the still-running watcher thread)
        # may race with the quiet cancel; either way, no notice must ever
        # appear once quiet is set.
        self.assertEqual(self.store.notices_for("job_4"), [])

    def test_loud_cancel_delivers_cancelled_notice(self):
        marker = self.marker()
        work = FastWork(delay_seconds=5.0, done_marker=marker, outcome={"status": "completed", "output": "never"})
        self.handoff.start("job_5", work.recovery)
        self.handoff.block("job_5", timeout_seconds=0.02)
        self.handoff.cancel("job_5", caller=True)
        notices = self.store.notices_for("job_5")
        self.assertEqual(len(notices), 1)
        self.assertIn("cancelled", notices[0]["body"])
        self.assertEqual(self.store.get_job("job_5")["status"], "cancelled")

    def test_notice_id_is_deterministic(self):
        self.assertEqual(notice_id("job_abc"), notice_id("job_abc"))
        self.assertNotEqual(notice_id("job_abc"), notice_id("job_xyz"))

    def test_duplicate_notice_delivery_is_idempotent(self):
        first = self.store.deliver_notice("job_6", "first body")
        second = self.store.deliver_notice("job_6", "second body (should be ignored)")
        self.assertTrue(first)
        self.assertFalse(second)
        notices = self.store.notices_for("job_6")
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["body"], "first body")

    def test_discard_parked_requires_parked_status(self):
        marker = self.marker()
        work = FastWork(delay_seconds=5.0, done_marker=marker, outcome={"status": "completed", "output": "never"})
        self.handoff.start("job_7", work.recovery)
        self.handoff.block("job_7", timeout_seconds=0.02)
        self.assertEqual(self.store.get_job("job_7")["status"], "backgrounded")
        with self.assertRaises(ValueError):
            self.handoff.discard_parked("job_7")

    def test_discarded_handoff_settles_as_restart_failure_not_lost(self):
        marker = self.marker()
        work = FastWork(delay_seconds=5.0, done_marker=marker, outcome={"status": "completed", "output": "never"})
        self.handoff.start("job_8", work.recovery)
        parked_ok = self.handoff.park_for_restart("job_8")
        self.assertTrue(parked_ok)
        self.assertEqual(self.store.get_job("job_8")["status"], "parked")
        self.handoff.discard_parked("job_8")
        job = self.store.get_job("job_8")
        self.assertEqual(job["status"], "error")
        self.assertEqual(job["error"], RESTART_INTERRUPTED_MESSAGE)
        notices = self.store.notices_for("job_8")
        self.assertEqual(len(notices), 1)
        self.assertIn(RESTART_INTERRUPTED_MESSAGE, notices[0]["body"])
        # Never labelled "cancelled" -- a restart interruption is a
        # distinct ending.
        self.assertNotIn("cancelled", notices[0]["body"])

    def test_on_notice_hook_fires_exactly_once_on_real_delivery(self):
        marker = self.marker()
        work = FastWork(delay_seconds=0.1, done_marker=marker, outcome={"status": "completed", "output": "hooked"})
        calls = []
        handoff = BlockingHandoff(store=self.store, on_notice=lambda job_id, body: calls.append((job_id, body)))
        handoff.start("job_hook", work.recovery)
        kind, _ = handoff.block("job_hook", timeout_seconds=0.02)
        self.assertEqual(kind, "backgrounded")
        deadline = time.monotonic() + 2.0
        while not calls and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "job_hook")
        self.assertIn("hooked", calls[0][1])

    def test_on_notice_hook_never_fires_on_quiet_settle(self):
        marker = self.marker()
        work = FastWork(delay_seconds=0.1, done_marker=marker, outcome={"status": "completed", "output": "quiet"})
        calls = []
        handoff = BlockingHandoff(store=self.store, on_notice=lambda job_id, body: calls.append((job_id, body)))
        handoff.start("job_hook_quiet", work.recovery)
        handoff.block("job_hook_quiet", timeout_seconds=0.02)
        handoff.cancel("job_hook_quiet", caller=False)
        time.sleep(0.3)
        self.assertEqual(calls, [])

    def test_cancelled_job_is_excluded_from_resume(self):
        marker = self.marker()
        work = FastWork(delay_seconds=5.0, done_marker=marker, outcome={"status": "completed", "output": "never"})
        self.handoff.start("job_9", work.recovery)
        self.handoff.block("job_9", timeout_seconds=0.02)
        self.handoff.cancel("job_9", caller=True)
        # Even though the job still has a recovery descriptor on file, a
        # terminally-settled job is never picked up by a later resume.
        pending_ids = [job["id"] for job in self.store.pending_jobs()]
        self.assertNotIn("job_9", pending_ids)


class TestGenuineProcessCrashAndResume(unittest.TestCase):
    """The real proof: a separate OS process starts a job backed by an
    independently-running detached subprocess, then dies (os._exit, no
    cleanup) before that work finishes. A fresh process then resumes and
    must deliver exactly one notice carrying the TRUE final outcome --
    never 'cancelled', and never a duplicate if resume runs twice."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store_path = os.path.join(self.tmp.name, "jobs.db")

    def tearDown(self):
        self.tmp.cleanup()

    def run_crash_harness(self, job_id: str, work_seconds: str, done_marker: str, block_timeout: str, mode: str):
        result = subprocess.run(
            [
                sys.executable,
                str(FIXTURES / "crash_harness.py"),
                self.store_path,
                job_id,
                work_seconds,
                done_marker,
                block_timeout,
                mode,
            ],
            cwd=str(FIXTURES),
            capture_output=True,
            text=True,
            timeout=10,
        )
        # The harness deliberately os._exit(1)s -- that's the crash, not a
        # test failure -- but it must have gotten through its own asserts
        # first (an AssertionError there would print to stderr).
        self.assertNotIn("AssertionError", result.stderr, result.stderr)

    def test_raw_crash_after_backgrounding_then_resume(self):
        done_marker = os.path.join(self.tmp.name, "raw_done.json")
        self.run_crash_harness("job_raw", "0.6", done_marker, "0.05", mode="raw")

        store = JobStore(self.store_path)
        self.assertEqual(store.get_job("job_raw")["status"], "backgrounded")
        self.assertEqual(store.notices_for("job_raw"), [])

        resumed = resume_at_boot(store, per_job_timeout=5.0)
        self.assertEqual(resumed, ["job_raw"])

        job = store.get_job("job_raw")
        self.assertEqual(job["status"], "completed")
        self.assertEqual(job["output"], "real-outcome")
        notices = store.notices_for("job_raw")
        self.assertEqual(len(notices), 1)
        self.assertIn("real-outcome", notices[0]["body"])

        # Resuming a second time must not fire a duplicate notice or
        # re-deliver -- the job is now terminal.
        resumed_again = resume_at_boot(store, per_job_timeout=1.0)
        self.assertEqual(resumed_again, [])
        self.assertEqual(len(store.notices_for("job_raw")), 1)
        store.close()

    def test_parked_before_backgrounding_then_resume(self):
        done_marker = os.path.join(self.tmp.name, "parked_done.json")
        self.run_crash_harness("job_parked", "0.6", done_marker, "999", mode="parked")

        store = JobStore(self.store_path)
        # Died while still in its original blocking wait -- never reached
        # "backgrounded" at all.
        self.assertEqual(store.get_job("job_parked")["status"], "parked")

        resumed = resume_at_boot(store, per_job_timeout=5.0)
        self.assertEqual(resumed, ["job_parked"])

        job = store.get_job("job_parked")
        self.assertEqual(job["status"], "completed")
        self.assertEqual(job["output"], "real-outcome")
        notices = store.notices_for("job_parked")
        self.assertEqual(len(notices), 1)
        # The real outcome was delivered -- never reported as a cancel,
        # even though the process that started it died mid-wait.
        self.assertNotIn("cancelled", notices[0]["body"])
        store.close()

    def test_on_notice_hook_fires_once_on_resume_at_boot(self):
        done_marker = os.path.join(self.tmp.name, "hook_resume_done.json")
        self.run_crash_harness("job_hook_resume", "0.6", done_marker, "0.05", mode="raw")

        store = JobStore(self.store_path)
        calls = []
        resumed = resume_at_boot(store, per_job_timeout=5.0, on_notice=lambda job_id, body: calls.append((job_id, body)))
        self.assertEqual(resumed, ["job_hook_resume"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "job_hook_resume")
        self.assertIn("real-outcome", calls[0][1])

        # A second resume is a no-op for the job itself AND must not
        # re-fire the hook -- the hook's "exactly once" contract holds
        # across a resume too, not just within one process.
        resumed_again = resume_at_boot(store, per_job_timeout=1.0, on_notice=lambda job_id, body: calls.append((job_id, body)))
        self.assertEqual(resumed_again, [])
        self.assertEqual(len(calls), 1)
        store.close()

    def test_duplicate_notice_survives_resume_delivered_before_crash(self):
        """If the first process actually managed to write the notice
        itself (e.g. the work finished a moment before the crash, in the
        narrow race window), a later resume must still not double it."""
        done_marker = os.path.join(self.tmp.name, "race_done.json")
        store = JobStore(self.store_path)
        handoff = BlockingHandoff(store=store)
        recovery = start_detached(
            [sys.executable, str(FIXTURES / "slow_work.py"), "0.05", done_marker, "raced-outcome"],
            done_marker=Path(done_marker),
        )
        handoff.start("job_race", recovery)
        handoff.block("job_race", timeout_seconds=0.01)
        time.sleep(0.3)  # let the watcher thread actually settle + notify
        self.assertEqual(len(store.notices_for("job_race")), 1)
        store.close()

        # A resume now would find the job already terminal; it must not
        # try to re-notify.
        store2 = JobStore(self.store_path)
        resumed = resume_at_boot(store2, per_job_timeout=1.0)
        self.assertEqual(resumed, [])
        self.assertEqual(len(store2.notices_for("job_race")), 1)
        store2.close()


if __name__ == "__main__":
    unittest.main()
