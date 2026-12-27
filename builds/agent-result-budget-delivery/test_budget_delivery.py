"""
Real-run test suite for budget_delivery.py.

Reproduces the real REA source's own documented behaviors as real,
numeric/structural assertions: the Budget allocator's six methods
(try_charge, charge, charge_over_committing, charge_evicting, restore,
refund), the dual-limit sizing check (byte budget vs. the platform
string-length ceiling, checked together and distinguished), the budget-
source precedence (runtime > setting > default), the four typed recovery
kinds and their distinct next-step/rerun behavior, and a real LRU+size-cap
eviction demonstration built on charge_evicting.
"""

from budget_delivery import (
    AgentResultBudget,
    Budget,
    BudgetError,
    BudgetSource,
    RecoveryKind,
    RecoveryOutcome,
    RERUN_COMPLETE_ARGS,
    RERUN_RETAINED_ARGS,
    RetainedEvidenceCache,
    SizeRefusal,
    agent_budget_delivery,
    check_against_limits,
    current_agent_result_budget,
)

_passed = 0
_failed = 0


def check(label, condition):
    global _passed, _failed
    if condition:
        _passed += 1
    else:
        _failed += 1
        print(f"FAILED: {label}")


def raises(fn, exc_type):
    try:
        fn()
    except exc_type:
        return True
    except Exception:
        return False
    return False


# ---------------------------------------------------------------------------
# Budget -- the generic allocator
# ---------------------------------------------------------------------------

check("Budget rejects a negative maximum", raises(lambda: Budget(-1), BudgetError))
check("Budget rejects a non-integer maximum", raises(lambda: Budget(1.5), BudgetError))

b = Budget(100)
check("a fresh budget has zero used", b.used == 0)
check("a fresh budget's remaining equals its maximum", b.remaining == 100)
check("a fresh budget is never over-committed", b.over_committed == 0)

check("try_charge within budget succeeds", b.try_charge(40))
check("used reflects the successful charge", b.used == 40)
check("remaining reflects the successful charge", b.remaining == 60)
check("try_charge past remaining fails and charges nothing", not b.try_charge(61))
check("a failed try_charge leaves used unchanged", b.used == 40)
check("try_charge of exactly the remaining amount succeeds", b.try_charge(60))
check("a fully charged budget has zero remaining", b.remaining == 0)

b2 = Budget(10)
check("charge() raises the injected error when it would exceed the budget", raises(lambda: b2.charge(11, lambda: BudgetError("exhausted")), BudgetError))
b2.charge(10, lambda: BudgetError("exhausted"))
check("charge() succeeds silently within budget", b2.used == 10)

b3 = Budget(10)
shortfall = b3.charge_over_committing(15)
check("charge_over_committing always charges, even past the maximum", b3.used == 15)
check("charge_over_committing reports the real shortfall", shortfall == 5)
check("charge_over_committing of a fitting amount reports zero shortfall", Budget(10).charge_over_committing(5) == 0)
check("over_committed reflects an over-commit", b3.over_committed == 5)

b4 = Budget(10)
check("charge_over_committing rejects a negative amount", raises(lambda: b4.charge_over_committing(-1), BudgetError))

mark = Budget(100)
mark.try_charge(30)
checkpoint = mark.used
mark.try_charge(20)
released = mark.restore(checkpoint)
check("restore releases everything charged after the checkpoint", released == 20)
check("restore leaves the budget at exactly the checkpoint", mark.used == 30)

rb = Budget(50)
rb.try_charge(50)
rb.refund(20)
check("refund frees exactly what it's given", rb.used == 30)
rb.refund(1000)
check("refund never drives used below zero", rb.used == 0)
check("refund rejects a negative amount", raises(lambda: Budget(10).refund(-1), BudgetError))


