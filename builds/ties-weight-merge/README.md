# TIES weight merge

A standalone, dependency-free (no torch, no numpy) Python reimplementation
of **TIES** (TRIm, Elect Sign, Merge) model-weight merging, read from the
full published article behind `FareedKhan-dev/memo-vs-rag`
("Building a New Kind of RAG System With No Search Step") — the direct,
fuller follow-up to this project's earlier bare-repo-link round
(see `/notes/memo-vs-rag-analysis.md`, which that round already fully
covered and extended `/builds/fingerprinted-ledger-prereg/` from).

## What this round added

The repo-only round already verified the sealed hypotheses file, its
hash, the honestly-reported primary-hypothesis loss (H2), and the
sign-flip erratum for H5b, and built `Amendment`/`decide_amended()` to
generalize that disclosed-correction pattern. This round's full article
confirms all of that directly from the primary source itself — its own
"Limits That I Faced" section states plainly: "A written erratum fixed
one rule's reversed sign before any MeMo answer was scored," independent
corroboration of a finding this project had only derived by reading the
repo's `notes/hypotheses_erratum.md` directly.

### A real, precisely-reconciled count discrepancy

The article's own figure caption reads "Eight predictions under one
seal," and its Limits section summarizes: "Two were met, the second came
out the opposite way, four stayed unresolved, and the near-copy one was
not met" (2 + 1 + 4 + 1 = 8). But the real sealed file this project
already read in full (`notes/hypotheses.md`, sha256 `a109f832...`,
re-confirmed exact) lists **nine** distinct hypothesis rows: H1, H2, H3,
H4, **H5a**, **H5b**, H6, H7, H8 — and the real per-row verdicts are
met = {H1, H7} (2), not-met-opposite = {H2} (1), **unresolved = {H3, H4,
H5a, H5b, H6} (5)**, not-met = {H8} (1), summing to **nine**, not eight.

The reconciliation is precise, not a sloppy miscount: H5a and H5b are two
separately-sealed rows with two different measures and two different
"met when" rules (H5a: does swapping the Executive lift MeMo at all; H5b:
does the Memory add *less* to the swapped Executive than to the main
one), but both resolve to "unresolved" on the real data. Narrating them
as one combined "H5" in the article's own summary reduces the total from
9 to 8 and the unresolved count from 5 to 4 — exactly the two numbers the
article states. Both the sealed file and the article's narrative are
internally correct; the article's own prose collapses a real, deliberate
two-rule split into one for readability, without saying so.

## Build decision

Checked `/builds/` first: nothing here reimplements a model-weight
merge algorithm — the nearest adjacent builds
(`weight-ablation-verifier`, `recursive-harness-primitives`) cover
ablation and harness-recursion, not merging. TIES, as the real
`memory/merge.py` implements it (read directly in the article's own
shown code, not copied), is a genuinely new, narrow, fully-specified
mechanism: for each layer, trim each model's change from the base to its
largest-magnitude entries, let the surviving entries vote on a sign per
entry, and average only the entries agreeing with that elected sign.

Built as plain `list[float]` arithmetic (one "layer" = one flat list)
rather than torch tensors — confirmed in an earlier round
(`weight-ablation-verifier`) that torch is blocked from this sandbox both
via the official CPU-wheel channel (a real 403 at the egress-proxy level)
and via plain PyPI (a stalled, non-completing download); the algorithm
itself needs nothing torch provides beyond elementwise array arithmetic,
so dropping it loses no real behavior.

## Proven

19/19 tests pass on the real run, no bug found. Includes a direct
reproduction of the article's own hand-described four-entry example
("the first entry keeps both changes and averages them, and the second
keeps only the change that agrees with the vote; trimming sets the other
two entries to zero") — the article shows this as an image with no
transcribable numbers, so the four weight values used here are this
build's own construction, chosen to reproduce exactly those three
described properties and stated plainly as such, not claimed as the
article's literal figure. Also covers: `top_fraction_mask`'s stable
tie-break (matching `torch.topk`'s own stable behavior on equal
magnitudes), density validation (`(0, 1]`), the floor-of-one-kept-entry
rounding rule, `lambda` scaling the merged delta before it's added back
onto the base, an exact sign-cancellation case (two surviving entries of
equal magnitude and opposite sign leave the base value untouched, the
same code path as full trimming to zero), a three-model majority-sign
merge, mismatched-delta-length and no-deltas error handling, and
non-mutation of the caller's `base`/`deltas` inputs.

## Deliberately not built

The real PyTorch-tensor version itself (torch confirmed blocked, as
above), the other merge method the article names alongside TIES (plain
task-arithmetic averaging, a strict subset of TIES with density=1.0 and
no sign election — trivially expressible as a one-line call to this
same module, not worth a second implementation), and the GPU
training/serving pipeline the merged Memory feeds into (needs a live
GPU and model APIs this sandbox doesn't have, the same standing
restriction as every model-dependent build in this project).
