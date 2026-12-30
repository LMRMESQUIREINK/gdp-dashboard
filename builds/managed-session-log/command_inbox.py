"""Idempotent command-admission inbox: independently reimplemented from
reading the real `command-inbox.ts` (ZCode, an AI coding workbench --
desktop/web/terminal agent -- apps/zcode-cli/packages/bootstrap/src/
zcode-protocol-v4/command-inbox.ts, Apache-2.0) in full, not ported from
its TypeScript/Promise-chain implementation. See
/notes/zcode-command-inbox-analysis.md.

The problem this solves: a client can retry a command (network drop,
impatient user) while the original attempt is still running, has
already finished, or has been evicted from a bounded cache. A naive
command-id-keyed cache either re-executes a side-effecting command
twice (data corruption) or reports "unknown" for a command that's
still genuinely in flight (the client retries, duplicating real work).

Three real mechanisms, all read directly from the source rather than
guessed from its README (there is no README -- ZCode ships no public
repo URL in its own package.json; this is a real, large, Apache-2.0-
licensed, actively-dated internal/commercial product, not an open-source
project with its own marketing page):

1. **Three strictly separated fact tiers.** `in_flight` (currently
   executing, pinned, never evicted) and `live_inputs` (accepted but not
   yet settled, pinned, never evicted) are kept completely apart from
   `settled` (a bounded per-session LRU). The real source's own
   documented bug this fixes: a single unbounded-looking table that is
   actually one LRU would, under >512 commands of churn, evict an
   entry that is STILL RUNNING -- a later query then reports "unknown",
   and the client retries, duplicating the side effect. Pinning takes
   an entry out of LRU-eviction risk entirely until it's genuinely done.

2. **Content-addressed request identity with an explicit field-exclusion
   set.** Two requests sharing the same (session, command) key are the
   same request only if a canonical hash of (client, type, payload) also
   matches -- otherwise it's a genuine conflict, not a retry. The real
   source's own documented bug this fixes: a legitimate retry's payload
   can differ in fields the HOST injects at dispatch time (e.g. the
   caller's own `additionalDirectories` example), which must not count
   toward the request's identity or every retry would look like a
   different request and get rejected as a conflict.

3. **A two-level FIFO gate.** A per-(session, command-id) gate serializes
   the admission DECISION; a separate per-session gate is held across
   the WHOLE lifecycle from admission through settle(), so different
   commands within one session execute in the CLI's own real admission
   order, while different sessions run fully in parallel. Reproduced here
   with real OS threads and `threading.Event` chains (the real source's
   `AsyncGateRegistry` is a chain of JS Promises) -- proven with real
   concurrent threads in the test suite, not simulated sequentially.

Deliberate scope cut: ZCode's own revision/log-epoch optimistic-
concurrency protocol, row-targeting guard, and the host-deferred-fork
timing carve-out are specific to its own collaborative-editing session
protocol and aren't generalizable; this module exposes a plain
`decide(command_type, payload) -> Decision` callback in their place, so
a caller supplies whatever business-rule guard it needs.
"""

from __future__ import annotations

import hashlib
import json
import threading
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Callable, Hashable, Optional

GLOBAL_BUCKET = "@global"
DEFAULT_SETTLED_LIMIT = 512


class CommandConflict(Exception):
    """Raised by nothing in this module directly -- a conflict is
    returned as a normal AckOutcome (status "rejected"), matching the
    real source's own style of never throwing on an ordinary business
    outcome. Exported for callers that prefer to raise on it themselves."""


def request_identity(
    client_id: str,
    command_type: str,
    payload: dict,
    exclude_fields: frozenset = frozenset(),
) -> str:
    """Canonical, deterministic hash of a request. Keys are sorted (via
    json.dumps sort_keys=True) so field order never changes the hash, and
    any field named in `exclude_fields` is stripped first -- the real
    source's own fix for host-injected dispatch-time context that can
    legitimately vary between retries of the same underlying request."""
    filtered = {k: v for k, v in payload.items() if k not in exclude_fields}
    content = json.dumps([client_id, command_type, filtered], sort_keys=True, default=str)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


@dataclass
class AckDecision:
    ack: dict
    remember: bool = False
    kind: str = "ack"


@dataclass
class ExecuteDecision:
    ack: dict
    kind: str = "execute"


Decision = AckDecision | ExecuteDecision


@dataclass
class AckOutcome:
    ack: dict
    kind: str = "ack"


