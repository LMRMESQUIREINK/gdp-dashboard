"""The model-routing gateway with sensitivity-based routing and
three-level token budgets -- from "A Blueprint for Production Agentic
AI Systems in the Enterprise" (Natarajan Selvaraj), the second of this
round's three next-moves on `policy/execution_ledger.py`'s own round
(see Addendum 5/6 in /notes/okf-rag-agentic-bundle-analysis.md). Checked
/builds/ first: nothing in this project enforces a multi-level LLM
token budget or routes a model call by data sensitivity -- a genuinely
new mechanism, distinct from `policy/write_tiers.py`'s write-risk
tiers (which govern COMMITTING a write, not which model is allowed to
SEE a piece of data) and from `ai-system-design-toolkit`'s
`provider_breaker.py` (which protects against a flaky downstream
provider, not against routing sensitive data to the wrong one).

Two independent decisions, made together because the article treats
them as one gateway call, but kept as two separate functions
internally so either can be tested (and reasoned about) on its own:

1. `route_model()` -- which model tier is even ALLOWED to see data of
   this sensitivity. Fails toward the SAFER direction: if nothing
   cleared for this sensitivity exists, this raises rather than
   silently falling back to the cheapest available tier regardless of
   what it's cleared to see. Among eligible tiers, the cheapest wins --
   cost optimization only ever happens inside the set of tiers that are
   already allowed to see the data, never instead of that check.

2. `TokenBudgetGateway.check_and_reserve()` -- whether there's token
   budget left, at three levels: a single request's own cap, a user's
   cumulative daily cap, and a domain's cumulative monthly cap. All
   three are checked before any counter is mutated, so a request that
   fails one level never partially reserves another.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class Sensitivity(str, Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


# Ordinal ordering so "cleared for at least this sensitivity" is a plain
# integer comparison, never a fragile string/enum-identity check.
_SENSITIVITY_ORDER = {
    Sensitivity.PUBLIC: 0,
    Sensitivity.INTERNAL: 1,
    Sensitivity.CONFIDENTIAL: 2,
    Sensitivity.RESTRICTED: 3,
}


@dataclass(frozen=True)
class ModelTier:
    name: str
    max_sensitivity: Sensitivity  # the highest sensitivity this tier is cleared to see
    cost_per_1k_tokens: float


class NoEligibleModelTier(ValueError):
    def __init__(self, sensitivity: Sensitivity) -> None:
        super().__init__(
            f"no model tier is cleared to see {sensitivity.value} data -- "
            f"refusing to fall back to an uncleared tier"
        )
        self.sensitivity = sensitivity


def route_model(tiers: list[ModelTier], sensitivity: Sensitivity) -> ModelTier:
    """Among the tiers cleared for AT LEAST this sensitivity, returns the
    cheapest. Raises NoEligibleModelTier rather than returning the
    globally cheapest tier when none of the eligible ones qualify --
    the one place this function refuses to optimize for cost over
    correctness."""
    eligible = [t for t in tiers if _SENSITIVITY_ORDER[t.max_sensitivity] >= _SENSITIVITY_ORDER[sensitivity]]
    if not eligible:
        raise NoEligibleModelTier(sensitivity)
    return min(eligible, key=lambda t: t.cost_per_1k_tokens)


@dataclass
class BudgetLimits:
    per_request_tokens: int
    per_user_daily_tokens: int
    per_domain_monthly_tokens: int


class BudgetExceeded(ValueError):
    def __init__(self, level: str, would_be_used: int, limit: int) -> None:
        super().__init__(
            f"{level} budget exceeded: {would_be_used} tokens would exceed the "
            f"limit of {limit}"
        )
        self.level = level
        self.would_be_used = would_be_used
        self.limit = limit


class TokenBudgetGateway:
    """In-memory on purpose, same convention as `write_tiers.WriteStager`
    for a short-lived, per-process record -- a real deployment would
    back the daily/monthly counters with something durable, same as
    that module's own stated scope. Every check happens BEFORE any
    counter is mutated: a request that fails any one of the three
    levels reserves nothing at any level, confirmed directly by a test
    rather than assumed from the code's shape."""

    def __init__(self, limits: BudgetLimits) -> None:
        self.limits = limits
        self._user_daily: dict[tuple[str, str], int] = {}
        self._domain_monthly: dict[tuple[str, str], int] = {}

    def check_and_reserve(self, *, user: str, domain: str, tokens_requested: int,
                           now: Optional[datetime] = None) -> dict:
        now = now or datetime.now(timezone.utc)
        day_key = (user, now.date().isoformat())
        month_key = (domain, f"{now.year:04d}-{now.month:02d}")

        if tokens_requested > self.limits.per_request_tokens:
            raise BudgetExceeded("per_request", tokens_requested, self.limits.per_request_tokens)

        user_used = self._user_daily.get(day_key, 0)
        would_be_user = user_used + tokens_requested
        if would_be_user > self.limits.per_user_daily_tokens:
            raise BudgetExceeded("per_user_daily", would_be_user, self.limits.per_user_daily_tokens)

        domain_used = self._domain_monthly.get(month_key, 0)
        would_be_domain = domain_used + tokens_requested
        if would_be_domain > self.limits.per_domain_monthly_tokens:
            raise BudgetExceeded("per_domain_monthly", would_be_domain, self.limits.per_domain_monthly_tokens)

        self._user_daily[day_key] = would_be_user
        self._domain_monthly[month_key] = would_be_domain
        return {"user_daily_used": would_be_user, "domain_monthly_used": would_be_domain}


@dataclass
class RouteResult:
    model_tier: ModelTier
    user_daily_used: int
    domain_monthly_used: int


def route_and_budget(gateway: TokenBudgetGateway, tiers: list[ModelTier], *,
                      sensitivity: Sensitivity, user: str, domain: str,
                      tokens_requested: int, now: Optional[datetime] = None) -> RouteResult:
    """The combined gateway call the article actually describes:
    sensitivity-based routing decided FIRST (a call that shouldn't go
    out at all is refused before any budget is ever touched), then the
    three-level budget check/reservation."""
    tier = route_model(tiers, sensitivity)
    usage = gateway.check_and_reserve(user=user, domain=domain, tokens_requested=tokens_requested, now=now)
    return RouteResult(model_tier=tier, **usage)
