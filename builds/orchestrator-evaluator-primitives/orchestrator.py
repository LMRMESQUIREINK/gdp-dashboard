"""Orchestrator-workers, per Anthropic's "Building Effective Agents"
(see /notes/building-effective-agents-analysis.md):

    "a central LLM dynamically breaks down tasks, delegates them to worker
    LLMs, and synthesizes their results ... the key difference from
    parallelization is its flexibility -- subtasks aren't pre-defined, but
    are determined by the orchestrator based on the specific input."

That one property -- subtasks are DETERMINED FROM THE INPUT, not fixed in
advance -- is what distinguishes this from the Parallelization pattern's
"sectioning," whose subtasks are the same every time by definition. Once
the orchestrator has decided what the subtasks are, dispatching them and
combining their results is exactly sectioning -- so this module reuses
run_sections()/combine_sections() from aggregation.py (copied in
unmodified from /builds/parallel-aggregation-primitives/, same cross-
build convention as every other shared interface in this project) rather
than re-implementing dispatch/combine a second time. The only genuinely
new piece here is the breakdown step itself.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Generic, TypeVar

from aggregation import SectionResult, combine_sections, run_sections

T = TypeVar("T")
R = TypeVar("R")


@dataclass(frozen=True)
class Subtask(Generic[T]):
    id: str
    description: str
    input: T


@dataclass(frozen=True)
class OrchestrationResult(Generic[R]):
    ok: bool
    subtasks: list[Subtask]
    section_results: list[SectionResult]
    synthesized: R | None
    reason: str


class EmptyBreakdownError(Exception):
    """Raised when breakdown_fn returns zero subtasks -- refusing to
    silently treat "no subtasks" as a trivially-combined empty result."""


def orchestrate(
    task: object,
    breakdown_fn: Callable[[object], list[Subtask]],
    worker_fn: Callable[[Subtask], R],
    synthesize_fn: Callable[[dict[str, R]], R],
    require_all: bool = True,
) -> OrchestrationResult[R]:
    """breakdown_fn(task) dynamically decides the subtasks FOR THIS
    SPECIFIC task -- that's the part Parallelization's sectioning doesn't
    do. Everything after that (dispatch each subtask independently,
    combine their results) is literally sectioning, reused rather than
    reimplemented.
    """
    subtasks = breakdown_fn(task)
    if not subtasks:
        raise EmptyBreakdownError(
            "breakdown_fn produced zero subtasks -- the orchestrator has "
            "nothing to delegate and no result to synthesize"
        )

    sections = {st.id: st for st in subtasks}
    section_results = run_sections(sections, worker_fn)
    combined = combine_sections(
        section_results,
        lambda worker_outputs: synthesize_fn(worker_outputs),
        require_all=require_all,
    )
    return OrchestrationResult(
        ok=combined.ok,
        subtasks=subtasks,
        section_results=section_results,
        synthesized=combined.value,
        reason=combined.reason,
    )
