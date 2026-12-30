# Analysis: "From Babysitting AI to Orchestrating Agents: How AI Coding
# Workflows Evolved from 2025 to 2026" (Akshat Trivedi, levelup.gitconnected.com)

Source: a pasted article, full text (2,254 words, 158 lines, saved and
measured via `wc`/`grep`). The piece's canonical home is
`akshattrivedi.dev/blog/from-babysitting-ai-to-orchestrating-agents-how-ai-coding-workflows-evolved-from-2025-to-2026/`,
syndicated to `levelup.gitconnected.com`. No code, no linked repo — a
conceptual taxonomy of AI-coding-agent workflows, split into three named
2025 patterns (supervised) and three named 2026 patterns (autonomous).

## Measured first

The article's own stated structure was checked against the real body
text rather than taken on its word: "I would broadly classify the
approaches into three categories" (2025) and "I'd classify these
emerging approaches into three categories" (2026) — `grep -n "Type A\|
Type B\|Type C"` confirms exactly three `Type A/B/C` headings per era,
no more, no fewer. The claim is accurate.

Six named patterns total:

**2025 (supervised)**
- Type A: Micro-manage Everything (approve every tool call)
- Type B: Plan First, Execute Later (Plan mode → review → execute)
- Type C: Spec-Driven Development — SDD (structured specs as a shared
  source of truth, surviving beyond one conversation)

**2026 (autonomous)**
- Type A: YOLO Mode (unrestricted execution, no approval prompts)
- Type B: Ralph Loops (iterative task-select → implement → test →
  record progress in persistent files/Git → next iteration, often with
  a fresh context window → repeat until a completion condition is met)
- Type C: Multi-Agent Systems and Swarms (Architect/Frontend/Backend/
  Testing/Review agents, coordinated by an orchestrator, parallel
  execution of independent subtasks)

The article's own closing synthesis proposes a combined workflow (Plan →
Specify → Orchestrate → Execute-via-Ralph-loops → Verify) and states
plainly that the 2025 patterns aren't being abandoned, just combined
with newer capability. Worth noting as observation, not an error: that
combined workflow draws on four of the six named types (2025's Type B
and C, 2026's Type B and C) but never Type A of either era (Micro-manage
Everything, YOLO Mode) — consistent with the article's own framing of
those two as opposite extremes rather than building blocks, not a gap in
its own argument.

