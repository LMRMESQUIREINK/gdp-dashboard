# Agent Write-Scope Guard

A real Claude Code `PreToolUse` hook that enforces "only one named agent may
write to a protected set of paths" as a hard **deny**, not a warning.

## Where this came from

Built while analyzing "Spec-Driven, Agentic UI Automation with Playwright
and Claude Code" (Selvaganesan Thangavelu, Medium) — full write-up in
`/notes/spec-driven-ui-automation-analysis.md`. The article states, as an
"honest limit": *"a hook can't tell which agent called it. So only the
secret guard blocks, and the rest warn."* Its own stated rule — "Only one
agent can create or change a spec, so every change goes through one set of
rules" — is consequently enforced only via a rule in the writer agent's own
instructions plus a human stop-and-ask; the hook layer is left as a
backstop that merely warns.

**Checked directly against Claude Code's real, current hook documentation
rather than taken on the article's word, and found false.** A `PreToolUse`
hook's input carries `agent_id` and `agent_type`, identifying the specific
subagent (if any) making the tool call — confirmed via the real docs at
`code.claude.com/docs/en/hooks`. This build is the working counter-example:
a real hook that genuinely blocks the wrong agent (or the main session
itself) from writing to a protected path, using the real, current,
non-deprecated decision contract.

## The real contract this is built against

Confirmed directly from the documentation, not assumed:

- `PreToolUse` input includes `tool_name`, `tool_input`, `tool_use_id`, plus
  the common fields `agent_id`/`agent_type`/`session_id`/etc.
- For `Write` and `Edit`, `tool_input.file_path` is **always absolute**.
- A hook communicates its decision via
  `hookSpecificOutput.permissionDecision` ∈ `"allow" | "deny" | "ask" |
  "defer"`, with `hookSpecificOutput.permissionDecisionReason` shown to
  Claude for `"deny"` (and to the user, in the prompt, for `"ask"`). The
  **top-level** `decision`/`reason` fields are deprecated for this event
  (`"approve"`/`"block"` map to `"allow"`/`"deny"`) — this build uses the
  current, non-deprecated form.
- Exit 0 with no stdout output means "the hook has no decision to report;
  the tool call continues through the normal permission flow" — exactly as
  if the hook weren't installed.
- The docs confirm `agent_id`/`agent_type` are present for a subagent's
  tool call, but say nothing about their presence or absence for a tool
  call made directly by the main session. This guard does **not** assume
  either way: it only checks whether `agent_type` equals an authorized
  value, so an absent `agent_type` is treated the same as a wrong one —
  correctly denying a direct main-session edit to a protected path, which
  is exactly as much a violation of "only one agent may change a spec" as
  a different subagent doing it.

## Deliberate design limits, stated plainly

- Only `Write` and `Edit` are covered — both have a confirmed, documented,
  always-absolute `file_path`. `NotebookEdit`'s own file-path field name
  wasn't confirmed in the same documentation pass and is left out rather
  than guessed at.
- This guard **only ever emits `deny` or stays silent** — it never emits
  `allow`, which would actively skip Claude Code's own normal permission
  prompt, a stronger effect than this guard is meant to have. Proven by a
  dedicated test (`test_only_denies_never_actively_allows`).
- Path matching is intentionally narrow: a pattern ending in `/**` matches
  anywhere under that directory (substring match against the always-
  absolute real path, since the project root isn't known in advance);
  anything else is matched with `fnmatch` against the final path segment.
  Not a general-purpose glob engine.
- Malformed JSON on stdin fails open (exit 0, no decision) rather than
  blocking — a hook bug should never become a denial-of-service on every
  tool call in the session.

## Files

- `agent_write_guard.py` — the hook script. Reads a `PreToolUse` JSON
  payload on stdin, applies `ScopeConfig` (protected path patterns +
  authorized `agent_type` set), and emits a deny decision or stays silent.
- `test_agent_write_guard.py` — 19 tests, including real subprocess calls
  piping JSON into the actual script exactly as Claude Code's hook runner
  would, not only direct function calls.

## Proof

19/19 tests pass on the real run, including:

- The article's own exact scenario reproduced: an authorized `spec-writer`
  agent_type writing to `workspace/specs/**` is not denied; the article's
  own named read-only `test-diagnoser` agent_type attempting the same
  write is denied, with its name in the denial reason.
- A direct main-session edit (no `agent_type` at all) to a protected path
  is also denied — the gap the article's own incorrect premise left open.
- An unrelated tool (`Read`) and an unrelated path are never denied,
  regardless of which agent is calling.
- A custom-config test proving multiple authorized agents and a
  restricted tool set both work correctly.
- Three real subprocess CLI calls, piping JSON to the actual script file
  via stdin and reading its stdout/exit code, not just calling functions
  in-process.

No bug was found in this build's own first draft — stated plainly rather
than manufactured, unlike several other rounds in this project that did
find one.

## Installing it for real

Wire it into `.claude/settings.json` under the `PreToolUse` hook event,
matching on the `Write`/`Edit` tools:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Write|Edit",
        "hooks": [
          { "type": "command", "command": "python3 agent_write_guard.py" }
        ]
      }
    ]
  }
}
```

Adjust `default_config()`'s `protected_patterns`/`authorized_agent_types`
(or pass a custom `ScopeConfig` if importing `decide()` directly) to match
your own project's protected directories and designated writer agent name.

## What this round deliberately did not build

- A reimplementation of the article's scoped test-data resolver, failure-
  triage decision tree, or keyword-engine/validator — all real,
  generalizable mechanisms in their own right, but this round focused on
  the one finding sharp enough to need a working counter-example: the
  article's own stated "honest limit" about hooks turned out to be
  checkably false, and the right response was to prove it with real,
  tested code against the real hook contract, not to survey everything
  else the article does well.
- A live, multi-agent Claude Code session actually exercising this hook —
  this sandbox can't spin up a second Claude Code session with real
  subagents to drive it end-to-end; tested instead with schema-faithful
  simulated `PreToolUse` payloads matching every field name and shape
  confirmed directly against the real documentation.
