---
type: Module
title: policy/audit_orchestrator.py
description: audit_policy_domain -- dynamically breaks a policy-compliance audit into one subtask per distinct (agent, tool, operation) selector actually registered, via the real PolicyEvaluator.
generated: { by: process:claude-code-session, at: 2026-12-23T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-23T00:00:00Z }
status: stable
stale_after: 2027-03-23T00:00:00Z
---
# policy/audit_orchestrator.py

The subtask count is genuinely dynamic -- it grows or shrinks with
however many distinct operations exist in the policy list at call time,
never hardcoded. Flags any operation with no REQUIRES_APPROVAL/DENY
policy anywhere as a real compliance gap, not just a reporting line.

## Consumers

None in this repo yet -- a machine-confirmed leaf, same honest
reporting convention as `policy/clarification.py`'s own entry.
