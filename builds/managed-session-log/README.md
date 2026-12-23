# Managed Session Log

A standalone, dependency-free Python reimplementation of the durable,
append-only session event log from Anthropic's real engineering
article, "Scaling Managed Agents: Decoupling the brain from the hands"
(anthropic.com/engineering/managed-agents, published Apr 8, 2026) --
full analysis in `/notes/scaling-managed-agents-analysis.md`.

Every primitive name and signature used here was checked directly
against the primary article (not just the pasted newsletter summary)
before this module was written: `emitEvent(id, event)`,
`getEvents()` ("positional slices of the event stream"),
`getSession(id)`, `wake(sessionId)`, `execute(name, input) → string`,
and `provision({resources})` all appear essentially verbatim in
Anthropic's own text.

## The one idea this build exists to prove

The article's own sharpest line: **"The session stores what happened.
The harness decides what Claude needs to see next."**

```python
from managed_session import SessionStore, build_context_window

store = SessionStore("session.db")
store.emit_event("s1", "tool_call", {"tool": "run_tests"})
store.emit_event("s1", "tool_result", {"ok": True})

# The harness's own policy for what the model sees next -- a tail
# window is the simplest one, built here on top of get_events():
window = build_context_window(store, "s1", tail=5)

# But nothing is ever actually lost -- get_events() can always
# retrieve what the window omitted:
full_history = store.get_events("s1")
```

`get_events()` takes a positional slice (`start`/`end` sequence
numbers, optionally filtered by `kind`) -- the harness decides which
slice to read; the store never decides for it.

## `wake()`: recovering a crashed harness with no access to its memory

```python
handle = store.wake("s1")  # a BRAND NEW process, no shared memory with the dead one
new_events = handle.events_since_wake(store)
```

Proven with a genuine subprocess crash, not a mocked one --
`harness_runner.py` is a tiny real "harness" process that
`test_managed_session.py` kills with `os._exit(1)` right after an
event's commit (exactly what a hard container crash does), then
starts over as a fresh process and resumes using only the SQLite log.

**A real bug found and fixed while writing that test, not in the
source article** -- the first draft of the resume logic blindly
restarted from `last_seq // events_per_turn`, which silently
*duplicated* the interrupted turn's tool-call step without ever
recording that a crash had happened. The fix: on resume, check whether
the last recorded event is a `tool_call` with no matching
`tool_result`. If so, that step didn't complete -- it's marked
`tool_call_abandoned` explicitly (never silently pretended away)
before the turn is redone, the same "never silently retry an ambiguous
action as if nothing happened" discipline this project already applies
to execution-outcome tracking elsewhere
(`/builds/policy-control-plane/policy/execution_ledger.py`'s
`UNKNOWN` status, reimplemented standalone here rather than imported).
`test_a_fresh_process_resumes_from_the_real_crash_point` asserts the
honest resulting shape directly: one `tool_call_abandoned` marker for
the interrupted turn, that turn's `tool_call` appearing twice (once
abandoned, once redone), and every turn getting exactly one real
`tool_result` -- never a fabricated one for the abandoned attempt.

## The "hands" side stays a thin, swappable interface

```python
from managed_session import Hands, SandboxExecutionError

hands = Hands()
hands.register("run_tests", lambda input: "5 passed")
try:
    hands.execute("run_tests", {})
except SandboxExecutionError:
    ...  # the harness catches this and reports it to the model as a
         # tool-call error -- it never becomes a harness crash
```

Credential isolation (the article's two patterns: bundling a Git token
into sandbox init, vs. an OAuth-token vault behind a dedicated proxy
for MCP tools) is **not** rebuilt here -- this project's existing
object-capability credential vault
(`/builds/policy-control-plane/policy/redaction_vault.py`'s
`PIIVault`, where each request-scoped instance holds only the tokens
it minted) already implements that exact isolation pattern in a
different, adjacent domain, and a second implementation would add
nothing.

## Checked `/builds/` first

`agent-checkpoint-layer` checkpoints one linear workflow's fixed,
named stages -- a different shape from an open-ended event stream of
arbitrary kinds. `policy-control-plane/execution_ledger.py` tracks one
action's `staged`/`confirmed`/`committed`/`failed`/`unknown` status,
not a full conversational history with harness-controlled context
projection. `run-terminal-ledger` is a different concern entirely
(idempotent singleton terminal-outcome confirmation). Nothing in this
project implements a general append-only session event log with
positional-slice retrieval and crash recovery via a brand-new process.

## Proven

```bash
python3 -m unittest test_managed_session -v
```

**21/21 tests pass**, including:

