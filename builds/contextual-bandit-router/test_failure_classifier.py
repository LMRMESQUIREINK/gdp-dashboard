"""Tests for failure_classifier.py.

Each test in TestBaseTable reproduces one literal row of the real
docs/en/architecture/01-routing-and-bandit-scoring.md section 9 table
exactly, transcribed in the module's own docstring. The asterisk/
provider-moment-attribution tests reproduce the table's own footnote
rules, including the precise distinction between the two different
exemption sets (see failure_classifier.py's module docstring).
"""

import datetime
import unittest

from failure_classifier import (
    COUNTS_FOR_MODEL_BENCHING,
    ESCALATION_LADDER_SECONDS,
    EmptyCompletionTracker,
    ErrorKind,
    ModelBenchTracker,
    SkipScope,
    classify,
    daily_exhausted_cooldown_until,
    escalation_ladder_cooldown,
)

UTC = datetime.timezone.utc


class TestBaseTable(unittest.TestCase):
    def test_invalid_key(self):
        c = classify(ErrorKind.INVALID_KEY)
        self.assertEqual(c.skip_scope, SkipScope.KEY)
        self.assertEqual(c.cooldown_seconds, 5 * 60)
        self.assertEqual(c.model_penalty, 0)
        self.assertFalse(c.counts_for_limit_learning)

    def test_payment_required(self):
        c = classify(ErrorKind.PAYMENT_REQUIRED)
        self.assertEqual(c.skip_scope, SkipScope.KEY)
        self.assertEqual(c.cooldown_seconds, 24 * 60 * 60)
        self.assertEqual(c.model_penalty, 0)
        self.assertFalse(c.counts_for_limit_learning)

    def test_account_suspended(self):
        c = classify(ErrorKind.ACCOUNT_SUSPENDED)
        self.assertEqual(c.skip_scope, SkipScope.KEY_ALL_MODELS_ON_PLATFORM_AND_PLATFORM)
        self.assertEqual(c.cooldown_seconds, 24 * 60 * 60)
        self.assertEqual(c.model_penalty, 0)
        self.assertFalse(c.counts_for_limit_learning)

    def test_model_forbidden_with_no_other_key(self):
        c = classify(ErrorKind.MODEL_FORBIDDEN, other_usable_keys_remain=False)
        self.assertEqual(c.skip_scope, SkipScope.MODEL)
        self.assertEqual(c.cooldown_seconds, 24 * 60 * 60)
        self.assertEqual(c.model_penalty, 1)
        self.assertFalse(c.counts_for_limit_learning)

    def test_daily_exhausted_with_no_other_key(self):
        c = classify(ErrorKind.DAILY_EXHAUSTED, other_usable_keys_remain=False)
        self.assertEqual(c.skip_scope, SkipScope.MODEL_AND_KEY)
        self.assertEqual(c.model_penalty, 3)
        self.assertTrue(c.counts_for_limit_learning)

    def test_rate_limited_transient_with_no_other_key(self):
        c = classify(ErrorKind.RATE_LIMITED_TRANSIENT, other_usable_keys_remain=False)
        self.assertEqual(c.skip_scope, SkipScope.KEY)
        self.assertEqual(c.cooldown_seconds, ESCALATION_LADDER_SECONDS[0])
        self.assertEqual(c.model_penalty, 3)
        self.assertTrue(c.counts_for_limit_learning)

    def test_server_error_with_no_other_key(self):
        c = classify(ErrorKind.SERVER_ERROR, other_usable_keys_remain=False)
        self.assertEqual(c.skip_scope, SkipScope.PLATFORM)
        self.assertEqual(c.cooldown_seconds, ESCALATION_LADDER_SECONDS[0])
        self.assertEqual(c.model_penalty, 1)
        self.assertFalse(c.counts_for_limit_learning)

    def test_empty_completion_is_exempt_by_default(self):
        c = classify(ErrorKind.EMPTY_COMPLETION)
        self.assertEqual(c.skip_scope, SkipScope.KEY)
        self.assertEqual(c.cooldown_policy, "exempt")
        self.assertEqual(c.model_penalty, 0)
        self.assertFalse(c.counts_for_limit_learning)

    def test_context_too_large(self):
        c = classify(ErrorKind.CONTEXT_TOO_LARGE)
        self.assertEqual(c.skip_scope, SkipScope.MODEL)
        self.assertIsNone(c.cooldown_seconds)
        self.assertEqual(c.model_penalty, 0)
        self.assertTrue(c.counts_for_limit_learning)

    def test_response_format_ignored(self):
        c = classify(ErrorKind.RESPONSE_FORMAT_IGNORED)
        self.assertEqual(c.skip_scope, SkipScope.MODEL)
        self.assertIsNone(c.cooldown_seconds)
        self.assertEqual(c.model_penalty, 0)
        self.assertFalse(c.counts_for_limit_learning)


