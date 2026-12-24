import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from command_inbox import AckDecision, CommandInbox, ExecuteDecision  # noqa: E402
from command_inbox_session_bridge import (  # noqa: E402
    COMMAND_SETTLED_KIND,
    GLOBAL_SESSION_KEY,
    make_fallback_from_session_store,
    make_session_backed_inbox,
)
from managed_session import SessionStore  # noqa: E402


def execute_decide(command_type: str, payload: dict):
    return ExecuteDecision(ack={"command_id": payload["command_id"], "status": "accepted"})


def reject_decide(command_type: str, payload: dict):
    return AckDecision(ack={"status": "rejected", "reason_code": "proto.noop"}, remember=False)


class TestCommandSettledEventLogging(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.session_store = SessionStore(os.path.join(self.tmp.name, "session.db"))

    def tearDown(self):
        self.session_store.close()
        self.tmp.cleanup()

    def test_real_settle_produces_exactly_one_command_settled_event(self):
        inbox = make_session_backed_inbox(execute_decide, self.session_store)
        outcome = inbox.handle("sess_1", "cmd_1", "client_a", "do_thing", {"command_id": "cmd_1"})
        self.assertEqual(outcome.kind, "execute")
        outcome.settle({"status": "succeeded", "result": "42"})

        events = self.session_store.get_events("sess_1")
        settled = [e for e in events if e.kind == COMMAND_SETTLED_KIND]
        self.assertEqual(len(settled), 1)
        self.assertEqual(settled[0].payload["command_id"], "cmd_1")
        self.assertEqual(settled[0].payload["final_ack"]["status"], "succeeded")
        self.assertEqual(settled[0].payload["final_ack"]["result"], "42")

    def test_duplicate_retry_after_settle_does_not_log_a_second_event(self):
        inbox = make_session_backed_inbox(execute_decide, self.session_store)
        outcome = inbox.handle("sess_1", "cmd_1", "client_a", "do_thing", {"command_id": "cmd_1"})
        outcome.settle({"status": "succeeded"})

        # A retry with the SAME identity after settle must resolve as a
        # duplicate ack -- not re-execute, and therefore not fire
        # on_settle a second time.
        retry = inbox.handle("sess_1", "cmd_1", "client_a", "do_thing", {"command_id": "cmd_1"})
        self.assertEqual(retry.kind, "ack")
        self.assertEqual(retry.ack["status"], "duplicate")

        settled = [e for e in self.session_store.get_events("sess_1") if e.kind == COMMAND_SETTLED_KIND]
        self.assertEqual(len(settled), 1)

    def test_reject_only_ack_never_logs_a_session_event(self):
        inbox = make_session_backed_inbox(reject_decide, self.session_store)
        outcome = inbox.handle("sess_1", "cmd_2", "client_a", "do_thing", {"command_id": "cmd_2"})
        self.assertEqual(outcome.kind, "ack")
        self.assertEqual(outcome.ack["status"], "rejected")

        events = self.session_store.get_events("sess_1")
        self.assertEqual([e for e in events if e.kind == COMMAND_SETTLED_KIND], [])

    def test_none_session_id_logs_under_global_session_key(self):
        inbox = make_session_backed_inbox(execute_decide, self.session_store)
        outcome = inbox.handle(None, "cmd_3", "client_a", "do_thing", {"command_id": "cmd_3"})
        outcome.settle({"status": "succeeded"})

        global_events = self.session_store.get_events(GLOBAL_SESSION_KEY)
        settled = [e for e in global_events if e.kind == COMMAND_SETTLED_KIND]
        self.assertEqual(len(settled), 1)
        self.assertEqual(settled[0].payload["command_id"], "cmd_3")

        # And a plain "sess_1" session, never touched, stays empty.
        self.assertEqual(self.session_store.get_events("sess_1"), [])

    def test_two_different_sessions_each_get_their_own_event(self):
        inbox = make_session_backed_inbox(execute_decide, self.session_store)
        o1 = inbox.handle("sess_a", "cmd_4", "client_a", "do_thing", {"command_id": "cmd_4"})
        o2 = inbox.handle("sess_b", "cmd_4", "client_a", "do_thing", {"command_id": "cmd_4"})
        o1.settle({"status": "succeeded", "from": "a"})
        o2.settle({"status": "succeeded", "from": "b"})

        a_events = [e for e in self.session_store.get_events("sess_a") if e.kind == COMMAND_SETTLED_KIND]
        b_events = [e for e in self.session_store.get_events("sess_b") if e.kind == COMMAND_SETTLED_KIND]
        self.assertEqual(len(a_events), 1)
        self.assertEqual(len(b_events), 1)
        self.assertEqual(a_events[0].payload["final_ack"]["from"], "a")
        self.assertEqual(b_events[0].payload["final_ack"]["from"], "b")

    def test_bridge_still_blocks_a_concurrent_duplicate_on_the_shared_result(self):
        # Not re-proving command-inbox's own FIFO-gate concurrency suite --
        # just confirming the bridged inbox is still a REAL CommandInbox
        # (same query()/handle() blocking semantics), not a shim that lost
        # them.
        import threading

        inbox = make_session_backed_inbox(execute_decide, self.session_store)
        outcome = inbox.handle("sess_1", "cmd_5", "client_a", "do_thing", {"command_id": "cmd_5"})
        results = []

        def query_blocks():
            results.append(inbox.query("sess_1", "cmd_5"))

        t = threading.Thread(target=query_blocks)
        t.start()
        self.assertTrue(t.is_alive())
        outcome.settle({"status": "succeeded", "proof": "real-block"})
        t.join(timeout=5)
        self.assertEqual(results[0]["proof"], "real-block")


class TestDurableFallbackRoundTrip(unittest.TestCase):
    """Closes the loop between the same-day move (every settle logged
    durably) and the within-a-week move (a fallback chain consulted on
    an in-memory miss) -- a real settle-then-recover round trip through
    the actual SQLite-backed SessionStore, not two independently-tested
    halves taken on faith to compose."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, "session.db")
        self.session_store = SessionStore(self.db_path)

    def tearDown(self):
        self.session_store.close()
        self.tmp.cleanup()

    def _churn_and_settle(self, inbox: CommandInbox, bucket, count: int) -> None:
        for i in range(count):
            outcome = inbox.handle(bucket, f"churn-{i}", "c", "noop", {"command_id": f"churn-{i}"})
            outcome.settle({"status": "succeeded"})

    def test_evicted_command_resolves_via_the_real_durable_log_not_a_stand_in(self):
        # First, confirm the base failure mode with NO fallback attached
        # (a bare CommandInbox, same session_store never even consulted):
        # churn genuinely evicts the command from settled, query() really
        # does come back unknown.
        bare = CommandInbox(execute_decide, settled_limit=4)
        bare.handle("sess_1", "cmd_1", "client_a", "do_thing", {"command_id": "cmd_1"}).settle(
            {"status": "succeeded", "result": "real work happened once"}
        )
        self._churn_and_settle(bare, "sess_1", 10)
        self.assertIsNone(bare.query("sess_1", "cmd_1"))

        # Now the session-backed inbox: same churn, same in-memory
        # eviction, but the real durable SessionStore (not a synthetic
        # dict) recovers the fact.
        inbox = make_session_backed_inbox(execute_decide, self.session_store, settled_limit=4)
        outcome = inbox.handle("sess_1", "cmd_1", "client_a", "do_thing", {"command_id": "cmd_1"})
        outcome.settle({"status": "succeeded", "result": "real work happened once"})
        self._churn_and_settle(inbox, "sess_1", 10)

        retry = inbox.handle("sess_1", "cmd_1", "client_a", "do_thing", {"command_id": "cmd_1"})
        self.assertEqual(retry.kind, "ack")
        self.assertEqual(retry.ack["status"], "duplicate")
        self.assertEqual(retry.ack["result"], "real work happened once")

    def test_fallback_recovered_identity_still_catches_a_real_conflict_through_sqlite(self):
        inbox = make_session_backed_inbox(execute_decide, self.session_store, settled_limit=4)
        outcome = inbox.handle(
            "sess_1", "cmd_1", "client_a", "do_thing", {"command_id": "cmd_1", "x": 1}
        )
        outcome.settle({"status": "succeeded"})
        self._churn_and_settle(inbox, "sess_1", 10)

        # A retry reusing the now-evicted "cmd_1" with a GENUINELY
        # DIFFERENT payload must be rejected as a conflict, not silently
        # replayed -- only possible because the durable event also
        # carried the original request_identity.
        conflicting = inbox.handle(
            "sess_1", "cmd_1", "client_a", "do_thing", {"command_id": "cmd_1", "x": 2}
        )
        self.assertEqual(conflicting.kind, "ack")
        self.assertEqual(conflicting.ack["status"], "rejected")
        self.assertEqual(conflicting.ack["reason_code"], "proto.commandConflict")

    def test_brand_new_inbox_same_session_store_recovers_a_command_it_never_admitted(self):
        """The real restart case: a FRESH CommandInbox (zero in-memory
        state of its own -- as if the harness process restarted) shares
        only the durable SessionStore with the one that originally
        admitted and settled the command. It still resolves correctly,
        purely from durable storage."""
        first_process_inbox = make_session_backed_inbox(
            execute_decide, self.session_store, settled_limit=4
        )
        outcome = first_process_inbox.handle(
            "sess_1", "cmd_restart", "client_a", "do_thing", {"command_id": "cmd_restart"}
        )
        outcome.settle({"status": "succeeded", "from": "before the restart"})

        fresh_process_inbox = make_session_backed_inbox(
            execute_decide, self.session_store, settled_limit=4
        )
        retry = fresh_process_inbox.handle(
            "sess_1", "cmd_restart", "client_a", "do_thing", {"command_id": "cmd_restart"}
        )
        self.assertEqual(retry.kind, "ack")
        self.assertEqual(retry.ack["status"], "duplicate")
        self.assertEqual(retry.ack["from"], "before the restart")

    def test_standalone_fallback_function_returns_none_for_a_command_never_logged(self):
        fallback = make_fallback_from_session_store(self.session_store)
        self.assertIsNone(fallback("sess_1", "never-happened"))


if __name__ == "__main__":
    unittest.main()
