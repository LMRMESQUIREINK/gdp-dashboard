"""Pure-Python reimplementation of TIES (TRIm, Elect Sign, Merge) model-
weight merging.

Read directly from FareedKhan-dev/memo-vs-rag's own memory/merge.py, shown
in full in the article "Building a New Kind of RAG System With No Search
Step" -- independently reimplemented here, not copied, and generalized
from one PyTorch tensor at a time to one plain list[float] "layer" at a
time, so it needs no torch at all.

Why no torch: an earlier round in this project (weight-ablation-verifier)
confirmed torch is blocked from this sandbox both via the official CPU-
wheel channel (a real 403 at the egress-proxy level) and via plain PyPI
(a stalled download that never completed) -- the same restriction applies
here, and the algorithm itself needs nothing torch provides beyond
elementwise arithmetic over a 1-D array.

The algorithm, read from the real source:
  1. For each model being merged in, take its RAW change from the base
     model for this layer (delta = model - base).
  2. Trim each delta down to its `density` share of entries with the
     largest magnitude; every other entry becomes 0 (TRIm).
  3. For each entry (column, across all the trimmed deltas), the SIGN of
     the sum of that column's values is the elected sign for that entry
     (Elect Sign). An entry where every delta trimmed to 0 has no sign
     and is left untouched.
  4. Average only the entries that agree with the elected sign (ties and
     zeros excluded), scale by lambda, and add back onto the base (Merge).

The real source measures a weight tensor's "largest entries" as the
fraction kept by torch.topk, which is stable with respect to the original
order on exact ties -- `top_fraction_mask` reproduces that tie-break
directly, by sorting candidate indices with a stable sort keyed on
magnitude alone.
"""


def top_fraction_mask(values, density):
    """Keep only the `density` share of `values` with the largest
    magnitude; every other entry becomes 0.0. Ties are broken by original
    index (a stable sort keeps the earlier index when magnitudes tie),
    matching torch.topk's stable tie-break on the real source's own trim
    step.
    """
    if not (0.0 < density <= 1.0):
        raise ValueError(f"density must be in (0, 1], got {density}")
    n = len(values)
    if n == 0:
        return []
    k = max(1, round(n * density))
    order = sorted(range(n), key=lambda i: (-abs(values[i]), i))
    keep = set(order[:k])
    return [v if i in keep else 0.0 for i, v in enumerate(values)]


def sign(x):
    if x > 0:
        return 1
    if x < 0:
        return -1
    return 0


def ties_merge_layer(base, deltas, density=0.3, lam=1.0):
    """TIES merge for one layer (one flat list of weights).

    base: list[float] -- the base model's values for this layer.
    deltas: list[list[float]] -- each model's RAW (untrimmed) change from
        `base` for this same layer (model_values - base), one list per
        model being merged in. Every delta must be the same length as
        `base`.
    density: the share of each delta's entries kept by trimming, in (0, 1].
    lam: the scale applied to the merged, averaged delta before it is
        added back onto `base` (the real source's own `lam` parameter).

    Returns the merged layer as a new list[float]; `base` and `deltas`
    are never mutated.
    """
    n = len(base)
    for d in deltas:
        if len(d) != n:
            raise ValueError("every delta must be the same length as base")
    if not deltas:
        raise ValueError("ties_merge_layer needs at least one delta")

    trimmed = [top_fraction_mask(d, density) for d in deltas]
    merged = []
    for j in range(n):
        column = [t[j] for t in trimmed]
        elected = sign(sum(column))
        if elected == 0:
            # Nothing survived trimming for this entry (or they cancelled
            # exactly) -- the real source's torch.sign(0) == 0 case; no
            # delta is applied here, matching the real `agree` mask being
            # all-False against a zero sign.
            merged.append(base[j])
            continue
        agreeing = [v for v in column if sign(v) == elected]
        avg = sum(agreeing) / len(agreeing) if agreeing else 0.0
        merged.append(base[j] + lam * avg)
    return merged
