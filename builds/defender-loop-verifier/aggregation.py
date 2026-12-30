"""Generalized Parallelization primitives (sectioning + voting), per
Anthropic's "Building Effective Agents" (anthropic.com/research/building-
effective-agents, published Dec 19 2024, confirmed as the current live
page): "Parallelization ... manifests in two key variations: Sectioning:
Breaking a task into independent subtasks run in parallel. Voting:
Running the same task multiple times to get diverse outputs."

This project already has one real, bespoke instance of the voting half --
defender_loop_verifier.verify_crash() requires `crashed >= (runs // 2 + 1)`
across repeated detonations before calling a finding reproducible -- but
that rule is inlined for one specific outcome type (a boolean "did it
crash") and isn't reusable elsewhere. This module extracts the general
mechanism: never guess a winner on a tie or a non-majority plurality --
report "no consensus" explicitly instead, the same fail-closed discipline
this project applies throughout (policy-control-plane's default-deny,
html-ai-sanitizer's unclassified-field default).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Callable, Generic, Hashable, Iterable, TypeVar

T = TypeVar("T", bound=Hashable)
R = TypeVar("R")


@dataclass(frozen=True)
class VoteResult(Generic[T]):
    winner: T | None
    counts: dict[T, float]
    total_votes: float
    consensus: bool
    reason: str


def majority_vote(outcomes: Iterable[T], threshold_fraction: float = 0.5) -> VoteResult[T]:
    """A value wins only if its vote share is strictly greater than
    `threshold_fraction` (default 0.5 -- a strict majority). A tie, or no
    value clearing the bar, reports consensus=False and winner=None rather
    than arbitrarily picking the first-seen value.
    """
    outcomes = list(outcomes)
    if not outcomes:
        return VoteResult(None, {}, 0, False, "no outcomes supplied")
    counts = Counter(outcomes)
    total = len(outcomes)
    best_value, best_count = counts.most_common(1)[0]
    tied = [v for v, c in counts.items() if c == best_count]
    if len(tied) > 1:
        return VoteResult(None, dict(counts), total, False,
                           f"tie between {len(tied)} values at {best_count}/{total} votes each")
    if best_count / total > threshold_fraction:
        return VoteResult(best_value, dict(counts), total, True,
                           f"{best_count}/{total} votes ({best_count / total:.0%}) "
                           f"exceeds the {threshold_fraction:.0%} threshold")
    return VoteResult(None, dict(counts), total, False,
                       f"best value only reached {best_count}/{total} votes "
                       f"({best_count / total:.0%}), not above {threshold_fraction:.0%}")


def plurality_vote(outcomes: Iterable[T]) -> VoteResult[T]:
    """Winner is whichever value appears most often -- no majority required.
    A plurality TIE (two or more values sharing the max count) still has no
    real winner, so it reports consensus=False the same as majority_vote.
    """
    outcomes = list(outcomes)
    if not outcomes:
        return VoteResult(None, {}, 0, False, "no outcomes supplied")
    counts = Counter(outcomes)
    total = len(outcomes)
    best_count = max(counts.values())
    tied = [v for v, c in counts.items() if c == best_count]
    if len(tied) > 1:
        return VoteResult(None, dict(counts), total, False,
                           f"plurality tie between {len(tied)} values at {best_count}/{total} each")
    winner = tied[0]
    return VoteResult(winner, dict(counts), total, True,
                       f"plurality winner with {best_count}/{total} votes, no tie")


def weighted_vote(outcomes_with_weights: Iterable[tuple[T, float]]) -> VoteResult[T]:
    """Each (value, weight) pair contributes `weight` to that value's total.
    Winner is the value with the highest total weight; a tie in total
    weight reports consensus=False, same as the unweighted variants.
    Every weight must be > 0 -- a zero or negative weight is a caller bug,
    not a vote worth silently ignoring.
    """
    pairs = list(outcomes_with_weights)
    if not pairs:
        return VoteResult(None, {}, 0, False, "no outcomes supplied")
    totals: dict[T, float] = {}
    grand_total = 0.0
    for value, weight in pairs:
        if weight <= 0:
            raise ValueError(f"weighted_vote requires weight > 0, got {weight!r} for {value!r}")
        totals[value] = totals.get(value, 0.0) + weight
        grand_total += weight
    best_count = max(totals.values())
    tied = [v for v, c in totals.items() if c == best_count]
    if len(tied) > 1:
        return VoteResult(None, totals, grand_total, False,
                           f"weight tie between {len(tied)} values at {best_count} each")
    winner = tied[0]
    return VoteResult(winner, totals, grand_total, True,
                       f"weighted winner with {best_count}/{grand_total} total weight")


@dataclass(frozen=True)
class SectionResult(Generic[R]):
    section_id: str
    ok: bool
    value: R | None = None
    error: str | None = None


def run_sections(
    sections: dict[str, object],
    worker_fn: Callable[[object], R],
) -> list[SectionResult[R]]:
    """Runs every section's worker_fn independently. A raised exception in
    one section never prevents another section's result from being
    collected -- that independence is the whole point of "sectioning" in
    the source article (as opposed to a sequential pipeline where an
    earlier failure blocks everything after it).
    """
    results: list[SectionResult[R]] = []
    for section_id, section_input in sections.items():
        try:
            value = worker_fn(section_input)
            results.append(SectionResult(section_id, True, value=value))
        except Exception as exc:  # noqa: BLE001 - deliberately broad: a worker's own
            # exception type is section-specific and unpredictable; the contract here
            # is "record it and keep going," not "only catch what I anticipated."
            results.append(SectionResult(section_id, False, error=f"{type(exc).__name__}: {exc}"))
    return results


@dataclass(frozen=True)
class CombineResult(Generic[R]):
    ok: bool
    value: R | None
    failed_sections: list[str] = field(default_factory=list)
    reason: str = ""


def combine_sections(
    results: list[SectionResult[R]],
    combiner_fn: Callable[[dict[str, R]], R],
    require_all: bool = True,
) -> CombineResult[R]:
    """Combines section results into one value via combiner_fn, which
    receives {section_id: value} for the successful sections only.

    require_all=True (the default): if ANY section failed, refuse to
    combine at all and name exactly which sections failed -- never
    silently synthesize a final answer out of a partial result set.

    require_all=False: combine whatever succeeded, but still name the
    failed sections explicitly in the result rather than dropping them
    unmentioned.
    """
    failed = [r.section_id for r in results if not r.ok]
    succeeded = {r.section_id: r.value for r in results if r.ok}

    if failed and require_all:
        return CombineResult(
            ok=False, value=None, failed_sections=failed,
            reason=f"{len(failed)} of {len(results)} sections failed "
                   f"({', '.join(failed)}); refusing to combine a partial result set",
        )

    combined = combiner_fn(succeeded)
    reason = "all sections succeeded" if not failed else (
        f"combined {len(succeeded)} successful sections; "
        f"{len(failed)} failed and were excluded ({', '.join(failed)})"
    )
    return CombineResult(ok=True, value=combined, failed_sections=failed, reason=reason)
