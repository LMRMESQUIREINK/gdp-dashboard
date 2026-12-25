---
type: Module
title: eval_gate.py
description: run_gate_eval() -- the deterministic GATE layer of Eval, producing a real Decision from an EvalBatch, with an optional hand-off to a model-assessment layer when no gate rule matches.
generated: { by: process:claude-code-session, at: 2026-11-28T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-11-28T00:00:00Z }
status: stable
stale_after: 2027-02-28T00:00:00Z
---
# eval_gate.py

Real repo: "Gate -- The deterministic first layer of Eval: who may
originate work, and with what strength." Only a gate rule can ever
grant `EXPLICIT` Strength; a gate miss hands off to the typed
assessment-layer interface ([assessment.md](./assessment.md)) rather
than concluding `IGNORE` on the gate layer's silence alone.

## Consumers

None found by grep -- no other non-test `.py` file in this build
imports `eval_gate.py` yet. `test_eval_gate.py`/`test_assessment.py`/
`test_assessor_tfidf.py` all exercise it directly (same convention as
every other module's own test file in every bundle in this project,
not modeled as a consumer). `/builds/interface-lift-toolkit/
thread_gate_tool.py` also imports a copy of this file, but it's a
separate, unmodified cross-build snapshot in that build's own
repository root, per this project's standing "copy in unmodified,
don't live-sync" convention -- not a real import edge inside THIS
build's own source tree, so it's not listed here. See that build's
own `okf_knowledge/` bundle for its copy's local consumer edges.