class TestAsteriskSuppression(unittest.TestCase):
    # "* Only when no other usable key of the model remains."
    def test_model_forbidden_penalty_suppressed_when_other_key_remains(self):
        c = classify(ErrorKind.MODEL_FORBIDDEN, other_usable_keys_remain=True)
        self.assertEqual(c.model_penalty, 0)

    def test_daily_exhausted_penalty_suppressed_when_other_key_remains(self):
        c = classify(ErrorKind.DAILY_EXHAUSTED, other_usable_keys_remain=True)
        self.assertEqual(c.model_penalty, 0)

    def test_rate_limited_transient_penalty_suppressed_when_other_key_remains(self):
        c = classify(ErrorKind.RATE_LIMITED_TRANSIENT, other_usable_keys_remain=True)
        self.assertEqual(c.model_penalty, 0)

    def test_server_error_penalty_suppressed_when_other_key_remains(self):
        c = classify(ErrorKind.SERVER_ERROR, other_usable_keys_remain=True)
        self.assertEqual(c.model_penalty, 0)

    def test_non_asterisk_kinds_unaffected_by_other_key_flag(self):
        # invalid_key/payment_required/account_suspended carry no penalty
        # at all, so the flag has nothing to suppress -- still 0 either way.
        for kind in (ErrorKind.INVALID_KEY, ErrorKind.PAYMENT_REQUIRED, ErrorKind.ACCOUNT_SUSPENDED):
            self.assertEqual(classify(kind, other_usable_keys_remain=True).model_penalty, 0)
            self.assertEqual(classify(kind, other_usable_keys_remain=False).model_penalty, 0)


class TestProviderMomentAttributionExemption(unittest.TestCase):
    # "With provider-moment attribution on, 429 / 5xx / timeout /
    # transport failures get no model penalty." -- a DIFFERENT set from
    # the asterisk set: it excludes 403 model forbidden.
    def test_daily_exhausted_exempted(self):
        c = classify(ErrorKind.DAILY_EXHAUSTED, other_usable_keys_remain=False, provider_moment_attribution=True)
        self.assertEqual(c.model_penalty, 0)

    def test_rate_limited_transient_exempted(self):
        c = classify(ErrorKind.RATE_LIMITED_TRANSIENT, other_usable_keys_remain=False, provider_moment_attribution=True)
        self.assertEqual(c.model_penalty, 0)

    def test_server_error_exempted(self):
        c = classify(ErrorKind.SERVER_ERROR, other_usable_keys_remain=False, provider_moment_attribution=True)
        self.assertEqual(c.model_penalty, 0)

    def test_model_forbidden_is_NOT_exempted_by_provider_moment_attribution(self):
        # The precise distinction this round's analysis flagged: the
        # footnote names "429 / 5xx / timeout / transport" only, never
        # 403 model forbidden, so this must still carry its penalty.
        c = classify(ErrorKind.MODEL_FORBIDDEN, other_usable_keys_remain=False, provider_moment_attribution=True)
        self.assertEqual(c.model_penalty, 1)


class TestEscalationLadder(unittest.TestCase):
    def test_first_attempt_is_first_rung(self):
        self.assertEqual(escalation_ladder_cooldown(0), ESCALATION_LADDER_SECONDS[0])

    def test_later_attempts_climb_the_ladder(self):
        self.assertEqual(escalation_ladder_cooldown(1), ESCALATION_LADDER_SECONDS[1])
        self.assertEqual(escalation_ladder_cooldown(2), ESCALATION_LADDER_SECONDS[2])

    def test_clamps_at_the_top_rung(self):
        self.assertEqual(escalation_ladder_cooldown(999), ESCALATION_LADDER_SECONDS[-1])

    def test_negative_attempt_index_rejected(self):
        with self.assertRaises(ValueError):
            escalation_ladder_cooldown(-1)


