"""
Operationalizes the real repo's own central rule ("if an explanation is
true, every part it names should matter, and should matter the way the
explanation says") as a real, numeric pass/fail check, rather than a
reported drop table a person has to eyeball -- the real source's own
`drops()` function (wsp/switchoff.py) stops at reporting the numbers;
this module adds the actual verification step on top of the same
mechanism.

Every ``Part`` names its own ``min_drop`` explicitly -- never inferred
or auto-tuned -- the same "the caller supplies what it already knows,
the module never guesses" discipline this project applies throughout
(assessment.AssessmentRequest.gate_declined_scopes,
pitch_cost_disclosure_check's caller-supplied feature keyword,
partial_capture_count_check's caller-supplied capture evidence).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Sequence

from ablation import ParamStore, Target, zeroed


@dataclass(frozen=True)
class Part:
    """One claimed piece of an explanation: a name for a person to read,
    the weights it claims to own, and how much a real score function
    should drop when they're zeroed -- the explanation's own prediction,
    stated as a number the check can hold it to."""

    name: str
    targets: Sequence[Target]
    min_drop: float

    def __post_init__(self) -> None:
        if not self.targets:
            raise ValueError(f"part {self.name!r} names no targets")
        if self.min_drop < 0:
            raise ValueError(f"part {self.name!r} has a negative min_drop")


@dataclass(frozen=True)
class DropResult:
    part: str
    intact_score: float
    ablated_score: float
    drop: float


@dataclass(frozen=True)
class PartVerdict:
    part: str
    drop: DropResult
    required_min_drop: float
    matters_as_claimed: bool


@dataclass(frozen=True)
class VerificationReport:
    intact_score: float
    verdicts: List[PartVerdict]

    @property
    def all_parts_matter(self) -> bool:
        return all(v.matters_as_claimed for v in self.verdicts)

    @property
    def failing_parts(self) -> List[str]:
        return [v.part for v in self.verdicts if not v.matters_as_claimed]


ScoreFn = Callable[[ParamStore], float]


def measure_drops(
    params: ParamStore, score_fn: ScoreFn, parts: Sequence[Part]
) -> List[DropResult]:
    """Hidden-score drop with each named part switched off in turn,
    beside the intact network's score -- the real source's own
    `drops()` function, generalized to any injectable score function
    instead of hardcoding `wsp.verify.hidden`, so this module can be
    pointed at any domain's own accuracy/robustness measure."""
    intact = score_fn(params)
    results = []
    for part in parts:
        with zeroed(params, part.targets):
            ablated = score_fn(params)
        results.append(
            DropResult(
                part=part.name,
                intact_score=intact,
                ablated_score=ablated,
                drop=intact - ablated,
            )
        )
    return results


def verify_parts_matter(
    params: ParamStore, score_fn: ScoreFn, parts: Sequence[Part]
) -> VerificationReport:
    """Run `measure_drops`, then hold every part to its own stated
    `min_drop` -- the real missing step between "here is a drop table"
    and "the explanation is actually confirmed true." A part whose
    ablation drops the score by less than it claims is a real,
    reportable failure of the explanation, not a rounding matter."""
    drops = measure_drops(params, score_fn, parts)
    verdicts = [
        PartVerdict(
            part=d.part,
            drop=d,
            required_min_drop=part.min_drop,
            matters_as_claimed=d.drop >= part.min_drop,
        )
        for d, part in zip(drops, parts)
    ]
    intact = score_fn(params)
    return VerificationReport(intact_score=intact, verdicts=verdicts)
