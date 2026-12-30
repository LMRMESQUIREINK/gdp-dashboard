# dsh-thread-mandate

A real, standalone, dependency-free Python reimplementation of the one
mechanism in `deepseek-ai/dsh-superagent-prototype` that is both genuinely
new to this project and fully specified enough to build for real: **Thread
Subscription fan-out**, and the **Policy / Eval / Mandate** authorization
split that keeps "who may act" separate from "who gets to see what."
Analyzed from a pasted Medium article plus the real linked repo in
`/notes/dsh-superagent-analysis.md`.

## What this is NOT

Not a port of dsh-superagent's actual product -- that needs a live GitHub
App, a live Feishu bot, and a live model, none available here. Not the
Router/Worker dispatch loop itself either (no model call exists in this
build). This is the real repo's own `docs/001-domain.md` domain model,
read directly and reimplemented independently from its concept table and
its "Rejected concepts" table -- not copied from the real TypeScript
source (`src/core/*.ts`), which this build never needed to read line by
line once the domain model's own prose rules were clear enough to
reimplement from.

## The real finding this build operationalizes

The Medium article frames DSH's Router/Worker split as better than a
main-agent-coordinates-subagents pattern because "Workers... perceive
conflicts by subscribing to the same Thread" rather than needing central
coordination. Read against the real repo's own domain-model document,
that line understates how deliberate the design actually is: **Subscription
has no admission check at all** -- "A matching Trigger fans out to every
live subscribed Ticket, with no check of who sent it" -- while
**authorization (Mandate) is a separate concept Eval alone can grant**. The
real repo's own "Rejected concepts" table states the reasoning explicitly:
*"Admission checks on Subscriptions" was rejected because "A Subscription
covers the whole Thread; the Mandate separates authorization from
context."* That's the actual mechanism making decentralized conflict
perception safe: a Worker-equivalent can see everything happening on a
Thread it's subscribed to, for free, with no risk of that visibility
quietly becoming new authority, because nothing about Subscription ever
touches a Mandate.

