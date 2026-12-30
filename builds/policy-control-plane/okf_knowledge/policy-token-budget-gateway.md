---
type: Module
title: policy/token_budget_gateway.py
description: Sensitivity / route_model / TokenBudgetGateway / route_and_budget -- the Blueprint's sensitivity-based model routing plus per-request/per-user-daily/per-domain-monthly token budgets.
generated: { by: process:claude-code-session, at: 2026-12-04T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-04T00:00:00Z }
status: stable
stale_after: 2027-03-04T00:00:00Z
---
# policy/token_budget_gateway.py

`route_model()` fails toward the SAFER direction: among model tiers
cleared for at least the data's sensitivity, it picks the cheapest --
but if nothing is cleared at all, it raises `NoEligibleModelTier`
rather than falling back to the globally cheapest tier regardless of
clearance. `TokenBudgetGateway.check_and_reserve()` checks all three
budget levels (request/user-daily/domain-monthly) before mutating any
counter, so a failed check reserves nothing at any level -- a real,
machine-confirmed leaf: no other module in this repo imports it yet,
and it imports nothing of its own beyond the stdlib.

## Consumers

None in this repo yet.
