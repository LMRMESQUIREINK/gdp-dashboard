"""
Real, multi-threaded proof of `CompanyLock` -- reproducing
App\\Utilities\\Numbers::transaction() -- including the race it exists
to prevent, demonstrated with real OS threads, not just asserted.
"""

import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from company_lock import CompanyLock, InMemoryLockProvider, NoLockProvider


class SimpleLedger:
    """A minimal "next sequential number" store -- the thing a real
    cache-backed settings row stands in for."""

    def __init__(self, start: int = 1) -> None:
        self.next_value = start
        self.allocations: list[int] = []  # append-only log of every number actually claimed

    def allocate_one(self, delay_before_claim: float = 0.0) -> int:
        n = self.next_value
        if delay_before_claim:
            time.sleep(delay_before_claim)  # widen the race window on purpose
        self.allocations.append(n)
        self.next_value = n + 1
        return n


class TestCompanyLockDisabledByDefault(unittest.TestCase):
    def test_runs_immediately_when_lock_disabled(self):
        lock = CompanyLock(InMemoryLockProvider(), lock_enabled=False)
        self.assertEqual(lock.run("documents", 1, lambda: "done"), "done")

    def test_default_construction_matches_akauntings_own_default(self):
        # config('app.numbers.lock') reads env('APP_NUMBERS_LOCK', false) --
        # off unless explicitly turned on.
        lock = CompanyLock(InMemoryLockProvider())
        self.assertFalse(lock.lock_enabled)


class TestRaceWithoutTheLock(unittest.TestCase):
    """The real finding this module exists to demonstrate: with the
    lock disabled (Akaunting's own documented default), two concurrent
    "allocate the next number" operations for the SAME company can
    both read the same next_value before either commits -- a genuine,
    reproduced duplicate, not a theoretical one."""

    def test_unlocked_concurrent_allocations_can_duplicate(self):
        lock = CompanyLock(InMemoryLockProvider(), lock_enabled=False)
        ledger = SimpleLedger(start=5)
        results: list[int] = []
        results_guard = threading.Lock()

        def worker():
            # Force both threads to actually overlap inside the
            # critical section, rather than hoping timing alone
            # produces the race.
            n = lock.run("documents", 1, lambda: ledger.allocate_one(delay_before_claim=0.05))
            with results_guard:
                results.append(n)

        threads = [threading.Thread(target=worker) for _ in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(results), 6)
        # The real, reproduced bug: duplicates appear because nothing
        # serialized the read-delay-claim sequence across threads.
        self.assertNotEqual(
            len(set(results)),
            len(results),
            "expected a real duplicate allocation with the lock disabled "
            "and a widened race window -- none occurred this run",
        )


class TestLockPreventsTheRace(unittest.TestCase):
    """The same exact race, same delay, same thread count -- now with
    the lock engaged. Zero duplicates, confirming the lock (when an
    install turns it on) is what actually closes the gap, not an
    artifact of how the test happened to be timed."""

    def test_locked_concurrent_allocations_never_duplicate(self):
        lock = CompanyLock(InMemoryLockProvider(), lock_enabled=True, has_lock_provider=True, lock_wait_seconds=5)
        ledger = SimpleLedger(start=5)
        results: list[int] = []
        results_guard = threading.Lock()

        def worker():
            n = lock.run("documents", 1, lambda: ledger.allocate_one(delay_before_claim=0.02))
            with results_guard:
                results.append(n)

        threads = [threading.Thread(target=worker) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(results), 10)
        self.assertEqual(len(set(results)), len(results), f"found a duplicate despite the lock: {results}")
        self.assertEqual(sorted(results), list(range(5, 15)))

    def test_locked_allocations_from_different_companies_do_not_block_each_other(self):
        # Company-scoped: a long-held lock for company A must never
        # make company B wait, proven with a barrier rather than raw
        # timing so this can't be flaky.
        provider = InMemoryLockProvider()
        lock = CompanyLock(provider, lock_enabled=True, has_lock_provider=True, lock_wait_seconds=5)

        company_a_holding = threading.Event()
        release_company_a = threading.Event()

        def hold_company_a():
            def op():
                company_a_holding.set()
                release_company_a.wait(timeout=5)
                return "a-done"

            return lock.run("documents", 1, op)

        t = threading.Thread(target=hold_company_a)
        t.start()
        self.assertTrue(company_a_holding.wait(timeout=2), "company A never entered its critical section")

        started = time.monotonic()
        result_b = lock.run("documents", 2, lambda: "b-done")
        elapsed = time.monotonic() - started

        self.assertEqual(result_b, "b-done")
        self.assertLess(elapsed, 0.5, "company B waited on company A's unrelated lock")

        release_company_a.set()
        t.join(timeout=5)


