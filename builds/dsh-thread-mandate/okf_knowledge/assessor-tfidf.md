---
type: Module
title: assessor_tfidf.py
description: TfidfAssessor -- a real, working Assessor backed by judge/'s TF-IDF + logistic-regression TrainedJudge, in place of a live Jev/LLM call this sandbox cannot make.
generated: { by: process:claude-code-session, at: 2026-11-28T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-11-28T00:00:00Z }
status: stable
stale_after: 2027-02-28T00:00:00Z
---
# assessor_tfidf.py

Combines two of `judge/primitives.py`'s real question types the exact
way `/builds/jev-pattern-router/router_demo.py` already combines them
(a Choice classification layered with a Noul check): `category` (which
known scope, or `"decline"`) and `stop` (is this a halt/withdrawal
request). A real, demo-scoped `Assessor`, not a scripted stand-in.

## Consumers

None found by grep -- no other non-test `.py` file in this build
imports `assessor_tfidf.py` yet. `test_assessor_tfidf.py` exercises it
directly, both through the real `run_gate_eval()` end-to-end path and
through a direct call against the module's own declined-scope honesty
check (same convention as every other module's own test file in this
project, not modeled as a consumer).
