---
type: Module
title: policy/evidence_collector.py
description: classify_command / collect_evidence_from_commands -- turns a real shell-command transcript into EvidenceItem objects (a safety-biased default of CLAIM for anything unrecognized). Copied unmodified from /builds/test-integrity-guard/.
generated: { by: process:claude-code-session, at: 2026-12-18T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-18T00:00:00Z }
status: stable
stale_after: 2027-03-18T00:00:00Z
---
# policy/evidence_collector.py

Copied unmodified (except import paths, adjusted to this package's
`policy.` namespace) from
`/builds/test-integrity-guard/evidence_collector.py`. Imports
`EvidenceItem`/`EvidenceKind` from `independent_verification_check.py`.

## Consumers

- [policy-review-gate.md](./policy-review-gate.md) -- imports
  `collect_evidence_from_commands()` to build both parties' evidence
  from the implementer's and reviewer's real command transcripts.
