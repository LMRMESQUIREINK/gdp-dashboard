---
type: Module
title: judge/primitives.py
description: ChoiceQuestion/NoulQuestion/ScoreQuestion -- the three Jev primitives, each declaring its own answer space up front, copied in unmodified from /builds/jev-pattern-router/.
generated: { by: process:claude-code-session, at: 2026-11-28T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-11-28T00:00:00Z }
status: stable
stale_after: 2027-02-28T00:00:00Z
---
# judge/primitives.py

A static, point-in-time snapshot of `/builds/jev-pattern-router/
judge/primitives.py` (this project's standing cross-build-copy
convention -- not live-synced).

## Consumers

- [assessor-tfidf.md](./assessor-tfidf.md) -- imports `ChoiceQuestion`/
  `NoulQuestion` directly to build `TfidfAssessor`'s two real questions.
- [judge-judge.md](./judge-judge.md) -- `TrainedJudge.ask()` imports
  `ChoiceQuestion`/`NoulQuestion`/`ScoreQuestion` from this file to
  `isinstance()`-check which answer shape to build.
- [judge-init.md](./judge-init.md) -- re-exports `ChoiceQuestion`/
  `NoulQuestion`/`ScoreQuestion` from this file.
