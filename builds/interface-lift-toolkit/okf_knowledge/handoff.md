---
type: Module
title: handoff.py
description: BlockingHandoff/JobStore/resume_at_boot — block-then-background tool-call handoff with idempotent async notice delivery. Copied in unmodified from /builds/blocking-background-handoff.
generated: { by: process:claude-code-session, at: 2026-12-24T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-24T00:00:00Z }
status: stable
stale_after: 2027-03-24T00:00:00Z
---
# handoff.py

Reimplements the real block-then-background mechanism in
anomalyco/opencode's `codemode/job.ts` (see
/notes/opencode-codemode-handoff-analysis.md). Imports `server_handoff`
(real import — `start()` can refuse during a restart window).

## Consumers

- `background_tool_wrapper.py` — the generic tool wrapper that lets a
  legitimately slow `effect="local"` tool background instead of
  blocking this toolkit's own dispatch loop.
- [admission-backgroundable-tool.md](./admission-backgroundable-tool.md)
  -- blocks on, and reuses, an already-started job's `BlockingHandoff`
  state for a retried duplicate call.
