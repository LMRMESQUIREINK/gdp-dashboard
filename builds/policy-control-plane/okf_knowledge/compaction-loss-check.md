---
type: Module
title: compaction_loss_check.py
description: check_compaction_preserves_failure_reasons -- flags a compacted summary that drops a failed attempt's own stated reason, from "You don't need long context" (NVIDIA arXiv 2611.05306).
generated: { by: process:claude-code-session, at: 2026-12-23T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-23T00:00:00Z }
status: stable
stale_after: 2027-03-23T00:00:00Z
---
# compaction_loss_check.py

Copied in unmodified from `/builds/orchestrator-evaluator-primitives/`
(itself copied from `/builds/managed-session-log/`, same cross-build
convention as `prop_firm_*.py` elsewhere in this project). A Required-
presence lexical check: does every failed attempt's own stated reason
still have most of its significant words present somewhere in a
compacted summary that's about to replace the raw history.

## Consumers

- [compressing-evaluator-optimizer.md](./compressing-evaluator-optimizer.md)
  -- verifies every compression against this check before trusting it,
  raising rather than silently wiping the history on a lossy summary.
- [policy-payload-optimizer.md](./policy-payload-optimizer.md) -- imports
  `FailedAttempt` directly for `compress_fn`'s own type hint.
