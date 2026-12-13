"""Tests for decision_routing.py.

Reproduces each of the real doc's four named "when in doubt, Balanced"
triggers individually, plus the excerpting lengths, the strategy-preset
weight table, the pinned-request skip, and the 30-minute cache TTL --
each against a fake, injectable clock for determinism (same convention
as provider_breaker.py's deterministic backoff tests elsewhere in this
project).
"""

import unittest

from decision_routing import (
    DECIDABLE_PRESETS,
    STRATEGY_PRESETS,
    DecisionOutcome,
    DecisionResult,
    DecisionRouter,
    DecisionUnavailable,
    excerpt_for_decision,
)


class FakeClock:
    def __init__(self, start: float = 0.0):
        self.t = start

    def __call__(self) -> float:
        return self.t

    def advance(self, seconds: float) -> None:
        self.t += seconds


class ScriptedDecider:
    """Replays a fixed sequence of results/exceptions, one per call."""

    def __init__(self, script):
        self._script = list(script)
        self.calls = 0

    def decide(self, judged_text: str) -> DecisionResult:
        self.calls += 1
        item = self._script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class ElapsedTimeDecider:
    """A decider whose own `decide()` call advances the shared fake
    clock by a fixed amount, to simulate "the decision takes longer
    than 1.5s" deterministically."""

    def __init__(self, clock: FakeClock, elapsed_seconds: float, result: DecisionResult):
        self._clock = clock
        self._elapsed = elapsed_seconds
        self._result = result
        self.calls = 0

    def decide(self, judged_text: str) -> DecisionResult:
        self.calls += 1
        self._clock.advance(self._elapsed)
        return self._result


class TestExcerptForDecision(unittest.TestCase):
    def test_system_prompt_clipped_to_400_chars(self):
        text = excerpt_for_decision("S" * 1000, "U" * 10)
        system_part = text.split("\x1e")[0]
        self.assertEqual(len(system_part), 400)

    def test_user_message_clipped_to_1600_chars(self):
        text = excerpt_for_decision("S" * 10, "U" * 3000)
        user_part = text.split("\x1e")[1]
        self.assertEqual(len(user_part), 1600)

    def test_short_inputs_are_not_padded(self):
        text = excerpt_for_decision("hi", "there")
        self.assertEqual(text, "hi\x1ethere")


class TestStrategyPresets(unittest.TestCase):
    def test_exact_weights_from_the_real_table(self):
        self.assertEqual((0.50, 0.25, 0.25), _w(STRATEGY_PRESETS["balanced"]))
        self.assertEqual((0.35, 0.10, 0.55), _w(STRATEGY_PRESETS["smartest"]))
        self.assertEqual((0.35, 0.55, 0.10), _w(STRATEGY_PRESETS["fastest"]))
        self.assertEqual((0.70, 0.15, 0.15), _w(STRATEGY_PRESETS["reliable"]))

    def test_every_preset_sums_to_one(self):
        for name, w in STRATEGY_PRESETS.items():
            self.assertAlmostEqual(w.reliability + w.speed + w.intelligence, 1.0, msg=name)

    def test_decidable_presets_matches_the_table_keys(self):
        self.assertEqual(DECIDABLE_PRESETS, frozenset(STRATEGY_PRESETS.keys()))


def _w(weights):
    return (weights.reliability, weights.speed, weights.intelligence)


class TestDecided(unittest.TestCase):
    def test_high_confidence_choice_is_used_directly(self):
        decider = ScriptedDecider([DecisionResult("smartest", 0.92)])
        router = DecisionRouter(decider, clock=FakeClock())
        outcome = router.route("sys", "msg")
        self.assertEqual(outcome, DecisionOutcome("smartest", "decided"))


class TestLowConfidenceFallback(unittest.TestCase):
    def test_below_min_probability_falls_to_balanced(self):
        decider = ScriptedDecider([DecisionResult("smartest", 0.42)])
        router = DecisionRouter(decider, clock=FakeClock())
        outcome = router.route("sys", "msg")
        self.assertEqual(outcome, DecisionOutcome("balanced", "low_confidence"))

    def test_exactly_at_the_threshold_is_NOT_low_confidence(self):
        # the doc's rule is "below the minimum confidence" -- equal to
        # the floor should still count as decided.
        decider = ScriptedDecider([DecisionResult("fastest", 0.5)])
        router = DecisionRouter(decider, clock=FakeClock(), min_probability=0.5)
        outcome = router.route("sys", "msg")
        self.assertEqual(outcome, DecisionOutcome("fastest", "decided"))


