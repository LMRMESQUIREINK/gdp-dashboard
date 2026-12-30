---
type: Module
title: orchestrator.py
description: Subtask / orchestrate -- Orchestrator-workers, reusing aggregation.py's sectioning for dispatch/combine, adding only dynamic task breakdown.
generated: { by: process:claude-code-session, at: 2026-12-23T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-23T00:00:00Z }
status: stable
stale_after: 2027-03-23T00:00:00Z
---
# orchestrator.py

Copied in unmodified from `/builds/orchestrator-evaluator-primitives/`.
`orchestrate()` raises `EmptyBreakdownError` rather than silently
synthesizing a result from zero subtasks.

## Consumers

- [policy-audit-orchestrator.md](./policy-audit-orchestrator.md) -- the
  one real wiring of this mechanism in this build: dynamically breaks
  "audit this policy domain" into one subtask per distinct (agent, tool,
  operation) selector actually present in the policy set.
