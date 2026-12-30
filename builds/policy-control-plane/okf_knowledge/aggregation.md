---
type: Module
title: aggregation.py
description: majority_vote / plurality_vote / weighted_vote / run_sections / combine_sections -- the generalized Parallelization primitives (sectioning + voting) from Anthropic's "Building Effective Agents."
generated: { by: process:claude-code-session, at: 2026-12-23T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-23T00:00:00Z }
status: stable
stale_after: 2027-03-23T00:00:00Z
---
# aggregation.py

Copied in unmodified from `/builds/parallel-aggregation-primitives/`,
same cross-build convention as `prop_firm_*.py` elsewhere in this
project. Every vote function fails toward an explicit "no consensus" on
a tie rather than guessing, matching this build's own default-deny
discipline (`policy/evaluator.py`'s "no applicable policy -> DENY").

## Consumers

- [orchestrator.md](./orchestrator.md) -- `run_sections`/
  `combine_sections` are the dispatch+combine mechanics underneath
  Orchestrator-workers' own dynamic breakdown.
