---
type: Module
title: policy/review_gate.py
description: CodeChangeReview / assess_code_change_review / guard_code_change_write -- the real wiring of the test-integrity/independent-review mechanism into this build's write-tier governance flow, refusing a code change before it reaches write_tiers.guard_write() at all when its combined review risk is UNMITIGATED_HIGH_RISK.
generated: { by: process:claude-code-session, at: 2026-12-18T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-18T00:00:00Z }
status: stable
stale_after: 2027-03-18T00:00:00Z
---
# policy/review_gate.py

A real, machine-confirmed sink within this package -- grepped directly,
no other module here imports it (only `test_review_gate.py`, a test
file, not modeled as a concept per this bundle's own convention). It
imports from four modules: `combined_review_risk.py`,
`evidence_collector.py`, `independent_verification_check.py`,
`test_integrity_guard.py`, plus `TierRule`/`WriteStager`/`guard_write`
from this package's own pre-existing `write_tiers.py`.

## Consumers

(none yet -- a leaf sink, consumed only by its own test file)
