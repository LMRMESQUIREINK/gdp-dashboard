# Noise-Adaptive Speedup Gate

A standalone, dependency-free Python reimplementation of two real,
independently-verified statistical mechanisms from **Fast Anything V4**
(`EL4CTEO/fast-anything`) — a real, actively-developed CLI performance-
profiling tool. Full analysis: `/notes/fast-anything-analysis.md`.

## Authenticity checked before anything else

`git ls-remote https://github.com/EL4CTEO/fast-anything.git` returned
real refs (several active branches), and the npm registry's own JSON
(`https://registry.npmjs.org/@el4cteo/fast-anything`) confirmed
`dist-tags.latest == "4.0.1"` with a real version history
(`3.1.0`→`3.1.1`→`3.2.0`→`3.5.0`→`4.0.1`) — matching the uploaded
source's own `package.json` exactly. `crates.io`'s API returned a 403
when queried directly from this sandbox, a likely egress restriction
(consistent with this project's long-documented blocked-domain list);
its `fast-anything` crate publication claim is left unconfirmed rather
than disputed.

## What this closes

The real tool's own headline claim ("the trial cannot qualify as a
verified speedup" if results disagree or are too noisy) rests on two
mechanisms, both read in full from `crates/fa-stats/src/`:

1. **`bootstrap.rs`/`verdict.rs` — a noise-adaptive significance gate.**
   Rather than gating a before/after timing comparison against a FIXED
   threshold, it gates against one computed LIVE, in the same session,
   from a genuine A/A comparison: more runs of the unchanged base code
   (the "control"). `noise()` measures how far two sets of runs of the
   SAME code land from each other on this machine, right now; `decide()`
   then requires the WHOLE 95% bootstrap interval of the candidate's
   speedup to clear both that noise floor and a separately-configured
   minimum-gain floor. A noisy machine needs a bigger measured gap
   before anything is called "faster"; a quiet one needs less.

2. **`schedule.rs` — a counterbalanced interleaving scheduler.**
   `interleave()`/`interleave_seeded()` decide the ORDER base/candidate/
   control runs are taken in, specifically to defeat a cold-start
   warm-up penalty landing unevenly on whichever side runs first, and a
   monotonic drift (thermal throttling, rising background load) landing
   unevenly on whichever side runs later. The six-permutation table is
   built from pairs that are exact reversals of each other (`ABC`/`CBA`,
   `BCA`/`ACB`, `CAB`/`BAC`), so over a full six-round block every side
   sits in every slot position exactly twice — proven directly below,
   reproducing the real source's own exact documented pattern string
   (`"ABCCBABCAACBCABBAC"`), not just asserted.

## Checked against this project's own `/builds/paired-bootstrap-ratchet/` first

That earlier build (from a different source, Fareed Khan's
`agentic-warehouse-analyst`) is a **paired** bootstrap of per-item
deltas against a **fixed zero boundary** (`ci_lo > 0` for "significantly
improved"). This mechanism is an **independent two-sample** bootstrap
of a **ratio of medians** against a boundary that **moves with how
noisy the machine actually is this session** — the right shape for "did
this whole-command wall-clock measurement actually get faster," not
"did this specific paired metric improve." Grepped `/builds/` and
`/notes/` for `interleav`/`counterbalanc`/`noise.adaptive`/`a/a
comparison` before building — the one hit (`sequential-numbering-guard`)
was an unrelated use of "interleaving" describing thread-race timing in
a concurrency test, confirmed by reading the line in context.

## Determinism

This module is internally deterministic given a seed (same seed →
same answer within this reimplementation), using Python's own `random`
module for resampling — it does **not** claim bit-for-bit agreement
with the real tool's own numbers (Rust's `fastrand` RNG is not
reproduced). `mix()` is ported faithfully (a splitmix64-style mixing
step matching the real source's bit operations), and its own
reproducibility/distinctness properties are tested directly.

## Proof, not just plausibility

`test_speedup_gate.py` reproduces the real `fa-stats` test suite's own
named scenarios as real, numeric assertions, including:

- The real pinned pattern string, `interleave(6, True)` → exact match
  on `"ABCCBABCAACBCABBAC"`.
- Every `decide()` scenario from the real Rust tests: identical samples
  → `Same`/speedup 1.0; a clear 2× speedup → `Faster` with a tight CI; a
  2% difference under 5% noise → `Same`; a minimum-gain floor that the
  WHOLE interval (not just the point estimate) must clear; a minimum
  gain that can never be met → never `Faster`; one wild run on either
  side not flipping an otherwise-same-code verdict; fewer than
  `MIN_RUNS` usable runs → `Same`/not judged/asks for more; a fully
  broken side → `Same`/not judged/does **not** ask for more (more runs
  won't fix a broken timer).
- A real 500-seed-per-case **Monte Carlo false-alarm-rate check**: an
  honest A/A comparison (no real difference) across three noise
  profiles stays under a 5% false-positive rate for both `Faster` and
  `Slower`, and under the real tool's usual 3% minimum-gain floor, false
  alarms drop to ≤10/500 — the same "does the mechanism actually work"
  proof discipline as this project's `active-falsification-harness`
  (CEM vs. uniform sampling).
- A real **statistical-power** check: a genuine 15% speedup, with
  realistic per-run noise, is correctly found `Faster` in ≥150/200
  trials.
- Every counterbalance property for `interleave()`/`interleave_seeded()`:
  every side appears exactly the asked number of times, every round
  takes each side once, no side is systematically first or last, the
  average slot position is exactly equal across sides over a full block,
  a seeded order rotates who goes first across many sessions, and a
  seeded order stays reproducible for a fixed seed.

**2751/2751 checks pass on the real run** (the count includes many
parametrized sub-checks across seeds/run-counts). No bug was found in
this build's own first draft — stated plainly rather than manufactured.

## Usage

```python
from speedup_gate import decide, interleave_seeded

order = interleave_seeded(runs_per_side=7, with_control=True, seed=42)
# drive your own measurement loop in this exact order, then:

base_wall_times = [...]       # 7 runs of the original code
candidate_wall_times = [...]  # 7 runs of the changed code
control_wall_times = [...]    # 7 more runs of the original code (noise control)

d = decide(base_wall_times, candidate_wall_times, control_wall_times, min_gain=0.03, seed=1)
print(d.standing, d.speedup, d.ci_low, d.ci_high, d.noise, d.judged, d.more_runs_may_decide)
```

## Deliberately not built

- The real tool's own CLI/MCP/profiler/skills surface (`fast-anything
  scan`, `fast-anything mcp`, the four shipped `skills/*/SKILL.md`
  files) — this round extracted the one generalizable statistical
  mechanism, not a clone of the vendor's own instance, per this
  project's established "extract the pattern, never build a duplicate
  of the vendor's own branded instance" discipline.
- Reproducing the real tool's own four-row benchmark table (NetworkX,
  VS Code, Pygments, Zod) or its `npm run evidence:verify` reproducibility
  claim — this sandbox has no need to run those specific workloads to
  verify the generalizable mechanism, and the source's own methodology
  (median of 11 interleaved runs) is exactly what `interleave()` and
  `decide()` together implement.
- Rust `fastrand`-bit-identical resampling — not needed for a correct,
  independently-verifiable reimplementation of the algorithm.
