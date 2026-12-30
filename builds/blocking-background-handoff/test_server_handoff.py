import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from handoff import BlockingHandoff, HandoffRefused, JobStore, Recovery  # noqa: E402
from server_handoff import DEFAULT_TTL_SECONDS, REFUSED_MESSAGE, ServerHandoff  # noqa: E402
from handoff import DONT_POLL_TEMPLATE  # noqa: E402


class FakeClock:
    def __init__(self, start: float = 1000.0):
        self.t = start

    def now(self) -> float:
        return self.t

    def advance(self, seconds: float) -> None:
        self.t += seconds


class TestServerHandoffSignal(unittest.TestCase):
    def test_default_ttl_matches_real_source(self):
        self.assertEqual(DEFAULT_TTL_SECONDS, 120.0)

    def test_inactive_before_begin(self):
        clock = FakeClock()
        signal = ServerHandoff(now=clock.now)
        self.assertFalse(signal.active())

    def test_active_immediately_after_begin(self):
        clock = FakeClock()
        signal = ServerHandoff(now=clock.now)
        signal.begin()
        self.assertTrue(signal.active())

    def test_expires_after_ttl_elapses(self):
        clock = FakeClock()
        signal = ServerHandoff(ttl_seconds=10.0, now=clock.now)
        signal.begin()
        clock.advance(9.9)
        self.assertTrue(signal.active())
        clock.advance(0.2)
        self.assertFalse(signal.active())

    def test_clear_deactivates_immediately(self):
        clock = FakeClock()
        signal = ServerHandoff(ttl_seconds=100.0, now=clock.now)
        signal.begin()
        self.assertTrue(signal.active())
        signal.clear()
        self.assertFalse(signal.active())

    def test_a_second_begin_resets_the_window(self):
        clock = FakeClock()
        signal = ServerHandoff(ttl_seconds=10.0, now=clock.now)
        signal.begin()
        clock.advance(9.0)
        signal.begin()  # a fresh handoff signal, resets the TTL
        clock.advance(9.0)
        self.assertTrue(signal.active())


class TestStartRefusedDuringHandoff(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = JobStore(os.path.join(self.tmp.name, "jobs.db"))
        self.handoff = BlockingHandoff(store=self.store)
        self.recovery = Recovery(pid=os.getpid(), done_marker=os.path.join(self.tmp.name, "never.json"))

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_start_refused_while_signal_active(self):
        clock = FakeClock()
        signal = ServerHandoff(now=clock.now)
        signal.begin()
        with self.assertRaises(HandoffRefused) as ctx:
            self.handoff.start("job_refused", self.recovery, handoff_signal=signal)
        self.assertEqual(str(ctx.exception), REFUSED_MESSAGE)

    def test_refused_start_never_persists_a_job_row(self):
        """Nothing happened at all -- no row, nothing to park or resume
        later, unlike a call that was already running."""
        clock = FakeClock()
        signal = ServerHandoff(now=clock.now)
        signal.begin()
        with self.assertRaises(HandoffRefused):
            self.handoff.start("job_never_persisted", self.recovery, handoff_signal=signal)
        self.assertIsNone(self.store.get_job("job_never_persisted"))

    def test_start_succeeds_with_no_signal_supplied(self):
        # Default behavior (no handoff_signal argument at all) is
        # completely unchanged -- the real risk of this addition.
        self.handoff.start("job_no_signal", self.recovery)
        self.assertIsNotNone(self.store.get_job("job_no_signal"))

    def test_start_succeeds_once_signal_clears(self):
        clock = FakeClock()
        signal = ServerHandoff(now=clock.now)
        signal.begin()
        signal.clear()
        self.handoff.start("job_after_clear", self.recovery, handoff_signal=signal)
        self.assertIsNotNone(self.store.get_job("job_after_clear"))

    def test_start_succeeds_after_signal_naturally_expires(self):
        clock = FakeClock()
        signal = ServerHandoff(ttl_seconds=5.0, now=clock.now)
        signal.begin()
        clock.advance(5.1)
        self.handoff.start("job_after_expiry", self.recovery, handoff_signal=signal)
        self.assertIsNotNone(self.store.get_job("job_after_expiry"))

    def test_refused_advice_is_opposite_of_already_running_advice(self):
        """The real source's whole point: these two messages must never
        say the same thing. One tells the caller to retry; the other
        tells it specifically not to."""
        self.assertNotEqual(REFUSED_MESSAGE, DONT_POLL_TEMPLATE)
        self.assertIn("run it again", REFUSED_MESSAGE.lower())
        self.assertNotIn("don't", REFUSED_MESSAGE.lower())
        self.assertIn("don't", DONT_POLL_TEMPLATE.lower())


if __name__ == "__main__":
    unittest.main()
