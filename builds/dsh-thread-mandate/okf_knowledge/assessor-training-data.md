---
type: Module
title: assessor_training_data.py
description: TRAIN/TEST -- labeled examples for TfidfAssessor, in this build's own two-scope demo domain, matching jev-pattern-router's own TRAIN/TEST split discipline.
generated: { by: process:claude-code-session, at: 2026-11-28T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-11-28T00:00:00Z }
status: stable
stale_after: 2027-02-28T00:00:00Z
---
# assessor_training_data.py

TRAIN is what `TfidfAssessor`'s `TrainedJudge` fits on. TEST is held
out and never shown to the classifier during training -- used only by
`test_assessor_tfidf.py`'s held-out accuracy check, where a real,
honestly-reported generalization-gap finding (4/5, not forced to 5/5)
lives.

## Consumers

None found by grep -- no other non-test `.py` file in this build
imports `assessor_training_data.py` yet. `test_assessor_tfidf.py`
exercises it directly (same convention as every other module's own
test file in this project, not modeled as a consumer).
