"""
Copied from /builds/test-integrity-guard/test_integrity_guard.py
unmodified -- same cross-build-reuse convention as every other
copied-in module in this project.

A standalone, dependency-free Python module that detects test-assertion
softening: a diff to a test file that makes its own checks weaker,
rather than a genuine change to what the test verifies.

Built from a real, independently-corroborated finding this round: a
Google Cloud codelab ("Architecting an Autonomous Software Factory:
End-to-End Agentic Delivery") names this exact risk by name --
"assertion softening" -- when one LLM writes both the implementation
and its own tests in the same session: the model can quietly weaken a
failing assertion so the suite passes, rather than fixing the real bug.
The codelab's own fix is architectural (route test-writing to a
separate QA session with its own sandbox), not a check on the diff
itself. This module is the piece neither the codelab nor the article
describing it ("Agentic AI Software Factories: The Evolution of
Software Engineering into Autonomous Production Systems," DhanushKumar)
actually builds: a deterministic, after-the-fact detector that compares
a test file's two versions and flags specific softening patterns,
usable as a gate regardless of which agent/session produced the diff.

Checked /builds/ first: `agent-write-scope-guard` enforces WHO may write
a spec file (a PreToolUse hook denying unauthorized writers), a
different axis from WHETHER a diff to a test file -- from any writer --
weakens what it checks. `tool-flow-taint-guard` tracks value provenance
across a conversation, not test-file semantics. `defender-loop-verifier`
never trusts an agent's self-report of a crash, but has no notion of a
test file's own assertions changing. Nothing in this project compares
two versions of a test file for softening before this build.

Deliberately narrow about what counts as "softening," the same
"a flagged mismatch should be strong evidence, not a guess" discipline
this project's other diff/claim checkers already follow
(curriculum-link-auditor's check_author_attribution,
pitch-cost-disclosure-check's check_disclosure): a test function that
disappears, an assertion count that drops within a still-present
function, a skip/xfail marker newly added, a numeric tolerance that
widens, or an assertion literally replaced by a tautology. A test that
gets STRICTER (more assertions, a tighter tolerance, a removed skip) is
never flagged -- only loosening.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from enum import Enum


class SofteningKind(str, Enum):
    TEST_REMOVED = "test_removed"
    ASSERTION_COUNT_DECREASED = "assertion_count_decreased"
    SKIP_OR_XFAIL_ADDED = "skip_or_xfail_added"
    TOLERANCE_WIDENED = "tolerance_widened"
    TAUTOLOGY_INTRODUCED = "tautology_introduced"


@dataclass(frozen=True)
class Finding:
    kind: SofteningKind
    test_name: str
    detail: str


@dataclass(frozen=True)
class IntegrityReport:
    findings: list[Finding] = field(default_factory=list)

    @property
    def is_clean(self) -> bool:
        return not self.findings

    def summary(self) -> str:
        if self.is_clean:
            return "No test softening detected."
        lines = [f"{len(self.findings)} softening finding(s):"]
        for f in self.findings:
            lines.append(f"  [{f.kind.value}] {f.test_name}: {f.detail}")
        return "\n".join(lines)


_TEST_PREFIX = "test"
_SKIP_DECORATOR_NAMES = {
    "skip",
    "skipIf",
    "skipUnless",
    "expectedFailure",
}
# pytest.mark.skip / pytest.mark.xfail / pytest.mark.skipif
_PYTEST_SKIP_MARKS = {"skip", "xfail", "skipif"}

# Calls whose numeric arguments encode a tolerance. Maps call name to
# (index or keyword of the tolerance-bearing argument, direction) where
# direction is "smaller_is_stricter" (places: fewer decimal places is
# looser) or "larger_is_stricter" is never used here -- every supported
# call's tolerance argument gets *looser* as the value grows, except
# `places`, which gets *looser* as the value shrinks.
_LOOSER_WHEN_SMALLER = {"places"}
_LOOSER_WHEN_LARGER = {"delta", "rel", "abs"}


def _is_test_function(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    return node.name.startswith(_TEST_PREFIX)


def _decorator_name(dec: ast.expr) -> str | None:
    # @skip(...) / @pytest.mark.skip(...) / bare @skip / @pytest.mark.skip
    target = dec.func if isinstance(dec, ast.Call) else dec
    if isinstance(target, ast.Attribute):
        return target.attr
    if isinstance(target, ast.Name):
        return target.id
    return None


def _has_skip_marker(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    for dec in node.decorator_list:
        name = _decorator_name(dec)
        if name in _SKIP_DECORATOR_NAMES or name in _PYTEST_SKIP_MARKS:
            return True
    return False


def _call_name(call: ast.Call) -> str | None:
    f = call.func
    if isinstance(f, ast.Attribute):
        return f.attr
    if isinstance(f, ast.Name):
        return f.id
    return None


def _literal_value(node: ast.expr) -> float | int | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        inner = _literal_value(node.operand)
        return -inner if inner is not None else None
    return None


def _is_tautology(test_expr: ast.expr | None) -> bool:
    """`assert True`, `assertTrue(True)`, `assert 1 == 1` -- a check with
    no real content."""
    if test_expr is None:
        return False
    if isinstance(test_expr, ast.Constant) and test_expr.value is True:
        return True
    if isinstance(test_expr, ast.Compare) and len(test_expr.ops) == 1:
        left = _literal_value(test_expr.left)
        right = _literal_value(test_expr.comparators[0])
        if left is not None and right is not None and isinstance(test_expr.ops[0], ast.Eq):
            return left == right
    return False


@dataclass
class _AssertInfo:
    """One assert statement or self.assertX(...) call inside a test
    function, reduced to what this module needs to compare."""

    is_tautology: bool
    tolerance_call: str | None = None
    tolerance_value: float | int | None = None


def _collect_asserts(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[_AssertInfo]:
    found: list[_AssertInfo] = []
    for child in ast.walk(node):
        if isinstance(child, ast.Assert):
            found.append(_AssertInfo(is_tautology=_is_tautology(child.test)))
        elif isinstance(child, ast.Call):
            name = _call_name(child)
            if name is None or not name.startswith("assert"):
                continue
            tolerance_call = None
            tolerance_value = None
            if name in ("assertAlmostEqual", "assertAlmostEquals"):
                for kw in child.keywords:
                    if kw.arg in _LOOSER_WHEN_SMALLER or kw.arg in _LOOSER_WHEN_LARGER:
                        val = _literal_value(kw.value)
                        if val is not None:
                            tolerance_call, tolerance_value = kw.arg, val
                # positional `places` as the 3rd positional arg (self, a, b, places)
                if tolerance_call is None and len(child.args) >= 3:
                    val = _literal_value(child.args[2])
                    if val is not None:
                        tolerance_call, tolerance_value = "places", val
            is_single_bare_true = (
                name in ("assertTrue", "assertFalse")
                and len(child.args) == 1
                and isinstance(child.args[0], ast.Constant)
                and child.args[0].value in (True, False)
            )
            tautology = is_single_bare_true and (
                (name == "assertTrue" and child.args[0].value is True)
                or (name == "assertFalse" and child.args[0].value is False)
            )
            found.append(
                _AssertInfo(
                    is_tautology=tautology,
                    tolerance_call=tolerance_call,
                    tolerance_value=tolerance_value,
                )
            )
    return found


def _pytest_approx_calls(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[tuple[str, float]]:
    """pytest.approx(x, rel=Y) / pytest.approx(x, abs=Z) -- tracked
    separately since it's an expression, not an assert call itself."""
    out: list[tuple[str, float]] = []
    for child in ast.walk(node):
        if isinstance(child, ast.Call) and _call_name(child) == "approx":
            for kw in child.keywords:
                if kw.arg in ("rel", "abs"):
                    val = _literal_value(kw.value)
                    if val is not None:
                        out.append((kw.arg, val))
    return out


