import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from managed_session import (
    Hands,
    SandboxExecutionError,
    SessionNotFound,
    SessionStore,
    build_context_window,
)

HERE = os.path.dirname(os.path.abspath(__file__))


class TestEmitAndGetEvents(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.store = SessionStore(self.tmp.name)

    def tearDown(self):
        self.store.close()
        os.unlink(self.tmp.name)

    def test_events_get_monotonic_sequence_numbers(self):
        a = self.store.emit_event("s1", "model_request", {"text": "hi"})
        b = self.store.emit_event("s1", "tool_call", {"tool": "run"})
        self.assertEqual(a.seq, 1)
        self.assertEqual(b.seq, 2)

    def test_get_events_returns_full_history_in_order(self):
        for i in range(5):
            self.store.emit_event("s1", "tool_call", {"i": i})
        events = self.store.get_events("s1")
        self.assertEqual([e.seq for e in events], [1, 2, 3, 4, 5])
        self.assertEqual([e.payload["i"] for e in events], [0, 1, 2, 3, 4])

    def test_get_events_is_a_positional_slice(self):
        for i in range(10):
            self.store.emit_event("s1", "tool_call", {"i": i})
        middle = self.store.get_events("s1", start=4, end=7)
        self.assertEqual([e.seq for e in middle], [4, 5, 6, 7])

    def test_get_events_filters_by_kind_without_renumbering(self):
        self.store.emit_event("s1", "model_request", {})
        self.store.emit_event("s1", "tool_call", {})
        self.store.emit_event("s1", "tool_result", {})
        self.store.emit_event("s1", "tool_call", {})
        calls = self.store.get_events("s1", kinds=("tool_call",))
        self.assertEqual([e.seq for e in calls], [2, 4])  # true original seq, not re-numbered

    def test_sessions_are_independent(self):
        self.store.emit_event("s1", "tool_call", {})
        self.store.emit_event("s2", "tool_call", {})
        self.store.emit_event("s2", "tool_call", {})
        self.assertEqual(self.store.get_session("s1").last_seq, 1)
        self.assertEqual(self.store.get_session("s2").last_seq, 2)

    def test_unknown_session_raises(self):
        with self.assertRaises(SessionNotFound):
            self.store.get_session("never-existed")

    def test_end_session_marks_status(self):
        self.store.emit_event("s1", "tool_call", {})
        self.assertEqual(self.store.get_session("s1").status, "active")
        self.store.end_session("s1")
        self.assertEqual(self.store.get_session("s1").status, "ended")


class TestWake(unittest.TestCase):
    """wake() must recover purely from the durable log -- no access to
    whatever a dead harness held in memory."""

    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.store = SessionStore(self.tmp.name)

    def tearDown(self):
        self.store.close()
        os.unlink(self.tmp.name)

    def test_wake_reports_the_true_last_seq(self):
        for i in range(3):
            self.store.emit_event("s1", "tool_call", {"i": i})
        handle = self.store.wake("s1")
        self.assertEqual(handle.last_seq, 3)

    def test_events_since_wake_returns_only_whats_new(self):
        for i in range(3):
            self.store.emit_event("s1", "tool_call", {"i": i})
        handle = self.store.wake("s1")
        self.store.emit_event("s1", "tool_call", {"i": "new-1"})
        self.store.emit_event("s1", "tool_call", {"i": "new-2"})
        new_events = handle.events_since_wake(self.store)
        self.assertEqual([e.payload["i"] for e in new_events], ["new-1", "new-2"])

    def test_wake_on_unknown_session_raises(self):
        with self.assertRaises(SessionNotFound):
            self.store.wake("never-existed")


class TestContextWindowDoesNotLoseHistory(unittest.TestCase):
    """The article's own central distinction: the session stores
    everything; the harness decides what subset Claude sees next. The
    omitted events must still be retrievable on demand."""

    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.store = SessionStore(self.tmp.name)
        for i in range(20):
            self.store.emit_event("s1", "tool_call", {"i": i})

    def tearDown(self):
        self.store.close()
        os.unlink(self.tmp.name)

    def test_tail_window_is_the_most_recent_events_only(self):
        window = build_context_window(self.store, "s1", tail=5)
        self.assertEqual([e.seq for e in window], [16, 17, 18, 19, 20])

    def test_older_events_omitted_from_the_window_are_still_retrievable(self):
        window = build_context_window(self.store, "s1", tail=5)
        window_seqs = {e.seq for e in window}
        self.assertNotIn(1, window_seqs)  # omitted from the working set...
        full_history = self.store.get_events("s1")
        self.assertEqual(len(full_history), 20)  # ...but never actually lost
        earliest = self.store.get_events("s1", start=1, end=1)
        self.assertEqual(len(earliest), 1)
        self.assertEqual(earliest[0].payload["i"], 0)

    def test_tail_window_larger_than_history_returns_everything(self):
        window = build_context_window(self.store, "s1", tail=1000)
        self.assertEqual(len(window), 20)


class TestHandsFailureIsAToolCallErrorNotAHarnessCrash(unittest.TestCase):
    """A sandbox/tool failure must surface as a typed exception the
    harness can catch and hand back to the model -- it must never be
    indistinguishable from a harness-level crash."""

    def test_an_unregistered_tool_raises_sandbox_execution_error(self):
        hands = Hands()
        with self.assertRaises(SandboxExecutionError):
            hands.execute("does-not-exist", {})

    def test_a_tool_that_itself_raises_is_wrapped_not_propagated_raw(self):
        hands = Hands()
        hands.register("flaky", lambda _: (_ for _ in ()).throw(RuntimeError("disk full")))
        with self.assertRaises(SandboxExecutionError) as ctx:
            hands.execute("flaky", {})
        self.assertIn("disk full", str(ctx.exception))

    def test_the_harness_can_catch_it_and_keep_going(self):
        hands = Hands()
        hands.register("flaky", lambda _: (_ for _ in ()).throw(RuntimeError("boom")))
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        try:
            store = SessionStore(tmp.name)
            try:
                hands.execute("flaky", {})
            except SandboxExecutionError as exc:
                store.emit_event("s1", "tool_result", {"error": str(exc)})
            # The harness process is still alive and the session is still usable.
            store.emit_event("s1", "model_request", {"text": "try something else"})
            self.assertEqual(store.get_session("s1").last_seq, 2)
            store.close()
        finally:
            os.unlink(tmp.name)

    def test_provision_returns_a_fresh_opaque_container_id(self):
        hands = Hands()
        a = hands.provision({"image": "python:3.12"})
        b = hands.provision({"image": "python:3.12"})
        c = hands.provision({"image": "python:3.11"})
        self.assertEqual(a, b)  # the same recipe deterministically names the same container id
        self.assertNotEqual(a, c)


class TestRealSubprocessCrashAndResume(unittest.TestCase):
    """The test that actually proves durability: a REAL process is
    killed with os._exit(1) right after an event commits -- exactly
    what a hard container crash does -- and a brand-new process later
    resumes correctly using only the SQLite-backed log, never the dead
    process's memory."""

    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()

    def tearDown(self):
        os.unlink(self.tmp.name)

    def _run(self, *extra_args):
        return subprocess.run(
            [sys.executable, os.path.join(HERE, "harness_runner.py"), self.tmp.name, "s1", *extra_args],
            capture_output=True, text=True, timeout=10,
        )

    def test_crashed_subprocess_exits_nonzero(self):
        result = self._run("--turns", "5", "--crash-after", "3")
        self.assertNotEqual(result.returncode, 0)

    def test_events_committed_before_the_crash_survive_it(self):
        self._run("--turns", "5", "--crash-after", "3")
        store = SessionStore(self.tmp.name)
        try:
            meta = store.get_session("s1")
            # crash-after=3 means exactly 3 events committed before os._exit(1).
            self.assertEqual(meta.last_seq, 3)
            self.assertEqual(meta.status, "active")  # the crash never reached end_session
        finally:
            store.close()

    def test_a_fresh_process_resumes_from_the_real_crash_point(self):
        crashed = self._run("--turns", "5", "--crash-after", "3")
        self.assertNotEqual(crashed.returncode, 0)

        resumed = self._run("--turns", "5", "--resume")
        self.assertEqual(resumed.returncode, 0)

        store = SessionStore(self.tmp.name)
        try:
            meta = store.get_session("s1")
            self.assertEqual(meta.status, "ended")  # the resumed run completed cleanly

            # The crash happened mid-turn 1: its tool_call committed
            # (seq 3) but its tool_result never did. Resume must not
            # pretend that never happened -- it marks the interrupted
            # call abandoned, THEN redoes turn 1 for real, rather than
            # silently treating the abandoned call as if it had
            # completed or silently re-using its result.
            abandoned = store.get_events("s1", kinds=("tool_call_abandoned",))
            self.assertEqual(len(abandoned), 1)
            self.assertEqual(abandoned[0].payload["turn"], 1)

            tool_calls = store.get_events("s1", kinds=("tool_call",))
            turns_called = [e.payload["turn"] for e in tool_calls]
            # Turn 1 legitimately appears twice: once abandoned, once
            # redone. Every other turn appears exactly once.
            self.assertEqual(sorted(turns_called), [0, 1, 1, 2, 3, 4])

            tool_results = store.get_events("s1", kinds=("tool_result",))
            turns_resulted = [e.payload["turn"] for e in tool_results]
            # Every turn gets exactly one real result -- the abandoned
            # attempt never gets a (fabricated) one of its own.
            self.assertEqual(sorted(turns_resulted), [0, 1, 2, 3, 4])

            # 1 abandoned marker + 6 tool_calls + 5 tool_results = 12.
            self.assertEqual(meta.last_seq, 12)
        finally:
            store.close()

    def test_a_clean_run_with_no_crash_needs_no_resume(self):
        result = self._run("--turns", "3")
        self.assertEqual(result.returncode, 0)
        store = SessionStore(self.tmp.name)
        try:
            meta = store.get_session("s1")
            self.assertEqual(meta.status, "ended")
            self.assertEqual(meta.last_seq, 6)
        finally:
            store.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
