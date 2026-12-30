#!/usr/bin/env python3
"""2-3-week next-move: wire brain/check.py's own verdict contract into
gate-floor-checker's improvable-vs-structural distinction.

Background: AGENTS.md's own rule (see /notes/open-marketing-brain-analysis.md)
requires the judge's code-based verdict TWICE before a lesson gets promoted
to brain/lessons.md's "Works" tier -- i.e. a logged change is re-checked on
successive weekly brain runs (jobs/monday.md), building up a real trial
history exactly like gate-floor-checker's own CaseTrials: one trial per
weekly re-check, "blocked" meaning "didn't clear LOOKS REAL this time."

The real improvable-vs-structural distinction maps onto check.py's own
domain concretely, not just by analogy:

  - FAIL_IMPROVABLE: a change keeps reading COULD BE LUCK / TOO EARLY
    across every weekly re-check so far, but nothing about the data rules
    out a future LOOKS REAL -- more days passing grows the real
    `ordinary` comparison pool check() itself recomputes on every call,
    so the verdict genuinely can still flip later.

  - FAIL_STRUCTURAL: at least one of three *architectural* facts holds,
    confirmed from the data itself, not inferred from trial history
    alone (the same discipline gate-floor-checker's own
    `known_structural` flag already requires):

    1. The metric named in the change has NEVER had a single number
       logged in numbers/daily.csv -- no weekly re-check can ever change
       an UNKNOWN verdict caused by this, since there is nothing to
       compare.
    2. The metric has been STOPPED (check.py's own run() arithmetic:
       `(today - max(s)).days - 1 > 0`) for longer than a stated
       long-abandonment threshold -- tracking has genuinely ended, not
       just gapped.
    3. The metric's own best-ever historical (BEFORE+days)-day window
       sum, anywhere in its whole recorded history, still falls short of
       MIN_COUNT -- the metric's real event rate is too low for this
       change's window length to EVER clear TOO SMALL, however long you
       wait.
    4. A SHARED verdict where BOTH overlapping changes' own full windows
       are already entirely in the past -- the overlap is a permanent,
       already-fixed fact of two already-dated log.csv rows, not
       something future data could resolve.

Nothing about check.py's own logic is touched, reimplemented, or
second-guessed here -- this module calls the real, vendored `check()`
directly and only adds the architectural-fact detection check.py itself
doesn't attempt (it reports MISSING/STOPPED as plain data-health
warnings in run(), never connects them to a specific logged change's
own promotability).
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
import check as judge  # noqa: E402  (the real, unmodified open-marketing-brain judge)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gate_floor_checker import CaseTrials, GateFloorReport  # noqa: E402  (copied in unmodified, see README)

STOPPED_ABANDONMENT_DAYS = 180  # long enough that it's abandonment, not an ordinary gap


def blocked_for_gate(verdict: str) -> bool:
    """A trial blocks the promotion gate unless the judge confirmed the
    change's effect is real. Every other verdict (UNKNOWN, TOO EARLY,
    TOO SMALL, COULD BE LUCK, SHARED) means "not yet confirmed," which is
    exactly what blocks a promotion the same way a blocking finding
    blocks the real source's own release gate."""
    return verdict != "LOOKS REAL"


def _metric_never_logged(metric: str, numbers: dict) -> bool:
    return metric not in numbers or not numbers[metric]


def _metric_long_stopped(metric: str, numbers: dict, today) -> tuple[bool, int]:
    series = numbers.get(metric)
    if not series:
        return False, 0
    stopped = (today - max(series)).days - 1
    return stopped > STOPPED_ABANDONMENT_DAYS, stopped


def _best_possible_window_sum(metric: str, numbers: dict, window_len: int) -> int:
    """The highest (sum of) `window_len` CONSECUTIVE recorded days anywhere
    in this metric's whole history -- a real ceiling on what any window of
    this length could ever total, used only to confirm a metric's event
    rate is structurally too low, never to predict a specific future
    window's result."""
    series = numbers.get(metric)
    if not series:
        return 0
    days = sorted(series)
    best = 0
    for start in days:
        total = 0
        gap = False
        for i in range(window_len):
            d = start + timedelta(i)
            if d not in series:
                gap = True
                break
            total += series[d]
        if not gap:
            best = max(best, total)
    return best


def _shared_is_permanent(change: dict, log: list, today) -> list[str]:
    """A SHARED verdict is permanent once BOTH overlapping changes' own
    windows are already fully in the past -- confirmed from log.csv's own
    already-fixed dates, independent of any future today or backfill."""
    start = judge.day(change["date"])
    n = int(change.get("days") or 14)
    end = start + timedelta(n)
    permanent = []
    for c in log:
        if c is change or c["metric"].strip() != change["metric"].strip():
            continue
        c_start = judge.day(c["date"])
        c_n = int(c.get("days") or 14)
        c_end = c_start + timedelta(c_n)
        overlaps = c_start < end and c_end > start
        both_past = today >= end and today >= c_end
        if overlaps and both_past:
            permanent.append(c["id"])
    return permanent