def _functions_by_name(tree: ast.Module) -> dict[str, ast.FunctionDef | ast.AsyncFunctionDef]:
    out: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _is_test_function(node):
            out[node.name] = node
    return out


def compare_test_files(before_src: str, after_src: str) -> IntegrityReport:
    """Parse both versions of a test file and report every softening
    finding. Raises SyntaxError if either version doesn't parse --
    this module makes no attempt to guess at broken source."""
    before = _functions_by_name(ast.parse(before_src))
    after = _functions_by_name(ast.parse(after_src))

    findings: list[Finding] = []

    for name, before_fn in before.items():
        after_fn = after.get(name)
        if after_fn is None:
            findings.append(
                Finding(SofteningKind.TEST_REMOVED, name, "present before, absent after")
            )
            continue

        before_asserts = _collect_asserts(before_fn)
        after_asserts = _collect_asserts(after_fn)

        before_real = sum(1 for a in before_asserts if not a.is_tautology)
        after_real = sum(1 for a in after_asserts if not a.is_tautology)
        if after_real < before_real:
            findings.append(
                Finding(
                    SofteningKind.ASSERTION_COUNT_DECREASED,
                    name,
                    f"{before_real} real assertion(s) before, {after_real} after",
                )
            )

        if not _has_skip_marker(before_fn) and _has_skip_marker(after_fn):
            findings.append(
                Finding(SofteningKind.SKIP_OR_XFAIL_ADDED, name, "a skip/xfail marker was added")
            )

        new_tautologies = sum(1 for a in after_asserts if a.is_tautology) - sum(
            1 for a in before_asserts if a.is_tautology
        )
        if new_tautologies > 0:
            findings.append(
                Finding(
                    SofteningKind.TAUTOLOGY_INTRODUCED,
                    name,
                    f"{new_tautologies} new always-true assertion(s) (e.g. assertTrue(True))",
                )
            )

        for before_a, after_a in zip(
            (a for a in before_asserts if a.tolerance_call),
            (a for a in after_asserts if a.tolerance_call),
        ):
            if before_a.tolerance_call != after_a.tolerance_call:
                continue
            kind = before_a.tolerance_call
            bv, av = before_a.tolerance_value, after_a.tolerance_value
            widened = (
                (kind in _LOOSER_WHEN_SMALLER and av < bv)
                or (kind in _LOOSER_WHEN_LARGER and av > bv)
            )
            if widened:
                findings.append(
                    Finding(
                        SofteningKind.TOLERANCE_WIDENED,
                        name,
                        f"{kind}={bv!r} widened to {kind}={av!r}",
                    )
                )

        before_approx = _pytest_approx_calls(before_fn)
        after_approx = _pytest_approx_calls(after_fn)
        for (bk, bv), (ak, av) in zip(before_approx, after_approx):
            if bk == ak and av > bv:
                findings.append(
                    Finding(
                        SofteningKind.TOLERANCE_WIDENED,
                        name,
                        f"pytest.approx({bk}={bv!r}) widened to {bk}={av!r}",
                    )
                )

    return IntegrityReport(findings=findings)


def same_session_risk(implementation_changed: bool, test_softened: bool) -> bool:
    """The exact risk the Google codelab names by name: a single
    agent/session that both authored the implementation AND weakened
    the test that would have caught a problem with it. Either half
    alone is routine (a legitimate implementation PR with no test
    changes; a legitimate test update by itself); the compound case is
    what the codelab's dev/QA session split exists to prevent."""
    return implementation_changed and test_softened
