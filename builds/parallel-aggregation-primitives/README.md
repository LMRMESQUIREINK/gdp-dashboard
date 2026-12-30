# parallel-aggregation-primitives

Generalized implementations of the two sub-patterns Anthropic's own
"Building Effective Agents" names under **Parallelization**
(`anthropic.com/research/building-effective-agents`, published Dec 19
2024, confirmed as the current live page — see
`/notes/building-effective-agents-analysis.md`):

> **Sectioning**: Breaking a task into independent subtasks run in
> parallel.
> **Voting**: Running the same task multiple times to get diverse
> outputs.

## Why this, and not something else

This project already has four builds covering the article's **Routing**
pattern (`jev-pattern-router`, `contextual-bandit-router`,
`difficulty-aware-switching`, `model-modality-gate`), several builds
touching **Orchestrator-workers** territory (`dsh-thread-mandate`,
`subagent-admission-pool`, `ralph-loop-runner`), and several touching
**Evaluator-optimizer** territory (`gate-floor-checker`,
`test-integrity-guard`). **Parallelization** was the one pattern with no
standalone, reusable mechanism anywhere in `/builds/` — the only existing
instance of its "voting" half is a single hardcoded rule inside
`/builds/defender-loop-verifier/verifier.py`:

```python
def verify_crash(binary, input_path, runs=3):
    crashed = sum(1 for _ in range(runs) if detonate(binary, input_path).crashed)
    passed = crashed >= (runs // 2 + 1)
```

That's a majority vote over boolean outcomes, inlined for one specific
use (crash reproducibility) and not reusable for anything else. This
module extracts it into a real, general primitive and proves the
extraction is faithful — not just plausible — by reproducing that exact
rule's pass/fail decision for every possible crash count at `runs=3` and
`runs=5`.

## What's here

**`aggregation.py`**

- `majority_vote(outcomes, threshold_fraction=0.5)` — a value wins only
  with a vote share strictly above the threshold. A tie, or no value
  clearing the bar, returns `consensus=False, winner=None` — never an
  arbitrary pick.
- `plurality_vote(outcomes)` — winner is whichever value appears most
  often, no majority required; a plurality *tie* (two+ values sharing the
  max count) still reports no consensus.
- `weighted_vote(outcomes_with_weights)` — same no-arbitrary-pick
  discipline, but votes carry a weight (e.g. a classifier's own
  confidence) instead of counting 1 each. Rejects a zero/negative weight
  outright rather than silently ignoring it.
- `run_sections(sections, worker_fn)` — runs every section's worker
  independently; one section raising never blocks another section's
  result from being collected, which is the property that distinguishes
  sectioning from a sequential pipeline.
- `combine_sections(results, combiner_fn, require_all=True)` — by
  default refuses to combine at all if any section failed, naming
  exactly which ones (never synthesizes a final answer from a silently
  partial result set); `require_all=False` combines what succeeded but
  still names the failures explicitly in the result rather than dropping
  them unmentioned.

## Proof

`tests/test_aggregation.py`, 21/21 passing on the real run, including:

- `TestDefenderLoopVerifierReproduction` — the central proof. For every
  possible crash count at `runs=3` (0 through 3) and `runs=5` (0 through
  5), `defender_loop_verifier`'s original inline rule and the generalized
  `majority_vote()` agree exactly on pass/fail. If they disagreed, the
  extraction would be wrong, not just imprecise — this is what actually
  establishes it's a faithful generalization rather than a superficially
  similar one.
- A three-way plurality tie, an exact 50/50 majority tie, and a
  non-majority plurality (2 of 5 votes) all correctly report
  `consensus=False` rather than guessing — the same fail-closed
  discipline this project applies throughout (`policy-control-plane`'s
  default-deny, `html-ai-sanitizer`'s unclassified-field default).
- Sectioning: a worker that raises on one section input, run across
  three sections, leaves the other two sections' results intact and
  collected — proving independence, not just absence of a crash.
- Combining: `require_all=True` refuses outright and names the failed
  section when one fails; `require_all=False` combines the rest and
  still names what was excluded.

No bug was found in this build's own first draft — every test passed on
the first real run, stated plainly rather than manufactured.

## Deliberately not built this round

- Wiring this into `defender-loop-verifier` itself (replacing its inline
  rule with a call to `majority_vote`) — the inline version works and is
  already shipped and tested; swapping it out would be a refactor with no
  new capability, not something this round's source asked for.
- The **Orchestrator-workers** and **Evaluator-optimizer** patterns —
  real, named next moves, each closer to an existing build
  (`dsh-thread-mandate`/`ralph-loop-runner` and
  `gate-floor-checker`/`test-integrity-guard` respectively) than
  Parallelization was, left unbuilt in favor of shipping one clean
  mechanism well rather than three rushed ones.
- A live multi-model "run the same prompt 3 times and vote" demo — this
  sandbox has no live model access (the standing restriction documented
  throughout this project); the primitives here are model-agnostic by
  design so they work on any outcome a caller supplies, live-model or not.