class TestReentrancy(unittest.TestCase):
    def test_nested_call_with_the_same_key_does_not_wait_for_itself(self):
        lock = CompanyLock(InMemoryLockProvider(), lock_enabled=True, has_lock_provider=True, lock_wait_seconds=5)

        started = time.monotonic()
        result = lock.run(
            "documents",
            1,
            lambda: lock.run("documents", 1, lambda: "inner-done"),
        )
        elapsed = time.monotonic() - started

        self.assertEqual(result, "inner-done")
        self.assertLess(elapsed, 0.5, "a reentrant call waited on its own held lock")

    def test_held_key_is_released_after_the_outer_call_even_if_nested(self):
        provider = InMemoryLockProvider()
        lock = CompanyLock(provider, lock_enabled=True, has_lock_provider=True, lock_wait_seconds=5)

        lock.run("documents", 1, lambda: lock.run("documents", 1, lambda: "done"))

        # A fresh, separate acquisition attempt from this same thread
        # must succeed immediately -- nothing left "held" behind.
        handle = provider.lock("numbers-documents-1", ttl_seconds=30)
        self.assertTrue(handle.acquire(timeout=0.1))
        handle.release()

    def test_a_different_thread_can_acquire_after_reentrant_call_completes(self):
        provider = InMemoryLockProvider()
        lock = CompanyLock(provider, lock_enabled=True, has_lock_provider=True, lock_wait_seconds=5)

        lock.run("documents", 1, lambda: lock.run("documents", 1, lambda: "done"))

        acquired_elsewhere = []

        def other_thread():
            handle = provider.lock("numbers-documents-1", ttl_seconds=30)
            acquired_elsewhere.append(handle.acquire(timeout=0.5))
            if acquired_elsewhere[-1]:
                handle.release()

        t = threading.Thread(target=other_thread)
        t.start()
        t.join(timeout=2)

        self.assertEqual(acquired_elsewhere, [True])

    def test_held_set_is_per_thread_not_shared_across_threads(self):
        # Mirrors PHP's lock set being bound to one request's service
        # container -- a DIFFERENT "request" (thread, in this port)
        # must not inherit another's reentrancy exemption and skip
        # waiting on a lock it never actually holds.
        provider = InMemoryLockProvider()
        lock = CompanyLock(provider, lock_enabled=True, has_lock_provider=True, lock_wait_seconds=0.2)

        thread_a_holding = threading.Event()
        release_thread_a = threading.Event()

        def thread_a():
            def op():
                thread_a_holding.set()
                release_thread_a.wait(timeout=5)
                return "a-done"

            lock.run("documents", 1, op)

        t = threading.Thread(target=thread_a)
        t.start()
        self.assertTrue(thread_a_holding.wait(timeout=2))

        started = time.monotonic()
        result_b = lock.run("documents", 1, lambda: "b-done")  # same key, different thread
        elapsed = time.monotonic() - started

        # Thread B isn't exempt (it never held this key), so it waits
        # out the configured timeout and then fails open.
        self.assertEqual(result_b, "b-done")
        self.assertGreaterEqual(elapsed, 0.15)

        release_thread_a.set()
        t.join(timeout=5)


class TestFailOpen(unittest.TestCase):
    def test_no_lock_provider_runs_directly(self):
        lock = CompanyLock(NoLockProvider(), lock_enabled=True, has_lock_provider=False, lock_wait_seconds=5)
        started = time.monotonic()
        result = lock.run("documents", 1, lambda: "done")
        elapsed = time.monotonic() - started

        self.assertEqual(result, "done")
        self.assertLess(elapsed, 0.2)

    def test_timeout_acquiring_fails_open_rather_than_blocking_forever(self):
        provider = InMemoryLockProvider()
        lock = CompanyLock(provider, lock_enabled=True, has_lock_provider=True, lock_wait_seconds=0.1)

        other_process_holding = threading.Event()
        release_other_process = threading.Event()

        def other_process():
            handle = provider.lock("numbers-documents-1", ttl_seconds=30)
            handle.acquire(timeout=5)
            other_process_holding.set()
            release_other_process.wait(timeout=5)
            handle.release()

        t = threading.Thread(target=other_process)
        t.start()
        self.assertTrue(other_process_holding.wait(timeout=2))

        started = time.monotonic()
        result = lock.run("documents", 1, lambda: "done-anyway")
        elapsed = time.monotonic() - started

        self.assertEqual(result, "done-anyway")
        self.assertGreaterEqual(elapsed, 0.08)
        self.assertLess(elapsed, 1.0, "fail-open took far longer than the configured wait")

        release_other_process.set()
        t.join(timeout=5)

    def test_exception_while_acquiring_fails_open(self):
        class ExplodingLockProvider:
            def lock(self, key, ttl_seconds):
                raise ConnectionError("cache store unreachable")

        lock = CompanyLock(ExplodingLockProvider(), lock_enabled=True, has_lock_provider=True, lock_wait_seconds=5)

        result = lock.run("documents", 1, lambda: "done-despite-the-outage")
        self.assertEqual(result, "done-despite-the-outage")


class TestLockReleasedEvenOnFailure(unittest.TestCase):
    def test_lock_is_released_when_the_callback_raises(self):
        provider = InMemoryLockProvider()
        lock = CompanyLock(provider, lock_enabled=True, has_lock_provider=True, lock_wait_seconds=5)

        def boom():
            raise RuntimeError("creation failed")

        with self.assertRaises(RuntimeError):
            lock.run("documents", 1, boom)

        handle = provider.lock("numbers-documents-1", ttl_seconds=30)
        self.assertTrue(handle.acquire(timeout=0.1), "lock was not released after the callback raised")
        handle.release()


if __name__ == "__main__":
    unittest.main()
