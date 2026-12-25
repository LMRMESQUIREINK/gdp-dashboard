"""Evaluator-optimizer, per Anthropic's "Building Effective Agents" (see
/notes/building-effective-agents-analysis.md):

    "one LLM call generates a response while another provides evaluation
    and feedback in a loop ... This workflow is particularly effective
    when we have clear evaluation criteria, and when iterative refinement
    provides measurable value."

The load-bearing property this module enforces is the one the article's
own wording implies but a careless implementation can drop: the
evaluator's feedback from attempt N must actually reach generate_fn for
attempt N+1 -- not be computed and then discarded. A loop that evaluates
but never feeds the critique back in is not this pattern, it's just
retrying blindly.

Deliberately NOT the same shape as this project's existing
`gate_floor_checker` (which reads an EXTERNAL, already-recorded trial
history across separate runs of a candidate, over time, to decide if a
gate is structurally impossible to clear) or `test_integrity_guard`
(which checks whether a diff quietly weakened its own tests). Both of
those are after-the-fact judgments on existing records. This module
actively DRIVES a live generate -> evaluate -> regenerate cycle within
one call, with the evaluator's critique text threaded through as an
explicit input to the next generation attempt.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Generic, TypeVar

T = TypeVar("T")


@dataclass(frozen=True)
class Evaluation:
    accepted: bool
    feedback: str  # required even on acceptance, for a real audit trail --
    # never optional, so a caller can't quietly skip explaining a rejection.


@dataclass(frozen=True)
class Attempt(Generic[T]):
    attempt_number: int
    output: T
    feedback_received_before_this_attempt: str | None
    evaluation: Evaluation


@dataclass(frozen=True)
class EvaluatorOptimizerResult(Generic[T]):
    accepted: bool
    final_output: T | None
    attempts: list[Attempt]
    reason: str


def run_evaluator_optimizer(
    task: object,
    generate_fn: Callable[[object, str | None], T],
    evaluate_fn: Callable[[object, T], Evaluation],
    max_attempts: int = 3,
) -> EvaluatorOptimizerResult[T]:
    """generate_fn(task, feedback_or_None) -> output. On the first attempt
    feedback is None; on every later attempt it is the PRIOR evaluation's
    own feedback text, never summarized or dropped.

    Stops as soon as evaluate_fn reports acceptance. If max_attempts is
    exhausted without acceptance, returns accepted=False with the full
    attempt history -- it never silently returns the last (possibly still
    bad) output as if it had been accepted.
    """
    if max_attempts < 1:
        raise ValueError(f"max_attempts must be >= 1, got {max_attempts}")

    attempts: list[Attempt[T]] = []
    feedback: str | None = None

    for attempt_number in range(1, max_attempts + 1):
        output = generate_fn(task, feedback)
        evaluation = evaluate_fn(task, output)
        attempts.append(Attempt(attempt_number, output, feedback, evaluation))

        if evaluation.accepted:
            return EvaluatorOptimizerResult(
                accepted=True, final_output=output, attempts=attempts,
                reason=f"accepted on attempt {attempt_number}/{max_attempts}: {evaluation.feedback}",
            )
        feedback = evaluation.feedback

    return EvaluatorOptimizerResult(
        accepted=False, final_output=None, attempts=attempts,
        reason=f"exhausted {max_attempts} attempts without acceptance; "
               f"last feedback: {attempts[-1].evaluation.feedback}",
    )