The pasted text itself cuts off mid-word at the very end ("...more hype
than substan[ce]") — a property of the paste as received, confirmed by
re-extracting the raw message content directly rather than assumed to
be an extraction error on this end; it falls after the article's
substantive content (the closing rhetorical questions to the reader),
so nothing load-bearing was lost.

## Verified: the Ralph Wiggum attribution

The article's one specific, checkable factual claim is: "The Ralph
Wiggum technique, popularised by Geoffrey Huntley." Checked via web
search (a direct fetch of `ghuntley.com/ralph/`, the primary source,
failed with `getaddrinfo ENOTFOUND` — the same egress-restriction class
already documented throughout this project for dozens of other domains,
now extended to ghuntley.com) against multiple independent secondary
sources (tessl.io, dev.to, repowise.dev, devinterrupted.substack.com,
linearb.io, futureagi.com, and Wikipedia, which now carries its own page
on the technique):

**Confirmed accurate.** Geoffrey Huntley is the real originator of the
technique (named July 14, 2025, in a post titled "Ralph Wiggum as a
'software engineer,'" after the Simpsons character), and "popularised
by" is a fair, if slightly conservative, characterization — multiple
independent sources credit him as both inventor and the person who
drove its adoption (an 18-month recap post calls him "the person behind
the Ralph loop"; he's reported to have run a 3-month Ralph loop that
built a complete programming language, "cursed").

**One real, precise gap between the article's framing and the real,
primitive technique, found by checking the mechanics rather than just
the name:** the article's step 6 — "the process continues until the
completion criteria are met or a stopping condition is reached" —
presents an explicit stopping condition as part of "a typical Ralph
loop." But per multiple independent secondary sources, the real,
primitive mechanism Huntley actually named is a bare, **unbounded**
shell loop: `while :; do cat PROMPT.md | agent; done` — with no stopping
condition built in at all. The clearest explicit stopping mechanism
found in any source is Anthropic's own later Claude Code plugin
packaging of the technique (`/ralph-loop:ralph-loop "..."
--completion-promise "DONE" --max-iterations 10`) — a tool built *on
top of* the primitive, not a property of the primitive itself. A second,
related nuance: Huntley's own documented practice (per the same
secondary sources) involves him actively tuning the prompt across
iterations ("tunes the process... like a guitar," adding guardrail
phrases after failures) — closer to ongoing human supervision of a
convergence process than the fully hands-off "set it running until a
condition fires" framing the article's six clean numbered steps imply.
None of this makes the article wrong about what a *well-built* Ralph
loop should do (an explicit stopping condition is good practice, and the
article's own "What doesn't" section for Type B warns against running
one "without reliable tests and explicit stopping conditions" — which is
exactly right) — but it does present added discipline as if it were
simply describing the existing technique, when it's closer to a
documented improvement on a more primitive original.

Every other mechanical detail in the article's six-step description
matches secondary sources on the real technique closely: one task
selected per pass ("the agent selects one task and implements it,"
matching Huntley's own quoted advice to "pick the most important item
and do only one"), test-driven feedback ("it runs tests and checks the
results," matching the described "backpressure" from compilers/tests/
type-checkers), persistent state in files and Git rather than
conversational memory ("the next iteration can inspect the current
state and continue from there," matching "progress builds up in files
and git history rather than in the model's context window"), and a
fresh context window per pass.

## Checked `/builds/` before deciding whether to build

This project already has real, tested mechanisms covering most of the
article's conceptual ground piece by piece:

- **`orchestration-decision-engine`** — an Observe→Evaluate→Choose→
  Execute→Verify loop with retry-bounded recovery/escalation. Extremely
  close in shape to a Ralph loop's own retry logic, but scoped to *one*
  workflow's single objective (`WorkflowState` is explicitly "not
  memory... scoped to one workflow_id's own run"), not a *list* of
  independent tasks with one selected per pass.
- **`agent-checkpoint-layer`** — durable, SQLite+WAL checkpoint/pause/
  resume across a real process crash, proven the same way this round's
  own crash-resume test is proven. Scoped to one linear workflow's own
  fixed named stages, not an open task list to select from.
- **`gate-floor-checker`** — `FAIL_IMPROVABLE` vs. `FAIL_STRUCTURAL`,
  built from an entirely unrelated source (a GitHub newsletter round on
  `ayghri/i-have-adhd`'s eval harness) but directly on-point for the
  article's own named Type B risk: "agents can get stuck repeating
  failed approaches."
- **`test-integrity-guard`** — detects a diff that makes a test pass by
  weakening it rather than fixing the implementation, built from an
  unrelated source (DhanushKumar's "Agentic AI Software Factories"
  article). Directly relevant to a Ralph-loop risk the *source article
  itself never names*.
- **`policy-control-plane`'s `write_tiers.py`/`egress_gateway.py`** and
  **`claude-code-mods`'s `blast-radius`** — both already address the
  risk-framing side of the article's Type A ("YOLO Mode"): gating
  destructive operations behind approval tiers or a confirmation
  dialog, rather than disabling approval prompts outright.
- **`subagent-admission-pool`** and **`dsh-thread-mandate`** — admission
  control and Mandate/Subscription authorization fan-out for
  concurrently-running agents, the closest existing coverage of the
  article's Type C ("Multi-Agent Systems and Swarms").

No single existing build implements the article's own specific Type B
mechanism as described — **select exactly one task per pass from a
persistent task list, with durable cross-process state** — because
every existing piece is either single-workflow-scoped
(`orchestration-decision-engine`, `agent-checkpoint-layer`) or solves a
different, adjacent problem (`gate-floor-checker`, `test-integrity-
guard`). That is a real, narrow gap: not a reason to build a fifth
separate mechanism from scratch, but a reason to compose the three
genuinely relevant existing pieces into the one thing none of them did
alone.

## Built

`/builds/ralph-loop-runner/` — see that build's own README for the full
writeup, including a real bug found and fixed while testing this
build's own first draft (a `@property` called as a method, and a
default retry threshold that would have classified every ordinary
retry-needing task as structurally stuck after a single failure).
`gate_floor_checker.py` and `test_integrity_guard.py` are copied in
unmodified, matching this project's established cross-build convention
(`prop_firm_*.py` into `trading-jarvis`, `memory_layer.py` into
`jarvis_orchestrator.py`, and so on).

Deliberately not built: a reimplementation of Huntley's own bare,
unbounded shell-loop primitive (trivial, and would add nothing over
stating the finding above in prose), and the actual "implement this
task" step — that needs a live coding-agent call this sandbox doesn't
have, the same standing restriction as every model-dependent build in
this project.
