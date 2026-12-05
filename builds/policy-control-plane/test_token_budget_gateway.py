"""Tests for policy/token_budget_gateway.py -- the Blueprint article's
sensitivity-based model routing plus three-level (request/user-daily/
domain-monthly) token budget enforcement."""
from __future__ import annotations

import unittest
from datetime import datetime, timezone

from policy.token_budget_gateway import (
    BudgetExceeded,
    BudgetLimits,
    ModelTier,
    NoEligibleModelTier,
    Sensitivity,
    TokenBudgetGateway,
    route_and_budget,
    route_model,
)

TIERS = [
    ModelTier(name="fast-cheap", max_sensitivity=Sensitivity.PUBLIC, cost_per_1k_tokens=0.10),
    ModelTier(name="standard", max_sensitivity=Sensitivity.INTERNAL, cost_per_1k_tokens=0.50),
    ModelTier(name="secure-standard", max_sensitivity=Sensitivity.CONFIDENTIAL, cost_per_1k_tokens=1.20),
    # deliberately pricier than secure-standard so "cheapest eligible,
    # not cheapest overall" is a real discriminating test, not a given.
    ModelTier(name="restricted-enclave", max_sensitivity=Sensitivity.RESTRICTED, cost_per_1k_tokens=5.00),
]


class TestRouteModel(unittest.TestCase):
    def test_public_data_routes_to_the_cheapest_tier(self):
        self.assertEqual(route_model(TIERS, Sensitivity.PUBLIC).name, "fast-cheap")

    def test_confidential_data_never_routes_to_a_lower_cleared_tier(self):
        tier = route_model(TIERS, Sensitivity.CONFIDENTIAL)
        self.assertEqual(tier.name, "secure-standard")
        self.assertNotIn(tier.name, {"fast-cheap", "standard"})

    def test_among_eligible_tiers_the_cheapest_wins_not_the_globally_cheapest(self):
        # for INTERNAL data, "standard" (0.50) and the two higher tiers are
        # all eligible, but "fast-cheap" (0.10, PUBLIC-only) is not -- the
        # cheapest ELIGIBLE tier must win, not the cheapest tier overall.
        tier = route_model(TIERS, Sensitivity.INTERNAL)
        self.assertEqual(tier.name, "standard")

    def test_restricted_data_with_no_cleared_tier_raises_rather_than_falls_back(self):
        public_only = [ModelTier(name="fast-cheap", max_sensitivity=Sensitivity.PUBLIC, cost_per_1k_tokens=0.10)]
        with self.assertRaises(NoEligibleModelTier):
            route_model(public_only, Sensitivity.RESTRICTED)

    def test_empty_tier_list_raises(self):
        with self.assertRaises(NoEligibleModelTier):
            route_model([], Sensitivity.PUBLIC)


