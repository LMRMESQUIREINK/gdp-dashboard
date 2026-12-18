---
type: Module
title: policy/independent_verification_check.py
description: EvidenceItem / VerificationRecord / check_independent_verification -- classifies whether a Reviewer's evidence genuinely differs from an Implementer's, or merely restates it. Copied unmodified from /builds/test-integrity-guard/.
generated: { by: process:claude-code-session, at: 2026-12-18T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-18T00:00:00Z }
status: stable
stale_after: 2027-03-18T00:00:00Z
---
# policy/independent_verification_check.py

Copied unmodified from
`/builds/test-integrity-guard/independent_verification_check.py`. Has
no internal `policy.*` imports of its own -- a leaf within this
package, standing alone on `dataclasses`/`enum`/`typing`.

## Consumers

- [policy-combined-review-risk.md](./policy-combined-review-risk.md) --
  imports `IndependenceVerdict` to fold into a combined risk verdict.
- [policy-evidence-collector.md](./policy-evidence-collector.md) --
  imports `EvidenceItem`/`EvidenceKind` to build evidence items from
  real command transcripts.
- [policy-review-gate.md](./policy-review-gate.md) -- imports
  `IndependenceVerdict`/`VerificationRecord`/
  `check_independent_verification` directly to assess a code change's
  review.
