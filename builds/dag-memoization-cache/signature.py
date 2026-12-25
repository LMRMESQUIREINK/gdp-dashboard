"""signature.py -- an independent, standalone reimplementation of
comfy-org/ComfyUI's real node-execution-cache signature algorithm
(comfy_execution/caching.py's CacheKeySetInputSignature,
get_ordered_ancestry, to_hashable, and execution.py's IsChangedCache),
read directly from the real source (cloned 2026-12-10, commit
459abce) rather than guessed at. See README.md for the full analysis
and what's deliberately not reproduced (the hierarchical/subcache
system for nested dynamic prompts, and the actual RAM-pressure/LRU
cache backends -- this build reimplements the SIGNATURE algorithm and
a single flat memoization cache, not ComfyUI's full multi-tier cache
stack).

The real mechanism, read from execution.py / comfy_execution/caching.py:

- A node's cache key is NOT a hash of its actual input data (tensors
  can't be hashed cheaply or meaningfully). Instead it's a signature
  built from the node's own [class_type, is_changed_value] plus the
  SAME signature, recursively, for every node it transitively depends
  on through linked inputs -- so an upstream change invalidates every
  downstream node's cache key without ever touching the data itself.
- A linked input is recorded as (key, ("ANCESTOR", ancestor_index,
  socket)) where ancestor_index is this node's own DFS-discovery
  position in its ordered ancestry list -- NOT the ancestor's real
  node id. Two structurally identical graphs with different id
  numbering get the identical signature, which is the real,
  deliberate point: renumbering/renaming nodes never busts the cache.
- `IS_CHANGED`/`fingerprint_inputs`: a node class can opt in to being
  treated as always-potentially-different (e.g. a random-seed source,
  or a node that reads an external file that might have changed with
  no input change at all) by defining this hook; its return value is
  folded into the node's own immediate signature. If the hook raises,
  the real code swallows the exception and stores `float("NaN")` as
  the "is_changed" value instead of crashing -- and because NaN != NaN,
  that sentinel can never equal itself in a later signature comparison,
  so the node's cache key never matches across ticks. A crashing
  volatility check fails SAFE (always recompute), never silently wrong
  (never falsely cached).
- `to_hashable`: primitives pass through unchanged; a Mapping becomes
  a frozenset of (hashable key, hashable value) pairs sorted by key
  first (order-independent); a Sequence becomes a frozenset of
  (index, hashable value) pairs (order IS preserved, via the explicit
  index, but packaged in a hashable frozenset rather than a tuple);
  anything else (an arbitrary object with no defined hashable
  structure) becomes a fresh `Unhashable()` sentinel each time. Two
  `Unhashable()` instances are never `==` to each other (plain object
  identity), so any node whose constant inputs include an
  unrecognized, structurally-unhashable value can never hit the
  cache -- the same fail-safe-to-recompute discipline as the
  IS_CHANGED exception path, applied to inputs instead of volatility
  checks.
"""
from __future__ import annotations

import itertools
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Callable, Optional


class Unhashable:
    """A fresh sentinel for a constant input value with no defined
    hashable structure. Deliberately has no __eq__/__hash__ override
    beyond Python's default identity-based ones, so two signatures
    that each contain one of these NEVER compare equal to each other
    -- this is what forces a cache miss for an input type the
    signature algorithm doesn't know how to represent faithfully,
    matching the real module's own choice (there, the sentinel's
    `.value` is `float("NaN")`, which has the identical property:
    nan != nan)."""

    __slots__ = ()


def to_hashable(obj: Any):
    if isinstance(obj, (int, float, str, bool, bytes, type(None))):
        return obj
    elif isinstance(obj, Mapping):
        return frozenset((to_hashable(k), to_hashable(v)) for k, v in sorted(obj.items()))
    elif isinstance(obj, Sequence):
        return frozenset(zip(itertools.count(), (to_hashable(i) for i in obj)))
    else:
        return Unhashable()


@dataclass(frozen=True)
class Link:
    """A linked input: this input's value comes from another node's
    output, not a constant."""
    ancestor_node_id: str
    ancestor_socket: int = 0


