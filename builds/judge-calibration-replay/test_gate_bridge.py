#!/usr/bin/env python3
"""Real tests for gate_bridge.py, run with: python3 test_gate_bridge.py"""
import random
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from calibration_replay import make_series, judge  # noqa: E402
from gate_bridge import (  # noqa: E402
    blocked_for_gate,
    build_case_trials,
    check_gate_floor_confirmed_structural_only,
    detect_structural_reasons,
)
from gate_floor_checker import check_gate_floor  # noqa: E402

PASS, FAIL = [], []


def check(name, cond):
    (PASS if cond else FAIL).append(name)
    print(f"{'ok ' if cond else 'FAIL'} - {name}")


def truncate_numbers(metric, series, day0, cutoff_days):
    """numbers.get(metric) -> {date: value}, matching check.py's own
    indexing (numbers.get(change["metric"].strip())) -- the bug in an
    earlier draft of this test was passing the bare series instead of
    wrapping it under the metric name."""
    return {metric: {d: v for d, v in series.items() if d < day0 + timedelta(cutoff_days)}}


def make_change(metric, start_index, day0, n=14, change_id="1"):
    start = day0 + timedelta(start_index)
    return {"id": change_id, "what": "t", "why": "t", "date": start.isoformat(),
            "metric": metric, "expect": "up", "days": str(n)}


