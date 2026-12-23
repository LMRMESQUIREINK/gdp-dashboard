---
type: Module
title: evaluator_optimizer.py
description: Evaluation / run_evaluator_optimizer -- Evaluator-optimizer, a live generate-evaluate-regenerate loop with the critique text actually threaded back into the next attempt.
generated: { by: process:claude-code-session, at: 2026-12-23T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-23T00:00:00Z }
status: stable
stale_after: 2027-03-23T00:00:00Z
---
# evaluator_optimizer.py

Copied in unmodified from `/builds/orchestrator-evaluator-primitives/`.
Deliberately a different shape from `policy/test_integrity_guard.py`'s
`same_session_risk()` (an after-the-fact judgment on an existing diff) --
this module actively drives a live loop, with `Evaluation.feedback`
required even on acceptance.

## Consumers

- [policy-payload-optimizer.md](./policy-payload-optimizer.md) -- the
  one real wiring of this mechanism in this build: repeatedly proposes a
  tool-call payload until the real `PolicyEvaluator` clears it to ALLOW.
- [compressing-evaluator-optimizer.md](./compressing-evaluator-optimizer.md)
  -- reuses `Evaluation` directly for its own compressing variant.
