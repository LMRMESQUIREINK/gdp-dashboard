---
type: Module
title: admission_backgroundable_tool.py
description: register_admitted_backgroundable_tool/admit_and_run — wires command_inbox.py's idempotent admission in front of background_tool_wrapper.py's own job ids, so a RETRIED tool call reuses an already-admitted job's job_id instead of re-running the underlying function.
generated: { by: process:claude-code-session, at: 2026-12-24T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-24T00:00:00Z }
status: stable
stale_after: 2027-03-24T00:00:00Z
---
# admission_backgroundable_tool.py

The identity used is the call's own content (`request_identity(
DISPATCH_CLIENT_ID, fn.__name__, kwargs)`), since `toolkit.loop.
run_agent()` passes `registry.call(block.name, **block.input)` with no
separate stable request id of its own -- the model's `tool_use.id`
never reaches the registry layer. Deliberately scoped to one process's
own lifetime, matching `background_tool_wrapper.py`'s own stated
scope limit: admission dedup is in-memory, not restart-surviving.

## Consumers

None found by grep among this build's own shipped modules -- it's a
top-level tool-registration entry point, called directly by
`test_admission_backgroundable_tool.py`, the same role
`background-tool-wrapper.md` plays for its own unwrapped sibling
(deliberately not a markdown link, for the same reason noted there: a
test file isn't a real consumer edge).