def detect_structural_reasons(change: dict, log: list, numbers: dict, today,
                               before: int = judge.BEFORE, min_count: int = judge.MIN_COUNT) -> list[str]:
    """Every architectural fact that would make this change's promotion
    gate structurally unpassable, confirmed from the data itself -- never
    inferred purely from a trial history, the same discipline
    gate-floor-checker's own `known_structural` flag requires."""
    metric = change["metric"].strip()
    n = int(change.get("days") or 14)
    reasons = []

    if _metric_never_logged(metric, numbers):
        reasons.append(f"metric '{metric}' has never had a single number logged in numbers/daily.csv")
        return reasons  # nothing else to check without any data for this metric

    long_stopped, stopped_days = _metric_long_stopped(metric, numbers, today)
    if long_stopped:
        reasons.append(
            f"metric '{metric}' has had no new numbers for {stopped_days} days "
            f"(over the {STOPPED_ABANDONMENT_DAYS}-day abandonment threshold) -- tracking has stopped"
        )

    ceiling = _best_possible_window_sum(metric, numbers, before + n)
    if ceiling < min_count:
        reasons.append(
            f"metric '{metric}''s own best-ever {before + n}-day window ever recorded only "
            f"totals {ceiling}, below MIN_COUNT={min_count} -- this metric's event rate is "
            f"structurally too low for a {n}-day change to ever clear TOO SMALL"
        )

    permanent_overlaps = _shared_is_permanent(change, log, today)
    if permanent_overlaps:
        reasons.append(
            f"permanently overlaps change(s) {', '.join(permanent_overlaps)}, both now fully in "
            f"the past -- SHARED attribution can never be resolved by future data"
        )

    return reasons


@dataclass
class BridgeResult:
    case_trials: CaseTrials
    structural_reasons: list[str]
    verdicts: list[str]


def build_case_trials(case_id: str, change: dict, log: list,
                       numbers_snapshots_by_today: list[tuple], known_structural=None) -> BridgeResult:
    """One trial per (today, numbers) snapshot -- e.g. successive weekly
    brain runs re-checking the same logged change as more days accumulate.
    Calls the real, unmodified judge.check() for every trial."""
    if not numbers_snapshots_by_today:
        raise ValueError("no trial snapshots supplied")

    verdicts, blocked = [], []
    for today, numbers in numbers_snapshots_by_today:
        verdict, _, _ = judge.check(change, log, numbers, today)
        verdicts.append(verdict)
        blocked.append(blocked_for_gate(verdict))

    last_today, last_numbers = numbers_snapshots_by_today[-1]
    reasons = detect_structural_reasons(change, log, last_numbers, last_today)
    if known_structural is None:
        known_structural = bool(reasons)

    return BridgeResult(
        case_trials=CaseTrials(case_id, blocked, known_structural=known_structural),
        structural_reasons=reasons,
        verdicts=verdicts,
    )


def check_gate_floor_confirmed_structural_only(cases: list[CaseTrials]) -> GateFloorReport:
    """A real correction to gate_floor_checker's own `check_gate_floor`,
    needed specifically for check.py's own domain.

    gate_floor_checker's own `CaseTrials.never_cleared` property is
    intrinsic to each case and cannot be changed by filtering the batch:
    it is True whenever EVERY recorded trial blocked, known_structural or
    not -- `check_gate_floor`'s own exclusion (`excluding_never_cleared`)
    therefore always excludes BOTH a confirmed-structural case AND any
    case that merely hasn't cleared yet in its few recorded trials, with
    no way (within that API alone) to tell the two apart.

    In check.py's domain, re-checks happen on a slow weekly cadence
    (AGENTS.md's own "twice before promotion" rule), so real trial counts
    stay low -- 2, maybe 3-4. At that count, a genuinely improvable change
    that simply hasn't cleared LOOKS REAL *yet* (COULD BE LUCK every time
    so far, by ordinary bad luck) reads empirically identical to a
    confirmed-structural one under gate_floor_checker's own rule -- the
    exact "three trials is few, per-case SD reaches 0.95" risk its own
    README already names, just now concretely reproducible here with
    check.py's own real verdicts.

    This function reproduces `check_gate_floor`'s own verdict logic
    exactly, with one change: "structural" means ONLY `known_structural`
    -- never inferred from a case's own trial history. A case that merely
    hasn't cleared yet, and isn't confirmed structural, stays correctly
    classified as FAIL_IMPROVABLE rather than silently swept into an
    "excluding structural cases" PASS it doesn't deserve."""
    if not cases:
        raise ValueError("no cases supplied")

    blocked_now = [c.case_id for c in cases if c.blocked_count > 0 or c.known_structural]
    confirmed_structural = [c.case_id for c in cases if c.known_structural]

    if not blocked_now:
        verdict = "PASS"
    elif any(cid in confirmed_structural for cid in blocked_now):
        verdict = "FAIL_STRUCTURAL"
    else:
        verdict = "FAIL_IMPROVABLE"

    excluding = None
    if verdict == "FAIL_STRUCTURAL":
        remaining = [c for c in cases if c.case_id not in confirmed_structural]
        if remaining:
            excluding = check_gate_floor_confirmed_structural_only(remaining)

    return GateFloorReport(
        total_cases=len(cases),
        currently_passing=(verdict == "PASS"),
        blocked_case_ids=blocked_now,
        never_cleared_case_ids=confirmed_structural,  # redefined here: confirmed, not merely empirical
        verdict=verdict,
        excluding_never_cleared=excluding,
    )
