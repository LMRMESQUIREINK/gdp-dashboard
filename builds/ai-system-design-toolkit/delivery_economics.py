"""Cost-per-accepted-outcome economics, from a pasted article: "Stop
Buying AI Agents. Start Building Harnesses." (Andrii Tkachuk, Medium) --
a different, genuinely new source extending this project's existing
toolkit for AI-infrastructure economics (see README).

The article's own worked example (Setup A: $120 total cost / 30 accepted
PRs = $4.00/PR; Setup B: $200 total cost / 80 accepted PRs = $2.50/PR)
makes a real point: the setup that costs more IN TOTAL is cheaper PER
ACCEPTED RESULT. The fuller formula the article states directly:

cost_per_accepted_outcome =
    (inference + execution + allocated_fixed_infrastructure
     + licenses + platform_operations + human_review_rework)
    / accepted_outcomes

with one explicit rule given in the same breath: "If no PRs are
accepted, the metric is undefined. Don't let a zero in the numerator
hide that" -- a zero-accepted-outcomes run must raise, never silently
report a cost of $0 or divide-by-zero into infinity/NaN.

A second rule, also stated directly: "establish the baseline before the
rollout, or you'll end up crediting the platform for a change in team
behavior that had nothing to do with it." `compare_to_baseline()` makes
that an enforced precondition rather than a reminder -- it refuses to
call a new setup an "improvement" unless a real, recorded pre-rollout
baseline was supplied, never inferred or assumed zero.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class CostBreakdown:
    inference: float = 0.0
    execution: float = 0.0
    allocated_fixed_infrastructure: float = 0.0
    licenses: float = 0.0
    platform_operations: float = 0.0
    human_review_rework: float = 0.0

    def total(self) -> float:
        return (
            self.inference
            + self.execution
            + self.allocated_fixed_infrastructure
            + self.licenses
            + self.platform_operations
            + self.human_review_rework
        )


class NoAcceptedOutcomes(Exception):
    """Raised instead of returning 0.0 or NaN when a run accepted
    nothing -- the article's own explicit rule: a zero in the numerator
    must never be read as "free.\""""


@dataclass(frozen=True)
class DeliveryEconomicsResult:
    total_cost: float
    accepted_outcomes: int
    cost_per_accepted_outcome: float


def cost_per_accepted_outcome(
    costs: CostBreakdown, accepted_outcomes: int
) -> DeliveryEconomicsResult:
    if accepted_outcomes < 0:
        raise ValueError("accepted_outcomes cannot be negative")
    if accepted_outcomes == 0:
        raise NoAcceptedOutcomes(
            "no outcomes were accepted -- cost per accepted outcome is "
            "undefined, not zero or free"
        )
    total = costs.total()
    return DeliveryEconomicsResult(
        total_cost=total,
        accepted_outcomes=accepted_outcomes,
        cost_per_accepted_outcome=total / accepted_outcomes,
    )


@dataclass(frozen=True)
class SetupComparison:
    cheaper_total: str
    cheaper_per_outcome: str
    result_a: DeliveryEconomicsResult
    result_b: DeliveryEconomicsResult


def compare_setups(
    name_a: str,
    costs_a: CostBreakdown,
    accepted_a: int,
    name_b: str,
    costs_b: CostBreakdown,
    accepted_b: int,
) -> SetupComparison:
    """Reproduces the article's own point directly: the setup with the
    higher TOTAL cost can still be the cheaper one PER ACCEPTED outcome.
    Both comparisons are computed independently and reported separately
    -- never collapsed into one "cheaper" verdict."""
    result_a = cost_per_accepted_outcome(costs_a, accepted_a)
    result_b = cost_per_accepted_outcome(costs_b, accepted_b)

    def _winner(value_a: float, value_b: float) -> str:
        if value_a < value_b:
            return name_a
        if value_b < value_a:
            return name_b
        return "tie"

    return SetupComparison(
        cheaper_total=_winner(result_a.total_cost, result_b.total_cost),
        cheaper_per_outcome=_winner(
            result_a.cost_per_accepted_outcome, result_b.cost_per_accepted_outcome
        ),
        result_a=result_a,
        result_b=result_b,
    )


@dataclass(frozen=True)
class Baseline:
    """A real, measured pre-rollout baseline -- never inferred, and
    never defaulted to zero. `recorded_at` is a plain caller-supplied
    label (a date, a sprint name) so a later comparison can show what
    the baseline's basis actually was."""

    recorded_at: str
    cost_per_accepted_outcome: float


class NoBaselineRecorded(Exception):
    """Raised by compare_to_baseline when no pre-rollout baseline was
    ever supplied -- the article's own rule: crediting an "improvement"
    with no real baseline risks crediting the platform for a change in
    team behavior that had nothing to do with it."""


@dataclass(frozen=True)
class BaselineComparison:
    baseline: Baseline
    current: DeliveryEconomicsResult
    improved: bool
    delta: float  # negative = current is cheaper per outcome than baseline


def compare_to_baseline(
    baseline: Baseline | None, current: DeliveryEconomicsResult
) -> BaselineComparison:
    if baseline is None:
        raise NoBaselineRecorded(
            "no pre-rollout baseline was recorded -- establish one before "
            "claiming an improvement, per the article's own stated rule"
        )
    delta = current.cost_per_accepted_outcome - baseline.cost_per_accepted_outcome
    return BaselineComparison(
        baseline=baseline, current=current, improved=delta < 0, delta=delta
    )
