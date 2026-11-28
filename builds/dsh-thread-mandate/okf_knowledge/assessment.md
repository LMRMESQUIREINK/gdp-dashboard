---
type: Module
title: assessment.py
description: AssessmentRequest/AssessmentResult/Assessor -- the typed contract for the model-ASSESSMENT layer of Eval, closing the gate-only build's IGNORE conflation.
generated: { by: process:claude-code-session, at: 2026-11-28T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-11-28T00:00:00Z }
status: stable
stale_after: 2027-02-28T00:00:00Z
---
# assessment.py

Only the assessment layer can ever grant the real repo's `inferred`
Strength -- a gate rule only ever grants `explicit`. `Assessor` is any
callable matching `Callable[[AssessmentRequest], AssessmentResult]`; no
live-model implementation lives here, only the typed contract itself.

## Consumers

- [eval-gate.md](./eval-gate.md) -- `run_gate_eval()` imports `Strength`
  directly and locally imports `AssessmentRequest` to build the
  assessment hand-off.
- [assessor-tfidf.md](./assessor-tfidf.md) -- `TfidfAssessor` is a real,
  working `Assessor` implementing this exact contract.
