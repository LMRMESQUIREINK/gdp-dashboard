"""Failure-triggered context compression for the Evaluator-optimizer
loop, from a pasted article, "The $800k AI Skill Stanford Just
Open-Sourced And Why Your Agents Still Crash" (levelup.gitconnected.com)
-- see /notes/stanford-cs329a-reflection-circuit-analysis.md.

The article's own worked failure mode: "If the agent struggles with a
specific bug, it will loop ten times. Suddenly, you have dumped forty
thousand tokens of failures into the prompt. The model gets confused by
its own bad code and completely loses the plot ... When a reflection
loop fails more than three times, the system pauses. It triggers a
separate compression function that reads the entire history of the loop
and summarizes it ... The massive context array is wiped, replaced by
this single highly dense summary, and the Generator starts fresh."

This project's existing `evaluator_optimizer.run_evaluator_optimizer()`
(built one round earlier from Anthropic's own "Building Effective
Agents" Evaluator-optimizer pattern -- confirmed, independently and
from a completely different source, to be the same mechanism this
article brands "reflection circuit") only ever threads the SINGLE MOST
RECENT feedback string forward on each attempt. It never accumulates
the unbounded context this article's compression step exists to fix --
so it was never actually at risk of the failure mode described here.
This module is the genuinely missing piece: a history that DOES
accumulate in full between compressions, a configurable consecutive-
failure threshold that triggers compression, and -- the part a careless
implementation of this idea would skip -- a compression step whose
output is VERIFIED, not just trusted, against
/builds/managed-session-log/'s own
`check_compaction_preserves_failure_reasons()` (copied in unmodified as
`compaction_loss_check.py`, same cross-build convention as every other
shared interface in this project). A compression that silently drops
the reason an approach failed for is worse than no compression at all
-- it invites the generator to repeat the exact mistake the loop
already ruled out.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Generic, TypeVar

from compaction_loss_check import (
    CompactionLossReport,
    FailedAttempt,
    check_compaction_preserves_failure_reasons,
)
from evaluator_optimizer import Evaluation

T = TypeVar("T")


class CompressionDroppedAReason(Exception):
    """Raised when compress_fn's own summary fails the real failure-
    reason-preservation check. Never silently accepted -- the whole
    point of verifying the compression is to catch exactly this before
    the generator starts fresh on an amnesiac summary."""


@dataclass(frozen=True)
class CompressionEvent:
    attempt_number: int  # the attempt AFTER which this compression fired
    attempts_compressed: int
    summary: str
    loss_report: CompactionLossReport


@dataclass(frozen=True)
class CompressingAttempt(Generic[T]):
    attempt_number: int
    output: T
    context_given: str
    evaluation: Evaluation


@dataclass(frozen=True)
class CompressingResult(Generic[T]):
    accepted: bool
    final_output: T | None
    attempts: list[CompressingAttempt]
    compression_events: list[CompressionEvent]
    reason: str


def run_compressing_evaluator_optimizer(
    task: object,
    generate_fn: Callable[[object, str], T],
    evaluate_fn: Callable[[object, T], Evaluation],
    compress_fn: Callable[[list[FailedAttempt]], str],
    max_attempts: int = 10,
    compress_after_consecutive_failures: int = 3,
    min_overlap_fraction: float = 0.5,
) -> CompressingResult[T]:
    """generate_fn(task, context_text) -> output. context_text is either
    "" (no failures yet), the raw accumulated failure transcript (while
    under the compression threshold -- this is deliberately allowed to
    grow, reproducing the article's own described problem), or a single
    compressed summary (immediately after a compression fires, and the
    `full_history` it compressed is wiped -- "the Generator starts
    fresh").

    compress_fn(failed_attempts) -> a dense summary string. Its output
    is checked against check_compaction_preserves_failure_reasons()
    before being trusted; a summary that drops any prior reason raises
    CompressionDroppedAReason instead of silently proceeding.
    """
    if compress_after_consecutive_failures < 1:
        raise ValueError("compress_after_consecutive_failures must be >= 1")

    attempts: list[CompressingAttempt[T]] = []
    compression_events: list[CompressionEvent] = []
    full_history: list[FailedAttempt] = []
    consecutive_failures = 0
    context_text = ""

    for attempt_number in range(1, max_attempts + 1):
        output = generate_fn(task, context_text)
        evaluation = evaluate_fn(task, output)
        attempts.append(CompressingAttempt(attempt_number, output, context_text, evaluation))

        if evaluation.accepted:
            return CompressingResult(
                accepted=True, final_output=output, attempts=attempts,
                compression_events=compression_events,
                reason=f"accepted on attempt {attempt_number}/{max_attempts}: {evaluation.feedback}",
            )

        full_history.append(FailedAttempt(action=str(output), reason=evaluation.feedback))
        consecutive_failures += 1

        if consecutive_failures >= compress_after_consecutive_failures:
            summary = compress_fn(full_history)
            loss_report = check_compaction_preserves_failure_reasons(
                full_history, summary, min_overlap_fraction=min_overlap_fraction,
            )
            if loss_report.is_lossy:
                raise CompressionDroppedAReason(
                    f"compress_fn's summary drops {len(loss_report.findings)} of "
                    f"{len(full_history)} prior failure reasons -- refusing to wipe "
                    f"the history on an amnesiac summary"
                )
            compression_events.append(CompressionEvent(
                attempt_number=attempt_number, attempts_compressed=len(full_history),
                summary=summary, loss_report=loss_report,
            ))
            context_text = summary
            full_history = []
            consecutive_failures = 0
        else:
            # deliberately grows unbounded until a compression fires --
            # this IS the problem the article describes, reproduced on
            # purpose so the compression step has something real to fix.
            context_text = "\n".join(f"- tried {a.action!r}: failed because {a.reason}" for a in full_history)

    return CompressingResult(
        accepted=False, final_output=None, attempts=attempts,
        compression_events=compression_events,
        reason=f"exhausted {max_attempts} attempts without acceptance",
    )