class TestTokenBudgetGateway(unittest.TestCase):
    def setUp(self):
        self.limits = BudgetLimits(
            per_request_tokens=1000, per_user_daily_tokens=3000, per_domain_monthly_tokens=10000,
        )
        self.gateway = TokenBudgetGateway(self.limits)
        self.now = datetime(2026, 6, 15, 12, 0, 0, tzinfo=timezone.utc)

    def test_a_single_request_within_all_limits_succeeds(self):
        usage = self.gateway.check_and_reserve(
            user="alice", domain="finance", tokens_requested=500, now=self.now,
        )
        self.assertEqual(usage["user_daily_used"], 500)
        self.assertEqual(usage["domain_monthly_used"], 500)

    def test_per_request_cap_is_enforced(self):
        with self.assertRaises(BudgetExceeded) as ctx:
            self.gateway.check_and_reserve(
                user="alice", domain="finance", tokens_requested=1001, now=self.now,
            )
        self.assertEqual(ctx.exception.level, "per_request")

    def test_per_user_daily_cap_is_cumulative_across_calls(self):
        for _ in range(3):
            self.gateway.check_and_reserve(user="alice", domain="finance", tokens_requested=1000, now=self.now)
        # a 4th call of 1000 would push alice to 4000, over the 3000 cap
        with self.assertRaises(BudgetExceeded) as ctx:
            self.gateway.check_and_reserve(user="alice", domain="finance", tokens_requested=1000, now=self.now)
        self.assertEqual(ctx.exception.level, "per_user_daily")

    def test_per_domain_monthly_cap_is_cumulative_across_different_users(self):
        # a monthly domain cap is shared across every user in that domain,
        # not scoped per-user the way the daily cap is
        self.gateway.check_and_reserve(user="alice", domain="finance", tokens_requested=1000, now=self.now)
        self.gateway.check_and_reserve(user="bob", domain="finance", tokens_requested=1000, now=self.now)
        for _ in range(7):
            self.gateway.check_and_reserve(user=f"user-{_}", domain="finance", tokens_requested=1000, now=self.now)
        # domain is now at 9000; one more 1000-token request from anyone pushes to 10000, which is AT the cap
        self.gateway.check_and_reserve(user="carol", domain="finance", tokens_requested=1000, now=self.now)
        with self.assertRaises(BudgetExceeded) as ctx:
            self.gateway.check_and_reserve(user="dave", domain="finance", tokens_requested=1, now=self.now)
        self.assertEqual(ctx.exception.level, "per_domain_monthly")

    def test_a_failed_check_reserves_nothing_at_any_level(self):
        # drain alice's daily budget right up to the edge, one
        # per_request-sized chunk (1000) at a time
        self.gateway.check_and_reserve(user="alice", domain="finance", tokens_requested=1000, now=self.now)
        self.gateway.check_and_reserve(user="alice", domain="finance", tokens_requested=1000, now=self.now)
        self.gateway.check_and_reserve(user="alice", domain="finance", tokens_requested=500, now=self.now)
        domain_used_before = self.gateway._domain_monthly[("finance", "2026-06")]
        with self.assertRaises(BudgetExceeded):
            # this would push alice to 3100, over her 3000 daily cap
            self.gateway.check_and_reserve(user="alice", domain="finance", tokens_requested=600, now=self.now)
        self.assertEqual(self.gateway._user_daily[("alice", "2026-06-15")], 2500)
        self.assertEqual(self.gateway._domain_monthly[("finance", "2026-06")], domain_used_before)

    def test_a_new_day_resets_the_per_user_daily_counter(self):
        self.gateway.check_and_reserve(user="alice", domain="finance", tokens_requested=1000, now=self.now)
        self.gateway.check_and_reserve(user="alice", domain="finance", tokens_requested=1000, now=self.now)
        self.gateway.check_and_reserve(user="alice", domain="finance", tokens_requested=900, now=self.now)
        # a 4th same-day chunk of 900 would push alice to 3800, over her 3000 cap
        with self.assertRaises(BudgetExceeded):
            self.gateway.check_and_reserve(user="alice", domain="finance", tokens_requested=900, now=self.now)
        next_day = datetime(2026, 6, 16, 0, 1, 0, tzinfo=timezone.utc)
        # the same 900-token request fails on day 1 but succeeds once the day rolls over
        usage = self.gateway.check_and_reserve(user="alice", domain="finance", tokens_requested=900, now=next_day)
        self.assertEqual(usage["user_daily_used"], 900)

    def test_a_new_month_resets_the_per_domain_monthly_counter(self):
        for i in range(10):
            self.gateway.check_and_reserve(user=f"u{i}", domain="finance", tokens_requested=1000, now=self.now)
        # the domain is now exactly at its 10000 cap for June; one more
        # token of anyone's pushes it over
        with self.assertRaises(BudgetExceeded):
            self.gateway.check_and_reserve(user="zed", domain="finance", tokens_requested=1, now=self.now)
        next_month = datetime(2026, 7, 1, 0, 1, 0, tzinfo=timezone.utc)
        # July starts fresh -- the same 1000-token request now succeeds
        usage = self.gateway.check_and_reserve(user="zed", domain="finance", tokens_requested=1000, now=next_month)
        self.assertEqual(usage["domain_monthly_used"], 1000)


class TestRouteAndBudget(unittest.TestCase):
    def test_combined_call_routes_and_reserves_together(self):
        gateway = TokenBudgetGateway(BudgetLimits(1000, 3000, 10000))
        now = datetime(2026, 6, 15, tzinfo=timezone.utc)
        result = route_and_budget(
            gateway, TIERS, sensitivity=Sensitivity.CONFIDENTIAL,
            user="alice", domain="finance", tokens_requested=500, now=now,
        )
        self.assertEqual(result.model_tier.name, "secure-standard")
        self.assertEqual(result.user_daily_used, 500)
        self.assertEqual(result.domain_monthly_used, 500)

    def test_routing_failure_happens_before_any_budget_is_touched(self):
        gateway = TokenBudgetGateway(BudgetLimits(1000, 3000, 10000))
        now = datetime(2026, 6, 15, tzinfo=timezone.utc)
        public_only = [TIERS[0]]
        with self.assertRaises(NoEligibleModelTier):
            route_and_budget(
                gateway, public_only, sensitivity=Sensitivity.RESTRICTED,
                user="alice", domain="finance", tokens_requested=500, now=now,
            )
        # nothing was reserved -- the routing refusal happened first
        self.assertEqual(gateway._user_daily.get(("alice", "2026-06-15"), 0), 0)
        self.assertEqual(gateway._domain_monthly.get(("finance", "2026-06"), 0), 0)


if __name__ == "__main__":
    unittest.main()
