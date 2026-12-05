"""
A dependency-free equivalent of code.ipynb's cell 46/48 graph construction
-- networkx's DiGraph, without the networkx dependency. Reproduces its one
behavior the real notebook's own comment calls out explicitly: a second
edge added between the same (source, target) pair overwrites the first
edge's label rather than creating a second parallel edge ("DiGraph
overwrites edges with same source/target. Use MultiDiGraph if multiple
edges needed.").
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from normalize import NormalizedTriple


@dataclass
class SimpleDiGraph:
    _nodes: "dict[str, None]" = field(default_factory=dict)  # ordered set
    _edges: "dict[Tuple[str, str], str]" = field(default_factory=dict)

    def add_edge(self, source: str, target: str, label: str) -> None:
        self._nodes.setdefault(source, None)
        self._nodes.setdefault(target, None)
        self._edges[(source, target)] = label  # overwrite, matching DiGraph

    def number_of_nodes(self) -> int:
        return len(self._nodes)

    def number_of_edges(self) -> int:
        return len(self._edges)

    def nodes(self) -> List[str]:
        return list(self._nodes.keys())

    def edges(self) -> List[Tuple[str, str, str]]:
        return [(s, t, label) for (s, t), label in self._edges.items()]

    def degree(self, node: str) -> int:
        return sum(1 for s, t in self._edges if s == node or t == node)


def build_graph(triples: "list[NormalizedTriple]") -> SimpleDiGraph:
    graph = SimpleDiGraph()
    for t in triples:
        graph.add_edge(t.subject, t.object, t.predicate)
    return graph
