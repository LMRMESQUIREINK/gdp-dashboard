"""Difficulty-Aware Switching.

Reimplementation of the Task Difficulty Index (TDI) mechanism from
"7 Agentic AI Design Patterns for Building Reliable, Autonomous
Multi-Agent Systems" (DhanushKumar, Medium) -- a strategy-selection
pattern that estimates how hard a task is from four normalized signals
(horizon, evidence confidence, context utilization, historical success)
and picks between depth-first execution (commit to one approach),
breadth-first exploration (fan out several approaches), or an
LLM-assisted decision in the ambiguous middle.

The source gives the formula and the selection thresholds as a single
illustrative snapshot. Two things it names but never builds a mechanism
for: "TDI should be recalculated after meaningful execution steps" (a
task that looks hard can turn out easy, and vice versa) and "track
false difficulty estimates... calibrate [the weights] using historical
task outcomes." `TaskDifficultyTracker` makes the first real (it stores
every evaluation for a task and can report when the selected strategy
actually changed between two of them); `CalibrationLog` makes the
second real as a measurement, not an auto-tuner -- it reports the
observed failure rate per strategy so a human can decide whether the
weights or thresholds need adjusting, rather than silently adjusting
them itself.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple

LOW_THRESHOLD = 0.3
HIGH_THRESHOLD = 0.7

_SIGNAL_FIELDS = ("horizon", "evidence_confidence", "context_utilization", "historical_success")


class Strategy(Enum):
    DEPTH_FIRST = "depth_first"
    BREADTH_FIRST = "breadth_first"
    LLM_ASSISTED_DECISION = "llm_assisted_decision"


@dataclass(frozen=True)
class DifficultySignals:
    """The four normalized (0..1) inputs the source article names."""

    horizon: float
    evidence_confidence: float
    context_utilization: float
    historical_success: float

    def __post_init__(self) -> None:
        for name in _SIGNAL_FIELDS:
            value = getattr(self, name)
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be between 0 and 1, got {value}")


@dataclass(frozen=True)
class Weights:
    """Weights for the four signals. Must sum to 1.0, per the source's
    own stated requirement ("the weights should sum to one")."""

    horizon: float = 0.25
    evidence_confidence: float = 0.35
    context_utilization: float = 0.15
    historical_success: float = 0.25

    def __post_init__(self) -> None:
        total = self.horizon + self.evidence_confidence + self.context_utilization + self.historical_success
        if abs(total - 1.0) > 1e-9:
            raise ValueError(f"weights must sum to 1.0, got {total}")


DEFAULT_WEIGHTS = Weights()


def calculate_tdi(signals: DifficultySignals, weights: Weights = DEFAULT_WEIGHTS) -> float:
    """Reproduces the source's own formula exactly:

    TDI = (w1 * Horizon) + (w2 * (1 - Evidence Confidence))
        + (w3 * Context Utilization) + (w4 * (1 - Historical Success Rate))
    """
    tdi = (
        weights.horizon * signals.horizon
        + weights.evidence_confidence * (1 - signals.evidence_confidence)
        + weights.context_utilization * signals.context_utilization
        + weights.historical_success * (1 - signals.historical_success)
    )
    return round(tdi, 4)


def select_strategy(tdi: float, low: float = LOW_THRESHOLD, high: float = HIGH_THRESHOLD) -> Strategy:
    """Reproduces the source's own selection logic exactly, including its
    boundary behavior: TDI strictly less than `low` is depth_first, TDI
    strictly greater than `high` is breadth_first -- a TDI landing exactly
    on either threshold falls into the ambiguous llm_assisted_decision
    band, not the adjacent category."""
    if not 0.0 <= tdi <= 1.0:
        raise ValueError("TDI must be between 0 and 1.")
    if tdi < low:
        return Strategy.DEPTH_FIRST
    if tdi > high:
        return Strategy.BREADTH_FIRST
    return Strategy.LLM_ASSISTED_DECISION


@dataclass(frozen=True)
class Evaluation:
    task_id: str
    step: int
    signals: DifficultySignals
    tdi: float
    strategy: Strategy


@dataclass
class EvaluationHistory:
    evaluations: List[Evaluation] = field(default_factory=list)

    def latest(self) -> Optional[Evaluation]:
        return self.evaluations[-1] if self.evaluations else None

    def strategy_switches(self) -> List[Tuple[Evaluation, Evaluation]]:
        """Consecutive evaluation pairs where the selected strategy
        actually changed -- the concrete signal the source's own
        engineering-considerations section asks to track ("unnecessary
        fan-outs", "unsuccessful deep explorations")."""
        return [
            (prev, curr)
            for prev, curr in zip(self.evaluations, self.evaluations[1:])
            if prev.strategy != curr.strategy
        ]


class TaskDifficultyTracker:
    """Evaluates and stores TDI history per task, operationalizing the
    source's "difficulty is not static... TDI should be recalculated
    after meaningful execution steps" into something that can actually
    answer "did the strategy change, and when.\""""

    def __init__(self, weights: Weights = DEFAULT_WEIGHTS, low: float = LOW_THRESHOLD, high: float = HIGH_THRESHOLD):
        self._weights = weights
        self._low = low
        self._high = high
        self._by_task: Dict[str, EvaluationHistory] = {}

    def evaluate(self, task_id: str, signals: DifficultySignals) -> Evaluation:
        tdi = calculate_tdi(signals, self._weights)
        strategy = select_strategy(tdi, self._low, self._high)
        history = self._by_task.setdefault(task_id, EvaluationHistory())
        evaluation = Evaluation(
            task_id=task_id,
            step=len(history.evaluations),
            signals=signals,
            tdi=tdi,
            strategy=strategy,
        )
        history.evaluations.append(evaluation)
        return evaluation

    def history_for(self, task_id: str) -> EvaluationHistory:
        return self._by_task.get(task_id, EvaluationHistory())


@dataclass(frozen=True)
class CalibrationRecord:
    task_id: str
    strategy: Strategy
    tdi: float
    succeeded: bool


class CalibrationLog:
    """Records (strategy, tdi, outcome) per completed task so a human can
    detect systematic miscalibration -- the source names "track false
    difficulty estimates... calibrate [weights] using historical task
    outcomes" but gives no mechanism for it. This is a measurement layer,
    not an auto-tuner: it reports the observed failure rate per strategy
    and leaves the decision of whether to adjust weights or thresholds to
    a human, rather than silently reweighting itself."""

    def __init__(self) -> None:
        self._records: List[CalibrationRecord] = []

    def record(self, task_id: str, strategy: Strategy, tdi: float, succeeded: bool) -> None:
        self._records.append(CalibrationRecord(task_id, strategy, tdi, succeeded))

    def false_difficulty_rate(self, strategy: Strategy) -> Optional[float]:
        """Fraction of tasks assigned `strategy` that did NOT succeed.

        Returns None, never 0.0, when no records exist for that strategy
        -- a bare 0.0 would misread as "perfectly calibrated" when
        nothing was ever actually measured."""
        relevant = [r for r in self._records if r.strategy == strategy]
        if not relevant:
            return None
        failed = sum(1 for r in relevant if not r.succeeded)
        return round(failed / len(relevant), 4)

    def records_for(self, strategy: Strategy) -> List[CalibrationRecord]:
        return [r for r in self._records if r.strategy == strategy]