- Monotonic sequence numbers, positional slicing (`start`/`end`),
  kind-filtering that preserves true original `seq` rather than
  renumbering, and independent per-session histories.
- `wake()` reporting the true last sequence number and
  `events_since_wake()` returning only what's genuinely new.
- The context-window/full-history distinction: a tail window omits
  old events from what gets sent to the model, but `get_events()` can
  always retrieve them -- nothing is ever actually deleted.
- A hands-side failure (an unregistered tool, a tool that itself
  raises) surfacing as `SandboxExecutionError`, catchable by the
  harness without ending the session.
- The real subprocess crash-and-resume sequence above, including the
  bug this round's own first draft had and fixed.

## Deliberately not built

- The credential-isolation patterns -- already covered by
  `/builds/policy-control-plane/policy/redaction_vault.py` in an
  adjacent domain, per the discipline above.
- TTFT/lazy-provisioning measurement -- the article reports real,
  specific numbers for this (p50 TTFT down ~60%, p95 down over 90%
  after decoupling), confirmed directly against the primary source,
  but there's no workload or infrastructure in this sandbox to
  benchmark against; reproducing the number would mean inventing a
  fake benchmark rather than measuring anything real.
- A full "many brains, many hands" scheduler -- the article's own
  described trade-off (coordinating several execution environments
  needs the model to reason about where each operation runs) is a
  model-capability question, not a mechanism with fixed, testable
  behavior to reimplement.

## `compaction_loss_check.py` -- added from a different, later source

A pasted newsletter article, "Your AI Agent May Not Need Long Context"
(vijayasekhardeepak.com), covering NVIDIA's "You don't need long
context" (arXiv 2611.05306) -- see
`/notes/you-dont-need-long-context-analysis.md`, Addendum 1, the round
this extends from (also the round that built
`/builds/ai-system-design-toolkit/context_compaction_economics.py`
from the same paper, from a different, earlier source).

The article's own worked failure mode (section 6): an agent tries
three approaches to fix a database migration, each failing for a
different reason. A naive compaction keeps only "Database migration is
failing." -- every reason is gone. Its own stated lesson: "a shorter
state is useful only when it preserves the information required for
future decisions." Without the reasons, a future invocation can't tell
it already ruled those three approaches out, and may repeat them.

`check_compaction_preserves_failure_reasons()` makes that check
mechanical: given the real `FailedAttempt` records a session recorded
(action + stated reason) and the compacted text about to replace them
in the model's context, flag any attempt whose reason's significant
words are mostly absent from the compacted text -- a lexical-overlap
check, not full semantic equivalence, the same honestly-narrow
discipline this project's other grounding checks state elsewhere
(`isGroundedField()` in `ai-agent-testing-framework`).

Proven directly against the article's own two named compactions of the
same three attempts: the "bad" one (losing every reason) flags all
three; the "good" one (preserving every reason, verbatim) flags none.
A partial-loss case (2 of 3 reasons kept) flags exactly the one
dropped, not all three and not none; a reworded-but-substantively-
identical reason is correctly NOT flagged, proving this is a real
overlap check and not an exact-string match; a reason with no
significant words of its own is skipped rather than always-flagged.
8/8 tests pass, all on the first real run -- no bug found this round,
stated plainly rather than manufactured. 29/29 across the whole build
(21 prior + 8 new), zero regression.

### Extended: a live discrimination test for the module's own stated limit

From a later round's own closing next-move: the module's docstring
already claims "a reason genuinely preserved but reworded past
recognition can still false-flag here," but nothing had actually
demonstrated it. `TestHardParaphraseIsADemonstratedRealLimit` does, side
by side with the existing mild-paraphrase true-negative: a hard
paraphrase conveying the identical real-world fact in genuinely
different vocabulary (confirmed via a direct set-intersection check to
share zero significant words with the original reason, not assumed) is
false-flagged as lossy, while the mild paraphrase (same core words,
reordered/extended) correctly isn't -- the same underlying fact, two
wordings, two different verdicts, purely a function of lexical distance
from the original. 3 new tests pass (11/11 in this file, 32/32 across
the whole build, up from 29), all on the first real run.

Deliberately not built: wiring this into `build_context_window()`
itself as an automatic gate -- that would need the harness to actually
classify which past events are "failed attempts with a reason" in the
first place, a labeling job this module takes as a given input rather
than infers from raw event payloads, the same "caller supplies what it
already knows" discipline this project applies elsewhere
(`assessment.AssessmentRequest.gate_declined_scopes`,
`pitch_cost_disclosure_check`'s caller-supplied feature keyword).
