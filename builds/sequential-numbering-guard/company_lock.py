"""
Independent Python reimplementation of Akaunting's App\\Utilities\\Numbers
class (app/Utilities/Numbers.php, akaunting/akaunting, BUSL-1.1 -- read
directly from the real source, not copied or executed from it: this
sandbox has no PHP/Laravel runtime to execute the original against).

THE REAL MECHANISM. Akaunting serializes "take the next sequential
number for a company's documents/transactions" behind a named,
per-company cache lock, so two concurrent requests from the SAME
company don't race for the same number. Three things about it are
worth building and testing for real rather than taking on the source's
own word:

1. IT IS OFF BY DEFAULT. `config('app.numbers.lock')` reads
   `env('APP_NUMBERS_LOCK', false)` -- false unless the install's own
   `.env` explicitly turns it on, which the shipped config comment says
   is meant "for installs whose servers share a cache store that
   locks, like Redis." Most self-hosted installs (file/database cache)
   run this critical section completely unlocked out of the box.

2. IT FAILS OPEN, NOT CLOSED, in three distinct, deliberate ways --
   never blocking a request indefinitely or crashing it:
     a. the lock is disabled by config -- run directly, no lock
        attempted at all;
     b. the cache store in use doesn't implement an atomic
        `LockProvider` (e.g. the file or array driver) -- run directly;
     c. the lock can't be acquired within the configured wait, or
        acquiring it raises for any reason -- catch it, run anyway.

3. IT IS REENTRANT within one logical unit of work: a call nested
   inside another call already holding the same (name, company_id) key
   does not wait for itself. The real PHP tracks this via a lock set
   bound to the current service-container instance -- effectively
   scoped to one HTTP request. This port uses `threading.local()` as
   the closest Python equivalent: one thread stands in for one
   logical "request," since Python has no per-request container the
   way a single-threaded PHP-FPM request does.

Deliberately NOT ported: PHP's actual `Illuminate\\Cache` driver
implementations (Redis/Memcached/database `LockProvider`s). This module
takes an injectable lock provider instead (see `InMemoryLockProvider`
below, a real mutual-exclusion lock keyed by name, suitable for
exercising genuine multi-threaded races in tests) and a
`NoLockProvider` standing in for a cache store that can't lock at all.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional, Protocol, TypeVar

T = TypeVar("T")


class LockHandle(Protocol):
    def acquire(self, timeout: float) -> bool: ...
    def release(self) -> None: ...


class LockProvider(Protocol):
    """Mirrors PHP's `Illuminate\\Contracts\\Cache\\LockProvider` --
    a cache store capable of handing out a real, exclusive lock."""

    def lock(self, key: str, ttl_seconds: float) -> LockHandle: ...


@dataclass
class _InMemoryLockHandle:
    _provider: "InMemoryLockProvider"
    _key: str
    _ttl_seconds: float

    def acquire(self, timeout: float) -> bool:
        lock = self._provider._lock_for(self._key)
        return lock.acquire(timeout=timeout if timeout >= 0 else -1)

    def release(self) -> None:
        lock = self._provider._lock_for(self._key)
        try:
            lock.release()
        except RuntimeError:
            # Releasing a lock this thread never held -- mirrors a cache
            # driver's own release() being a no-op on a stale/expired key,
            # never a crash.
            pass


class InMemoryLockProvider:
    """A real, process-wide mutual-exclusion lock keyed by name --
    stands in for a Redis/Memcached-backed `Cache::lock()`, with
    genuine blocking/timeout semantics so a test can exercise an
    actual race, not a simulated one."""

    def __init__(self) -> None:
        self._locks: dict[str, threading.Lock] = {}
        self._registry_guard = threading.Lock()

    def _lock_for(self, key: str) -> threading.Lock:
        with self._registry_guard:
            if key not in self._locks:
                self._locks[key] = threading.Lock()
            return self._locks[key]

    def lock(self, key: str, ttl_seconds: float) -> LockHandle:
        return _InMemoryLockHandle(self, key, ttl_seconds)


class NoLockProvider:
    """Stands in for a cache store that does NOT implement
    `LockProvider` (e.g. Laravel's file or array driver) -- any attempt
    to use it as a lock provider is a configuration error the real
    code guards against by checking `instanceof LockProvider` first,
    so this class's `lock()` is never meant to be called; it exists
    only so `CompanyLock` can be constructed with `has_lock_provider
    =False` and tested against that branch explicitly."""

    def lock(self, key: str, ttl_seconds: float) -> LockHandle:
        raise NotImplementedError(
            "NoLockProvider offers no real lock -- CompanyLock must "
            "never call this; it exists to exercise the "
            "has_lock_provider=False fail-open branch."
        )


class CompanyLock:
    """Reproduces `App\\Utilities\\Numbers::transaction()`.

    `lock_enabled` mirrors `config('app.numbers.lock')` (default
    False in the real app). `has_lock_provider` mirrors
    `Cache::getStore() instanceof LockProvider` -- when False, the
    real code never even tries to acquire a lock. `lock_wait_seconds`
    mirrors `config('app.numbers.lock_wait', 10)`; the lock's own TTL
    (30s in the real code, an unrelated safety expiry in case a
    process dies holding it) isn't modeled here since nothing in this
    port's tests depends on TTL expiry -- stated as a deliberate cut,
    not an oversight.
    """

    def __init__(
        self,
        lock_provider: LockProvider,
        *,
        lock_enabled: bool = False,
        has_lock_provider: bool = True,
        lock_wait_seconds: float = 10.0,
    ) -> None:
        self._lock_provider = lock_provider
        self.lock_enabled = lock_enabled
        self.has_lock_provider = has_lock_provider
        self.lock_wait_seconds = lock_wait_seconds
        self._held = threading.local()

    def _held_keys(self) -> set[str]:
        if not hasattr(self._held, "keys"):
            self._held.keys = set()
        return self._held.keys

    def run(self, name: str, company_id: int, callback: Callable[[], T]) -> T:
        if not self.lock_enabled:
            return callback()

        key = f"numbers-{name}-{company_id}"

        held = self._held_keys()
        if key in held or not self.has_lock_provider:
            return callback()

        try:
            handle = self._lock_provider.lock(key, ttl_seconds=30.0)
            acquired = handle.acquire(timeout=self.lock_wait_seconds)
        except Exception:
            # Acquiring itself raised -- fail open, exactly as the real
            # code's `catch (\Throwable $e) { return $callback(); }` does.
            return callback()

        if not acquired:
            # Not free within the configured wait -- fail open, run
            # unlocked rather than block the request further.
            return callback()

        held.add(key)
        try:
            return callback()
        finally:
            held.discard(key)
            handle.release()
