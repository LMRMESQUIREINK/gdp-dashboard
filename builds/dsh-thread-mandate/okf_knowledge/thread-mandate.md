---
type: Module
title: thread_mandate.py
description: Thread/Ticket/Mandate/Subscription fan-out with zero admission check -- the Policy/Mandate split keeping "who sees what" separate from "who may act."
generated: { by: process:claude-code-session, at: 2026-11-28T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-11-28T00:00:00Z }
status: stable
stale_after: 2027-02-28T00:00:00Z
---
# thread_mandate.py

The real repo's own domain model (`deepseek-ai/dsh-superagent-
prototype`'s `docs/001-domain.md`): a Trigger fans out to every
Subscribed Ticket with no check of who sent it; authorization (Mandate)
is a separate concept Eval alone can grant. This is the one module
every other file in this build ultimately depends on.

## Consumers

- [eval-gate.md](./eval-gate.md) -- the gate layer's `run_gate_eval()`
  takes a `Trigger`/`EvalBatch`/`Policy` straight from this module and
  produces a real `Decision`.
- [assessment.md](./assessment.md) -- `AssessmentRequest`/
  `AssessmentResult` are built on this module's `Decision`, `EvalBatch`,
  `Policy`.
- [assessor-tfidf.md](./assessor-tfidf.md) -- imports `Decision`
  directly, to build the same `AssessmentResult` values a real
  assessor returns.
