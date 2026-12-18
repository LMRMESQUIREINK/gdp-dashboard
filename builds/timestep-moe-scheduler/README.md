# timestep-moe-scheduler

A standalone, dependency-free Python reimplementation of
[Wan-Video/Wan2.2](https://github.com/Wan-Video/Wan2.2)'s real
"timestep-partitioned MoE" mechanism, analyzed in
`/notes/wan22-timestep-moe-analysis.md`. Wan2.2's real source
(`wan/text2video.py`, `wan/configs/`) was read directly, not guessed
from the README's "Effective MoE Architecture" bullet.

## The real mechanism, and the precision it's worth stating

Wan2.2's README describes its MoE innovation as "separating the
denoising process cross timesteps with specialized powerful expert
models." Read literally that could suggest the usual meaning of "MoE"
in transformer literature — a learned, per-token gating network
choosing among several experts (as in, e.g., Mixtral). The real
mechanism, confirmed by reading `_prepare_model_for_timestep` directly,
is simpler and cheaper than that: a **fixed, single scalar threshold**
(`boundary`, a tuned config constant — `0.875` for T2V-A14B, `0.900`
for I2V-A14B, both as a fraction of `num_train_timesteps = 1000`) that
assigns exactly **two** experts across a diffusion denoising
trajectory — a `high_noise_model` for early steps and a
`low_noise_model` for later ones, switched with one `>=` comparison on
the current timestep. Not a bug or a misleading claim — it's a real,
much more interpretable and much cheaper form of "MoE" than the term
usually implies, worth stating precisely rather than assumed to mean
the LLM-style version.

Two more details, both read directly in the real code rather than
inferred:

- The classifier-free-guidance scale is selected by the **exact same**
  comparison, from a 2-element tuple whose own in-line comment states
  the convention: `sample_guide_scale = (3.0, 4.0)  # low noise, high
  noise`. The expert split and the guidance-scale split can never land
  on opposite sides of the boundary for the same timestep, because
  they're the same `if t >= boundary` check applied twice.
- With offloading enabled, only the currently-needed expert sits on
  the compute device at any instant; the real code checks each
  expert's *current* device before moving it, so a run of consecutive
  steps in the same regime causes **zero** redundant transfers — not
  one swap per denoising step. This is what lets a model shipping two
  full ~14B-parameter expert networks run on a consumer GPU that could
  never hold both at once.

## What this reimplements, and what's deliberately not built

Reimplemented: `TimestepMoERouter` (the boundary comparison, including
its exact inclusive side — `t >= boundary` routes to `high_noise`),
`RegimeSplit` (the per-regime value convention, generalized beyond
just the guidance scale), `ExpertResidencyManager` (the idempotent,
check-before-move swap logic), and `TimestepMoEScheduler` tying all
three together into the one call a real sampling loop would make per
step.

Deliberately not built: the actual diffusion transformer / VAE /
sampling solver (this sandbox has no GPU workload to run, and the
point of this build is the scheduling/routing mechanism, not a video
model); and the "+65.6%/+83.2% more training data than Wan2.1" and
"fastest 720P@24fps" claims in the README, which are real vendor
performance claims this round had no way to independently reproduce
without the actual model weights and a benchmark GPU — reported as
source-stated, not verified, same standing treatment as every other
unverifiable vendor-capability claim in this project.

## A real bug found and fixed in this build's own first draft

Three of the first draft's own tests failed on the very first run — in
the TEST's arithmetic, not the module. `ExpertResidencyManager.
ensure_resident()`'s real transfer log records TWO entries per regime
crossing (moving the old expert off the device, then moving the new
one on), plus one entry for the very first, cold-start call (nothing
was resident yet to move off). The first draft of the tests predicted
"one swap = one transfer," undercounting every scenario with an actual
crossing by exactly the number of crossings. Caught immediately by the
real run disagreeing with the hand-predicted numbers (`3 != 2`,
`7 != 4`), not by inspection — fixed by recomputing the correct formula
(`1 cold-start transfer + 2 transfers per crossing`) and correcting
every affected assertion, rather than loosening the module's own
correct, idempotent behavior to match the wrong prediction.

## Proven

14/14 tests pass, including:

- The real inclusive boundary comparison, confirmed at, just above,
  and just below the exact threshold value.
- Two real model families' different boundary constants (T2V's 0.875
  vs. I2V's 0.900) routing the identical timestep to different regimes
  — proof the router isn't hardcoded to one family's number.
- The guidance-scale split locked in lockstep with the expert split
  across a sweep of timesteps, against the real `(3.0, 4.0)` tuple.
- Zero redundant transfers across 20 consecutive calls in the same
  regime, and the real crossing-count arithmetic (`1 +
  2×crossings`) verified against both a realistic monotonic
  40-step T2V-A14B-shaped denoising trajectory (one crossing) and a
  deliberately adversarial oscillating sequence (three crossings).
- An unknown regime name is rejected with a typed error rather than
  silently mis-routing to an undefined state.

## Next moves

1. **Same-day** — wire `TimestepMoEScheduler` into a small end-to-end
   simulation using `dag-memoization-cache`'s own `ChangedCache`
   convention (this project's immediately preceding round) as a stand-
   in "expensive computation" per step, to show the combined effect of
   regime-aware scheduling plus structural memoization on a toy
   pipeline.
2. **Within a week** — generalize `ExpertResidencyManager` beyond
   exactly two experts to an LRU-style N-expert residency pool with a
   fixed device capacity, closing the gap between this build's
   two-expert case and a more general MoE-with-limited-VRAM scheduler.
3. **2-3 weeks** — a real cost model: given each expert's parameter
   count and a device's real memory bandwidth, estimate the wall-clock
   transfer cost `ensure_resident()` would actually incur, so a caller
   could decide whether offloading is worth it for a given workload
   shape before running it.
