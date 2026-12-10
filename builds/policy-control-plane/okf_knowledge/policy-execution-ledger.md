---
type: Module
title: policy/execution_ledger.py
description: ActionStatus / ExecutionLedger / AmbiguousOutcome -- the Blueprint's staged/confirmed/committed/failed/unknown per-action ledger, reconciliation, and batch compensation.
generated: { by: process:claude-code-session, at: 2026-12-04T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-04T00:00:00Z }
status: stable
stale_after: 2027-03-04T00:00:00Z
---
# policy/execution_ledger.py

`execute()` distinguishes a plain exception (a known, clean failure --
`fn` itself confirms the write never happened) from `AmbiguousOutcome`
(a timeout/dropped-connection -- the write's fate is genuinely unknown
and must go through `reconcile()`, never silently retried). This is a
real, machine-confirmed leaf: no other module in this repo imports it
yet -- it exists to wrap the real tool call inside `write_tiers.py`'s
`commit_write()` in a real deployment, but that wiring hasn't been
built, so the dependency runs the other direction (this module reuses
`approval_store.canonical_hash()`, it has no consumers of its own).

## Consumers

- [policy-write-tiers.md](./policy-write-tiers.md) -- `commit_write()`
  optionally routes the real call through `ExecutionLedger.execute()`,
  catching `AmbiguousOutcome` directly.
