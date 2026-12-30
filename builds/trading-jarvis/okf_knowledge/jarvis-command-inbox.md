---
type: Module
title: jarvis_command_inbox.py
description: admitted_run_tool/new_conversation_inbox — wires command_inbox.py's idempotent admission in front of jarvis_orchestrator.py's own `_run_tool()` if/elif dispatch, scoped to one ask_jarvis() conversation at a time.
generated: { by: process:claude-code-session, at: 2026-12-24T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-24T00:00:00Z }
status: stable
stale_after: 2027-03-24T00:00:00Z
---
# jarvis_command_inbox.py

A fresh `CommandInbox` is constructed per `ask_jarvis()` call
(`new_conversation_inbox()`) -- never shared globally across separate
conversations, so two different users legitimately asking about the
same symbol are never treated as duplicates of each other. The real
tool result is always nested under a `"cached"` key rather than merged
directly into the top-level ack, closing a real field-collision risk
found by reading `jarvis_memory.remember_preference()` before writing
any admission code: that tool's own return dict already carries a
`"status"` key, which CommandInbox's own duplicate-ack convention would
otherwise silently overwrite on every retry.

## Consumers

- [jarvis-orchestrator.md](./jarvis-orchestrator.md) -- `ask_jarvis()`
  constructs one conversation-scoped inbox and routes every
  `_run_tool()` call through `admitted_run_tool()` instead of calling
  it directly.
