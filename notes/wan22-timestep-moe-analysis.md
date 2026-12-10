# Analysis: `Wan-Video/Wan2.2` (github.com/Wan-Video/Wan2.2)

Source: a bare repo link, given with no accompanying instruction — per
this project's standing convention, the link itself is the instruction
to run the deep-analysis-and-ship loop.

## Measured first

Cloned fresh (`git clone --depth 1`, commit `1ea34ff`, dated 2026-09-21
— real but a few months old relative to several other repos this
project has recently analyzed). Apache-2.0-licensed, Alibaba's "Wan"
video-generation model family (Wan2.2: T2V/I2V/TI2V, plus Wan2.2-S2V
and Wan2.2-Animate), with a real linked paper (arXiv:2503.20314), real
HuggingFace/ModelScope organizations, and real third-party integration
(ComfyUI, Diffusers, several named community projects including
`vipshop/cache-dit`, a *different* caching layer for the same model
family — noted as a tangential connection to this project's immediately
preceding ComfyUI round, not pursued further this round).

## The mechanism read and verified

The README's own "Effective MoE Architecture" bullet — "separating the
denoising process cross timesteps with specialized powerful expert
models" — was checked by reading `wan/text2video.py`'s
`_prepare_model_for_timestep` and the surrounding sampling loop
directly, rather than taken at face value.

**A real, worth-stating precision point, not an error**: "MoE" here
does not mean the usual transformer-literature sense (a learned,
per-token gating network choosing among several experts, as in e.g.
Mixtral). It's a fixed, single scalar threshold — `boundary`, a tuned
config constant (`0.875` for T2V-A14B, `0.900` for I2V-A14B, both
confirmed directly in `wan/configs/wan_t2v_A14B.py`/
`wan_i2v_A14B.py`, as a fraction of `num_train_timesteps = 1000` from
`shared_config.py`) — that assigns exactly **two** experts across a
diffusion denoising trajectory: a `high_noise_model` for timesteps at
or above the boundary, a `low_noise_model` below it. Confirmed exactly:
`if t.item() >= boundary: required_model_name = 'high_noise_model'`.
A much simpler and cheaper mechanism than the term "MoE" usually
implies, and the README's own wording ("specialized... expert
models") is accurate to it, just easy to over-read given the term's
more common meaning elsewhere.

Two more details, both confirmed by reading the real code rather than
inferred: the classifier-free-guidance scale is selected by the exact
same `>=` comparison, from a 2-element tuple whose own in-line comment
states the convention explicitly —
`sample_guide_scale = (3.0, 4.0)  # low noise, high noise` — so the
expert split and the guidance-scale split are always in lockstep,
never independently misaligned, confirmed directly at
`sample_guide_scale = guide_scale[1] if t.item() >= boundary else
guide_scale[0]`. And with `offload_model=True`, the real code checks
each expert's *current* device before moving it
(`if next(...).parameters()).device.type == 'cuda': ... .to('cpu')`),
so a run of consecutive denoising steps within one regime causes zero
redundant transfers, not one swap per step — the mechanism that lets a
model shipping two full ~14B-parameter expert networks (the A14B
variants) run on a consumer GPU (the README names the RTX 4090) that
could never hold both experts resident at once.

Not independently verified: the README's own "+65.6% more images and
+83.2% more videos" training-data claim (vs. Wan2.1) and the "one of
the fastest 720P@24fps models" performance claim — both would need the
actual model weights and a benchmark GPU, neither available in this
sandbox; reported as source-stated, the same standing treatment this
project gives every unverifiable vendor-capability claim.

## Checked `/builds/` before deciding whether to build

Nothing in this project implements a timestep/threshold-based
model-switching scheduler with per-regime parameter selection and a
memory-constrained residency swap. The nearest adjacent builds
(`account-headroom-monitor`, `adaptive-refresh-policy`,
`dag-memoization-cache` from the immediately preceding round) each deal
with thresholds, offload-style device swaps, or caching individually,
but none combine a boundary-based two-way router, a locked-step
per-regime parameter split, and an idempotent swap manager into one
mechanism. Genuinely new.

## Built

`/builds/timestep-moe-scheduler/` — see that build's own README for
the full writeup, including a real bug found and fixed in this round's
own first-draft tests (not the module): three tests mispredicted the
real transfer-log arithmetic, having forgotten that one "swap" is two
log entries (the old expert off, the new one on), not one — caught
immediately by the first real run disagreeing with the hand-computed
numbers, fixed by recomputing the correct formula rather than loosening
the module's own correct, idempotent behavior. 14/14 tests pass,
including the real inclusive boundary comparison at the exact
threshold, two real model families' different boundary constants
routing an identical timestep to different regimes, the guidance-scale
split proven locked in lockstep with the expert split across a
timestep sweep, zero redundant transfers across 20 consecutive same-
regime calls, and the corrected crossing-count arithmetic verified
against both a realistic 40-step monotonic T2V-A14B-shaped trajectory
and a deliberately adversarial oscillating sequence.

Deliberately not built: the actual diffusion transformer/VAE/sampling
solver (no GPU workload in this sandbox, and the point of this round
is the routing/scheduling mechanism, not a video model) and the
README's own training-data/performance claims, neither independently
reproducible from here.
