"""Real tests of command_inbox.py, including the real concurrency
properties exercised with actual OS threads (not simulated
sequentially) -- the in-flight duplicate-waits-on-shared-result
property and the strict per-session FIFO/parallel-across-sessions
property both depend on genuine thread scheduling to mean anything.
"""

from __future__ import annotations

import threading
import time
import unittest

from command_inbox import (
    AckDecision,
    AckOutcome,
    CommandInbox,
    ExecuteDecision,
    ExecuteOutcome,
    request_identity,
)


def allow_everything(command_type: str, payload: dict) -> ExecuteDecision:
    return ExecuteDecision(ack={"command_id": "?", "status": "accepted"})


class TestRequestIdentity(unittest.TestCase):
    def test_same_request_same_identity(self):
        a = request_identity("client1", "createSession", {"name": "x", "roots": ["a"]})
        b = request_identity("client1", "createSession", {"name": "x", "roots": ["a"]})
        self.assertEqual(a, b)

    def test_field_order_does_not_change_identity(self):
        a = request_identity("c1", "t", {"a": 1, "b": 2})
        b = request_identity("c1", "t", {"b": 2, "a": 1})
        self.assertEqual(a, b)

    def test_different_payload_different_identity(self):
        a = request_identity("c1", "t", {"a": 1})
        b = request_identity("c1", "t", {"a": 2})
        self.assertNotEqual(a, b)

    def test_host_injected_field_excluded_from_identity_real_bug_fix(self):
        """The real source's own documented bug: a legitimate retry's
        payload can differ in fields the HOST injects at dispatch time
        (its own example: additionalDirectories changing between
        retries because the project's roots changed). Excluding that
        field must make the two payloads identical for identity
        purposes, even though the raw dicts differ."""
        first = {"name": "proj", "additionalDirectories": []}
        retried = {"name": "proj", "additionalDirectories": ["/new/root"]}
        without_exclusion_a = request_identity("c1", "createSession", first)
        without_exclusion_b = request_identity("c1", "createSession", retried)
        self.assertNotEqual(
            without_exclusion_a, without_exclusion_b,
            "sanity check: without exclusion these really do differ",
        )
        excluded = frozenset({"additionalDirectories"})
        with_exclusion_a = request_identity("c1", "createSession", first, excluded)
        with_exclusion_b = request_identity("c1", "createSession", retried, excluded)
        self.assertEqual(with_exclusion_a, with_exclusion_b)