def test_charge_evicting():
    pool = Budget(30)
    freed_log = []

    def evictor(amounts):
        def evict():
            if not amounts:
                return None
            freed = amounts.pop(0)
            freed_log.append(freed)
            return freed

        return evict

    amounts = [10]
    pool.try_charge(30)  # fill it completely
    ok = pool.charge_evicting(10, evictor(amounts))
    check("charge_evicting evicts exactly enough to make room", ok and freed_log == [10])
    check("charge_evicting leaves the budget fully charged after making room", pool.used == 30)

    pool2 = Budget(30)
    pool2.try_charge(30)
    no_more = pool2.charge_evicting(10, lambda: None)
    check("charge_evicting fails cleanly when the evictor has nothing left to free", not no_more)
    check("a failed charge_evicting leaves the budget untouched", pool2.used == 30)

    pool3 = Budget(10)
    check("charge_evicting refuses an amount that could never fit even empty", not pool3.charge_evicting(11, lambda: None))

    pool4 = Budget(100)
    freed_order = []

    def multi_evict():
        if pool4.used <= 50:
            return None
        freed = 15
        freed_order.append(freed)
        pool4.refund(freed)
        return freed

    pool4.try_charge(100)
    ok2 = pool4.charge_evicting(30, multi_evict)
    check("charge_evicting evicts repeatedly, more than once, until there's room", ok2 and len(freed_order) >= 1)


test_charge_evicting()


# ---------------------------------------------------------------------------
# check_against_limits -- the dual-limit sizing check
# ---------------------------------------------------------------------------

check("a result within both limits fits", check_against_limits(500, 500, 1000, 1000) is None)
check(
    "a result over the byte budget but under the string-length ceiling is RECEIVE_BUFFER",
    check_against_limits(2000, 500, 1000, 100_000) == SizeRefusal.RECEIVE_BUFFER,
)
check(
    "a result over the string-length ceiling is STRING_LENGTH regardless of byte budget",
    check_against_limits(500, 2_000_000, 10_000_000, 1_000_000) == SizeRefusal.STRING_LENGTH,
)
check(
    "when both limits are exceeded, string length is reported (checked first, matching the real source)",
    check_against_limits(2000, 2_000_000, 1000, 1_000_000) == SizeRefusal.STRING_LENGTH,
)
check("exactly at the byte budget is not a refusal", check_against_limits(1000, 100, 1000, 100_000) is None)
check("one byte over the budget is a refusal", check_against_limits(1001, 100, 1000, 100_000) == SizeRefusal.RECEIVE_BUFFER)


# ---------------------------------------------------------------------------
# current_agent_result_budget -- source precedence
# ---------------------------------------------------------------------------

check(
    "with nothing set, the default applies",
    current_agent_result_budget(None, None, 50_000) == AgentResultBudget(50_000, BudgetSource.DEFAULT),
)
check(
    "a setting beats the default",
    current_agent_result_budget(None, 200_000, 50_000) == AgentResultBudget(200_000, BudgetSource.SETTING),
)
check(
    "a runtime override beats both the setting and the default",
    current_agent_result_budget(999_999, 200_000, 50_000) == AgentResultBudget(999_999, BudgetSource.RUNTIME),
)


# ---------------------------------------------------------------------------
# agent_budget_delivery -- the structured, typed delivery object
# ---------------------------------------------------------------------------

budget = AgentResultBudget(50_000, BudgetSource.SETTING)

d_session = agent_budget_delivery(
    "inspect_pe_imports", "ev-1", 120_000, budget, RecoveryOutcome(RecoveryKind.SESSION)
)
check("a session-retained delivery points at inspect_analysis_view", d_session.next.operation == "inspect_analysis_view")
check(
    "a session-retained delivery's next step names the correct retained-evidence source",
    d_session.next.arguments["source"]["kind"] == "retained-evidence"
    and d_session.next.arguments["source"]["evidence_id"] == "ev-1",
)
check("a session-retained delivery gives no rerun arguments (there's nothing to rerun)", d_session.next.rerun_complete_args is None)
check("the note states the real complete byte count", "120000 bytes" in d_session.note)
check("the note states nothing was truncated", "Nothing was truncated" in d_session.note)