@dataclass
class ExecuteOutcome:
    command_type: str
    payload: dict
    ack: dict
    admission_seq: int
    settle: Callable[[dict], None]
    kind: str = "execute"


Outcome = AckOutcome | ExecuteOutcome


@dataclass
class _Entry:
    ack: dict
    request_identity: Optional[str] = None


@dataclass
class _InFlightEntry(_Entry):
    settled_event: threading.Event = field(default_factory=threading.Event)
    final_ack: Optional[dict] = None


class _FIFOGate:
    """A real FIFO lock keyed by an arbitrary hashable, modeled directly
    on the real source's `AsyncGateRegistry` (a chain of Promises keyed
    by string): `acquire(key)` blocks until every earlier, still-open
    acquire() on the SAME key has released, in exactly the order they
    were requested -- registration into the chain happens under a plain
    lock, so admission order is never ambiguous even under real
    concurrent callers."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._tails: dict[Hashable, threading.Event] = {}

    def acquire(self, key: Hashable) -> Callable[[], None]:
        my_turn = threading.Event()
        with self._lock:
            previous = self._tails.get(key)
            self._tails[key] = my_turn
        if previous is not None:
            previous.wait()
        released = False

        def release() -> None:
            nonlocal released
            if released:
                return
            released = True
            my_turn.set()
            with self._lock:
                if self._tails.get(key) is my_turn:
                    del self._tails[key]

        return release


class CommandInbox:
    def __init__(
        self,
        decide: Callable[[str, dict], Decision],
        settled_limit: int = DEFAULT_SETTLED_LIMIT,
        on_settle: Optional[Callable[[Optional[str], str, dict, Optional[str]], None]] = None,
        fallback_chain: tuple[Callable[[str, str], Optional[dict]], ...] = (),
    ) -> None:
        """`on_settle(session_id, command_id, final_ack, request_identity)`,
        when given, fires once a real (non-duplicate) settle() call records
        a command's final fact -- the same constructor-level hook shape as
        /builds/blocking-background-handoff's `BlockingHandoff(on_notice=...)`,
        so a caller can bridge a command's real outcome into a durable event
        log without this module exposing its private locking/recording
        internals. Fired with the ORIGINAL session_id (which may be None),
        not the internal GLOBAL_BUCKET substitution, and fired AFTER the
        session gate releases so a slow hook (e.g. a durable-store write)
        never holds up the next command admitted in that same session.

        The 4th argument, `request_identity`, is always a real string on
        the execute path (identity is computed unconditionally in
        `handle()` before a command ever reaches `decide()`) -- a durable
        hook that records it alongside the ack lets a LATER
        `fallback_chain` callback reading the same durable store recover
        full conflict-detection fidelity for an evicted-from-memory
        command, not just its cached ack. This widens the hook's own
        signature from the shape it first shipped with (3 args, no
        identity) -- a deliberate, documented extension made when
        composing `on_settle` with `fallback_chain` for the first time
        showed the identity was worth carrying through; any caller
        written against the original 3-arg shape must be updated to
        accept the 4th positional argument.

        `fallback_chain`, when given, is consulted in FIXED PRIORITY ORDER
        -- matching the real ZCode source's own transcript/timeline/child/
        discarded chain -- whenever a command id misses all three in-memory
        tiers (meaning either it was never admitted here, or it WAS and has
        since been evicted from the bounded settled LRU). Each callback is
        `lookup(bucket, command_id) -> Optional[dict]`; a hit must return
        `{"ack": {...}}`, optionally with `"request_identity"` when the
        caller's durable store can recover it -- without it, a retry of an
        evicted command is correctly replayed as a duplicate ack but can no
        longer be checked for a genuine conflict against a DIFFERENT
        payload reusing the same id, since the identity to compare against
        is gone. The first callback to return non-None wins; a hit is
        warmed back into the settled LRU so a second resolution of the same
        id (within this call or a later one) doesn't need to consult
        durable storage again."""
        self._decide = decide
        self._settled_limit = settled_limit
        self._on_settle = on_settle
        self._fallback_chain = fallback_chain
        self._lock = threading.Lock()
        self._in_flight: dict[str, dict[str, _InFlightEntry]] = {}
        self._live_inputs: dict[str, dict[str, _Entry]] = {}
        self._settled: dict[str, "OrderedDict[str, _Entry]"] = {}
        self._admission_seq: dict[str, int] = {}
        self._key_gate = _FIFOGate()
        self._session_gate = _FIFOGate()

    def handle(
        self,
        session_id: Optional[str],
        command_id: str,
        client_id: str,
        command_type: str,
        payload: dict,
        exclude_fields: frozenset = frozenset(),
    ) -> Outcome:
        identity = request_identity(client_id, command_type, payload, exclude_fields)
        bucket = session_id if session_id is not None else GLOBAL_BUCKET
        release_key = self._key_gate.acquire((bucket, command_id))
        settled_on_execute_path = False
        try:
            conflict = self._check_conflict(bucket, command_id, identity)
            if conflict is not None:
                return AckOutcome(conflict)
            existing = self._lookup(bucket, command_id)
            if existing is not None:
                return AckOutcome(self._retry_ack(existing))

            # Fixed lock order: key gate -> per-session admission gate.
            # The session gate is held until settle(), so within one
            # session, different command ids execute in the real
            # admission order; different sessions proceed fully in
            # parallel.
            release_session = self._session_gate.acquire(bucket)
            try:
                conflict = self._check_conflict(bucket, command_id, identity)
                if conflict is not None:
                    release_session()
                    return AckOutcome(conflict)
                existing = self._lookup(bucket, command_id)
                if existing is not None:
                    release_session()
                    return AckOutcome(self._retry_ack(existing))

                decision = self._decide(command_type, payload)
                if decision.kind == "ack":
                    if decision.remember:
                        self._remember_settled(bucket, command_id, decision.ack, identity)
                    release_session()
                    return AckOutcome(decision.ack)

                with self._lock:
                    seq = self._admission_seq.get(bucket, 0) + 1
                    self._admission_seq[bucket] = seq
                    entry = _InFlightEntry(ack=decision.ack, request_identity=identity)
                    self._in_flight.setdefault(bucket, {})[command_id] = entry

                # Pinned first, THEN the key gate releases -- a second
                # caller racing in right now sees the pinned entry, not
                # an empty slot it might mistake for "never admitted."
                release_key()
                settled_on_execute_path = True

                def settle(final: dict) -> None:
                    if entry.settled_event.is_set():
                        return
                    final_ack = {**decision.ack, **final}
                    with self._lock:
                        live = self._live_inputs.get(bucket, {}).get(command_id)
                        self._in_flight.get(bucket, {}).pop(command_id, None)
                        if live is not None:
                            live.ack = final_ack
                        else:
                            self._remember_settled_locked(bucket, command_id, final_ack, identity)
                    entry.final_ack = final_ack
                    entry.settled_event.set()
                    release_session()
                    if self._on_settle is not None:
                        self._on_settle(session_id, command_id, final_ack, identity)

                return ExecuteOutcome(
                    command_type=command_type,
                    payload=payload,
                    ack=decision.ack,
                    admission_seq=seq,
                    settle=settle,
                )
            except BaseException:
                release_session()
                raise
        finally:
            if not settled_on_execute_path:
                release_key()

    def pin_live_input(self, session_id: Optional[str], command_id: str, ack: dict) -> None:
        """Queue/guide admission pins a complete intent that settled-LRU
        churn must never touch."""
        bucket = session_id if session_id is not None else GLOBAL_BUCKET
        with self._lock:
            previous = (
                self._in_flight.get(bucket, {}).get(command_id)
                or self._live_inputs.get(bucket, {}).get(command_id)
                or self._settled.get(bucket, {}).get(command_id)
            )
            identity = previous.request_identity if previous is not None else None
            self._live_inputs.setdefault(bucket, {})[command_id] = _Entry(
                ack=ack, request_identity=identity
            )
            bucket_settled = self._settled.get(bucket)
            if bucket_settled is not None:
                bucket_settled.pop(command_id, None)

    def release_live_input(
        self, session_id: Optional[str], command_id: str, final_ack: Optional[dict] = None
    ) -> None:
        """A pinned live input enters transcript, is cancelled, or fails:
        unpin it, and fold its terminal fact into the settled LRU."""
        bucket = session_id if session_id is not None else GLOBAL_BUCKET
        with self._lock:
            live = self._live_inputs.get(bucket, {}).pop(command_id, None)
            ack = final_ack if final_ack is not None else (live.ack if live is not None else None)
            if ack is not None:
                self._remember_settled_locked(
                    bucket, command_id, ack, live.request_identity if live is not None else None
                )

    def query(self, session_id: Optional[str], command_id: str) -> Optional[dict]:
        """A read-only peek at a command's current fact, through the
        exact same in-flight/live/settled lookup `handle()` uses --
        including blocking on a genuinely in-flight command's shared
        final result, rather than ever reporting "unknown" for a
        command that is still, in fact, running."""
        bucket = session_id if session_id is not None else GLOBAL_BUCKET
        release_key = self._key_gate.acquire((bucket, command_id))
        try:
            return self._lookup(bucket, command_id)
        finally:
            release_key()

    def has_pinned_session_state(self, session_id: Optional[str]) -> bool:
        bucket = session_id if session_id is not None else GLOBAL_BUCKET
        with self._lock:
            return bool(self._in_flight.get(bucket)) or bool(self._live_inputs.get(bucket))

    def clear_session(self, session_id: Optional[str]) -> bool:
        """A resident deactivating must bring the inbox back to cold-
        start state -- but in-flight/live facts are reasons to REFUSE,
        not things to clear; the caller must treat a `False` return as
        "still pinned, try again later.\""""
        bucket = session_id if session_id is not None else GLOBAL_BUCKET
        with self._lock:
            if self._in_flight.get(bucket) or self._live_inputs.get(bucket):
                return False
            self._in_flight.pop(bucket, None)
            self._live_inputs.pop(bucket, None)
            self._settled.pop(bucket, None)
            self._admission_seq.pop(bucket, None)
            return True

    def _resolve_entry(self, bucket: str, command_id: str) -> Optional[_Entry]:
        """The in-flight/live/settled lookup every caller needs, extended
        with the durable fallback chain on a full in-memory miss. Does NOT
        wait on an in-flight entry's shared result -- callers that need
        that (only `_lookup`, for a genuinely-still-running command) check
        `_in_flight` themselves first."""
        with self._lock:
            entry = self._in_flight.get(bucket, {}).get(command_id) or self._live_inputs.get(
                bucket, {}
            ).get(command_id)
            if entry is None:
                bucket_settled = self._settled.get(bucket)
                if bucket_settled is not None and command_id in bucket_settled:
                    bucket_settled.move_to_end(command_id)
                    entry = bucket_settled[command_id]
        if entry is not None:
            return entry
        for fallback in self._fallback_chain:
            found = fallback(bucket, command_id)
            if found is not None:
                recovered = _Entry(ack=found["ack"], request_identity=found.get("request_identity"))
                self._remember_settled(bucket, command_id, recovered.ack, recovered.request_identity)
                return recovered
        return None

    def _lookup(self, bucket: str, command_id: str) -> Optional[dict]:
        with self._lock:
            inflight = self._in_flight.get(bucket, {}).get(command_id)
        if inflight is not None:
            # Wait on the SAME final result every other duplicate waits
            # on, rather than returning an empty/"unknown" ack for a
            # command that is genuinely still running.
            inflight.settled_event.wait()
            return inflight.final_ack
        entry = self._resolve_entry(bucket, command_id)
        return entry.ack if entry is not None else None

    def _check_conflict(
        self, bucket: str, command_id: str, identity: Optional[str]
    ) -> Optional[dict]:
        if identity is None:
            return None
        entry = self._resolve_entry(bucket, command_id)
        if entry is None or entry.request_identity is None or entry.request_identity == identity:
            return None
        return {
            "command_id": command_id,
            "status": "rejected",
            "reason_code": "proto.commandConflict",
            "message": "Command ID was already used for a different request.",
        }

    def _retry_ack(self, ack: dict) -> dict:
        # A terminal "failed" fact must never be overwritten by a
        # "duplicate" status -- a caller/UI that only checks for
        # "duplicate" vs "accepted" must still see the real failure.
        if ack.get("status") == "failed":
            return ack
        return {**ack, "status": "duplicate"}

    def _remember_settled(
        self, bucket: str, command_id: str, ack: dict, identity: Optional[str]
    ) -> None:
        with self._lock:
            self._remember_settled_locked(bucket, command_id, ack, identity)

    def _remember_settled_locked(
        self, bucket: str, command_id: str, ack: dict, identity: Optional[str]
    ) -> None:
        bucket_settled = self._settled.setdefault(bucket, OrderedDict())
        bucket_settled.pop(command_id, None)
        bucket_settled[command_id] = _Entry(ack=ack, request_identity=identity)
        while len(bucket_settled) > self._settled_limit:
            bucket_settled.popitem(last=False)