A second real, separately-stated rule closes a gap a naive version of this
idea would have: an ended Ticket's Subscriptions stay alive, and **a
person's message resumes it under its original Mandate with no new
Eval** -- but **a bot or CI message reaching the same subscription does
not resume it at all** ("messages from bots and CI do not reach it, since
its Executor reads its Threads again when it resumes"). Without that
actor-kind distinction, an ended Ticket sitting on a busy CI-heavy Thread
would resume constantly on noise it was never asked to act on again.

A third rule, read from the same table, distinguishes two mechanisms this
build keeps genuinely separate rather than conflating: a person's explicit
**stop** withdraws a Mandate outright, while a **Policy version that no
longer grants a Mandate's scope** also revokes it -- but only when that
Mandate is *revalidated*, which the real repo states happens specifically
"before an ended Ticket resumes," never retroactively against a Ticket
that's still running. "A Policy change on a live Ticket... does not revoke
Mandates" is itself a named rejected-concept entry ("Cancelling running
Tickets on a Policy change" -- rejected: "A cancelled change leaves
half-finished work; the change is recorded and delivered instead").

## Checked `/builds/` first

`/builds/fingerprinted-ledger-prereg/` (from a different source,
`FareedKhan-dev/dynamic-workflow-agents`) already covers a Lead/Worker
runtime's request-fingerprinting and pre-registered-hypothesis mechanisms
-- a different concern (caching/replay/anti-p-hacking, not authorization or
decentralized conflict perception). `/builds/policy-control-plane/`
already covers a three-effect (`ALLOW`/`DENY`/`REQUIRES_APPROVAL`) policy
evaluator with payload-hash-bound human approval -- a different shape of
governance problem (gating a single tool call, not managing a Ticket's
authorization lifecycle across resumes). `/builds/agent-checkpoint-layer/`
covers SQLite-WAL stage checkpoint/resume for a single linear workflow, not
many-to-many Thread/Ticket subscription. `/builds/orchestration-decision-
engine/` covers a single-agent Observe-Evaluate-Choose-Execute-Verify retry
loop, not multi-worker conflict perception. None of them implement
Subscription-based fan-out or a Mandate that survives a Ticket's end and is
only revalidated on resume -- a genuinely new gap.

## What's built

### `eval_gate.py` and `assessment.py` -- the real two-layer Eval, gate built, assessment's interface typed

Real repo: *"Eval -- The judgement on a batch of Triggers, in two layers:
gate and assessment... Gate -- The deterministic first layer of Eval: who
may originate work, and with what strength... Assessment -- The model's
judgement during Eval."* The README above originally said Eval itself was
"read and credited... but not reimplemented" -- that's now only true of
the model call inside the assessment layer; the gate layer is built and
tested, and the assessment layer's typed contract is too.

`eval_gate.py`'s `run_gate_eval(batch, policy, gate_rules, *,
expired_attempts=0, assessor=None)` takes an `EvalBatch` straight off
`Thread.start_eval()` and produces a real `EvalResult` (`decision`,
`mandate`, `strength`, `matched_scope`, `reason`). `accept_ticket()` and
`apply_stop()` are the two things an `EvalResult` is ever used for: create
a real, Subscription-fan-out-ready `Ticket` on `ACCEPT`, or withdraw a
targeted `Ticket`'s `Mandate` on `STOP`.

`assessment.py` closes a real gap in the gate-only version: with no
assessment layer, `run_gate_eval()` returned `IGNORE` the instant no gate
rule matched -- collapsing "no deterministic rule exists" into the same
bare decision as "a real assessment layer was consulted and declined,"
even though the real repo's Strength group (`explicit`/`inferred`) implies
these are different situations: only the assessment layer can ever grant
`inferred` strength (a gate rule only ever grants `explicit`), so a gate
miss was never itself a reason to stop looking. `AssessmentRequest`/
`AssessmentResult`/`Assessor` (a plain `Callable[[AssessmentRequest],
AssessmentResult]`) are the typed contract an assessor would plug into;
`EvalResult.reason` now distinguishes, in plain text, "no gate rule
matched; no assessment layer is configured" from "no gate rule matched;
assessment layer was consulted and declined." **No live model
implementation of an `Assessor` exists in this sandbox** -- the same
standing restriction as every other build here needing a live model call.
`test_assessment.py` exercises the real hand-off with a scripted stand-in
assessor, same mocking convention this project uses throughout for a
model-dependent component.

An assessor is held to exactly the same check the gate layer already
enforces for its own rules: it can name an `ACCEPT`/`STOP` scope, but that
scope still has to be one the *current* `Policy` grants, or it's refused
and falls through to the real `IGNORE`. A matching gate rule always
decides the batch *without ever calling the assessor at all* -- proven
directly in the test by a call-counter assessor that's wired in but never
invoked when the gate layer already matched.

```bash
python3 test_eval_gate.py      # 22/22
python3 test_assessment.py     # 20/20
```

### `assessor_tfidf.py` -- a REAL `Assessor`, not a scripted stand-in

`assessment.py`'s own docstring stated plainly that no live `Assessor`
implementation exists in this sandbox -- `test_assessment.py` only ever
exercises the hand-off mechanism with a scripted callable. This closes
that gap for real, using the one "judgment without a live model"
mechanism this project already has proven: `judge/` (copied in
unmodified from `/builds/jev-pattern-router/`, this project's standard
cross-build snapshot convention), a TF-IDF + logistic-regression
`TrainedJudge` in place of a real Jev/LLM call this sandbox cannot make
(no huggingface.co access, no live Anthropic key -- the exact same
restriction `judge/judge.py`'s own docstring already states).

`TfidfAssessor` combines two of `judge/primitives.py`'s real question
types the exact way `judge/router_demo.py` already combines them (a
Choice classification layered with a Noul check, not a new pattern
invented here): `category` (Choice -- which known scope, or a
`"decline"` sentinel, is this Trigger's `payload` text about?) and
`stop` (Noul -- is this asking to halt/withdraw work already under that
scope, rather than start new work?). A high `stop` probability turns an
otherwise-ACCEPT pick into a STOP for that same scope. `run_gate_eval()`
already re-checks `policy.grants(assessment.scope)`; this module adds
one more, earlier honesty check: a predicted scope that isn't even among
this call's own `gate_declined_scopes` is declined here too, rather than
confidently naming a scope the batch was never actually asked about.

Trained once, demo-scoped, on `assessor_training_data.TRAIN` --
matching `test_eval_gate.py`/`test_assessment.py`'s own two scope names
(`"repo:fix-bugs"`, `"repo:triage"`), same convention as
`judge/router_demo.py`'s own "one hardcoded category set" scope. This
is **not** a fully general classifier that works against arbitrary
scopes it never saw in training -- the same honest limit
`judge/judge.py` already states about itself (no semantic
understanding beyond its labeled examples).

```bash
python3 -m pip install -r requirements.txt   # scikit-learn, this
                                              # build's only dependency
