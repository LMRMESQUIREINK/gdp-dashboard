# Analysis: "Matt Pocock's Agentic Engineering Workflow" (vijayasekhardeepak.com)

Source: a pasted newsletter article, Dec 25 2026, covering Matt Pocock's
agentic-engineering workflow at a conceptual level (tactical vs. strategic
programming, designing upfront, a "mission" document, a clean harness,
procedure vs. ability skills, queues over infinite loops, "going AFK" via
Pocock's "Sand Castle" tool, and reviewing the system rather than just the
code).

This is a genuinely different article from the one this project already
analyzed from the same author (Matt Pocock) and same newsletter —
`/notes/mattpocock-skills-analysis.md` covered a different, more
repo-specific piece walking through six named skills in `mattpocock/skills`
(`grill-with-docs`, `to-spec`, `to-tickets`, `implement`, `code-review`,
`retro`). Confirmed by content diff before touching anything: zero overlap
in the specific skill names or mechanics discussed.

## Measure and verify, not just read for meaning

Three specific, checkable claims in the article, verified directly rather
than taken on trust:

### 1. "Sand Castle" is real

Confirmed via web search: Matt Pocock's real, open-source tool, `sandcastle`
(also `@ai-hero/sandcastle` on npm, `github.com/mattpocock/sandcastle`),
announced directly on his own X account — "I built a framework for
co-ordinating AFK coding agents... creates a worktree, runs a sandboxed
coding agent (on Docker)." Matches the article's description (AFK,
sandboxed, worktree, merge-back) closely. Not independently cloned this
round (no new mechanism beyond what's already covered by this project's
own `subagent-admission-pool`/`agent-checkpoint-layer` sandbox-isolation
work), but confirmed real rather than a fabricated product name.

### 2. "Procedure Skills" vs "Ability Skills" — real distinction, wrong name, missing the load-bearing rule

The article presents this as a developer-discipline distinction: ability
skills are ones "the agent can potentially decide to use," procedure
skills are ones "explicitly invoked by the developer as part of a defined
workflow" (its own six-step numbered example).

Re-cloned `mattpocock/skills` fresh (same repo this project read from in
an earlier round) specifically to check this against primary material
rather than the newsletter's paraphrase. Two findings:

- **The terminology doesn't match.** The real repo's own internal
  convention doc, `.agents/invocation.md`, calls these **"user-invoked"**
  and **"model-invoked"** — never "Procedure Skills" or "Ability Skills"
  anywhere in the repo (checked via `grep -ri "ability skill\|procedure
  skill"`, zero hits). Could be the newsletter author's own gloss, or
  sourced from a different Pocock primary (a talk/video not checked this
  round) — either way, a reader going to look for "Procedure Skills" in
  his actual shipped materials won't find that name.
- **The article omits the one rule that makes the system actually safe.**
  The real doc states the invariant in full, unqualified form:

  > "Each harness excludes a user-invoked skill from the model's reach in
  > its own way, so nothing but the human can fire it: no other skill
  > can. A user-invoked skill may invoke model-invoked skills, but it can
  > never reach another user-invoked skill."

  This is enforced structurally — `disable-model-invocation: true` in
  Claude Code frontmatter, `policy.allow_implicit_invocation: false` in
  Codex's `agents/openai.yaml` — not left to developer discipline, which
  is all the article's own six-step "Step 1: Invoke the planning
  procedure..." example implies. The article's framing makes "procedure"
  sound like "a human decided the order," when the real, load-bearing
  mechanic is "nothing else can ever call this, by any route, at the
  harness level."
- A second, smaller real rule, also unmentioned by the article: "The
  Skill tool takes one skill per call. A step that needs two skills is
  two calls, not one call with two names" — directly demonstrated in the
  real repo by `grill-with-docs/SKILL.md`'s own body, which reads only
  "Call the Skill tool twice, for 'grilling' and 'domain-modeling'."

