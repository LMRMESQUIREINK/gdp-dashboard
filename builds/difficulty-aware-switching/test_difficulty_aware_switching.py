import unittest

from difficulty_aware_switching import (
    CalibrationLog,
    DifficultySignals,
    Strategy,
    TaskDifficultyTracker,
    Weights,
    calculate_tdi,
    select_strategy,
)


class TestDifficultySignalsValidation(unittest.TestCase):
    def test_valid_signals_construct(self):
        DifficultySignals(horizon=0.5, evidence_confidence=0.5, context_utilization=0.5, historical_success=0.5)

    def test_horizon_out_of_range_rejected(self):
        with self.assertRaises(ValueError):
            DifficultySignals(horizon=1.5, evidence_confidence=0.5, context_utilization=0.5, historical_success=0.5)

    def test_evidence_confidence_negative_rejected(self):
        with self.assertRaises(ValueError):
            DifficultySignals(horizon=0.5, evidence_confidence=-0.1, context_utilization=0.5, historical_success=0.5)

    def test_context_utilization_out_of_range_rejected(self):
        with self.assertRaises(ValueError):
            DifficultySignals(horizon=0.5, evidence_confidence=0.5, context_utilization=2.0, historical_success=0.5)

    def test_historical_success_out_of_range_rejected(self):
        with self.assertRaises(ValueError):
            DifficultySignals(horizon=0.5, evidence_confidence=0.5, context_utilization=0.5, historical_success=-0.01)


class TestWeightsValidation(unittest.TestCase):
    def test_default_weights_sum_to_one(self):
        w = Weights()
        self.assertAlmostEqual(w.horizon + w.evidence_confidence + w.context_utilization + w.historical_success, 1.0)

    def test_weights_summing_over_one_rejected(self):
        with self.assertRaises(ValueError):
            Weights(horizon=0.5, evidence_confidence=0.5, context_utilization=0.5, historical_success=0.5)

    def test_weights_summing_under_one_rejected(self):
        with self.assertRaises(ValueError):
            Weights(horizon=0.1, evidence_confidence=0.1, context_utilization=0.1, historical_success=0.1)


class TestCalculateTdi(unittest.TestCase):
    def test_high_difficulty_signals_reproduce_hand_computed_value(self):
        signals = DifficultySignals(
            horizon=0.9, evidence_confidence=0.1, context_utilization=0.8, historical_success=0.2
        )
        # 0.25*0.9 + 0.35*0.9 + 0.15*0.8 + 0.25*0.8 = 0.225+0.315+0.12+0.2 = 0.86
        self.assertEqual(calculate_tdi(signals), 0.86)

    def test_low_difficulty_signals_reproduce_hand_computed_value(self):
        signals = DifficultySignals(
            horizon=0.1, evidence_confidence=0.9, context_utilization=0.1, historical_success=0.9
        )
        # 0.25*0.1 + 0.35*0.1 + 0.15*0.1 + 0.25*0.1 = 0.025+0.035+0.015+0.025 = 0.1
        self.assertEqual(calculate_tdi(signals), 0.1)

    def test_custom_weights_change_the_result(self):
        signals = DifficultySignals(
            horizon=1.0, evidence_confidence=0.0, context_utilization=0.0, historical_success=1.0
        )
        custom = Weights(horizon=1.0, evidence_confidence=0.0, context_utilization=0.0, historical_success=0.0)
        self.assertEqual(calculate_tdi(signals, custom), 1.0)


class TestSelectStrategy(unittest.TestCase):
    def test_below_low_threshold_is_depth_first(self):
        self.assertEqual(select_strategy(0.2999), Strategy.DEPTH_FIRST)

    def test_above_high_threshold_is_breadth_first(self):
        self.assertEqual(select_strategy(0.7001), Strategy.BREADTH_FIRST)

    def test_exactly_on_low_threshold_is_ambiguous_band_not_depth_first(self):
        self.assertEqual(select_strategy(0.3), Strategy.LLM_ASSISTED_DECISION)

    def test_exactly_on_high_threshold_is_ambiguous_band_not_breadth_first(self):
        self.assertEqual(select_strategy(0.7), Strategy.LLM_ASSISTED_DECISION)

    def test_middle_of_ambiguous_band(self):
        self.assertEqual(select_strategy(0.5), Strategy.LLM_ASSISTED_DECISION)

    def test_tdi_out_of_range_rejected(self):
        with self.assertRaises(ValueError):
            select_strategy(1.5)
        with self.assertRaises(ValueError):
            select_strategy(-0.1)

    def test_custom_thresholds_respected(self):
        self.assertEqual(select_strategy(0.4, low=0.5, high=0.5), Strategy.DEPTH_FIRST)
        self.assertEqual(select_strategy(0.6, low=0.5, high=0.5), Strategy.BREADTH_FIRST)