class TestDailyExhaustedCooldown(unittest.TestCase):
    def test_requires_timezone_aware_now(self):
        with self.assertRaises(ValueError):
            daily_exhausted_cooldown_until(datetime.datetime(2026, 1, 1))

    def test_retry_after_used_when_given_non_gemini(self):
        now = datetime.datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
        until = daily_exhausted_cooldown_until(now, retry_after_seconds=60)
        self.assertEqual(until, now + datetime.timedelta(seconds=60))

    def test_falls_back_to_next_utc_midnight_when_no_retry_after(self):
        now = datetime.datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
        until = daily_exhausted_cooldown_until(now)
        self.assertEqual(until, datetime.datetime(2026, 1, 2, 0, 0, tzinfo=UTC))

    def test_gemini_never_shorter_than_next_pacific_midnight(self):
        # A tiny retry_after that would expire well before Pacific
        # midnight must not shorten the real floor.
        now = datetime.datetime(2026, 7, 1, 10, 0, tzinfo=UTC)  # PDT (UTC-7)
        until = daily_exhausted_cooldown_until(now, retry_after_seconds=5, gemini_pacific_midnight=True)
        # Next Pacific midnight on 2026-07-01 is 2026-07-02T00:00-07:00 = 07:00 UTC on 07-02.
        self.assertEqual(until, datetime.datetime(2026, 7, 2, 7, 0, tzinfo=UTC))

    def test_gemini_retry_after_can_still_extend_past_pacific_midnight(self):
        now = datetime.datetime(2026, 7, 1, 10, 0, tzinfo=UTC)
        until = daily_exhausted_cooldown_until(now, retry_after_seconds=200000, gemini_pacific_midnight=True)
        self.assertEqual(until, now + datetime.timedelta(seconds=200000))

    def test_gemini_with_no_retry_after_still_uses_pacific_midnight(self):
        now = datetime.datetime(2026, 12, 1, 10, 0, tzinfo=UTC)  # PST (UTC-8)
        until = daily_exhausted_cooldown_until(now, gemini_pacific_midnight=True)
        self.assertEqual(until, datetime.datetime(2026, 12, 2, 8, 0, tzinfo=UTC))


class TestEmptyCompletionTracker(unittest.TestCase):
    def test_exempt_for_first_two_consecutive(self):
        t = EmptyCompletionTracker()
        self.assertFalse(t.record("m1", "k1", True))
        self.assertFalse(t.record("m1", "k1", True))

    def test_exemption_lifts_on_third_consecutive(self):
        t = EmptyCompletionTracker()
        t.record("m1", "k1", True)
        t.record("m1", "k1", True)
        self.assertTrue(t.record("m1", "k1", True))

    def test_non_empty_response_resets_the_streak(self):
        t = EmptyCompletionTracker()
        t.record("m1", "k1", True)
        t.record("m1", "k1", True)
        t.record("m1", "k1", False)  # resets
        self.assertFalse(t.record("m1", "k1", True))

    def test_streaks_are_independent_per_model_and_key(self):
        t = EmptyCompletionTracker()
        t.record("m1", "k1", True)
        t.record("m1", "k1", True)
        self.assertFalse(t.record("m2", "k1", True))  # different model
        self.assertFalse(t.record("m1", "k2", True))  # different key


