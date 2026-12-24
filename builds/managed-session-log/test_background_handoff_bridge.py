import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from background_handoff_bridge import (  # noqa: E402
    ASYNC_TOOL_RESULT_KIND,
    make_session_backed_handoff,
    resume_and_notify_session,
)
from handoff import JobStore, Recovery, start_detached  # noqa: E402
from managed_session import SessionStore  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


class TestSessionBackedHandoffLiveProcess(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.job_store = JobStore(os.path.join(self.tmp.name, "jobs.db"))
        self.session_store = SessionStore(os.path.join(self.tmp.name, "session.db"))

    def tearDown(self):
        self.job_store.close()
        self.session_store.close()
        self.tmp.cleanup()

    def test_background_completion_appears_as_session_event(self):
        marker = Path(self.tmp.name) / "done.json"
        recovery = start_detached(
            [sys.executable, str(FIXTURES / "slow_work.py"), "0.15", str(marker), "async-result"],
            done_marker=marker,
        )
        handoff = make_session_backed_handoff(self.job_store, self.session_store, session_id="sess_1")
        handoff.start("job_live", recovery)
        kind, message = handoff.block("job_live", timeout_seconds=0.02)
        self.assertEqual(kind, "backgrounded")
        self.assertIn("job_live", message)

        deadline = time.monotonic() + 2.0
        events = []
        while time.monotonic() < deadline:
            events = self.session_store.get_events("sess_1", kinds=(ASYNC_TOOL_RESULT_KIND,))
            if events:
                break
            time.sleep(0.01)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].kind, ASYNC_TOOL_RESULT_KIND)
        self.assertEqual(events[0].payload["job_id"], "job_live")
        self.assertIn("async-result", events[0].payload["body"])

        # A later harness turn asking for the model's visible window must
        # see the backgrounded call's real result like any other event.
        from managed_session import build_context_window

        window = build_context_window(self.session_store, "sess_1", tail=10)
        self.assertTrue(any(e.kind == ASYNC_TOOL_RESULT_KIND for e in window))

    def test_quiet_teardown_produces_no_session_event(self):
        marker = Path(self.tmp.name) / "done2.json"
        recovery = start_detached(
            [sys.executable, str(FIXTURES / "slow_work.py"), "0.2", str(marker), "never-seen"],
            done_marker=marker,
        )
        handoff = make_session_backed_handoff(self.job_store, self.session_store, session_id="sess_2")
        handoff.start("job_quiet", recovery)
        handoff.block("job_quiet", timeout_seconds=0.02)
        handoff.cancel("job_quiet", caller=False)
        time.sleep(0.5)
        events = self.session_store.get_events("sess_2", kinds=(ASYNC_TOOL_RESULT_KIND,))
        self.assertEqual(events, [])

    def test_finishing_within_timeout_produces_no_session_event(self):
        marker = Path(self.tmp.name) / "done3.json"
        recovery = start_detached(
            [sys.executable, str(FIXTURES / "slow_work.py"), "0.05", str(marker), "fast"],
            done_marker=marker,
        )
        handoff = make_session_backed_handoff(self.job_store, self.session_store, session_id="sess_3")
        handoff.start("job_fast", recovery)
        kind, outcome = handoff.block("job_fast", timeout_seconds=2.0)
        self.assertEqual(kind, "finished")
        self.assertEqual(outcome["output"], "fast")
        events = self.session_store.get_events("sess_3", kinds=(ASYNC_TOOL_RESULT_KIND,))
        self.assertEqual(events, [])


class TestResumeAndNotifySessionGenuineCrash(unittest.TestCase):
    """The real proof: a separate process starts a job, backgrounds it,
    then dies for real (os._exit, no cleanup). A fresh process resumes
    and the backgrounded job's real outcome must land in the session's
    own durable event log -- proving a crash of the harness that started
    the call never loses the eventual result from the model's visible
    history."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.job_store_path = os.path.join(self.tmp.name, "jobs.db")
        self.session_store_path = os.path.join(self.tmp.name, "session.db")

    def tearDown(self):
        self.tmp.cleanup()

    def test_resume_after_crash_appears_as_session_event(self):
        done_marker = os.path.join(self.tmp.name, "crash_done.json")
        result = subprocess.run(
            [
                sys.executable,
                str(FIXTURES / "crash_harness.py"),
                self.job_store_path,
                "job_crash_bridge",
                "0.6",
                done_marker,
                "0.05",
                "raw",
            ],
            cwd=str(FIXTURES),
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertNotIn("AssertionError", result.stderr, result.stderr)

        job_store = JobStore(self.job_store_path)
        session_store = SessionStore(self.session_store_path)
        resumed = resume_and_notify_session(
            job_store, session_store, session_id="sess_resume", per_job_timeout=5.0
        )
        self.assertEqual(resumed, ["job_crash_bridge"])

        events = session_store.get_events("sess_resume", kinds=(ASYNC_TOOL_RESULT_KIND,))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].payload["job_id"], "job_crash_bridge")
        self.assertIn("real-outcome", events[0].payload["body"])

        # A second resume must not duplicate the session event either.
        resumed_again = resume_and_notify_session(
            job_store, session_store, session_id="sess_resume", per_job_timeout=1.0
        )
        self.assertEqual(resumed_again, [])
        events_again = session_store.get_events("sess_resume", kinds=(ASYNC_TOOL_RESULT_KIND,))
        self.assertEqual(len(events_again), 1)

        job_store.close()
        session_store.close()


if __name__ == "__main__":
    unittest.main()