python3 test_assessor_tfidf.py               # 18/18
```

`test_assessor_tfidf.py` runs every held-out `assessor_training_data.TEST`
example through the REAL end-to-end `run_gate_eval(assessor=TfidfAssessor(...))`
path (not a direct classifier call), and proves: a real ACCEPT grants a
real Mandate with `INFERRED` strength; a real STOP names the exact scope
being withdrawn and carries no Mandate; a real decline on out-of-domain
text; a matching gate rule still decides without ever consulting the
real assessor (reconfirming `test_assessment.py`'s own property, this
time with a real classifier wired in rather than a scripted stand-in);
a batch with no textual payload declines cleanly rather than crashing;
and the assessor's own declined-scope honesty check, tested directly.

**A real, honestly-reported generalization-gap finding, not a bug fixed
by loosening a threshold**: held-out accuracy is 4/5, not 5/5. One
example ("stop sorting the backlog, wait until tomorrow") measures a
real stop probability of only 0.38 against the 0.70 floor -- a less
direct phrasing than the training examples' own "pause"/"halt"/"cancel"
verbs. Per this project's own stated rule for this exact classifier
(`judge/judge.py`'s module docstring, carried over from
`/builds/jev-pattern-router/`'s README: "don't reword a question or
retune a threshold to fix one disliked example"), the threshold was
**not** lowered to force this one case to pass -- the miss is reported
as information in the test's own output and the aggregate `>=4/5` bar
is asserted instead, the same discipline `jev-pattern-router`'s own
`test_judge.py` already applies to its own held-out set.

### `thread_mandate.py`

- `Trigger` -- one immutable event, carrying an `ActorKind` (`PERSON`,
  `BOT`, or `CI`), matching the real repo's own actor-kind distinction.
- `Policy` -- a versioned set of granted scopes.
- `Mandate` -- immutable except for one state transition (`withdraw()`,
  called only by a person's explicit stop); `revalidate(policy)` raises
  `MandateRevoked` if the *current* Policy no longer grants the Mandate's
  scope, even if it was valid under the Policy version it was created
  under.
- `Ticket` -- `stop()` withdraws its Mandate and marks it permanently
  unreachable; `receive_context()` is the one thing Subscription fan-out
  ever does to a Ticket, and it never raises, never checks authorization,
  and never triggers an Eval.
- `Thread` -- holds Subscriptions (many Tickets to one Thread, matching the
  real repo's rejected "at most one live Ticket per Thread" rule),
  `ingest()` fans a Trigger out to every live subscribed Ticket with no
  admission check, and `start_eval()`/`end_eval()` enforce at-most-one-
  running-Eval-per-Thread, merging Triggers that arrive mid-Eval into the
  *next* batch rather than the one already taken.

## Verification

```bash
python3 test_thread_mandate.py
```

16/16 checks pass on the real run, each one a direct, named reproduction
of a specific rule or rejected-concept entry from the real repo's
`docs/001-domain.md` (quoted in both the module's docstrings and the test
labels, so a failure here means a real disagreement with the source, not
an arbitrary synthetic expectation):

- Fan-out with zero admission check.
- Two independently-subscribed Tickets perceiving the same Trigger with no
  central coordinator -- the actual "perceive conflicts by subscribing to
  the same Thread" mechanism the source article names.
- Fan-out never triggers a fresh Eval.
- A stopped Ticket receives nothing further, and its Mandate is withdrawn.
- An ended Ticket resumes under its *original* Mandate on a person's
  message, but a bot/CI message on the same subscription does not resume
  it at all.
- A Ticket ending normally (not via `stop()`) leaves its Mandate intact.
- A Policy that no longer grants a Mandate's scope revokes it on
  revalidation -- a mechanism kept structurally distinct from a person's
  stop (the test asserts the Mandate was never *withdrawn*, only
  *revoked by revalidation*).
- A Policy change never retroactively touches a still-running Ticket's
  Mandate.
- At most one Eval runs on a Thread at a time; a second `start_eval()`
  call while one is running raises.
- A Trigger arriving mid-Eval lands in the *next* batch, not the one
  already taken.

**No bug found in this build's own first draft** -- all 16 checks passed
on the first real run, stated plainly rather than manufactured. (One
typo was caught and fixed before the first run: several docstrings in
the first draft of `thread_mandate.py` closed with four quote characters
instead of three, a straightforward syntax error caught immediately by
`python3 -c "import ast; ast.parse(...)"` before any test was written.)

## What's deliberately not built here

A live `Assessor` backed by the real Jev/LLM mechanism `assessment.py`
describes -- a transformer reading a question's criteria in natural
language with no training needed per question -- needs a real model
API, the same standing restriction as every other build in this
project needing one. `assessor_tfidf.py`'s `TfidfAssessor` is a real,
working `Assessor` (see above), but a genuinely different, much
simpler mechanism: a small trained classifier with no built-in
semantic understanding beyond its own labeled examples, not a
reproduction of Jev's actual contract-free generalization. This
project already has adjacent
governance mechanisms (`/builds/policy-control-plane/`,
`/builds/agent-checkpoint-layer/`) covering related ground from different
source articles, so a second, redundant general-purpose policy engine
wasn't built here either -- `eval_gate.py`'s `GateRule` is deliberately
narrow (originate/stop scopes keyed to actor names), matching only what
the real repo's own Gate concept actually is.

The real GitHub/Feishu Source implementations, the panel UI, and the
actual DeepSeek Harness Executor integration are all out of scope here --
none are testable from this sandbox without a live GitHub App or a live
DSH runtime, and none of them is the generalizable mechanism this build
set out to extract.

## Where this is used elsewhere in the project

`/builds/interface-lift-toolkit/thread_gate_tool.py` copies
`thread_mandate.py` and `eval_gate.py` in unmodified (this project's
standard cross-build convention: a static, point-in-time snapshot, not a
live sync -- that copy does not carry this round's `assessment.py`
addition, since the toolkit's gate wiring has no present need for it) and
wires `run_gate_eval()`/`accept_ticket()`/`apply_stop()` onto that
toolkit's real `ToolRegistry`, so a Ticket's Mandate genuinely gates real
tool dispatch (`prop_firm_size_check`) rather than staying a standalone
demo. See that build's own README/`okf_knowledge/` bundle for the details.
