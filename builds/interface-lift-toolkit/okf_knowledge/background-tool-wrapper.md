---
type: Module
title: background_tool_wrapper.py
description: register_backgroundable_tool/call_with_background_handoff — wraps any ToolRegistry tool so a call running longer than a timeout backgrounds (via handoff.py) instead of blocking run_agent()'s whole dispatch loop.
generated: { by: process:claude-code-session, at: 2026-12-24T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-24T00:00:00Z }
status: stable
stale_after: 2027-03-24T00:00:00Z
---
# background_tool_wrapper.py

Honest, stated scope limit (see the module's own docstring): backs a
job with an in-process thread, not a detached subprocess — correctly
implements block-then-background-then-notify within one process's own
lifetime, but does NOT survive a crash of the process running it the
way blocking-background-handoff's own crash tests prove for a real
detached subprocess.

## Consumers

- [admission-backgroundable-tool.md](./admission-backgroundable-tool.md)
  -- reuses `start_in_thread()` directly rather than duplicating it,
  for the brand-new-call path only (a retried duplicate skips it
  entirely).

Otherwise none found by grep among this build's own shipped modules —
it's also exercised directly by `test_background_tool_wrapper.py`, the
same top-level-registration role `tools_demo.md`/
`binary-metadata-tools.md` already document for their own entry points
(deliberately not a markdown link, for the same reason noted in those
files: a test file isn't a real consumer edge).