class TestBasicAdmissionAndSettle(unittest.TestCase):
    def test_simple_execute_then_settle_then_duplicate_retry(self):
        inbox = CommandInbox(decide=allow_everything)
        outcome = inbox.handle("s1", "cmd1", "client1", "doThing", {"x": 1})
        self.assertIsInstance(outcome, ExecuteOutcome)
        self.assertEqual(outcome.admission_seq, 1)
        outcome.settle({"status": "completed", "result": {"ok": True}})

        retry = inbox.handle("s1", "cmd1", "client1", "doThing", {"x": 1})
        self.assertIsInstance(retry, AckOutcome)
        self.assertEqual(retry.ack["status"], "duplicate")
        self.assertEqual(retry.ack["result"], {"ok": True})

    def test_conflicting_request_same_key_different_identity_is_rejected(self):
        inbox = CommandInbox(decide=allow_everything)
        outcome = inbox.handle("s1", "cmd1", "client1", "doThing", {"x": 1})
        self.assertIsInstance(outcome, ExecuteOutcome)
        conflict = inbox.handle("s1", "cmd1", "client1", "doThing", {"x": 999})
        self.assertIsInstance(conflict, AckOutcome)
        self.assertEqual(conflict.ack["status"], "rejected")
        self.assertEqual(conflict.ack["reason_code"], "proto.commandConflict")

    def test_host_injected_field_exclusion_prevents_false_conflict(self):
        """End-to-end version of the real bug fix: the SAME command id
        retried with a host-injected field changed must settle as a
        genuine retry, not a conflict -- once the caller tells the
        inbox which field is host-derived."""
        inbox = CommandInbox(decide=allow_everything)
        excluded = frozenset({"additionalDirectories"})
        first = inbox.handle(
            "s1", "cmd1", "client1", "createSession",
            {"name": "proj", "additionalDirectories": []}, exclude_fields=excluded,
        )
        self.assertIsInstance(first, ExecuteOutcome)

        # The retry (host-injected field changed) is still in flight --
        # calling it synchronously here would block the test thread, so
        # it runs on its own thread while `first` is still open, then
        # `first.settle()` unblocks it with the real shared result.
        result_holder: dict = {}
        thread = threading.Thread(target=lambda: result_holder.setdefault(
            "retry_outcome",
            inbox.handle(
                "s1", "cmd1", "client1", "createSession",
                {"name": "proj", "additionalDirectories": ["/new/root"]}, exclude_fields=excluded,
            ),
        ))
        thread.start()
        time.sleep(0.05)
        first.settle({"status": "completed", "result": {"sessionId": "sess_abc"}})
        thread.join(timeout=2)
        retry_outcome = result_holder["retry_outcome"]
        self.assertIsInstance(retry_outcome, AckOutcome)
        self.assertEqual(retry_outcome.ack["status"], "duplicate")
        self.assertEqual(retry_outcome.ack["result"], {"sessionId": "sess_abc"})

    def test_failed_status_never_overwritten_by_duplicate(self):
        inbox = CommandInbox(decide=allow_everything)
        outcome = inbox.handle("s1", "cmd1", "client1", "doThing", {"x": 1})
        outcome.settle({"status": "failed", "reason_code": "boom"})
        retry = inbox.handle("s1", "cmd1", "client1", "doThing", {"x": 1})
        self.assertEqual(retry.ack["status"], "failed")
        self.assertEqual(retry.ack["reason_code"], "boom")

    def test_noop_decision_remembered_and_replayed_as_duplicate(self):
        def decide_noop(command_type, payload):
            return AckDecision(
                ack={"command_id": "cmd1", "status": "noop", "reason_code": "proto.lateStop"},
                remember=True,
            )

        inbox = CommandInbox(decide=decide_noop)
        first = inbox.handle("s1", "cmd1", "client1", "stop", {})
        self.assertIsInstance(first, AckOutcome)
        self.assertEqual(first.ack["status"], "noop")
        retry = inbox.handle("s1", "cmd1", "client1", "stop", {})
        self.assertEqual(retry.ack["status"], "duplicate")
        self.assertEqual(retry.ack["reason_code"], "proto.lateStop")

    def test_reject_decision_not_remembered_by_default(self):
        def decide_reject(command_type, payload):
            return AckDecision(
                ack={"command_id": "cmd1", "status": "rejected", "reason_code": "proto.sessionNotFound"},
                remember=False,
            )

        inbox = CommandInbox(decide=decide_reject)
        first = inbox.handle("s1", "cmd1", "client1", "doThing", {})
        self.assertEqual(first.ack["status"], "rejected")
        # Not remembered -> a later retry gets evaluated fresh again,
        # not replayed as a duplicate of a rejection.
        second = inbox.handle("s1", "cmd1", "client1", "doThing", {})
        self.assertEqual(second.ack["status"], "rejected")
        self.assertNotIn("duplicate", [first.ack["status"], second.ack["status"]])


class TestInFlightDuplicateWaitsOnSharedResult(unittest.TestCase):
    """The central idempotency property, proven with a REAL second
    thread racing the first -- not simulated sequentially."""

    def test_two_concurrent_handles_same_key_share_one_final_result(self):
        inbox = CommandInbox(decide=allow_everything)
        first = inbox.handle("s1", "cmd1", "client1", "doThing", {"x": 1})
        self.assertIsInstance(first, ExecuteOutcome)

        results: list = []

        def duplicate_caller():
            outcome = inbox.handle("s1", "cmd1", "client1", "doThing", {"x": 1})
            results.append(outcome)

        thread = threading.Thread(target=duplicate_caller)
        thread.start()
        time.sleep(0.1)
        # The duplicate caller must be BLOCKED right now, not have
        # returned an empty/"unknown" ack while the real work is
        # still genuinely running.
        self.assertTrue(thread.is_alive())

        first.settle({"status": "completed", "result": {"value": 42}})
        thread.join(timeout=2)
        self.assertFalse(thread.is_alive())
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].ack["status"], "duplicate")
        self.assertEqual(results[0].ack["result"], {"value": 42})

    def test_query_during_execution_never_reports_unknown(self):
        inbox = CommandInbox(decide=allow_everything)
        outcome = inbox.handle("s1", "cmd1", "client1", "doThing", {"x": 1})
        self.assertIsInstance(outcome, ExecuteOutcome)

        query_result: list = []
        thread = threading.Thread(
            target=lambda: query_result.append(inbox.query("s1", "cmd1"))
        )
        thread.start()
        time.sleep(0.05)
        self.assertTrue(thread.is_alive(), "query must block on the still-running command")
        outcome.settle({"status": "completed", "result": {"done": True}})
        thread.join(timeout=2)
        self.assertEqual(query_result[0]["result"], {"done": True})


