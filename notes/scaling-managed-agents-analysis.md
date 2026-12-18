# Analysis: "Scaling Managed Agents: How Anthropic Decouples the Brain
from the Hands to Build Agents at Scale" (vijayasekhardeepak.com)

A pasted article, no accompanying instruction -- per this project's
standing convention, that is itself the instruction to run the
deep-analysis-and-ship loop.

## Source and measurement

This is a secondary write-up of a real Anthropic engineering article,
not an independent source in its own right -- so the real verification
surface is whether the secondary piece accurately reports the primary
one. Fetched the primary source directly
(`anthropic.com/engineering/managed-agents`, HTTP 200, title "Scaling
Managed Agents: Decoupling the brain from the hands") rather than
trusting the pasted summary's paraphrase.

Same author/newsletter (vijayasekhardeepak.com) already covered twice
in this project for its "N Open-Source GitHub Repositories" series
(`/notes/learning-path-12-repos-analysis.md` and Part 2); this is a
different kind of piece from that series -- a single-article technical
deep-dive, not a curated repo list.

## Claims checked directly against the primary source

- **Publish date "April 8, 2026"** -- confirmed exactly: the primary
  page itself shows "Published Apr 8, 2026." Upgraded from what would
  otherwise be a secondary-sourced date to a primary-confirmed one.
- **The pets-vs-cattle analogy** -- confirmed near-verbatim: "In the
  pets-vs-cattle analogy, a pet is a named, hand-tended individual you
  can't afford to lose, while cattle are interchangeable," with a
  section literally headed "Don't adopt a pet" and "The container
  became cattle."
- **All six function signatures** -- `execute(name, input) → string`,
  `provision({resources})`, `wake(sessionId)`, `getSession(id)`,
  `emitEvent(id, event)`, `getEvents()` -- all appear essentially
  verbatim in the primary text. This is an unusually precise piece of
  secondary technical reporting; credited directly rather than
  checked and moved past.
- **The two credential-isolation patterns** -- confirmed almost
  word-for-word: a Git access token wired into sandbox init so "Git
  push and pull work from inside the sandbox without the agent ever
  handling the token itself," and an OAuth-token vault behind "a
  dedicated proxy" for MCP tools where "the harness is never made
  aware of any credentials."
- **The Sonnet 4.5 / Opus 4.5 context-reset claim** -- confirmed, and
  the secondary piece's paraphrase ("premature task completion") loses
  a specific, vivid primary-source term worth crediting directly:
  Anthropic's own name for the phenomenon is **"context anxiety"**
  ("Claude Sonnet 4.5 would wrap up tasks prematurely as it sensed its
  context limit approaching"), and the harness's reset logic became
  unnecessary with Opus 4.5 ("the resets had become dead weight"), not
  merely "disappeared" as the secondary piece's thinner wording implies.

## A real, checkable gap: the newsletter's own "Anthropic reported the
following improvements:" sentence has nothing after it

Section 7 of the pasted article reads, verbatim: "Anthropic reported
the following improvements:" immediately followed by a new
subheading, with **no actual numbers given** -- an empty stub where a
real figure belongs. The primary source does state specific numbers in
exactly that spot: **p50 TTFT dropped roughly 60%, p95 dropped over
90%**, attributed directly to lazy container provisioning ("a session
that didn't need a container right away didn't wait for one"). This
reads as a genuine content-loss artifact from the newsletter's own
conversion process, not a deliberate omission -- the sentence
structure expects the numbers to follow and they simply aren't there.
An independent secondary source (a DEV Community write-up) separately
cites the same two figures, consistent with the primary source rather
than contradicting it.

## A precision note on "brain / hands / session" as three equal parts

The pasted article presents Brain, Hands, and Session as three
symmetrically-defined, co-equal components, each getting its own named
subsection with a parallel-structured definition. Checked directly
against the primary text, this flattens something slightly more
specific: Anthropic's own article formally names and defines three
things -- **a session** (the append-only event log), **a harness**
(the loop that calls Claude and routes tool calls), and **a sandbox**
(the execution environment) -- and only *afterward* glosses "brain" and
"hands" as informal names for groupings of those: "the 'brain' (Claude
and its harness)" and "the 'hands' (sandboxes and tools that perform
actions)." "Session" is the one term that's independently, formally
defined in both tellings; "brain" and "hands" are the primary source's
own metaphor layered on top of "harness" and "sandbox," not a fourth
and fifth component standing beside them. Not an error in the
newsletter's reporting -- a reasonable simplification for a general
audience -- but worth stating precisely rather than repeating the
three-equal-boxes framing as if it were the primary source's own
formal architecture diagram.

## The real, buildable mechanism

Checked `/builds/` first. The closest existing builds are a different
shape: `/builds/agent-checkpoint-layer/` checkpoints one linear
workflow's fixed, named stages (not an open-ended stream of arbitrary
event kinds); `/builds/policy-control-plane/policy/execution_ledger.py`
tracks a single action's `staged`/`confirmed`/`committed`/`failed`/
`unknown` status, a narrower concern than a full conversational
history with harness-controlled context projection; `/builds/
run-terminal-ledger/` is unrelated (idempotent singleton
terminal-outcome confirmation). Nothing in this project implements a
general, durable, append-only session event log with positional-slice
retrieval and genuine cross-process crash recovery.

**Built**: `/builds/managed-session-log/` -- `emit_event`/`get_events`
(a true positional slice, kind-filterable without renumbering)/
`get_session`/`wake` matching the primary source's own primitives
exactly, plus `build_context_window()` as one concrete "the harness
decides what Claude sees next" policy proving the article's central
distinction: an omitted event is never actually lost, only absent from
one particular working set. A thin `Hands.execute()`/`provision()`
interface demonstrates that a tool failure surfaces as a typed,
catchable error rather than a harness crash.

Proven with a genuine subprocess crash, not a mock: `harness_runner.py`
is killed with `os._exit(1)` right after an event's commit (exactly
what a hard container crash does), and a brand-new process later
resumes using only the durable SQLite log. **A real bug was found and
fixed while building this test, not read off the article**: the first
draft of the resume logic restarted blindly from
`last_seq // events_per_turn`, silently duplicating the interrupted
turn's step with no record that a crash had even happened. Fixed by
checking whether the last recorded event is a `tool_call` with no
matching `tool_result` -- if so, it's marked `tool_call_abandoned`
explicitly before the turn is redone, rather than silently pretended
away. 21/21 tests pass on the real run, including the honest resulting
shape of that fix (one abandoned-marker event, the interrupted turn's
`tool_call` appearing twice, every turn getting exactly one real
result).

## Deliberately not built

- The credential-isolation patterns -- already covered by this
  project's existing `/builds/policy-control-plane/
  policy/redaction_vault.py` object-capability vault in an adjacent
  domain; a second implementation would add nothing.
- TTFT/lazy-provisioning benchmarking -- the real numbers are now
  confirmed directly against the primary source, but there's no real
  workload or infrastructure in this sandbox to benchmark against, and
  fabricating one would misrepresent what was actually measured.
- A "many brains, many hands" scheduler -- the article's own described
  trade-off here is a model-reasoning question, not a mechanism with
  fixed, testable behavior.