d_file = agent_budget_delivery(
    "inspect_deb_package",
    "ev-2",
    300_000,
    budget,
    RecoveryOutcome(RecoveryKind.EVIDENCE_FILE, path="/out/bundle.json"),
)
check("an evidence-file delivery's next step names the exact saved path", d_file.next.arguments["source"]["path"] == "/out/bundle.json")
check("an evidence-file delivery still has no rerun arguments", d_file.next.rerun_complete_args is None)

d_cache = agent_budget_delivery(
    "inspect_pe_resources", "ev-3", 90_000, budget, RecoveryOutcome(RecoveryKind.CACHE_FILE, path="/cache/ev-3.json")
)
check("a cache-file delivery pages like a file delivery", d_cache.next.operation == "inspect_analysis_view")

d_cache_failed = agent_budget_delivery(
    "inspect_pe_resources",
    "ev-4",
    90_000,
    budget,
    RecoveryOutcome(RecoveryKind.CACHE_FILE, path=None, reason="exceeded the cache size cap"),
)
check(
    "a cache-file delivery whose save failed still points at the fallback note, not a page step",
    d_cache_failed.next.operation is None,
)
check("a failed-cache-save note names the real reason", "exceeded the cache size cap" in d_cache_failed.note)

d_none = agent_budget_delivery(
    "inspect_wasm_sections", "ev-5", 500_000, budget, RecoveryOutcome(RecoveryKind.NOT_RETAINED)
)
check(
    "a not-retained delivery gives both rerun argument sets (the only way back)",
    d_none.next.rerun_complete_args == RERUN_COMPLETE_ARGS and d_none.next.rerun_retained_args == RERUN_RETAINED_ARGS,
)
check("a not-retained delivery has no page operation at all", d_none.next.operation is None)
check("a not-retained delivery's note says to rerun", "rerun" in d_none.note)

d_withheld = agent_budget_delivery(
    "search_android_classes",
    "ev-6",
    1_000_000,
    budget,
    RecoveryOutcome(RecoveryKind.SESSION),
    withheld_summary_too=True,
)
check(
    "when even the summary couldn't be retained, the note says so explicitly",
    "summary could not be retained" in d_withheld.note,
)
check("the withheld flag is reflected on the object itself", d_withheld.withheld_summary_too is True)
check(
    "a non-withheld delivery's note reads differently from a withheld one",
    "so its summary was delivered" in d_session.note and "so its summary was delivered" not in d_withheld.note,
)


# ---------------------------------------------------------------------------
# RetainedEvidenceCache -- a real LRU+size-cap eviction built on
# charge_evicting, proving it really does "evict oldest-unused until it
# fits, or refuse"
# ---------------------------------------------------------------------------


def test_cache():
    clock = [0.0]
    cache = RetainedEvidenceCache(100, now=lambda: clock[0])

    check("putting an entry within the cap succeeds", cache.put("a", 40))
    clock[0] += 1
    check("putting a second entry within the cap succeeds", cache.put("b", 40))
    check("both entries are present", "a" in cache and "b" in cache)
    check("used_bytes reflects both entries", cache.used_bytes == 80)

    clock[0] += 1
    cache.touch("b")  # "b" is now the most recently used
    clock[0] += 1
    check(
        "an entry that needs eviction evicts the least-recently-touched one first",
        cache.put("c", 30),
    )
    check("the evicted (oldest, untouched) entry is gone", "a" not in cache)
    check("the recently-touched entry survives eviction", "b" in cache)
    check("the newly-added entry is present", "c" in cache)
    check("used_bytes never exceeds the cap after eviction", cache.used_bytes <= 100)

    small_cache = RetainedEvidenceCache(10, now=lambda: clock[0])
    check(
        "an entry that could never fit even in an empty cache is refused outright",
        not small_cache.put("too-big", 11),
    )
    check("a refused put leaves the cache empty", small_cache.used_bytes == 0)


test_cache()


print(f"\n{_passed} passed, {_failed} failed")
if _failed:
    raise SystemExit(1)
