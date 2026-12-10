---
type: Module
title: judge/__init__.py
description: Re-exports judge/judge.py, judge/primitives.py, judge/policy.py's public names as the judge package's own top-level surface. Copied in unmodified from /builds/jev-pattern-router/.
generated: { by: process:claude-code-session, at: 2026-11-28T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-11-28T00:00:00Z }
status: stable
stale_after: 2027-02-28T00:00:00Z
---
# judge/__init__.py

A static, point-in-time snapshot of `/builds/jev-pattern-router/
judge/__init__.py`.

## Consumers

None found by grep -- nothing in this build does a bare `import judge`
or `from judge import ...`; `assessor_tfidf.py` imports directly from
`judge.judge`/`judge.primitives` instead, bypassing this file's own
re-exports entirely. A genuine, machine-confirmed leaf with zero real
consumers in this repo -- the same "re-exports everything, imported by
nothing" finding `/builds/interface-lift-toolkit/`'s own
`toolkit/__init__.py` concept already documents, now found a second
time in a different build's package.