class TestTaskDifficultyTracker(unittest.TestCase):
    def test_evaluate_stores_history_in_order_with_correct_steps(self):
        tracker = TaskDifficultyTracker()
        s = DifficultySignals(horizon=0.5, evidence_confidence=0.5, context_utilization=0.5, historical_success=0.5)
        first = tracker.evaluate("task-1", s)
        second = tracker.evaluate("task-1", s)
        self.assertEqual(first.step, 0)
        self.assertEqual(second.step, 1)
        history = tracker.history_for("task-1")
        self.assertEqual(len(history.evaluations), 2)
        self.assertIs(history.latest(), second)

    def test_separate_tasks_have_separate_histories(self):
        tracker = TaskDifficultyTracker()
        s = DifficultySignals(horizon=0.5, evidence_confidence=0.5, context_utilization=0.5, historical_success=0.5)
        tracker.evaluate("task-a", s)
        tracker.evaluate("task-a", s)
        tracker.evaluate("task-b", s)
        self.assertEqual(len(tracker.history_for("task-a").evaluations), 2)
        self.assertEqual(len(tracker.history_for("task-b").evaluations), 1)

    def test_unknown_task_returns_empty_history_not_an_error(self):
        tracker = TaskDifficultyTracker()
        history = tracker.history_for("never-evaluated")
        self.assertEqual(history.evaluations, [])
        self.assertIsNone(history.latest())

    def test_reevaluation_after_a_discovery_detects_a_strategy_switch(self):
        """Reproduces the source's own scenario: 'A task that initially
        appears difficult may become straightforward after an important
        discovery... TDI should be recalculated after meaningful execution
        steps.' A low initial evidence_confidence pushes TDI into
        breadth_first; a later re-evaluation after a simulated discovery
        (evidence_confidence rises) should land in depth_first."""
        tracker = TaskDifficultyTracker()
        before_discovery = DifficultySignals(
            horizon=0.6, evidence_confidence=0.1, context_utilization=0.5, historical_success=0.3
        )
        after_discovery = DifficultySignals(
            horizon=0.1, evidence_confidence=0.95, context_utilization=0.1, historical_success=0.8
        )

        first = tracker.evaluate("research-task", before_discovery)
        second = tracker.evaluate("research-task", after_discovery)

        self.assertEqual(first.strategy, Strategy.BREADTH_FIRST)
        self.assertEqual(second.strategy, Strategy.DEPTH_FIRST)

        history = tracker.history_for("research-task")
        switches = history.strategy_switches()
        self.assertEqual(len(switches), 1)
        self.assertEqual(switches[0], (first, second))

    def test_no_switch_detected_when_strategy_stays_the_same(self):
        tracker = TaskDifficultyTracker()
        s = DifficultySignals(horizon=0.1, evidence_confidence=0.9, context_utilization=0.1, historical_success=0.9)
        tracker.evaluate("steady-task", s)
        tracker.evaluate("steady-task", s)
        self.assertEqual(tracker.history_for("steady-task").strategy_switches(), [])


class TestCalibrationLog(unittest.TestCase):
    def test_no_records_returns_none_not_zero(self):
        log = CalibrationLog()
        self.assertIsNone(log.false_difficulty_rate(Strategy.DEPTH_FIRST))

    def test_false_difficulty_rate_computed_correctly_for_depth_first(self):
        log = CalibrationLog()
        for i in range(8):
            log.record(f"ok-{i}", Strategy.DEPTH_FIRST, tdi=0.1, succeeded=True)
        for i in range(2):
            log.record(f"bad-{i}", Strategy.DEPTH_FIRST, tdi=0.1, succeeded=False)
        self.assertEqual(log.false_difficulty_rate(Strategy.DEPTH_FIRST), 0.2)

    def test_false_difficulty_rate_computed_correctly_for_breadth_first(self):
        log = CalibrationLog()
        for i in range(5):
            log.record(f"escalated-{i}", Strategy.BREADTH_FIRST, tdi=0.9, succeeded=False)
        self.assertEqual(log.false_difficulty_rate(Strategy.BREADTH_FIRST), 1.0)

    def test_strategies_are_tracked_independently(self):
        log = CalibrationLog()
        log.record("t1", Strategy.DEPTH_FIRST, tdi=0.1, succeeded=True)
        log.record("t2", Strategy.BREADTH_FIRST, tdi=0.9, succeeded=False)
        self.assertEqual(log.false_difficulty_rate(Strategy.DEPTH_FIRST), 0.0)
        self.assertEqual(log.false_difficulty_rate(Strategy.BREADTH_FIRST), 1.0)
        self.assertIsNone(log.false_difficulty_rate(Strategy.LLM_ASSISTED_DECISION))

    def test_records_for_returns_only_matching_strategy(self):
        log = CalibrationLog()
        log.record("t1", Strategy.DEPTH_FIRST, tdi=0.1, succeeded=True)
        log.record("t2", Strategy.BREADTH_FIRST, tdi=0.9, succeeded=False)
        depth_records = log.records_for(Strategy.DEPTH_FIRST)
        self.assertEqual(len(depth_records), 1)
        self.assertEqual(depth_records[0].task_id, "t1")


if __name__ == "__main__":
    unittest.main()