class TestSettledLRUNeverEvictsPinnedEntries(unittest.TestCase):
    """The specific real bug the three-tier design exists to fix: LRU
    churn on the SETTLED tier must never touch a command that's still
    genuinely in flight or pinned as a live input."""

    def _churn_settled(self, inbox: CommandInbox, bucket_session: str, count: int) -> None:
        for i in range(count):
            outcome = inbox.handle(bucket_session, f"filler_{i}", "client1", "doThing", {"i": i})
            outcome.settle({"status": "completed", "result": {"i": i}})

    def test_in_flight_entry_survives_512_plus_settled_churn(self):
        """Within one session, a command only executes once the previous
        one has settled -- real, correct serialization, not a bug to
        work around. So the realistic version of "a NEW in-flight entry
        survives heavy prior churn" (the real test's own name: "新
        in-flight", a *new* in-flight command) admits the pinned command
        AFTER 600 earlier commands have already churned the settled LRU
        well past its 512 default limit, then proves eviction never
        reaches into `_in_flight` regardless of how much churn preceded
        it -- querying it must BLOCK on the real shared result, not ever
        report "unknown" for a command that is, in fact, still running."""
        inbox = CommandInbox(decide=allow_everything)
        self._churn_settled(inbox, "s1", 600)  # well past the 512 default limit

        pinned = inbox.handle("s1", "cmd_pinned", "client1", "doThing", {"important": True})
        self.assertIsInstance(pinned, ExecuteOutcome)

        result: list = []
        thread = threading.Thread(target=lambda: result.append(inbox.query("s1", "cmd_pinned")))
        thread.start()
        time.sleep(0.05)
        self.assertTrue(thread.is_alive(), "still pinned and in-flight, must still be blocking")
        pinned.settle({"status": "completed", "result": {"survived": True}})
        thread.join(timeout=2)
        self.assertEqual(result[0]["result"], {"survived": True})

    def test_live_input_pin_survives_settled_churn(self):
        inbox = CommandInbox(decide=allow_everything)
        self._churn_settled(inbox, "s1", 600)
        inbox.pin_live_input("s1", "cmd_live", {"command_id": "cmd_live", "status": "accepted"})
        self._churn_settled(inbox, "s1", 600)
        self.assertEqual(inbox.query("s1", "cmd_live")["status"], "accepted")
        self.assertTrue(inbox.has_pinned_session_state("s1"))

    def test_settled_lru_evicts_oldest_beyond_limit(self):
        inbox = CommandInbox(decide=allow_everything, settled_limit=10)
        for i in range(15):
            outcome = inbox.handle("s1", f"cmd_{i}", "client1", "doThing", {"i": i})
            outcome.settle({"status": "completed", "result": {"i": i}})
        # The first 5 (oldest) should be evicted -- querying them must
        # re-run the host's decide() fresh (reported here as a brand
        # new ExecuteOutcome, since there's no durable fallback in
        # this module), not resolve to the old settled result.
        self.assertIsNone(inbox.query("s1", "cmd_0"))
        self.assertIsNotNone(inbox.query("s1", "cmd_14"))

    def test_settled_lru_isolated_per_session(self):
        inbox = CommandInbox(decide=allow_everything, settled_limit=5)
        # "shared_name" is session_A's FIRST command -- later churn in
        # session_A's own bucket will push it out of session_A's
        # bounded LRU, same as any other filler.
        first = inbox.handle("session_A", "shared_name", "client1", "doThing", {"session": "A"})
        first.settle({"status": "completed", "result": {"session": "A"}})
        for i in range(10):
            outcome = inbox.handle("session_A", f"cmd_{i}", "client1", "doThing", {"i": i})
            outcome.settle({"status": "completed", "result": {"i": i}})
        self.assertIsNone(inbox.query("session_A", "shared_name"), "evicted from session_A's own LRU")

        # The SAME command id, freshly admitted in a completely
        # different session bucket, is untouched by session_A's churn.
        outcome_b = inbox.handle("session_B", "shared_name", "client1", "doThing", {"session": "B"})
        self.assertIsInstance(outcome_b, ExecuteOutcome)
        outcome_b.settle({"status": "completed", "result": {"session": "B"}})
        self.assertEqual(inbox.query("session_B", "shared_name")["result"], {"session": "B"})