class TestTimeoutFallback(unittest.TestCase):
    def test_slow_decision_falls_to_balanced(self):
        clock = FakeClock()
        decider = ElapsedTimeDecider(clock, elapsed_seconds=2.0, result=DecisionResult("smartest", 0.9))
        router = DecisionRouter(decider, clock=clock, timeout_seconds=1.5)
        outcome = router.route("sys", "msg")
        self.assertEqual(outcome, DecisionOutcome("balanced", "timeout"))

    def test_just_under_the_budget_is_not_a_timeout(self):
        clock = FakeClock()
        decider = ElapsedTimeDecider(clock, elapsed_seconds=1.0, result=DecisionResult("reliable", 0.9))
        router = DecisionRouter(decider, clock=clock, timeout_seconds=1.5)
        outcome = router.route("sys", "msg")
        self.assertEqual(outcome, DecisionOutcome("reliable", "decided"))


class TestNoUsableKeyFallback(unittest.TestCase):
    def test_decision_unavailable_falls_to_balanced(self):
        decider = ScriptedDecider([DecisionUnavailable()])
        router = DecisionRouter(decider, clock=FakeClock())
        outcome = router.route("sys", "msg")
        self.assertEqual(outcome, DecisionOutcome("balanced", "unavailable"))


class TestCallFailsFallback(unittest.TestCase):
    def test_unexpected_exception_falls_to_balanced_not_raised(self):
        decider = ScriptedDecider([RuntimeError("boom")])
        router = DecisionRouter(decider, clock=FakeClock())
        outcome = router.route("sys", "msg")  # must not raise
        self.assertEqual(outcome, DecisionOutcome("balanced", "error"))

    def test_an_unrecognized_choice_also_falls_to_balanced(self):
        decider = ScriptedDecider([DecisionResult("made_up_preset", 0.99)])
        router = DecisionRouter(decider, clock=FakeClock())
        outcome = router.route("sys", "msg")
        self.assertEqual(outcome, DecisionOutcome("balanced", "error"))


class TestPinnedSkip(unittest.TestCase):
    def test_pinned_request_never_calls_the_decider(self):
        decider = ScriptedDecider([])
        router = DecisionRouter(decider, clock=FakeClock())
        outcome = router.route("sys", "msg", already_pinned=True)
        self.assertEqual(outcome, DecisionOutcome(None, "pinned_skip"))
        self.assertEqual(decider.calls, 0)


class TestCacheTtl(unittest.TestCase):
    def test_second_call_on_same_text_hits_cache_not_the_decider(self):
        decider = ScriptedDecider([DecisionResult("smartest", 0.9)])
        clock = FakeClock()
        router = DecisionRouter(decider, clock=clock, cache_ttl_seconds=1800)
        router.route("sys", "msg")
        outcome = router.route("sys", "msg")
        self.assertEqual(outcome, DecisionOutcome("smartest", "cached"))
        self.assertEqual(decider.calls, 1)

    def test_cache_expires_after_the_real_30_minute_ttl(self):
        decider = ScriptedDecider([DecisionResult("smartest", 0.9), DecisionResult("fastest", 0.9)])
        clock = FakeClock()
        router = DecisionRouter(decider, clock=clock, cache_ttl_seconds=1800)
        router.route("sys", "msg")
        clock.advance(1800.1)
        outcome = router.route("sys", "msg")
        self.assertEqual(outcome, DecisionOutcome("fastest", "decided"))
        self.assertEqual(decider.calls, 2)

    def test_different_judged_text_never_shares_a_cache_entry(self):
        decider = ScriptedDecider([DecisionResult("smartest", 0.9), DecisionResult("fastest", 0.9)])
        router = DecisionRouter(decider, clock=FakeClock())
        router.route("sys", "first message")
        outcome = router.route("sys", "a totally different message")
        self.assertEqual(outcome, DecisionOutcome("fastest", "decided"))
        self.assertEqual(decider.calls, 2)

    def test_balanced_fallback_result_is_also_cached(self):
        decider = ScriptedDecider([DecisionResult("smartest", 0.1)])  # low confidence -> balanced
        router = DecisionRouter(decider, clock=FakeClock())
        router.route("sys", "msg")
        outcome = router.route("sys", "msg")
        self.assertEqual(outcome, DecisionOutcome("balanced", "cached"))
        self.assertEqual(decider.calls, 1)


if __name__ == "__main__":
    unittest.main()
