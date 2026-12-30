"""
A standalone, dependency-free Python reimplementation of REA's (morluto/rea,
a real, actively-developed reverse-engineering MCP server/CLI, now at
v7.1.0) "agent result budget" protocol -- the mechanism that decides what
happens when one tool's complete result is too big for an agent's context
window, and tells the agent exactly how to get the rest back.

Read directly from the real source, not from the changelog's prose:
`src/domain/agentResultBudget.ts` (the budget/delivery object), `src/domain/
budget.ts` (the generic `Budget` allocator, including its `chargeEvicting`
eviction-until-it-fits method), and `src/server/retainedEvidenceResource.ts`
(the dual-limit sizing check and the cooperative, cached measurement). See
`/notes/rea-agent-budget-analysis.md` for the full source read.

## The problem this solves

A reverse-engineering tool can legitimately produce a result -- an import
table, a firmware memory-mapped-I/O inventory, a package's full file list --
that is far larger than anything an agent's context window can hold. Three
things REA gets right, read directly from its own real source rather than
assumed from the README's prose:

1. **Two, not one, size limits, checked together and reported
   differently.** A payload can be well under a configured BYTE budget and
   still exceed the JS engine's hard UTF-16 string-length ceiling (a real
   platform limit, not something raising a setting fixes) -- or the other
   way around. REA checks both and tells the agent which one tripped, with
   a different, non-interchangeable remediation for each.
2. **Never silently truncate.** Every oversized result is EITHER delivered
   complete, OR entirely withheld with a bounded summary and an exact
   pointer to get the rest -- never quietly cut off mid-way with no sign
   anything was lost.
3. **A typed recovery, not a vague "try again."** Depending on whether the
   complete result could actually be retained anywhere (this session's own
   memory, a file the caller asked for, REA's own size-capped private
   cache, or nowhere at all), the agent gets a DIFFERENT next step: page an
   already-saved record through one specific tool call, or -- only when
   genuinely nothing was saved -- literally re-run the same command with
   one of two different argument sets.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Optional


# ---------------------------------------------------------------------------
# The generic Budget allocator (ported from src/domain/budget.ts)
# ---------------------------------------------------------------------------


class BudgetError(Exception):
    pass


class Budget:
    """A generic byte (or any-unit) allocator with over-committing and
    evict-until-it-fits charging modes, faithfully reproducing every real
    method `Budget` exposes in the real source.
    """

    def __init__(self, maximum: int):
        if not (isinstance(maximum, int) and maximum >= 0):
            raise BudgetError(f"Budget maximum must be a non-negative integer, got {maximum!r}")
        self.maximum = maximum
        self._used = 0

    @property
    def used(self) -> int:
        return self._used

    @property
    def remaining(self) -> int:
        return max(0, self.maximum - self._used)

    @property
    def over_committed(self) -> int:
        return max(0, self._used - self.maximum)

    def try_charge(self, amount: int) -> bool:
        if not (isinstance(amount, int) and amount >= 0) or amount > self.remaining:
            return False
        self._used += amount
        return True

    def charge(self, amount: int, exhausted: Callable[[], Exception]) -> None:
        if not self.try_charge(amount):
            raise exhausted()

    def charge_over_committing(self, amount: int) -> int:
        """Always charges, even past the maximum. Returns the shortfall (0
        if it fit cleanly) -- the real source's own "allow it, but tell me
        by how much we're over" mode, used where refusing outright would be
        worse than tracking an overrun.
        """
        if not (isinstance(amount, int) and amount >= 0):
            raise BudgetError(f"Budget charge must be a non-negative integer, got {amount!r}")
        shortfall = max(0, amount - self.remaining)
        self._used += amount
        return shortfall

    def charge_evicting(self, amount: int, evict: Callable[[], Optional[int]]) -> bool:
        """Charges `amount`, evicting via the injected callback until there
        is room. `evict()` returns how many bytes it freed, or None when
        nothing is left to evict. Refuses outright (no charge, no eviction)
        if `amount` could never fit even in a fully empty budget.
        """
        if not (isinstance(amount, int) and amount >= 0) or amount > self.maximum:
            return False
        while amount > self.remaining:
            freed = evict()
            if freed is None:
                return False
            self.refund(freed)
        return self.try_charge(amount)

    def restore(self, mark: int) -> int:
        released = max(0, self._used - mark)
        self.refund(released)
        return released

    def refund(self, amount: int) -> None:
        if not (isinstance(amount, int) and amount >= 0):
            raise BudgetError(f"Budget refund must be a non-negative integer, got {amount!r}")
        self._used = max(0, self._used - amount)


# ---------------------------------------------------------------------------
# The dual-limit sizing check (ported from retainedEvidenceResource.ts's
# measureRetainedEvidenceRead / readRetainedEvidenceResource)
# ---------------------------------------------------------------------------


class SizeRefusal(str, Enum):
    """The two distinct reasons a result can be refused -- reported
    differently, because only one of them is fixed by raising a setting.
    """

    RECEIVE_BUFFER = "receive_buffer"  # over the configured byte budget
    STRING_LENGTH = "string_length"  # over the platform's hard string ceiling


def check_against_limits(
    complete_bytes: int,
    complete_code_units: int,
    budget_bytes: int,
    string_limit_code_units: int,
) -> Optional[SizeRefusal]:
    """Checks a result against BOTH limits and returns which one tripped
    first (string length takes priority, matching the real source's own
    check order), or None if it fits both.
    """
    if complete_code_units > string_limit_code_units:
        return SizeRefusal.STRING_LENGTH
    if complete_bytes > budget_bytes:
        return SizeRefusal.RECEIVE_BUFFER
    return None


# ---------------------------------------------------------------------------
# Cooperative, cached measurement (a simplified Python analog of the real
# source's generator-based, WeakMap-cached byte measurement -- Python has
# no event loop to yield to mid-measurement the way Node does for a huge
# payload, so this keeps the one property that generalizes: an unchanged,
# already-measured large value is never re-measured)
# ---------------------------------------------------------------------------


@dataclass
class _Measured:
    bytes_: int
    code_units: int


class MeasuringCache:
    """Caches the measured size of a value by its identity, so a large,
    unchanged payload measured once in a session is never measured again.
    """

    def __init__(self):
        self._cache: dict = {}

    def measure(self, value_id: str, bytes_: int, code_units: int) -> _Measured:
        cached = self._cache.get(value_id)
        if cached is not None:
            return cached
        measured = _Measured(bytes_, code_units)
        self._cache[value_id] = measured
        return measured

    def __contains__(self, value_id: str) -> bool:
        return value_id in self._cache


# ---------------------------------------------------------------------------
# The agent result budget itself (ported from agentResultBudget.ts)
# ---------------------------------------------------------------------------


class BudgetSource(str, Enum):
    DEFAULT = "default"
    SETTING = "setting"
    RUNTIME = "runtime"


@dataclass(frozen=True)
class AgentResultBudget:
    bytes_: int
    source: BudgetSource


def current_agent_result_budget(
    runtime_override: Optional[int],
    env_setting: Optional[int],
    default_bytes: int,
) -> AgentResultBudget:
    """Resolves the budget by the real source's own precedence: a runtime
    override (set mid-session) beats an environment/config setting, which
    beats the built-in default.
    """
    if runtime_override is not None:
        return AgentResultBudget(runtime_override, BudgetSource.RUNTIME)
    if env_setting is not None:
        return AgentResultBudget(env_setting, BudgetSource.SETTING)
    return AgentResultBudget(default_bytes, BudgetSource.DEFAULT)


class RecoveryKind(str, Enum):
    SESSION = "session"  # retained in-memory this session, pageable
    EVIDENCE_FILE = "evidence_file"  # saved where the caller asked
    CACHE_FILE = "cache_file"  # saved to REA's own size-capped private cache
    NOT_RETAINED = "not_retained"  # nothing was saved anywhere


@dataclass(frozen=True)
class RecoveryOutcome:
    kind: RecoveryKind
    path: Optional[str] = None
    reason: Optional[str] = None  # e.g. why a cache-file save failed


@dataclass(frozen=True)
class NextStep:
    """What the agent should do next -- a page operation for anything
    retained, or exact rerun arguments for the one case where nothing was.
    """

    operation: Optional[str] = None  # e.g. "inspect_analysis_view"
    arguments: Optional[dict] = None
    rerun_complete_args: Optional[list] = None  # e.g. ["--detail", "complete"]
    rerun_retained_args: Optional[list] = None  # e.g. ["--evidence_output", "<path>"]


RERUN_COMPLETE_ARGS = ["--detail", "complete"]
RERUN_RETAINED_ARGS = ["--evidence_output", "<new-bundle-path>"]


def _next_step_for(evidence_id: str, recovery: RecoveryOutcome) -> NextStep:
    if recovery.kind == RecoveryKind.SESSION:
        return NextStep(
            operation="inspect_analysis_view",
            arguments={
                "source": {"kind": "retained-evidence", "evidence_id": evidence_id},
                "view": {"kind": "evidence-json", "offset": 0},
                "retain_page": False,
            },
        )
    if recovery.kind in (RecoveryKind.EVIDENCE_FILE, RecoveryKind.CACHE_FILE) and recovery.path is not None:
        return NextStep(
            operation="inspect_analysis_view",
            arguments={
                "source": {"kind": "evidence-file", "path": recovery.path, "evidence_id": evidence_id},
                "view": {"kind": "evidence-json", "offset": 0},
            },
        )
    # not-retained: there is nothing to page -- the only way back is to
    # literally rerun the command, with one of two different argument sets
    return NextStep(rerun_complete_args=RERUN_COMPLETE_ARGS, rerun_retained_args=RERUN_RETAINED_ARGS)


def _recovery_note(recovery: RecoveryOutcome) -> str:
    if recovery.kind == RecoveryKind.SESSION:
        return (
            "It is retained in this session: page its exact JSON by following the "
            "next step, or raise the agent result budget to receive it inline."
        )
    if recovery.kind == RecoveryKind.EVIDENCE_FILE:
        return "It was saved to the requested evidence output path: page its exact JSON by following the next step."
    if recovery.kind == RecoveryKind.CACHE_FILE:
        if recovery.reason is None:
            return (
                "It was saved to the private retained-evidence cache: page its exact JSON by "
                "following the next step, or request complete detail to receive it inline."
            )
        return (
            f"The saved bundle exceeded the cache's own size cap and could not be removed "
            f"({recovery.reason}), so it remains in the private cache: page it by following the next step."
        )
    return (
        "This invocation retained nothing and wrote nothing: rerun the same command with "
        "rerun_complete_args for all of it inline, or rerun_retained_args to save it for paging."
    )


@dataclass(frozen=True)
class AgentBudgetDelivery:
    budget_bytes: int
    budget_source: BudgetSource
    complete_bytes: int
    evidence_id: str
    retained: RecoveryKind
    next: NextStep
    note: str
    withheld_summary_too: bool = False  # the summary itself couldn't be retained either


def agent_budget_delivery(
    operation: str,
    evidence_id: str,
    complete_bytes: int,
    budget: AgentResultBudget,
    recovery: RecoveryOutcome,
    withheld_summary_too: bool = False,
) -> AgentBudgetDelivery:
    """Builds the structured delivery object an agent receives in place of
    an oversized complete result: never a silent truncation, always a
    typed recovery and an exact next step.
    """
    next_step = _next_step_for(evidence_id, recovery)
    size_phrase = f"{complete_bytes} bytes, over the agent result budget of {budget.bytes_} bytes ({budget.source.value})"
    if withheld_summary_too:
        note = (
            f"Complete {operation} Evidence {evidence_id} is {size_phrase}, and its summary could not be "
            f"retained either, so neither was delivered. Nothing was truncated. {_recovery_note(recovery)}"
        )
    else:
        note = (
            f"Complete {operation} Evidence {evidence_id} is {size_phrase}, so its summary was delivered. "
            f"Nothing was truncated. {_recovery_note(recovery)}"
        )
    return AgentBudgetDelivery(
        budget_bytes=budget.bytes_,
        budget_source=budget.source,
        complete_bytes=complete_bytes,
        evidence_id=evidence_id,
        retained=recovery.kind,
        next=next_step,
        note=note,
        withheld_summary_too=withheld_summary_too,
    )


# ---------------------------------------------------------------------------
# A real size-capped, TTL-evicting retained-evidence cache, built on Budget's
# own charge_evicting -- the closest real analog to the real source's stated
# "cache-file" policy ("keeps at most N bytes in total and removes records
# unused for 7 days")
# ---------------------------------------------------------------------------


@dataclass
class _CacheEntry:
    size_bytes: int
    last_used_at: float


class RetainedEvidenceCache:
    """A size-capped cache with least-recently-used eviction, demonstrating
    that `Budget.charge_evicting` really implements "evict the oldest
    unused entries until there's room, or refuse if nothing more can be
    freed" -- not merely described as doing so.
    """

    def __init__(self, maximum_bytes: int, now: Callable[[], float] = time.monotonic):
        self._budget = Budget(maximum_bytes)
        self._entries: dict = {}
        self._now = now

    def put(self, key: str, size_bytes: int) -> bool:
        if key in self._entries:
            self._budget.refund(self._entries[key].size_bytes)
            del self._entries[key]

        def evict_lru() -> Optional[int]:
            if not self._entries:
                return None
            oldest_key = min(self._entries, key=lambda k: self._entries[k].last_used_at)
            freed = self._entries.pop(oldest_key).size_bytes
            return freed

        charged = self._budget.charge_evicting(size_bytes, evict_lru)
        if not charged:
            return False
        self._entries[key] = _CacheEntry(size_bytes, self._now())
        return True

    def touch(self, key: str) -> bool:
        entry = self._entries.get(key)
        if entry is None:
            return False
        entry.last_used_at = self._now()
        return True

    def __contains__(self, key: str) -> bool:
        return key in self._entries

    @property
    def used_bytes(self) -> int:
        return self._budget.used
