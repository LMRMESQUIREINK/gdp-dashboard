---
type: Module
title: policy/payload_optimizer.py
description: optimize_payload_for_allow -- Evaluator-optimizer against the real PolicyEvaluator; finds a payload that clears to ALLOW with no human approval needed, or honestly reports exhaustion. Also an opt-in compressing mode for a long negotiation.
generated: { by: process:claude-code-session, at: 2026-12-23T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-23T00:00:00Z }
status: stable
stale_after: 2027-03-23T00:00:00Z
---
# policy/payload_optimizer.py

Only the generator side (`propose_fn`) is a scripted stand-in -- the
evaluator side is the real, unmocked `PolicyEvaluator`, since policy
evaluation is already deterministic, model-free production code with
nothing to stand in for. `optimize_payload_for_allow_with_compression`
additionally imports `compressing_evaluator_optimizer.py` and
`compaction_loss_check.py` (plain code text, not a markdown link --
this file is their CONSUMER, so the real edge runs the other way and
is already declared in each of their own `## Consumers` sections; a
link here would manufacture a backward phantom edge, the same bug
class `policy-init.md`'s own negated-reference text guards against).

## Consumers

None in this repo yet -- a machine-confirmed leaf.