### 3. "Matt Pocock introduces the distinction between tactical and strategic programming" — misattributed, and the framing is reportedly stale

This dichotomy is John Ousterhout's, from *A Philosophy of Software
Design* (2018) — well-documented across independent sources (Chapter 3,
"Working Code Isn't Enough," the "tactical tornado" coinage, the
investment-mindset framing) and well predating any of Pocock's agentic-
engineering content. The article's "This is where Matt Pocock introduces
the distinction" is simply wrong about who originated it.

To Pocock's own credit, this isn't a case of him claiming the idea as his
own: his real repo credits Ousterhout by name repeatedly and carefully —
the README's own epigraph is a direct Ousterhout quote with attribution,
"Design It Twice" is twice stated as "from Ousterhout," and one skill file
goes further, explicitly *departing* from "Ousterhout's own definition"
of module depth and stating why. This is a careful, well-sourced
practitioner; the misattribution is the newsletter's, not Pocock's own.

**A sharper, independently-found wrinkle**: a changeset file in the real
repo (`.changeset/chief-of-staff-delegate-remember.md`) states plainly
that an earlier version of Pocock's `chief-of-staff` skill carried this
exact "tactical/strategic framing" — and it has since been **removed**:
"the schedules section and the tactical/strategic framing are gone." The
newsletter describes this framing as part of Pocock's current workflow;
his own changelog shows he moved away from it. Not provable from this
round's evidence whether the newsletter drew on a stale snapshot of his
materials or a separate, still-current primary source (a talk/video) —
stated as an open finding, not resolved either way.

## A verification near-miss, corrected before it became a claim

An early, loosely-scoped grep (`grep -rl "disable-model-invocation"
skills/`) returned both `skills/productivity/grilling/SKILL.md` and
`skills/engineering/domain-modeling/SKILL.md` in its file list, which
briefly read as a real inconsistency — `grill-with-docs` (user-invoked)
calling two apparently *also* user-invoked skills, directly violating the
"no other skill can" rule in the same file that states it. Rereading both
files in full (not just a `head`/`grep -B` snippet, which can silently
splice adjacent files' output together in a batched shell loop) showed
neither file actually sets `disable-model-invocation` in its own
frontmatter — the earlier grep match came from unrelated nearby text in
the combined stream, not from either file's real content — and
`engineering/README.md`'s own "## Model-invoked" section lists
`domain-modeling` explicitly. No inconsistency exists in the real repo;
the near-miss was a methodology error here, corrected by rereading the
primary files directly before writing anything down, per this project's
own "the detector is wrong until the line says otherwise" discipline —
applied here to a self-authored check, not a built one.

## Credited

- **"Review the system, not just the code" (article section 8)** matches,
  almost exactly, the real `retro/SKILL.md` this project already vendored
  from the earlier Matt Pocock round — "suggest improvements to the
  coding agent's environment... most severe first." Nothing new to build
  here; already covered.
- **The "mission" document** (what/why/who/constraints/success criteria)
  is a reasonable structural match to this project's own
  `/builds/agent-brief-grader/` (built from an unrelated Anthropic
  usage-habits report), which checks a brief for a stated reason, a
  stated boundary, and a checkable done-condition. A genuine convergent
  finding — two unrelated sources landing on overlapping structure — not
  a gap needing a new build.

## Built

Checked `/builds/` first: nothing in this project already models an
invocation-authority graph for a skill/tool registry (`skill-md-
validator`/`agent-md-validator` check frontmatter structure only;
`policy-control-plane`'s write tiers model write-action risk, a different
axis; `orchestration-decision-engine` is a pluggable rule router with no
concept of who may call what). `/builds/skill-invocation-authority-guard/`
generalizes the two real, verified rules above: the universal
"only-a-human-reaches-a-USER_ONLY-skill" invariant, and the one-skill-
per-dispatch-call arity rule — plus a text-level extractor that parses
real `Call the Skill tool ...` instructions out of a skill's own body,
so the checks can run directly against real `SKILL.md` text rather than
only hand-built fixtures. Proven against real, verbatim body text from
`grill-with-docs`, `implement`, and `to-spec`, plus one deliberately
malformed fixture built from the real doc's own named counter-example.
21/21 checks pass on the first real run — no bug found, stated plainly
rather than manufactured. Full writeup in that build's own README.

Deliberately not built this round: a real harness integration reading
actual `disable-model-invocation`/`agents/openai.yaml` frontmatter off
disk (this module takes a caller-supplied registry instead, the
established "caller supplies what it already knows" discipline), and the
article's separate Kanban-style task-queue section (BACKLOG → READY → IN
PROGRESS → REVIEW → DONE) — a real, different mechanism, left as a named
next-move rather than rushed in alongside this one.