class TestSessionFIFOAdmissionOrder(unittest.TestCase):
    """Strict per-session serialization through the WHOLE lifecycle
    (admission to settle), proven with real concurrent threads:
    admission_seq must be strictly monotonic and observed execution
    order must match it, within one session -- while a different
    session proceeds independently and is never blocked by the first."""

    def test_same_session_commands_execute_strictly_in_admission_order(self):
        inbox = CommandInbox(decide=allow_everything)
        execution_order: list[str] = []
        order_lock = threading.Lock()

        def run(command_id: str, hold_seconds: float):
            outcome = inbox.handle("s1", command_id, "client1", "doThing", {"id": command_id})
            self.assertIsInstance(outcome, ExecuteOutcome)
            with order_lock:
                execution_order.append(command_id)
            time.sleep(hold_seconds)
            outcome.settle({"status": "completed"})

        # cmd_a is started first and holds the session gate longest;
        # cmd_b and cmd_c are started concurrently right after -- the
        # session gate must force them to wait until cmd_a settles,
        # and then run in the order they actually called handle().
        t_a = threading.Thread(target=run, args=("cmd_a", 0.2))
        t_a.start()
        time.sleep(0.03)  # ensure cmd_a has genuinely entered first
        t_b = threading.Thread(target=run, args=("cmd_b", 0.0))
        t_c = threading.Thread(target=run, args=("cmd_c", 0.0))
        t_b.start()
        time.sleep(0.02)
        t_c.start()

        for t in (t_a, t_b, t_c):
            t.join(timeout=3)

        self.assertEqual(execution_order, ["cmd_a", "cmd_b", "cmd_c"])

    def test_admission_seq_strictly_monotonic_within_session(self):
        inbox = CommandInbox(decide=allow_everything)
        seqs: list[int] = []
        seq_lock = threading.Lock()

        def run(command_id: str):
            outcome = inbox.handle("s1", command_id, "client1", "doThing", {"id": command_id})
            with seq_lock:
                seqs.append(outcome.admission_seq)
            outcome.settle({"status": "completed"})

        threads = [threading.Thread(target=run, args=(f"cmd_{i}",)) for i in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=5)

        self.assertEqual(sorted(seqs), list(range(1, 21)))
        self.assertEqual(len(set(seqs)), 20, "every admission_seq in one session must be unique")

    def test_different_sessions_run_fully_in_parallel_not_serialized(self):
        inbox = CommandInbox(decide=allow_everything)
        started = threading.Event()
        release = threading.Event()

        def hold_session_a():
            outcome = inbox.handle("session_A", "cmd1", "client1", "doThing", {})
            started.set()
            release.wait(timeout=2)
            outcome.settle({"status": "completed"})

        t_a = threading.Thread(target=hold_session_a)
        t_a.start()
        self.assertTrue(started.wait(timeout=2))

        # session_B must be able to admit and settle its own command
        # WHILE session_A's command is still deliberately held open --
        # if sessions were wrongly serialized, this would hang.
        start = time.monotonic()
        outcome_b = inbox.handle("session_B", "cmd1", "client1", "doThing", {})
        elapsed = time.monotonic() - start
        self.assertIsNotNone(outcome_b)
        self.assertLess(elapsed, 0.5, "a different session must never wait on session A's gate")
        outcome_b.settle({"status": "completed"})

        release.set()
        t_a.join(timeout=2)

    def test_failed_settle_also_releases_session_gate_no_deadlock(self):
        inbox = CommandInbox(decide=allow_everything)
        first = inbox.handle("s1", "cmd1", "client1", "doThing", {})
        first.settle({"status": "failed", "reason_code": "boom"})

        # A second, DIFFERENT command id in the same session must not
        # deadlock behind a failed predecessor's session gate.
        second = inbox.handle("s1", "cmd2", "client1", "doThing", {})
        self.assertIsInstance(second, ExecuteOutcome)
        second.settle({"status": "completed"})


