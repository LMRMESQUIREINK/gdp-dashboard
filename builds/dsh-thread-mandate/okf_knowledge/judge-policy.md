---
type: Module
title: judge/policy.py
description: route() -- the policy layer over TrainedJudge's answers, copied in unmodified from /builds/jev-pattern-router/; its routing targets are that build's own trading-jarvis tool categories, not used by this build.
generated: { by: process:claude-code-session, at: 2026-11-28T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-11-28T00:00:00Z }
status: stable
stale_after: 2027-02-28T00:00:00Z
---
# judge/policy.py

A static, point-in-time snapshot of `/builds/jev-pattern-router/
judge/policy.py`. Deliberately **not** imported by `assessor_tfidf.py`
-- its `route()` function routes to `/builds/trading-jarvis/`'s own
tool categories (`signal_pipeline`/`prop_firm`/`swamp_decompose`),
which don't apply to this build's domain; `assessor_tfidf.py` writes
its own, different ACCEPT/STOP/IGNORE mapping directly against
`assessment.AssessmentResult` instead of reusing this function.

## Consumers

- [judge-init.md](./judge-init.md) -- re-exports `route` from this
  file. Real import, but `route` itself is never called by anything
  else in this build (see above) -- a genuinely unused, dead
  re-export, stated honestly rather than silently left ambiguous.
