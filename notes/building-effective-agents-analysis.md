# Analysis: "Building Effective Agents" (Anthropic, Dec 19 2024)

**Source:** `https://www.anthropic.com/research/building-effective-agents` —
pasted in full, no accompanying instruction (this project's standing
convention: an article pasted bare is itself the instruction to run the
deep-analysis-and-ship loop).

## Repeat-upload check

Grepped `/notes/*.md` and `CLAUDE.md`'s status log for "Building Effective
Agents," "augmented LLM," "orchestrator-workers," "evaluator-optimizer,"
"prompt chaining," and related terms before touching anything. No existing
analysis of this specific Anthropic post was found — it is genuinely new to
this project, despite its ideas underlying a large share of this project's
own `/builds/` portfolio (several of which were built from *downstream*
articles that cite or echo this one, without this project ever having
read the primary source directly until now).

## Verification

Fetched the live page directly rather than trusting the pasted text alone.
Every specific, checkable claim in the pasted article matches the current
live page exactly:

- **Published Dec 19, 2024**, with a real, current editorial note: "Much
  of the tooling landscape described in this post has changed since
  December 2024," pointing readers to "how we built Claude Managed
  Agents" and the Managed Agents documentation.
- **Named frameworks** — "The Claude Agent SDK," "Strands Agents SDK by
  AWS," "Rivet," and "Vellum" — all four confirmed present verbatim.
  Neither LangGraph nor an Amazon Bedrock agent framework is mentioned
  anywhere on the page, despite both being common fixtures of this genre
  of content elsewhere — a deliberate check against assuming a familiar
  framework list without reading the actual text.
- **SWE-bench** — referenced accurately ("agents can now solve real GitHub
  issues in the SWE-bench Verified benchmark based on the pull request
  description alone") with a link to a separate Anthropic post for the
  numbers; this page itself states no SWE-bench score.
- **Model Context Protocol** — referenced accurately as "our recently
  released Model Context Protocol" (true as of Dec 2024), linking to the
  MCP announcement.
- **Five workflow patterns**, confirmed exact: Prompt chaining, Routing,
  Parallelization, Orchestrator-workers, Evaluator-optimizer. "Autonomous
  agents" is **not** a sixth workflow pattern — the page draws a hard line
  between "Workflows" (predefined code paths) and "Agents" (the LLM
  dynamically directs its own process), with Agents its own separate
  section after the five workflows, exactly as the pasted text has it.

A genuinely clean verification round — nothing in the pasted text
contradicted the primary source.

## The real cross-project finding

The article's own editorial note links forward to "how we built Claude
Managed Agents" — which is **the exact real Anthropic engineering post**
this project already analyzed independently, in an earlier round, from a
completely different starting point (a secondary newsletter write-up of
it): `/notes/scaling-managed-agents-analysis.md`,
`/builds/managed-session-log/`. That means this project has now read both
ends of a real, continuous Anthropic lineage — the 2024 foundational
workflow/agent taxonomy, and the 2026 engineering post describing how
Anthropic's own production agent infrastructure (session/harness/sandbox,
the brain/hands split) evolved past it — without ever having intended to
connect them; the connection is visible only because this round finally
read the older, primary source directly.

## Mapping the five patterns (plus Agents) against this project's own `/builds/`

Rather than re-derive from scratch, each pattern was checked against the
existing portfolio before deciding whether anything here is a genuine gap:

- **Prompt chaining** (sequential steps, each processing the last's
  output, with programmatic gates between them) — the simplest pattern,
  and the one most directly usable in-session with no reusable mechanism
  needed. No existing build implements it as a standalone primitive, and
  none is warranted: it's conversation-shaped, not a gap.
