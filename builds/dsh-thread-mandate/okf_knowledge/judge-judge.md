---
type: Module
title: judge/judge.py
description: TrainedJudge -- a TF-IDF + logistic-regression classifier reproducing Jev's restricted-softmax CONTRACT (probabilities over only the declared answer space), copied in unmodified from /builds/jev-pattern-router/.
generated: { by: process:claude-code-session, at: 2026-11-28T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-11-28T00:00:00Z }
status: stable
stale_after: 2027-02-28T00:00:00Z
---
# judge/judge.py

A static, point-in-time snapshot of `/builds/jev-pattern-router/
judge/judge.py` (this project's standing cross-build-copy convention --
not live-synced; a later edit to the original does not retroactively
propagate here). No semantic understanding beyond its labeled training
examples -- a genuinely different, much simpler mechanism than Jev's
actual transformer, stated plainly in the module's own docstring.

## Consumers

- [assessor-tfidf.md](./assessor-tfidf.md) -- imports `TrainedJudge`
  directly to back `TfidfAssessor`.
- [judge-init.md](./judge-init.md) -- re-exports `ChoiceAnswer`/
  `NoulAnswer`/`ScoreAnswer`/`TrainedJudge` from this file.
