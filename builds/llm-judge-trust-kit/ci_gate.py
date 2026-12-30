"""
The CI deploy gate, independently reimplemented from `beefcake/checks.py`'s
`gate()` in MarinaWyss/evaluating-ai-systems -- "a suite-wide threshold
alone can let one check fail every single time, so important checks get
their own gate."

Checked `/builds/` first: this project's existing
`/builds/gate-floor-checker/` draws a different distinction
(FAIL_IMPROVABLE vs. FAIL_STRUCTURAL within ONE named check's own trial
history across repeated runs of a candidate). This module is the
different, complementary mechanism the real source actually implements:
a single suite-wide pass-rate threshold combined with MANDATORY per-check
thresholds across DIFFERENT checks in one run, so one chronically-failing
check can't hide behind an otherwise-healthy aggregate rate. Neither
subsumes the other.

Reworked over a plain list of `(check_name, passed)` pairs instead of a
`pandas.DataFrame` with a `case`/`check`/`passed` row shape -- confirmed
directly in the source that `gate()` itself never reads the `case`
column at all (only `groupby("check")["passed"].mean()` and the overall
`results["passed"].mean()`), so this module omits it rather than modeling
an unused field.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class CheckGate:
    pass_rate: float
    required: float
    gate: str  # "PASS" or "FAIL"


@dataclass(frozen=True)
class GateResult:
    suite_pass_rate: float
    suite_gate: str  # "PASS" or "FAIL"
    per_check_gates: Dict[str, CheckGate]
    deploy: bool


def gate(results: List[Tuple[str, bool]], suite_threshold: float, per_check: Dict[str, float]) -> GateResult:
    """`results`: one `(check_name, passed)` pair per case-and-check
    evaluation. Returns the suite pass rate, each named check's own pass
    rate, and whether every gate (suite-wide and every named per-check
    one) passes.

    A check named in `per_check` but never seen in `results` at all
    reads as a 0.0 pass rate -- "no evidence this check ran" fails its
    gate, the same as the source's own `by_check.get(c, 0)` default,
    rather than silently passing an unevaluated check."""
    if not results:
        raise ValueError("gate() requires at least one (check, passed) result")

    suite_rate = sum(1 for _, passed in results if passed) / len(results)

    totals: Dict[str, List[int]] = {}
    for check_name, passed in results:
        bucket = totals.setdefault(check_name, [0, 0])
        bucket[0] += 1 if passed else 0
        bucket[1] += 1

    check_gates: Dict[str, CheckGate] = {}
    for check_name, required in per_check.items():
        passed_count, total_count = totals.get(check_name, (0, 0))
        pass_rate = passed_count / total_count if total_count else 0.0
        check_gates[check_name] = CheckGate(
            pass_rate=round(pass_rate, 3),
            required=required,
            gate="PASS" if pass_rate >= required else "FAIL",
        )

    deploy = suite_rate >= suite_threshold and all(cg.gate == "PASS" for cg in check_gates.values())

    return GateResult(
        suite_pass_rate=round(suite_rate, 3),
        suite_gate="PASS" if suite_rate >= suite_threshold else "FAIL",
        per_check_gates=check_gates,
        deploy=deploy,
    )
