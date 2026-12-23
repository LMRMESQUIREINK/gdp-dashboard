---
type: Module
title: compressing_evaluator_optimizer.py
description: run_compressing_evaluator_optimizer -- Evaluator-optimizer with failure-triggered context compression, from "The $800k AI Skill Stanford Just Open-Sourced And Why Your Agents Still Crash."
generated: { by: process:claude-code-session, at: 2026-12-23T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-23T00:00:00Z }
status: stable
stale_after: 2027-03-23T00:00:00Z
---
# compressing_evaluator_optimizer.py

Copied in unmodified from `/builds/orchestrator-evaluator-primitives/`.
Unlike the plain `evaluator_optimizer.py` (which only ever threads the
single most recent feedback string forward and so never actually
accumulates unbounded context), this module genuinely accumulates the
raw rejection history between compressions, so a long negotiation has
something real for the compression step to fix.

## Consumers

- [policy-payload-optimizer.md](./policy-payload-optimizer.md) -- the
  opt-in compressing mode (`optimize_payload_for_allow_with_compression`),
  for a long negotiation against the real `PolicyEvaluator` that would
  otherwise grow unbounded the same way.