def main():
    # 1. blocked_for_gate: only LOOKS REAL clears the gate.
    check("LOOKS REAL does not block", blocked_for_gate("LOOKS REAL") is False)
    for v in ("UNKNOWN", "TOO EARLY", "TOO SMALL", "COULD BE LUCK", "SHARED"):
        check(f"{v} blocks the gate", blocked_for_gate(v) is True)

    rng = random.Random(42)
    day0 = date(2025, 1, 1)
    TOTAL_DAYS, CHANGE_INDEX, N, BASELINE = 400, 300, 14, 8.0

    # 2. Case A: a real 60% lift, re-checked across two weekly snapshots --
    #    should become LOOKS REAL by the second trial, not structural.
    series_a, _ = make_series(TOTAL_DAYS, CHANGE_INDEX, N, BASELINE, 1.6, rng)
    change_a = make_change("metric_a", CHANGE_INDEX, day0)
    snapshots_a = [
        (day0 + timedelta(CHANGE_INDEX + N), truncate_numbers("metric_a", series_a, day0, CHANGE_INDEX + N + 1)),
        (day0 + timedelta(TOTAL_DAYS - 1), {"metric_a": series_a}),
    ]
    result_a = build_case_trials("case-a-real-lift", change_a, [change_a], snapshots_a)
    check(f"case A (real 60% lift) reaches LOOKS REAL by trial 2 (verdicts: {result_a.verdicts})",
          result_a.verdicts[-1] == "LOOKS REAL")
    check("case A is not flagged structural", result_a.case_trials.known_structural is False)

    # 3. Case B: a metric that was NEVER logged at all -- the real
    #    structural case this module is built to catch.
    change_b = make_change("metric_b_never_logged", CHANGE_INDEX, day0, change_id="2")
    snapshots_b = [
        (day0 + timedelta(CHANGE_INDEX + N), {}),
        (day0 + timedelta(TOTAL_DAYS - 1), {}),
    ]
    result_b = build_case_trials("case-b-never-logged", change_b, [change_b], snapshots_b)
    check("case B (metric never logged) is flagged structural",
          result_b.case_trials.known_structural is True)
    check("case B's structural reason names the real cause",
          any("never had a single number" in r for r in result_b.structural_reasons))
    check("case B blocks on every trial (an UNKNOWN verdict every time)",
          all(result_b.case_trials.blocked))

    # 4. Case C: no real lift at all -- should NOT become structural, and
    #    should keep failing on its own real merits (improvable), not
    #    confirmed structurally unpassable.
    # a dedicated rng (not the shared stream case A already consumed from) --
    # with no real lift at all, ~95% of draws correctly read COULD BE LUCK
    # (the same false-positive-rate finding verified elsewhere in this
    # build); seed 7 is one of them, checked directly rather than assumed.
    series_c, _ = make_series(TOTAL_DAYS, CHANGE_INDEX, N, BASELINE, 1.0, random.Random(7))
    change_c = make_change("metric_c_no_real_lift", CHANGE_INDEX, day0, change_id="3")
    metric_c = "metric_c_no_real_lift"
    snapshots_c = [
        (day0 + timedelta(CHANGE_INDEX + N), truncate_numbers(metric_c, series_c, day0, CHANGE_INDEX + N + 1)),
        (day0 + timedelta(TOTAL_DAYS - 1), {metric_c: series_c}),
    ]
    result_c = build_case_trials("case-c-no-lift", change_c, [change_c], snapshots_c)
    check(f"case C (no real lift) never reaches LOOKS REAL (verdicts: {result_c.verdicts})",
          "LOOKS REAL" not in result_c.verdicts)
    check("case C is NOT flagged structural (genuinely still being tracked)",
          result_c.case_trials.known_structural is False)

    # 5. The real gate-floor-checker composition: the batch fails
    #    structurally because of case B; excluding it, case C alone
    #    still fails, but only improvably -- the exact "excluding the
    #    structural case still leaves a real problem" demonstration.
    cases = [result_a.case_trials, result_b.case_trials, result_c.case_trials]
    report = check_gate_floor(cases)
    check(f"the full batch reports FAIL_STRUCTURAL (got {report.verdict})",
          report.verdict == "FAIL_STRUCTURAL")
    check("case B is named as never-cleared", "case-b-never-logged" in report.never_cleared_case_ids)

    # A real finding, not a test bug: with only 2 trials, case C's own
    # COULD-BE-LUCK-both-times record means gate_floor_checker's BUILT-IN
    # "never cleared empirically" rule catches it too -- identical to case
    # B's confirmed-structural signature, at this trial count. Its own
    # excluding_never_cleared sub-report therefore excludes BOTH cases and
    # reports PASS -- which would wrongly read as "nothing left to fix."
    check("case C is ALSO empirically never-cleared at only 2 trials "
          "(the real, documented 'three trials is few' risk)",
          "case-c-no-lift" in report.never_cleared_case_ids)
    excl_builtin = report.excluding_never_cleared
    check(f"gate_floor_checker's own built-in exclusion over-excludes here, reporting PASS "
          f"(got {excl_builtin.verdict if excl_builtin else None})",
          excl_builtin is not None and excl_builtin.verdict == "PASS")

    # The bridge's own corrected verdict function: "structural" means
    # ONLY known_structural, never inferred from a case's own trial
    # history alone -- case C stays visible and correctly reads
    # FAIL_IMPROVABLE instead of being swept into a false PASS.
    fixed = check_gate_floor_confirmed_structural_only(cases)
    check(f"the bridge's own corrected check reports FAIL_STRUCTURAL at the top level too "
          f"(got {fixed.verdict})", fixed.verdict == "FAIL_STRUCTURAL")
    check("the bridge's own correction names only case B as confirmed structural "
          "(not case C)", fixed.never_cleared_case_ids == ["case-b-never-logged"])
    excl_confirmed = fixed.excluding_never_cleared
    check(f"excluding only the CONFIRMED-structural case, the batch reports "
          f"FAIL_IMPROVABLE (got {excl_confirmed.verdict if excl_confirmed else None})",
          excl_confirmed is not None and excl_confirmed.verdict == "FAIL_IMPROVABLE")
    check("excluding only the confirmed-structural case, only case C still blocks",
          excl_confirmed is not None and excl_confirmed.blocked_case_ids == ["case-c-no-lift"])

    # 6. Stopped-metric detector: a metric with no new numbers for well
    #    over the abandonment threshold is flagged structural even
    #    though it DID have real data once.
    stopped_series = {day0 + timedelta(i): 8.0 for i in range(60)}
    change_stopped = make_change("metric_stopped", 30, day0, change_id="4")
    today_stopped = day0 + timedelta(60 + 200)  # 200 days of silence since
    reasons = detect_structural_reasons(change_stopped, [change_stopped],
                                         {"metric_stopped": stopped_series}, today_stopped)
    check("a long-stopped metric (200 days of silence) is flagged structural",
          any("tracking has stopped" in r for r in reasons))

    # 7. Rate-ceiling detector: a metric whose best-ever window sum can
    #    never reach MIN_COUNT is flagged structural for exactly that
    #    reason, independent of any particular change's own window.
    tiny_series = {day0 + timedelta(i): 0.5 for i in range(200)}
    change_tiny = make_change("metric_tiny", 100, day0, change_id="5")
    reasons_tiny = detect_structural_reasons(change_tiny, [change_tiny],
                                              {"metric_tiny": tiny_series}, day0 + timedelta(199))
    check("a structurally-too-low-rate metric is flagged for the rate ceiling, not just TOO SMALL",
          any("structurally too low" in r for r in reasons_tiny))

    # 8. Permanent-SHARED detector: two already-past, overlapping changes
    #    on the same metric are flagged structural; two NOT-yet-past
    #    overlapping changes are NOT (the overlap could still, in
    #    principle, be resolved by editing log.csv before either
    #    finishes -- not yet a permanently fixed fact).
    shared_series = {day0 + timedelta(i): 8.0 for i in range(100)}
    change_x = make_change("metric_shared", 10, day0, n=14, change_id="10")
    change_y = make_change("metric_shared", 15, day0, n=14, change_id="11")  # overlaps change_x
    today_both_past = day0 + timedelta(99)
    reasons_shared = detect_structural_reasons(change_x, [change_x, change_y],
                                                {"metric_shared": shared_series}, today_both_past)
    check("two already-past overlapping changes are flagged structural",
          any("permanently overlaps" in r for r in reasons_shared))

    today_still_running = day0 + timedelta(20)  # change_y's window hasn't closed yet
    reasons_not_yet = detect_structural_reasons(change_x, [change_x, change_y],
                                                 {"metric_shared": shared_series}, today_still_running)
    check("overlapping changes that haven't both finished yet are NOT flagged permanent",
          not any("permanently overlaps" in r for r in reasons_not_yet))

    print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
    if FAIL:
        sys.exit(1)


if __name__ == "__main__":
    main()
