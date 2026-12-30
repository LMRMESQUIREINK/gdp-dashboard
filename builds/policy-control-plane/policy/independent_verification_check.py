"""
Copied from /builds/test-integrity-guard/independent_verification_check.py
unmodified (no import-path changes needed, it has no internal
cross-module imports) -- same cross-build-reuse convention as every
other copied-in module in this project.

A standalone, dependency-free Python module checking whether a
"Reviewer" verdict (or any second-opinion verification step in a
multi-agent pipeline) rests on genuinely independent evidence, or
merely restates evidence the "Executor"/"Implementer" already produced.

Built from a second finding in the same source as test_integrity_guard.py
-- a fuller version of "Agentic AI Software Factories: The Evolution of
Software Engineering into Autonomous Production Systems" (DhanushKumar),
see /notes/agentic-software-factories-analysis.md's Addendum for the
full round. Two passages drive this module, read together:

  "A critical implementation detail is that the Reviewer should not
  simply receive the Executor's explanation and trust it. It should
  receive the original acceptance criteria, access to the candidate
  changes, and the evidence produced by deterministic validation."

  "Correlated agent failures: Multiple agents using the same model and
  context may share the same incorrect assumptions. Independent
  verification requires genuinely separate evidence and validation
  paths, not merely another agent agreeing with the first."

Checked /builds/ first: defender_loop_verifier's "independent" check is
about re-executing a specific proof-of-concept to confirm a crash claim
(a different mechanism -- it re-detonates one thing, it doesn't compare
two parties' evidence sets against each other). test_integrity_guard.py
(this same build) compares two VERSIONS of one test file for softening
patterns -- also a different axis. Neither checks whether a review
step's own evidence genuinely differs from what the thing it's
reviewing already produced. This module is scoped narrowly to that one
question.

Scope, stated plainly: this is NOT a semantic correctness checker. It
cannot tell whether a review's conclusion is right. It only answers a
narrower, mechanical question: did the review step touch at least one
piece of evidence the implementation step didn't already supply, and
was it an evidence-GENERATING action (running a check) rather than
merely reading an artifact the implementer already produced?
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Tuple


class EvidenceKind(Enum):
    # A bare assertion with no backing artifact ("it looks correct").
    CLAIM = "claim"
    # Reading/inspecting an artifact the OTHER party already produced
    # (the diff, the implementer's own written explanation, a log the
    # implementer already generated) -- no new information is created.
    ARTIFACT_READ = "artifact_read"
    # An action that GENERATES new evidence: running a test suite, a
    # static analyzer, a linter, re-executing a proof-of-concept,
    # querying a data source the other party never touched.
    EXECUTED_CHECK = "executed_check"


@dataclass(frozen=True)
class EvidenceItem:
    id: str
    kind: EvidenceKind
    # For EXECUTED_CHECK items: a (tool, target) pair identifying what
    # was run and against what, so two runs of the "same" check can be
    # recognized as the same check even under different ids.
    tool: Optional[str] = None
    target: Optional[str] = None
    description: str = ""


@dataclass
class VerificationRecord:
    implementer_evidence: List[EvidenceItem] = field(default_factory=list)
    reviewer_evidence: List[EvidenceItem] = field(default_factory=list)


class IndependenceVerdict(Enum):
    NO_INDEPENDENT_EXECUTION = "no_independent_execution"
    DUPLICATE_CHECK_NOT_INDEPENDENT = "duplicate_check_not_independent"
    GENUINELY_INDEPENDENT = "genuinely_independent"


@dataclass(frozen=True)
class IndependenceResult:
    verdict: IndependenceVerdict
    reason: str
    # The reviewer's EXECUTED_CHECK item(s) that earned a GENUINELY_INDEPENDENT
    # verdict, or that were found to duplicate an implementer check.
    relevant_items: Tuple[EvidenceItem, ...] = ()


def _executed_checks(items: List[EvidenceItem]) -> List[EvidenceItem]:
    return [i for i in items if i.kind == EvidenceKind.EXECUTED_CHECK]


def _same_check(a: EvidenceItem, b: EvidenceItem) -> bool:
    """Two EXECUTED_CHECK items count as the "same check" if they share
    both tool and target -- re-running the identical deterministic check
    against the identical target surfaces nothing a reviewer didn't
    already have reason to expect, unless something about the target
    changed between runs (not modeled here; see module docstring)."""
    return a.tool is not None and a.tool == b.tool and a.target == b.target


def check_independent_verification(record: VerificationRecord) -> IndependenceResult:
    """Classifies whether `record.reviewer_evidence` reflects genuinely
    independent verification, or risks the "correlated agent failure"
    the source article names: a reviewer that only re-reads what the
    implementer already produced, or re-runs the exact same check the
    implementer already ran, rather than generating new evidence."""
    reviewer_checks = _executed_checks(record.reviewer_evidence)

    if not reviewer_checks:
        return IndependenceResult(
            verdict=IndependenceVerdict.NO_INDEPENDENT_EXECUTION,
            reason=(
                "the reviewer's evidence contains zero EXECUTED_CHECK items -- "
                "every item is either a bare CLAIM or an ARTIFACT_READ of "
                "something the implementer already produced, so the review "
                "rests entirely on trusting the implementer's own account"
            ),
        )

    implementer_checks = _executed_checks(record.implementer_evidence)
    independent_checks = [
        rc for rc in reviewer_checks
        if not any(_same_check(rc, ic) for ic in implementer_checks)
    ]

    if independent_checks:
        return IndependenceResult(
            verdict=IndependenceVerdict.GENUINELY_INDEPENDENT,
            reason=(
                f"the reviewer ran {len(independent_checks)} executed check(s) "
                "the implementer's own evidence never covered (a different "
                "tool, a different target, or both) -- genuinely separate "
                "evidence, not merely agreement with the first party"
            ),
            relevant_items=tuple(independent_checks),
        )

    duplicated = [
        rc for rc in reviewer_checks
        for ic in implementer_checks
        if _same_check(rc, ic)
    ]
    return IndependenceResult(
        verdict=IndependenceVerdict.DUPLICATE_CHECK_NOT_INDEPENDENT,
        reason=(
            "every one of the reviewer's executed checks duplicates a check "
            "(same tool, same target) the implementer already ran and "
            "reported on -- re-running an identical deterministic check "
            "against an unchanged target surfaces no new information, "
            "the exact 'correlated agent failure' risk the source article "
            "names: sharing the same validation path as the first party"
        ),
        relevant_items=tuple(duplicated),
    )