class TestLiveInputLifecycle(unittest.TestCase):
    def test_pin_then_release_folds_into_settled(self):
        inbox = CommandInbox(decide=allow_everything)
        inbox.pin_live_input("s1", "cmd_live", {"command_id": "cmd_live", "status": "accepted"})
        self.assertTrue(inbox.has_pinned_session_state("s1"))
        inbox.release_live_input("s1", "cmd_live", {"command_id": "cmd_live", "status": "completed"})
        self.assertFalse(inbox.has_pinned_session_state("s1"))
        self.assertEqual(inbox.query("s1", "cmd_live")["status"], "completed")

    def test_clear_session_refuses_while_pinned(self):
        inbox = CommandInbox(decide=allow_everything)
        outcome = inbox.handle("s1", "cmd1", "client1", "doThing", {})
        self.assertFalse(inbox.clear_session("s1"))
        outcome.settle({"status": "completed"})
        self.assertTrue(inbox.clear_session("s1"))

    def test_clear_session_succeeds_with_no_pinned_state(self):
        inbox = CommandInbox(decide=allow_everything)
        self.assertTrue(inbox.clear_session("s1"))


class TestDurableFallbackChain(unittest.TestCase):
    """The within-a-week follow-up: a command genuinely evicted from the
    bounded settled LRU must still resolve correctly from durable
    storage, not report "unknown" and let a retry re-execute."""

    def _churn_and_settle(self, inbox: CommandInbox, bucket: str, count: int) -> None:
        # Each churn command must actually SETTLE -- an admitted-but-never-
        # settled command stays pinned in-flight forever (never evicted)
        # AND holds the per-session FIFO gate open, which would deadlock
        # every later handle() call on the same bucket.
        for i in range(count):
            outcome = inbox.handle(bucket, f"churn-{i}", "c", "noop", {"command_id": f"churn-{i}"})
            outcome.settle({"status": "succeeded"})

    def test_evicted_command_resolves_via_fallback_instead_of_re_executing(self):
        calls = {"n": 0}

        def decide(command_type, payload):
            calls["n"] += 1
            return ExecuteDecision(ack={"command_id": payload["command_id"], "status": "accepted"})

        durable = {}

        def fallback(bucket, command_id):
            return durable.get((bucket, command_id))

        # First, confirm the base failure mode with NO fallback chain
        # attached: churn genuinely evicts cmd-1 from settled, and query()
        # really does come back "unknown" rather than finding it.
        bare_inbox = CommandInbox(decide, settled_limit=4)
        bare_inbox.handle("s1", "cmd-1", "client1", "do_thing", {"command_id": "cmd-1"}).settle(
            {"status": "succeeded"}
        )
        self._churn_and_settle(bare_inbox, "s1", 10)
        self.assertIsNone(bare_inbox.query("s1", "cmd-1"))

        # Now the fallback-equipped inbox: same churn, same eviction, but
        # durable storage recovers the fact instead of reporting unknown.
        inbox = CommandInbox(decide, settled_limit=4, fallback_chain=(fallback,))
        outcome = inbox.handle("s1", "cmd-1", "client1", "do_thing", {"command_id": "cmd-1"})
        outcome.settle({"status": "succeeded", "result": "real work happened once"})
        durable[("s1", "cmd-1")] = {"ack": {"command_id": "cmd-1", "status": "succeeded"}}
        self._churn_and_settle(inbox, "s1", 10)

        calls_before_retry = calls["n"]
        retry = inbox.handle("s1", "cmd-1", "client1", "do_thing", {"command_id": "cmd-1"})
        self.assertEqual(retry.kind, "ack")
        self.assertEqual(retry.ack["status"], "duplicate")
        # No new execution happened -- decide() was never called again for
        # cmd-1, only resolved through the fallback chain.
        self.assertEqual(calls["n"], calls_before_retry)

    def test_fallback_chain_consulted_in_fixed_priority_order_first_hit_wins(self):
        call_log = []

        def first_fallback(bucket, command_id):
            call_log.append("first")
            return {"ack": {"command_id": command_id, "status": "succeeded", "from": "first"}}

        def second_fallback(bucket, command_id):
            call_log.append("second")
            return {"ack": {"command_id": command_id, "status": "succeeded", "from": "second"}}

        inbox = CommandInbox(allow_everything, fallback_chain=(first_fallback, second_fallback))
        result = inbox.query("s1", "nowhere-in-memory")
        self.assertEqual(result["from"], "first")
        self.assertEqual(call_log, ["first"])  # second never consulted

    def test_fallback_chain_falls_through_to_second_entry_on_first_miss(self):
        def first_fallback(bucket, command_id):
            return None

        def second_fallback(bucket, command_id):
            return {"ack": {"command_id": command_id, "status": "succeeded", "from": "second"}}

        inbox = CommandInbox(allow_everything, fallback_chain=(first_fallback, second_fallback))
        result = inbox.query("s1", "nowhere-in-memory")
        self.assertEqual(result["from"], "second")

    def test_fallback_hit_is_warmed_into_settled_second_lookup_skips_the_chain(self):
        calls = {"n": 0}

        def fallback(bucket, command_id):
            calls["n"] += 1
            return {"ack": {"command_id": command_id, "status": "succeeded"}}

        inbox = CommandInbox(allow_everything, fallback_chain=(fallback,))
        first = inbox.query("s1", "warmed-cmd")
        second = inbox.query("s1", "warmed-cmd")
        self.assertEqual(first, second)
        self.assertEqual(calls["n"], 1)  # the chain was consulted exactly once

    def test_fallback_recovered_identity_still_catches_a_genuine_conflict(self):
        """The whole point of recovering `request_identity`, not just the
        ack: a retry reusing an EVICTED command id with a genuinely
        DIFFERENT payload must still be rejected as a conflict, not
        silently replayed as if it were the same request."""
        original_identity = request_identity("client1", "do_thing", {"command_id": "cmd-1", "x": 1})

        def fallback(bucket, command_id):
            return {
                "ack": {"command_id": command_id, "status": "succeeded"},
                "request_identity": original_identity,
            }

        inbox = CommandInbox(allow_everything, fallback_chain=(fallback,))
        outcome = inbox.handle("s1", "cmd-1", "client1", "do_thing", {"command_id": "cmd-1", "x": 2})
        self.assertEqual(outcome.kind, "ack")
        self.assertEqual(outcome.ack["status"], "rejected")
        self.assertEqual(outcome.ack["reason_code"], "proto.commandConflict")

    def test_fallback_without_identity_cannot_detect_conflict_honest_limitation(self):
        """Documented, not hidden: a fallback that can't recover the
        original request_identity means a conflict against an evicted
        command can no longer be caught -- the retry is replayed as an
        ordinary duplicate instead. This is the stated, honest scope limit,
        not a bug -- locked in as a real regression test so it can't
        silently change to "treat every fallback hit as a guaranteed
        conflict-safe retry" without a test failing."""

        def fallback(bucket, command_id):
            return {"ack": {"command_id": command_id, "status": "succeeded"}}  # no identity

        inbox = CommandInbox(allow_everything, fallback_chain=(fallback,))
        outcome = inbox.handle(
            "s1", "cmd-1", "client1", "do_thing", {"command_id": "cmd-1", "totally": "different"}
        )
        self.assertEqual(outcome.kind, "ack")
        self.assertEqual(outcome.ack["status"], "duplicate")  # not "rejected"

    def test_query_also_resolves_through_the_fallback_chain(self):
        def fallback(bucket, command_id):
            if command_id == "only-in-durable-storage":
                return {"ack": {"command_id": command_id, "status": "succeeded"}}
            return None

        inbox = CommandInbox(allow_everything, fallback_chain=(fallback,))
        self.assertIsNotNone(inbox.query("s1", "only-in-durable-storage"))
        self.assertIsNone(inbox.query("s1", "nowhere-at-all"))

    def test_genuinely_unknown_command_still_admits_as_new_when_every_fallback_misses(self):
        def miss(bucket, command_id):
            return None

        decided = []

        def decide(command_type, payload):
            decided.append(payload["command_id"])
            return ExecuteDecision(ack={"command_id": payload["command_id"], "status": "accepted"})

        inbox = CommandInbox(decide, fallback_chain=(miss,))
        outcome = inbox.handle("s1", "brand-new", "client1", "do_thing", {"command_id": "brand-new"})
        self.assertEqual(outcome.kind, "execute")
        self.assertEqual(decided, ["brand-new"])


if __name__ == "__main__":
    unittest.main()