class TestModelBenchTracker(unittest.TestCase):
    def test_not_benched_before_threshold(self):
        tracker = ModelBenchTracker()
        now = datetime.datetime(2026, 1, 1, tzinfo=UTC)
        tracker.record_failure("m1", "k1", ErrorKind.SERVER_ERROR, now)
        tracker.record_failure("m1", "k2", ErrorKind.SERVER_ERROR, now)
        self.assertFalse(tracker.is_benched("m1", now))

    def test_benched_on_third_qualifying_failure_within_window(self):
        tracker = ModelBenchTracker()
        now = datetime.datetime(2026, 1, 1, tzinfo=UTC)
        tracker.record_failure("m1", "k1", ErrorKind.SERVER_ERROR, now)
        tracker.record_failure("m1", "k2", ErrorKind.RATE_LIMITED_TRANSIENT, now + datetime.timedelta(minutes=5))
        tracker.record_failure("m1", "k3", ErrorKind.DAILY_EXHAUSTED, now + datetime.timedelta(minutes=10))
        self.assertTrue(tracker.is_benched("m1", now + datetime.timedelta(minutes=10)))

    def test_bench_expires_after_ten_minutes(self):
        tracker = ModelBenchTracker()
        now = datetime.datetime(2026, 1, 1, tzinfo=UTC)
        for i in range(3):
            tracker.record_failure("m1", "k1", ErrorKind.SERVER_ERROR, now + datetime.timedelta(seconds=i))
        bench_start = now + datetime.timedelta(seconds=2)
        self.assertTrue(tracker.is_benched("m1", bench_start + datetime.timedelta(minutes=9)))
        self.assertFalse(tracker.is_benched("m1", bench_start + datetime.timedelta(minutes=10, seconds=1)))

    def test_old_failures_outside_15min_window_dont_count(self):
        tracker = ModelBenchTracker()
        now = datetime.datetime(2026, 1, 1, tzinfo=UTC)
        tracker.record_failure("m1", "k1", ErrorKind.SERVER_ERROR, now)
        tracker.record_failure("m1", "k2", ErrorKind.SERVER_ERROR, now + datetime.timedelta(minutes=16))
        tracker.record_failure("m1", "k3", ErrorKind.SERVER_ERROR, now + datetime.timedelta(minutes=17))
        self.assertFalse(tracker.is_benched("m1", now + datetime.timedelta(minutes=17)))

    def test_key_and_account_scoped_failures_never_count(self):
        tracker = ModelBenchTracker()
        now = datetime.datetime(2026, 1, 1, tzinfo=UTC)
        for kind in (ErrorKind.INVALID_KEY, ErrorKind.PAYMENT_REQUIRED, ErrorKind.ACCOUNT_SUSPENDED):
            self.assertNotIn(kind, COUNTS_FOR_MODEL_BENCHING)
        for i, kind in enumerate((ErrorKind.INVALID_KEY, ErrorKind.PAYMENT_REQUIRED, ErrorKind.ACCOUNT_SUSPENDED)):
            tracker.record_failure("m1", f"k{i}", kind, now + datetime.timedelta(seconds=i))
        self.assertFalse(tracker.is_benched("m1", now))

    def test_benching_is_per_model_not_global(self):
        tracker = ModelBenchTracker()
        now = datetime.datetime(2026, 1, 1, tzinfo=UTC)
        for i in range(3):
            tracker.record_failure("m1", "k1", ErrorKind.SERVER_ERROR, now + datetime.timedelta(seconds=i))
        self.assertFalse(tracker.is_benched("m2", now))

    def test_single_probe_allowed_once_per_bench_cycle(self):
        tracker = ModelBenchTracker()
        now = datetime.datetime(2026, 1, 1, tzinfo=UTC)
        for i in range(3):
            tracker.record_failure("m1", "k1", ErrorKind.SERVER_ERROR, now + datetime.timedelta(seconds=i))
        self.assertTrue(tracker.try_probe("m1", now))
        self.assertFalse(tracker.try_probe("m1", now))  # already consumed this cycle

    def test_probe_not_offered_when_not_benched(self):
        tracker = ModelBenchTracker()
        now = datetime.datetime(2026, 1, 1, tzinfo=UTC)
        self.assertFalse(tracker.try_probe("m1", now))

    def test_a_fresh_bench_cycle_grants_a_new_probe(self):
        tracker = ModelBenchTracker()
        t0 = datetime.datetime(2026, 1, 1, tzinfo=UTC)
        for i in range(3):
            tracker.record_failure("m1", "k1", ErrorKind.SERVER_ERROR, t0 + datetime.timedelta(seconds=i))
        tracker.try_probe("m1", t0)
        after_expiry = t0 + datetime.timedelta(minutes=11)
        self.assertFalse(tracker.is_benched("m1", after_expiry))
        for i in range(3):
            tracker.record_failure("m1", "k1", ErrorKind.SERVER_ERROR, after_expiry + datetime.timedelta(seconds=i))
        self.assertTrue(tracker.try_probe("m1", after_expiry))


if __name__ == "__main__":
    unittest.main()