## Addendum: the Kanban task-queue move, built

Built on direct follow-up request: `/builds/kanban-task-queue/` — a
real, durable, concurrency-safe implementation of the article's own
section 6 (BACKLOG → READY → IN PROGRESS → REVIEW → DONE). The article
names but never specifies three things: which state a failed review
actually returns to, how "managing dependencies" is enforced, and how
two agents claiming from one pool avoid claiming the same task twice.
All three are made explicit and checkable: `review_fail(task_id,
return_to)` takes the caller's chosen target
(`IN_PROGRESS`/`READY`/`BACKLOG`, each with a distinct, tested effect)
rather than guessing from the failure reason; dependencies are a
`blocked_by` edge list lifted directly from a real primary source this
project already read in full this round, `mattpocock/skills`'s
`to-tickets/SKILL.md` ("each declaring the tickets that block it");
and claiming is one atomic SQLite transaction, proven safe under 8 real
concurrent threads racing 30 real tasks — every task claimed exactly
once, zero duplicates. 32/32 checks pass, stable across 5 repeated
runs. **Two real bugs found and fixed on the first run**: a module bug
(the empty-pool claim path manually rolled back *and then* raised,
which the surrounding `except` clause tried to roll back a second
time, masking the intended typed error behind a raw
`sqlite3.OperationalError`) and a test-authoring bug (a three-level
dependency-chain test assumed every task needed an explicit
`promote_ready()` call, missing that a dependent gets auto-promoted by
its blocker's own completion). Checked `/builds/ralph-loop-runner/`
first — read in full, confirmed genuinely distinct: a single-agent,
one-task-per-pass driver with no multi-agent concurrent claiming, no
REVIEW-stage routing, and no dependency-based promotion. Deliberately
not built: shared-file-conflict detection (the article's own separate,
named concern) and wiring the queue into a real multi-agent dispatch
loop — left as a named next-move.

### Addendum: wired into a real multi-agent dispatch loop

Built on direct follow-up request: `/builds/kanban-task-queue/
dispatch_loop.py` — wires the queue into a real multi-agent tool-
dispatch loop, following this project's established mocked-Anthropic-
client convention (`/builds/interface-lift-toolkit/test_agent_loop.py`,
every Trading Jarvis dispatch-loop test). A `run_worker()` loop claims,
drives a real two-turn tool-dispatch exchange against a mocked client
(a `tool_use` call dispatched to a real `write_deliverable()` file
write, not assumed to have happened), and submits for review; a
`run_reviewer()` loop pulls every REVIEW-stage task and applies a
caller-supplied `grade_fn`'s pass/fail verdict. 20/20 checks pass,
stable across 6 repeated runs, including all three `review_fail`
targets exercised *through the loop* rather than the raw queue API
(the same agent fixing and resubmitting an `IN_PROGRESS` failure, a
genuinely different agent picking up a `READY` reopen, and a `BACKLOG`
rescope correctly unclaimable until an explicit `promote_ready()`
call) and the original 8-thread/30-task concurrency stress test rerun
through the dispatch-loop wrapper itself, confirming it doesn't
reintroduce a race the raw queue API doesn't have. No bug found in
this round's wiring, stated plainly rather than manufactured.
