"""
A standalone, dependency-free reimplementation of VerifAI... no -- of
`explainable-weights` (github.com/FareedKhan-dev/explainable-weights),
the companion code for the real arXiv paper "Interpretable weight-space
programming builds transparent transformers and brain encoding models"
(arXiv:2611.18114, Microsoft Research/Johns Hopkins/Columbia/NYU).
Read directly from `wsp/switchoff.py`'s real `zeroed()`/`off()` context
managers rather than guessed at.

The real module's central idea: "If an explanation is true, every part
it names should matter, and should matter the way the explanation
says." It operationalizes this with a context manager that zeroes a
named part of a real PyTorch network (a whole weight tensor, a single
weight by index, a module's whole output via a forward hook, or a
module's input channels via a pre-hook), measures a held-out accuracy
drop, and restores the original values EXACTLY on exit -- never a
partial or approximate restore.

This reimplementation is dependency-free (no PyTorch, no model
installed in this sandbox -- `torch` is blocked by this sandbox's
egress proxy, same restriction class as every other build here needing
a large external wheel) and generalized over a plain `dict[str, list]`
parameter store instead of `nn.Module`. It keeps the two
module-independent mechanisms from the real source exactly: zeroing a
whole named entry, and zeroing one numbered weight inside a named
entry, both restored exactly. The module-output/input-channel hooks
are a real, stated scope cut -- those only make sense against an
actual differentiable framework with real modules, out of proportion
for a framework-free reimplementation.
"""

from __future__ import annotations

import contextlib
from typing import Dict, List, Sequence, Tuple, Union

Target = Union[str, Tuple[str, int]]
ParamStore = Dict[str, List[float]]


def _normalize(targets: Sequence[Target]) -> List[Tuple[str, Union[int, None]]]:
    normalized = []
    for t in targets:
        if isinstance(t, str):
            normalized.append((t, None))
        else:
            name, idx = t
            normalized.append((name, idx))
    return normalized


@contextlib.contextmanager
def zeroed(params: ParamStore, targets: Sequence[Target]):
    """Inside this block, the named weights are zero. They are restored
    exactly on exit, whether the block raises or not. A target is a
    whole named entry's name (zeros every value in it), or
    ``(name, index)`` for one number inside it -- matching the real
    source's own "a whole weight tensor, or (name, index) for one
    number in it" convention exactly.
    """
    normalized = _normalize(targets)
    for name, _ in normalized:
        if name not in params:
            raise KeyError(f"no such parameter: {name!r}")
    saved: Dict[Tuple[str, Union[int, None]], object] = {}
    try:
        for name, idx in normalized:
            if idx is None:
                saved[(name, idx)] = list(params[name])
                for i in range(len(params[name])):
                    params[name][i] = 0.0
            else:
                saved[(name, idx)] = params[name][idx]
                params[name][idx] = 0.0
        yield
    finally:
        for (name, idx), value in saved.items():
            if idx is None:
                params[name][:] = value
            else:
                params[name][idx] = value
