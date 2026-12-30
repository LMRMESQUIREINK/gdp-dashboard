"""Subagent admission control: sibling-name reservation and a shared
capacity pool -- independently reimplemented from the real,
deeply-specified mechanism in `deepseek-ai/deepseek-harness`
(packages/subagent/subagent/src/names.ts and activation.ts). See
/notes/deepseek-harness-analysis.md for the source round.

Two cooperating pieces, both read directly from the real source rather
than guessed from the README:

1. `SiblingNameReservations` -- a creator claims a child's name
   SYNCHRONOUSLY, before any await/yield point, so two concurrent
   creations under the same parent can never race onto the same name.
   Omitting a name selects the first free `agent-N`. A requested name
   must match `^[a-z][a-z0-9-]{0,31}$` and must not already be taken,
   either by a name already committed to the creator's catalog or by
   another reservation still pending under that same creator. The
   reservation is released when the creation commits (moving the name
   from "pending" to "committed" is the caller's job, not this
   module's) or when the creation fails -- release is always safe to
   call more than once.

2. `ActivationPool` -- one shared capacity pool per subagent-tree root.
   `reserve(capacity)` either allocates a slot and returns an
   idempotent release callable, or raises immediately with
   `ACTIVATION_LIMIT_REACHED` -- deliberately WITHOUT queuing. The real
   source's own stated reason, reproduced here as the design this
   module enforces rather than just documents: "a parent waiting for
   descendants must not wait for its own occupied slot." Only
   descendants ever reserve a slot -- nothing here charges the root
   itself, so the pool starts empty regardless of how many ancestors
   exist above it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Hashable


ROOT_AGENT_NAME = "lead"

# One lower-case segment of at most 32 characters, matching the real
# source exactly -- so a 36-character UUID can never collide with a
# generated or requested name.
_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9-]{0,31}$")


class SubagentError(Exception):
    """Base for every typed admission error, carrying the same `.code`
    string the real source raises (`SubagentError`'s own convention)."""

    def __init__(self, message: str, code: str):
        super().__init__(message)
        self.code = code


class InvalidAgentNameError(SubagentError):
    def __init__(self, requested: str):
        super().__init__(
            f"agent name {requested!r} is invalid; use 1-32 lower-case letters, "
            f"digits, or hyphens starting with a letter, other than "
            f"{ROOT_AGENT_NAME!r}",
            "INVALID_AGENT_NAME",
        )


class DuplicateAgentNameError(SubagentError):
    def __init__(self, requested: str):
        super().__init__(
            f"agent name {requested!r} is already used by another subagent "
            f"you created; choose another name",
            "DUPLICATE_AGENT_NAME",
        )


class ActivationLimitReachedError(SubagentError):
    def __init__(self, capacity: int):
        super().__init__(
            f"subagent limit reached (active child limit: {capacity}); wait "
            f"for an existing child to finish or complete this work with "
            f"the current agents",
            "ACTIVATION_LIMIT_REACHED",
        )


def is_agent_name(value: str) -> bool:
    """True for 1-32 lower-case letters, digits, or hyphens starting
    with a letter, other than the fixed root name `lead`."""
    return bool(_NAME_PATTERN.match(value)) and value != ROOT_AGENT_NAME


@dataclass
class SiblingNameReservation:
    name: str
    _release: Callable[[], None]

    def release(self) -> None:
        """Return the name to the pool. Safe to call more than once."""
        self._release()


class SiblingNameReservations:
    """Names claimed by in-flight creations, keyed by the exact live
    creator (by identity, matching the real source's `Map<Agent, Set>`
    -- any hashable object works as the creator key here)."""

    def __init__(self) -> None:
        self._pending: dict[Hashable, set[str]] = {}

    def reserve(
        self,
        parent: Hashable,
        committed: frozenset[str] | set[str],
        requested: str | None = None,
    ) -> SiblingNameReservation:
        """Claim a name synchronously before startup awaits, so
        concurrent siblings cannot share it.

        Raises `InvalidAgentNameError` or `DuplicateAgentNameError`
        before touching any state -- a rejected request never creates
        or mutates a pending set.
        """
        pending = self._pending.get(parent, set())

        def taken(name: str) -> bool:
            return name in committed or name in pending

        if requested is None:
            ordinal = 1
            while taken(f"agent-{ordinal}"):
                ordinal += 1
            name = f"agent-{ordinal}"
        else:
            if not is_agent_name(requested):
                raise InvalidAgentNameError(requested)
            if taken(requested):
                raise DuplicateAgentNameError(requested)
            name = requested

        pending.add(name)
        self._pending[parent] = pending

        def _release() -> None:
            pending.discard(name)
            # A later reservation for the same creator replaces the set
            # (a fresh `set()` on first use after this one empties out
            # and gets deleted); a stale release firing after that
            # replacement must not drop the newer set. Checking that
            # the map still holds THIS exact set object, not just that
            # the key exists, is what makes that safe.
            if not pending and self._pending.get(parent) is pending:
                del self._pending[parent]

        return SiblingNameReservation(name=name, _release=_release)


class ActivationPool:
    """One shared capacity pool for a subagent tree's root. Slots are
    reserved before a child materializes and released only after its
    cleanup completes -- the caller decides when "cleanup complete"
    means, this class only counts open slots."""

    def __init__(self) -> None:
        self._slots: set[object] = set()

    @property
    def size(self) -> int:
        """Slots reserved by starting, resident, or stopping children."""
        return len(self._slots)

    def reserve(self, capacity: int) -> Callable[[], None]:
        """Reserve one slot, or raise `ActivationLimitReachedError`
        immediately -- never queues, never retries on its own.

        Returns an idempotent release callable.
        """
        if len(self._slots) >= capacity:
            raise ActivationLimitReachedError(capacity)
        slot = object()
        self._slots.add(slot)
        return lambda: self._slots.discard(slot)


@dataclass(frozen=True)
class SubagentCapacity:
    running: int
    limit: int


class RootPools:
    """Lazily creates and remembers one `ActivationPool` per subagent
    tree root, matching the real source's per-root `WeakMap`. A plain
    `dict` is used here instead of a weak map -- the caller owns
    disposing a root's pool if it ever needs to be freed."""

    def __init__(self) -> None:
        self._pools: dict[Hashable, ActivationPool] = {}

    def pool_for(self, root: Hashable) -> ActivationPool:
        pool = self._pools.get(root)
        if pool is None:
            pool = ActivationPool()
            self._pools[root] = pool
        return pool

    def capacity_of(self, root: Hashable, limit: int) -> SubagentCapacity:
        """`running` can exceed `limit` right after the limit is
        lowered -- this reports the true count either way, it never
        clamps or raises over a decrease."""
        pool = self._pools.get(root)
        return SubagentCapacity(running=pool.size if pool else 0, limit=limit)
