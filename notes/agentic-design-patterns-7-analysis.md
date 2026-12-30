# Analysis: "7 Agentic AI Design Patterns for Building Reliable, Autonomous Multi-Agent Systems"

**Source**: a pasted Medium article by DhanushKumar
(medium.com/@danushidk507) — a fourth source from this author in this
project, confirmed genuinely new by grepping `CLAUDE.md`'s own status
log for "DhanushKumar" before touching anything (the three prior
sources are "Memory Engineering for AI Agents," "Building
Self-Improving AI Applications with Harness²," and "Agentic AI
Software Factories"; none of them is this article).

## What the source is

A conceptual architecture piece, not a benchmark or a vendor pitch:
seven named patterns for making multi-agent systems reliable over
long-running, multi-hour workflows, each with real, complete,
runnable Python or SQL shown directly in the article (not a vague
sketch). No external citations, benchmark figures, or dated claims
appear anywhere in the text — the named technologies (PostgreSQL,
Redis, Celery, Kubernetes, OpenTelemetry, Kafka, RabbitMQ) are all
well-known, real, and used in their ordinary senses, so there was
nothing to web-search or fact-check this round; the real verification
surface was internal consistency of the shown code and formulas, and
mapping every pattern against this project's own `/builds/` before
deciding whether to build anything.

## The seven patterns, checked against this project's own portfolio

1. **Fan-Out** — a coordinator distributes the same problem across
   several agents, each given a different strategy, and evaluates the
   results. Checked `/builds/subagent-admission-pool/` (admission
   control / capacity limiting for concurrently-running children — a
   different concern, not strategy diversity or result evaluation) and
   `/builds/active-falsification-harness/` (CEM-guided vs. uniform
   sampling — closer in spirit but a statistical sampling technique,
   not a multi-strategy coordinator pattern). Nothing in this project
   implements "N strategies, N agents, evaluate and pick the best" as
   a named mechanism. Not built this round — a real, well-specified
   candidate for a future round, but not the one this round focused
   on.

2. **Disposable Workers** — short-lived workers claim one task from a
   shared queue (`SELECT ... FOR UPDATE SKIP LOCKED`), execute it with
   a fresh context, persist a structured result, and terminate.
   Checked `/builds/ralph-loop-runner/`'s `RalphTaskStore` (a durable
   SQLite+WAL task list, but single-consumer — it picks exactly one
   task per pass, not designed for N concurrent workers racing to
   claim distinct tasks safely) and `/builds/agent-checkpoint-layer/`
   (checkpoints one linear workflow's own stages, not a task queue at
   all). The specific atomic-claim-without-double-processing mechanism
   isn't built anywhere in this project. A real, distinct candidate
   for a future round — not built this round.

3. **Cross-Agent Verification** — an independent agent checks a
   producer's claim against evidence and artifacts rather than
   re-reading the producer's own conclusions, built on a structured
   claim/evidence/artifacts handoff (`build_verification_request()`)
   with explicit verification requirements (check evidence
   authenticity, determine whether evidence supports the claim, search
   for counterexamples, reproduce independently). **This is already
   built**, from this project's own prior round on a closely related
   article by the same author ("Agentic AI Software Factories"):
   `/builds/test-integrity-guard/independent_verification_check.py`
   classifies a reviewer's evidence into `CLAIM`/`ARTIFACT_READ`/
   `EXECUTED_CHECK` and distinguishes a genuinely independent check
   (different tool or target) from a duplicate rerun — the same
   distinction this article's own "does the evidence actually exist...
   can the result be independently reproduced" checklist describes.
   That mechanism was extended with two more follow-ups just last
   round (`combined_review_risk.py`, `evidence_collector.py`) and
   wired into `/builds/policy-control-plane/`'s real governance
   pipeline (`policy/review_gate.py`). Not rebuilt — this is now the
   third time this author's own article series has independently
   converged on the exact same mechanism this project already has a
   real, tested implementation of.

