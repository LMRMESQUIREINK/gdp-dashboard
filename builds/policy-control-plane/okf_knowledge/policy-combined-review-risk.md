---
type: Module
title: policy/combined_review_risk.py
description: CombinedRiskVerdict / assess_combined_risk -- composes same_session_risk (test softening + implementation change) with IndependenceVerdict (was the review genuinely independent) into one severity verdict. Copied unmodified from /builds/test-integrity-guard/.
generated: { by: process:claude-code-session, at: 2026-12-18T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-18T00:00:00Z }
status: stable
stale_after: 2027-03-18T00:00:00Z
---
# policy/combined_review_risk.py

Copied unmodified (except import paths) from
`/builds/test-integrity-guard/combined_review_risk.py`. Imports
`same_session_risk` from `test_integrity_guard.py` and
`IndependenceVerdict` from `independent_verification_check.py`.

## Consumers

- [policy-review-gate.md](./policy-review-gate.md) -- imports
  `CombinedRiskVerdict`/`assess_combined_risk` to decide whether a code
  change is refused before it ever reaches `write_tiers.py`'s flow.