@dataclass
class GraphNode:
    node_id: str
    class_type: str
    inputs: dict  # key -> constant value, or Link(...)
    changed_fn: Optional[Callable[[], Any]] = None
    # Matches the real NOT_IDEMPOTENT / UNIQUE_ID-hidden-input escape
    # hatch: a node that legitimately depends on its own identity
    # (not just its structural position) must fold node_id into its
    # own signature, or two structurally-identical-but-distinct copies
    # of it would wrongly share a cache entry.
    include_own_id_in_signature: bool = False


class DynamicGraph:
    """A flat id -> GraphNode graph, matching the real DynamicPrompt's
    role in the signature algorithm: something the signature builder
    can look nodes up in by id."""

    def __init__(self):
        self._nodes: dict[str, GraphNode] = {}

    def add(self, node: GraphNode) -> None:
        self._nodes[node.node_id] = node

    def has_node(self, node_id: str) -> bool:
        return node_id in self._nodes

    def get_node(self, node_id: str) -> GraphNode:
        return self._nodes[node_id]


class ChangedCache:
    """Memoizes each node's IS_CHANGED-equivalent value for one pass
    over the graph (matching execution.py's IsChangedCache: computed
    at most once per node per prompt execution, never re-derived from
    cached outputs). A node with no changed_fn is treated as a plain
    False -- never volatile, matching the real "if not has_is_changed:
    self.is_changed[node_id] = False" path."""

    def __init__(self, graph: DynamicGraph):
        self.graph = graph
        self._values: dict[str, Any] = {}

    def get(self, node_id: str):
        if node_id in self._values:
            return self._values[node_id]
        node = self.graph.get_node(node_id)
        if node.changed_fn is None:
            value = False
        else:
            try:
                value = node.changed_fn()
            except Exception:
                # Fail SAFE toward "always recompute," never toward a
                # false cache hit -- the real module's exact choice.
                value = float("nan")
        self._values[node_id] = value
        return value


def get_ordered_ancestry(graph: DynamicGraph, node_id: str) -> tuple[list[str], dict[str, int]]:
    """DFS over linked inputs, sorted by input key for determinism,
    skipping an ancestor already discovered (so a diamond-shaped
    graph -- two paths converging on one shared ancestor -- lists that
    shared ancestor exactly once, at the position it was FIRST
    reached). Matches get_ordered_ancestry_internal exactly."""
    ancestors: list[str] = []
    order_mapping: dict[str, int] = {}

    def _walk(nid: str) -> None:
        if not graph.has_node(nid):
            return
        node = graph.get_node(nid)
        for key in sorted(node.inputs.keys()):
            value = node.inputs[key]
            if isinstance(value, Link):
                ancestor_id = value.ancestor_node_id
                if ancestor_id not in order_mapping:
                    ancestors.append(ancestor_id)
                    order_mapping[ancestor_id] = len(ancestors) - 1
                    _walk(ancestor_id)

    _walk(node_id)
    return ancestors, order_mapping


def immediate_node_signature(
    graph: DynamicGraph, node_id: str, changed_cache: ChangedCache, ancestor_order_mapping: dict[str, int]
) -> list:
    """This node's own signature contribution: class_type + its own
    changed-value, optionally its own node_id (if it opted in), then
    every sorted input -- a link becomes an ("ANCESTOR", index,
    socket) reference by POSITION in the caller's ancestry list, a
    constant is included by value."""
    if not graph.has_node(node_id):
        return [float("nan")]
    node = graph.get_node(node_id)
    signature: list = [node.class_type, changed_cache.get(node_id)]
    if node.include_own_id_in_signature:
        signature.append(node_id)
    for key in sorted(node.inputs.keys()):
        value = node.inputs[key]
        if isinstance(value, Link):
            ancestor_index = ancestor_order_mapping[value.ancestor_node_id]
            signature.append((key, ("ANCESTOR", ancestor_index, value.ancestor_socket)))
        else:
            signature.append((key, value))
    return signature


def node_signature(graph: DynamicGraph, node_id: str, changed_cache: ChangedCache):
    """The full cache key for one node: its own immediate signature,
    then every ancestor's immediate signature in ancestry order,
    converted to a hashable form. This is the actual cache key
    (matching CacheKeySetInputSignature.get_node_signature)."""
    ancestors, order_mapping = get_ordered_ancestry(graph, node_id)
    full_signature = [immediate_node_signature(graph, node_id, changed_cache, order_mapping)]
    for ancestor_id in ancestors:
        full_signature.append(immediate_node_signature(graph, ancestor_id, changed_cache, order_mapping))
    return to_hashable(full_signature)
