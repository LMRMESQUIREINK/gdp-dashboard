"""cache.py -- the flat memoization cache built on top of signature.py's
node-signature algorithm, matching comfy_execution/caching.py's
BasicCache's get_local/set_local/clean_unused semantics (the part of
the real multi-tier cache stack this build reimplements; see README.md
for what's deliberately left out -- the hierarchical subcache system
for nested/looped dynamic prompts, and the LRU/RAM-pressure eviction
policies, neither of which changes the signature algorithm itself).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from signature import ChangedCache, DynamicGraph, node_signature


@dataclass
class ExecutionResult:
    node_id: str
    output: Any
    cache_hit: bool


class DagMemoCache:
    """One flat signature -> output cache, shared across however many
    graph "ticks" (prompt executions) the caller runs. `set_graph()`
    binds the cache to a specific graph + the node ids that will be
    requested this tick -- matching BasicCache.set_prompt's role of
    computing every requested node's signature up front for this
    tick, before any node actually runs."""

    def __init__(self):
        self._cache: dict[Any, Any] = {}
        self._current_keys: dict[str, Any] = {}
        # Every set of keys a still-"live" tick has asked to preserve.
        # Mirrors BasicCache's ability to hold more than one prompt's
        # keys at once (several ticks in flight) before clean_unused
        # actually evicts anything.
        self._live_keyholders: list[dict[str, Any]] = []

    def set_graph(self, graph: DynamicGraph, node_ids: list[str]) -> ChangedCache:
        changed_cache = ChangedCache(graph)
        keys = {node_id: node_signature(graph, node_id, changed_cache) for node_id in node_ids}
        self._current_keys = keys
        self._live_keyholders.append(keys)
        return changed_cache

    def get(self, node_id: str) -> ExecutionResult | None:
        key = self._current_keys.get(node_id)
        if key is None:
            return None
        if key in self._cache:
            return ExecutionResult(node_id, self._cache[key], cache_hit=True)
        return None

    def set(self, node_id: str, output: Any) -> None:
        key = self._current_keys[node_id]
        self._cache[key] = output

    def end_tick(self) -> None:
        """This tick's own key-set is no longer protected on its own
        -- but it stays protected if any OTHER still-live tick happens
        to reference the same keys. Matches BasicCache's end_prompt()
        + _clean_cache()'s preserve-across-every-live-prompt rule."""
        if self._current_keys in self._live_keyholders:
            self._live_keyholders.remove(self._current_keys)

    def clean_unused(self) -> int:
        """Evicts every cache entry not referenced by any currently
        live tick's key-set. Returns the number of entries evicted."""
        preserve: set = set()
        for keys in self._live_keyholders:
            preserve.update(keys.values())
        to_remove = [key for key in self._cache if key not in preserve]
        for key in to_remove:
            del self._cache[key]
        return len(to_remove)

    def size(self) -> int:
        return len(self._cache)
