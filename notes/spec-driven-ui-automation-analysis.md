# Analysis: "Spec-Driven, Agentic UI Automation with Playwright and Claude Code" (Selvaganesan Thangavelu, Medium)

Source: a pasted Medium article, no accompanying instruction beyond the
text itself — per this project's standing convention, the bare paste is
the instruction to run the deep-analysis-and-ship loop. Saved verbatim to
a scratchpad file first (263 lines, 3,274 words, 19,702 chars,
`696d4c4d2f60df07…` sha256) so every count below is re-derivable, not
carried from memory.

Same author as the previous round (`tselva88`/Selvaganesan Thangavelu,
`Selenium_Java_Test_Framework`), but a completely different framework:
TypeScript/Playwright/Claude-Code-agents, not Java/Selenium/TestNG — a
conceptual architecture article, not a repo walkthrough. Confirmed before
anything else: the author's real public GitHub
(`github.com/tselva88?tab=repositories`) lists exactly one public repo,
the already-analyzed `Selenium_Java_Test_Framework` — no companion repo
exists for this second framework, public or findable. Unlike last round,
there is no real code here to clone and compile; the verification surface
is entirely (1) the accuracy of the specific Playwright/Claude Code
feature claims, and (2) comparing the described architecture against real
tooling that does something similar.

## What the article describes

A two-phase loop: an "author" phase where a Claude Code agent explores a
live app once per test scenario and writes a plain JSON spec (keyword +
selector-key + data-key steps), and a "run" phase where a small, shared
"keyword engine" replays the spec via Playwright with zero model calls at
run time. Selectors and context-scoped test data live outside the spec,
resolved by key at run time. A separate failure-triage step answers
deterministic questions in code (session validity, environment/role
scope, known bugs) before escalating anything to a read-only "diagnoser"
agent, which only ever proposes a fix for a human to approve.

## Verified exactly as claimed

Every specific Playwright API named in the article was checked directly
against the real, currently-published package — not assumed from general
familiarity:

- **`ariaSnapshot()`** — confirmed in `playwright-core@1.65.2`'s real
  type definitions, on both `Page` and `Locator` (`grep -n ariaSnapshot
  types.d.ts`), matching the article's description ("agents read the
  page's accessibility tree as text instead of screenshots").
- **`storageState`** — confirmed real (`BrowserContext.storageState()`/
  `Browser.newContext({ storageState })`), matching the claimed "login
  happens once, the session is saved, agents and test runs reuse it."
- **`getByRole`/`getByLabel`** — confirmed real, standard locator methods.
- The real, official `@playwright/cli` package (Microsoft,
  `microsoft/playwright-cli`, downloaded via `npm pack` rather than
  trusted from its README) uses the exact same underlying mechanic —
  numbered element refs from an accessibility-tree `snapshot` command
  (`e3`, `e15`, …) — independently corroborating that ARIA-snapshot-based,
  screenshot-free exploration is a real, currently-practiced pattern, not
  an invented detail.
- **Claude Code subagent frontmatter** — the article's shown fields
  (`name`, `description`, `tools`, `model`) and its prose claim that each
  subagent file also carries "an effort level" both confirmed real and
  current, independently verified against Claude Code's own
  documentation (`code.claude.com/docs/en/sub-agents`): `effort` is a
  real, documented frontmatter field (`low`/`medium`/`high`/`xhigh`/
  `max`), alongside others the article doesn't mention (`permissionMode`,
  `maxTurns`, `isolation`, `skills`, `hooks`, `memory`).

## A real, well-evidenced finding: the article's own "honest limit" is false

The article states plainly: *"One honest limit: a hook can't tell which
agent called it. So only the secret guard blocks, and the rest warn."*
This is used to justify a real architectural choice — the hook layer is
restricted to warnings for everything except one hard-coded secrets check,
with the article's own stated rule ("Only one agent can create or change a
spec") left to be enforced by an agent's own instructions plus a human
stop-and-ask, rather than by the hook layer itself.

Checked directly against Claude Code's real, current hook documentation
(`code.claude.com/docs/en/hooks`), not taken on the article's word: **the
claim is false.** A `PreToolUse` hook's input includes `agent_id` and
`agent_type` — "Agent name (for example, `"Explore"` or
`"security-reviewer"`). Present when the session uses `--agent` or the
hook fires inside a subagent" — so a hook genuinely can, and does, know
which subagent (if any) is making the tool call. The one real nuance
preserved rather than glossed over: the docs confirm presence for a
subagent call but say nothing explicit about whether `agent_id`/
`agent_type` are present or absent for a tool call made directly by the
main session — so a hook built on this should check "does `agent_type`
equal an authorized value," never assume what an absent field means.

