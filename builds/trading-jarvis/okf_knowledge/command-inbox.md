---
type: Module
title: command_inbox.py
description: CommandInbox/request_identity — idempotent command-admission inbox (three-tier in-flight/live/settled facts, a two-level FIFO gate, a durable fallback chain). Copied in unmodified from /builds/command-inbox.
generated: { by: process:claude-code-session, at: 2026-12-24T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-24T00:00:00Z }
status: stable
stale_after: 2027-03-24T00:00:00Z
---
# command_inbox.py

Independently reimplemented from ZCode's real `command-inbox.ts` (see
/notes/zcode-command-inbox-analysis.md). In this build it's used with
the call's own content (tool name + input) as both the command id and
the request identity, since `ask_jarvis()`'s tool-dispatch loop has no
separate stable request id of its own to supply.

## Consumers

- [jarvis-command-inbox.md](./jarvis-command-inbox.md) -- admits every
  `_run_tool()` call through `CommandInbox.handle()` before deciding
  whether to actually run the tool or reuse an already-settled
  conversation-scoped result.
