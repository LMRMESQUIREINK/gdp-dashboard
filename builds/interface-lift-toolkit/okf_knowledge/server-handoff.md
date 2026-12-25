---
type: Module
title: server_handoff.py
description: ServerHandoff — a TTL-bounded restart signal. A brand-new call started while it's active is refused outright (never persisted), with the opposite advice of an already-running call that backgrounds.
generated: { by: process:claude-code-session, at: 2026-12-24T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-24T00:00:00Z }
status: stable
stale_after: 2027-03-24T00:00:00Z
---
# server_handoff.py

Ported directly from the real `codemode/handoff-signal.ts` (see
/notes/opencode-codemode-handoff-analysis.md). No imports from this
toolkit's own modules — stdlib-only (`time`, `typing`).

## Consumers

- `handoff.py` — `BlockingHandoff.start()`/`resume_at_boot()`'s
  optional `handoff_signal` parameter.