4. **External State Store** — a database (not the LLM context window)
   as the source of truth for structured entities and relationships,
   with deterministic deduplication (a unique-key constraint) instead
   of asking an LLM whether two records represent the same thing.
   Checked `/builds/fingerprinted-ledger-prereg/` and
   `/builds/run-terminal-ledger/` (both do deterministic, hash-based
   idempotent confirmation — close in spirit to "the application
   enforces identity, not the model's judgment" — but neither
   implements the entity-plus-relationship graph model this article
   describes) and `/builds/agent-memory-layer/`'s
   `persistence.SQLiteMemoryStore` (a real durable store, but for
   preference/fact memory records with a lifecycle, not a general
   entity/relationship graph). Partial overlap, not a full match — not
   built this round.

5. **Event-Driven Wake** — a planner stays inactive until a database
   change fires an event (PostgreSQL `LISTEN`/`NOTIFY`, Redis Pub/Sub,
   or a message broker), with debouncing (grouping several events
   within a short window into one wake) and idempotent event handling.
   Checked `/builds/managed-session-log/` (a durable, append-only
   session event log with `emit_event`/`get_events`/`wake` primitives
   — genuinely close, built from a different, earlier Anthropic
   engineering article — but it doesn't debounce multiple events into
   one planner wake, which is this article's own specific addition).
   A real, narrow gap (just the debouncing layer on top of an
   already-built event log) — not built this round, left as a
   same-day-scale next move.

6. **Difficulty-Aware Switching** — a Task Difficulty Index (TDI)
   computed from four normalized signals, used to pick between
   depth-first execution, breadth-first fan-out, or an LLM-assisted
   decision in the ambiguous middle. Checked `/builds/jev-pattern-
   router/` (confidence-gated escalation for a safety decision —
   different domain, same "threshold on a computed score" shape) and
   `/builds/orchestration-decision-engine/` (a general Observe-
   Evaluate-Choose-Execute-Verify loop with pluggable rule conditions
   — doesn't compute a specific difficulty index or choose between
   exploration breadth). Nothing in this project implements this
   specific, fully-specified formula-plus-thresholds mechanism. **This
   is the pattern built this round** — see
   `/builds/difficulty-aware-switching/`.

7. **Episodic Memory** — task-type-keyed records of attempted
   approach, outcome, failure reason, and suggested alternative,
   retrieved before executing a similar task to avoid repeating known
   mistakes. Checked `/builds/agent-memory-layer/` carefully, since
   it's the closest existing candidate: that build's real mechanism is
   subject-scoped standing preference/fact memories with a lifecycle
   (`RAW→ACTIVE→CONFIRMED→SUPERSEDED→STALE→ARCHIVED→FORGOTTEN`) and
   Generative-Agents-style recency/importance/relevance scoring — a
   genuinely different shape of content (what the user prefers, not
   what went wrong on a past attempt at a task type) and a different
   retrieval trigger (recalling a standing preference vs. consulting
   lessons learned before attempting a similar task again). A real,
   distinct gap — not built this round, named as the strongest
   remaining candidate for a future round.

## What was built

`/builds/difficulty-aware-switching/` — a faithful reimplementation of
pattern 6's TDI formula and selection thresholds (including the exact
boundary behavior: landing precisely on 0.3 or 0.7 stays in the
ambiguous band, not the adjacent category), plus two real additions
the article names as needed but never builds a mechanism for: a
`TaskDifficultyTracker` that stores every evaluation for a task and
detects when the *selected strategy itself* changes between
re-evaluations (the article's own "TDI should be recalculated after
meaningful execution steps"), and a `CalibrationLog` that reports the
observed failure rate per strategy as a measurement a human can act
on — deliberately not an auto-tuner, since the article names the
discipline of tracking outcomes but never specifies a calibration
algorithm, and inventing a sophisticated one would overstep what the
source actually describes.

28/28 tests pass, including the article's own formula reproduced
exactly against two hand-computed signal sets, the exact ambiguous-
band boundary behavior at 0.3 and 0.7, and a direct reproduction of
the article's own named scenario (a task that re-evaluates from
breadth-first into depth-first territory after a simulated
"discovery"). One real bug was found and fixed in this round's own
test fixture (not the module) — see the build's README for the exact
numbers.

Deliberately kept distinct from `/builds/contextual-bandit-router/`:
that build is a genuine self-adjusting Thompson-sampling bandit; TDI
is the opposite — a fixed, human-readable formula meant to be
hand-calibrated by a person reading the calibration log, never a
self-adjusting model. Conflating the two in the write-up would
misrepresent what the source actually proposes.