This matters beyond a technicality, because it's load-bearing for the
article's own design: the stated reason for *not* making the write-scope
rule a hard block is a premise that doesn't hold.

## A real, substantive comparison: Microsoft's own official tooling does something similar, differently

Searching for a public repo matching this framework instead surfaced
something more interesting: the official `@playwright/cli` package (via
`npm pack`, read directly, not from its README) shipped, in version
`0.1.11`, a reference doc titled literally **"Spec-driven testing (plan →
generate → heal)"** — later consolidated into `test-generation.md` in the
current `0.1.25` (confirmed by diffing the two tarballs' file lists and
reading `SKILL.md`'s own cross-reference; the concept wasn't dropped, the
file was reorganized).

The overlap in vocabulary and problem framing is real — Microsoft's own
tool also moves through "plan" (explore + write a spec file), "generate"
(turn the spec into a runnable test), and "heal" (diagnose a failure, fix
it, reconcile the spec with reality) — but the actual mechanism is
materially different, and worth stating precisely:

- **Official `@playwright/cli`**: "generate" means writing real Playwright
  **TypeScript code**, one `.spec.ts` file per scenario. "Heal" means
  editing that generated code directly, then *optionally* updating the
  spec afterward to match — the doc's own wording is to "reconcile the
  spec with reality," treating the spec as secondary documentation of the
  code, not the executable artifact itself.
- **This article's framework**: the JSON spec *is* the executable
  artifact. The only code that ever exists is one shared keyword engine,
  identical for every test. Healing proposes a fix to the *spec*, never
  generates or edits a one-off script.

Credited directly: the article's approach achieves something the official
tool's approach structurally can't — a test suite that never accumulates
N independently-generated script files, each free to drift from whatever
locator/assertion conventions its own generation session happened to
produce. The trade-off, which the article doesn't address: official
`@playwright/cli`'s healed output is ordinary, debuggable TypeScript any
Playwright-familiar engineer can read immediately, while this article's
scriptless engine shifts that burden onto learning the keyword
vocabulary/spec schema — a real, legitimate cost this framework's own
"QA engineers with little automation experience" selling point doesn't
weigh against it.

One independently convergent finding, surfaced only by reading both
sources together: the official tool's own healing section states, nearly
word for word, the same rule the article states as its central guardrail —
*"Unclear whether the app change is intentional (spec is stale) or a
regression (test was right, app is wrong) → stop and ask the user"* (the
real doc) vs. *"If the application is broken, the test is never changed
to make it pass"* (the article). Two independently built tools landing on
the identical non-negotiable rule.

## Build decision

Checked `/builds/` first: `agent-md-validator` checks `.claude/agents/
*.md` frontmatter statically (not a runtime hook), `claude-code-mods`
implements the plugin `$`-API mod mechanism (a different Claude Code
extension surface entirely — register.ts modules, not `settings.json`-
wired `PreToolUse` scripts), `policy-control-plane` is a generic backend
policy engine with no Claude Code hook schema awareness. Nothing in this
project implements or tests a real `PreToolUse` hook against the actual
documented `agent_id`/`agent_type`/`tool_input.file_path` contract.

**Built**: `/builds/agent-write-scope-guard/` — a real `PreToolUse` hook
script directly operationalizing the article's own stated rule ("Only one
agent can create or change a spec") as a genuine hard deny, using the
real, current, non-deprecated `hookSpecificOutput.permissionDecision`
contract — the concrete, working counter-example to the article's false
"honest limit." The scoped test-data resolver, the failure-triage decision
tree, and the keyword-engine/validator are all real, generalizable
mechanisms the article describes well, but were deliberately left
unbuilt this round in favor of the one finding sharp enough to need a
tested, working artifact rather than a description.

Tested with 19 schema-faithful simulated `PreToolUse` payloads (every
field name/shape confirmed against the real docs, not guessed), including
three real subprocess CLI calls piping JSON into the actual script file
exactly as Claude Code's hook runner would. All 19 pass; no bug found in
this build's own first draft.

## Deliberately not built

- The scoped-value resolver ("adapting only adds," "an unlearned role
  fails loudly") and the failure-triage decision tree — both real,
  well-specified, generalizable mechanisms, left as named next moves
  rather than built reflexively alongside the hook guard.
- A live, multi-agent Claude Code session actually exercising the new
  hook end-to-end — this sandbox can't spin up a second session with
  real subagents to drive it; the real hook contract was confirmed via
  direct documentation reads instead, and the script was tested against
  schema-faithful simulated payloads.
- Any reimplementation of Microsoft's own `@playwright/cli` plan/generate/
  heal mechanism — it's real, official, and already shipping; nothing to
  extract that this project doesn't already have access to by installing
  the real package.