- **Routing** (classify input, dispatch to a specialized follow-up) — the
  single most-covered pattern in this project's history: `jev-pattern-
  router` (a trained classifier), `contextual-bandit-router` (Thompson-
  sampling bandit routing), `difficulty-aware-switching` (a fixed Task
  Difficulty Index threshold), and `model-modality-gate` (capability-based
  routing) each cover a different angle of it. No new build warranted.
- **Parallelization** (sectioning + voting) — checked carefully, and
  found to be the one pattern with **no standalone, reusable mechanism**
  anywhere in `/builds/`. Its only existing instance is a single hardcoded
  majority-of-3 rule inside `/builds/defender-loop-verifier/verifier.py`'s
  `verify_crash()` — real, tested, but inlined for one specific boolean
  outcome type and never generalized. This is the gap built this round
  (see `/builds/parallel-aggregation-primitives/`).
- **Orchestrator-workers** (a central LLM dynamically breaks a task into
  subtasks and synthesizes worker results) — partially adjacent to
  `dsh-thread-mandate` (fan-out via Subscription, but no dynamic
  breakdown or synthesis step), `subagent-admission-pool` (capacity
  gating, not breakdown), and `ralph-loop-runner` (a persistent task
  list, picking one task per pass — closer to the article's own
  "Autonomous agents" category than to this specific workflow pattern).
  A real, named next move, left unbuilt this round.
- **Evaluator-optimizer** (one LLM generates, another evaluates and gives
  feedback, looped until satisfied) — adjacent to `gate-floor-checker`
  (distinguishes FAIL_IMPROVABLE from FAIL_STRUCTURAL given a trial
  history) and `test-integrity-guard` (catches a test suite quietly
  weakened rather than a real fix), but neither implements the literal
  two-role generate→critique→regenerate loop with structured feedback
  text fed back into the next attempt. Also a real, named next move.
- **Agents** (autonomous, open-ended, self-directed tool use) — this
  project's whole `trading-jarvis`/`policy-control-plane`/`agent-
  checkpoint-layer`/`okf-navigator` cluster already implements most of
  what this section calls for (tool-use loops, governance gates, durable
  state, dependency-impact awareness) via dozens of separate, more
  specific downstream sources. Nothing new to extract from this section
  alone.

## Built

`/builds/parallel-aggregation-primitives/` — `majority_vote`/
`plurality_vote`/`weighted_vote` (each failing toward an explicit
"no consensus" on a tie rather than an arbitrary pick) plus
`run_sections`/`combine_sections` (independent dispatch + a combine step
that refuses to synthesize a result from a silently-partial section set
unless the caller explicitly opts in). Proven, not just plausible: a
dedicated test class reproduces `defender-loop-verifier`'s exact inline
majority-of-3 rule through the new generalized `majority_vote()` for
every possible crash count at `runs=3` and `runs=5`, confirming the
extraction is faithful rather than superficially similar. 21/21 tests
pass on the real run; no bug found in this build's own first draft,
stated plainly rather than manufactured. Full writeup and the two
deliberately-unbuilt next moves (Orchestrator-workers, Evaluator-
optimizer) are in the build's own README.

## Addendum: all three suggested next-moves done in one round, not a subset

**(1) Same-day — `majority_vote()` wired into `defender-loop-verifier`**,
replacing `verify_crash()`'s inline `crashed >= (runs // 2 + 1)` formula
with a call to the shared primitive (`aggregation.py` copied in
unmodified, same cross-build convention as every other shared interface
in this project). No behavioral change at `runs=3` — confirmed by the
pre-existing `test_verify_crash_requires_majority_of_reruns` passing
unchanged — plus a new test exercising run counts the canary-based test
never tries (an exact 2-of-4 tie, correctly still failing). 19/19 tests
pass (up from 18).

**(2) Within a week — `/builds/orchestrator-evaluator-primitives/`**,
the two remaining named workflow patterns, Orchestrator-workers and
Evaluator-optimizer: `orchestrator.py` (dynamic task breakdown, reusing
`run_sections()`/`combine_sections()` from the Parallelization build
rather than reimplementing dispatch/combine) and `evaluator_optimizer.py`
(a live generate→evaluate→regenerate loop, with a test proving the
evaluator's feedback is genuinely threaded into the next generation
attempt — a generator built to be LITERALLY UNABLE to succeed without
reading it). 9/9 tests pass.

**(3) 2-3 weeks — both wired into one real pipeline**,
`/builds/policy-control-plane/`, per this project's established
proof-against-a-real-pipeline discipline: `policy/audit_orchestrator.py`
dynamically breaks a compliance audit into one subtask per distinct
(agent, tool, operation) selector actually registered in the real
`demo_policies.POLICIES` (subtask count proven to grow from 1 to 2 the
moment a new operation is added, with zero code change), and
`policy/payload_optimizer.py` repeatedly proposes a tool-call payload
against the real, unmocked `PolicyEvaluator` until it clears to ALLOW —
only the proposer is a scripted stand-in; the evaluator needs none,
since policy evaluation is already deterministic, model-free code. 7 new
tests pass, reproduced by hand against the real `contracts > 5`
condition before being trusted. All 104 of `policy-control-plane`'s own
tests re-run to confirm zero regression (up from 97); its
`okf_knowledge/` bundle gained five new concept files, and
`okf-navigator`'s `drift_check.py` confirmed zero drift across all 27
modules afterward (up from 22). **One real, honest finding caught while
re-running the existing suite**: `test_okf_impact.py`'s own hardcoded
hand-verified snapshot of start nodes with a hop-2-only consumer failed
once `aggregation.md` genuinely joined that set (`aggregation.md` →
`orchestrator.md` → `policy-audit-orchestrator.md` is a real two-hop
chain hop-1 doesn't reach) — confirmed clean by `drift_check.py` first,
then the snapshot updated in place, the same "correct yourself in
public" pattern that file's own comment already documents for an
earlier round's `policy-execution-ledger.md` addition. Full details in
each build's own README.
