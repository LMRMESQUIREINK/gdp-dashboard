---
type: Module
title: policy/test_integrity_guard.py
description: compare_test_files / same_session_risk -- detects a test file getting weaker between two versions (assertion softening), copied unmodified from /builds/test-integrity-guard/.
generated: { by: process:claude-code-session, at: 2026-12-18T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-18T00:00:00Z }
status: stable
stale_after: 2027-03-18T00:00:00Z
---
# policy/test_integrity_guard.py

Copied unmodified from `/builds/test-integrity-guard/test_integrity_guard.py`
(same cross-build-reuse convention as `prop_firm_*.py` elsewhere in this
project). Has no internal `policy.*` imports of its own -- it's a leaf
within this package, standing alone on `ast`/`re`/`dataclasses`/`enum`.

## Consumers

- [policy-combined-review-risk.md](./policy-combined-review-risk.md) --
  imports `same_session_risk()` directly.
- [policy-review-gate.md](./policy-review-gate.md) -- imports
  `compare_test_files()` to assess whether a code change's own tests
  got weaker between versions.
