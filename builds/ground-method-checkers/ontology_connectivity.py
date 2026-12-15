"""
ontology_connectivity.py -- checks whether every class and property in an
ontology "slice" connects back to a shared enterprise core, operationalizing
the GROUND Ontology Method's own stated rule:

  "Every new class or property connects to the core, as a subclass, a
  subproperty, or a relationship to a core concept. A class that
  connects to nothing is an island... Make it a test: CI fails if a
  slice adds a class or property that does not connect to the core."

That line is GROUND.md's own text (github.com/cloudbadal007/ground-
ontology-method, GROUND.md, "The shared core" section). Read directly
rather than assumed: the real repository's own CI config
(.github/workflows/ci.yml) runs exactly two jobs -- the quickstart and
the gather example -- and implements no such check anywhere; grepping
the whole repo for "island", "subClassOf" or "subPropertyOf" turns up
zero hits outside this prose. This module is the real, generalizable
version of the check the method calls for but the method's own
repository doesn't yet run.

Run against the repository's own single worked example (Kestrel
Mutual's ontology.ttl) with no core supplied at all -- because none
exists anywhere in that repo -- every one of its three classes
correctly reports as an island: a true, honestly-stated structural fact
about the method's own minimal "enough for the tour" demonstration, not
a bug in this checker.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from rdflib import OWL, RDF, RDFS, Graph


def _classes(g: Graph) -> set:
    return set(g.subjects(RDF.type, OWL.Class)) | set(g.subjects(RDF.type, RDFS.Class))


def _properties(g: Graph) -> set:
    out: set = set()
    for prop_type in (OWL.ObjectProperty, OWL.DatatypeProperty, RDF.Property):
        out |= set(g.subjects(RDF.type, prop_type))
    return out


def _build_adjacency(g: Graph) -> dict:
    """Undirected adjacency over classes and properties, via the three
    link kinds GROUND.md itself names: subclass, subproperty, and "a
    relationship to a core concept" -- read here as a property's
    declared domain or range."""
    adj: dict = {}

    def link(a, b) -> None:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)

    for s, o in g.subject_objects(RDFS.subClassOf):
        link(s, o)
    for s, o in g.subject_objects(RDFS.subPropertyOf):
        link(s, o)
    for s, o in g.subject_objects(RDFS.domain):
        link(s, o)
    for s, o in g.subject_objects(RDFS.range):
        link(s, o)
    return adj


@dataclass
class IslandReport:
    core_entity_count: int
    extension_entity_count: int
    islands: set = field(default_factory=set)

    @property
    def is_clean(self) -> bool:
        return not self.islands

    def describe(self) -> str:
        if self.is_clean:
            return (
                f"{self.extension_entity_count} extension class(es)/property(ies) "
                f"checked against {self.core_entity_count} core entity/entities -- "
                "all connect to the core."
            )
        names = ", ".join(sorted(str(i) for i in self.islands))
        return (
            f"{len(self.islands)} of {self.extension_entity_count} extension "
            f"class(es)/property(ies) are islands (no path to any of "
            f"{self.core_entity_count} core entities): {names}"
        )


def find_islands(core_graph: Graph, extension_graph: Graph) -> set:
    """Return every class/property declared in extension_graph with no
    path -- via subClassOf, subPropertyOf, domain, or range, any number
    of hops, through other extension entities included -- to anything
    declared in core_graph.

    An empty core_graph (no shared core at all, the real Kestrel
    example's own case) correctly flags every extension entity: nothing
    can be reachable from an empty frontier."""
    core_entities = _classes(core_graph) | _properties(core_graph)
    combined = core_graph + extension_graph
    adjacency = _build_adjacency(combined)

    reachable = set()
    frontier = list(core_entities)
    seen = set(core_entities)
    while frontier:
        node = frontier.pop()
        reachable.add(node)
        for neighbor in adjacency.get(node, ()):
            if neighbor not in seen:
                seen.add(neighbor)
                frontier.append(neighbor)

    extension_entities = _classes(extension_graph) | _properties(extension_graph)
    return {e for e in extension_entities if e not in reachable and e not in core_entities}


def check_no_islands(core_graph: Graph, extension_graph: Graph) -> IslandReport:
    core_entities = _classes(core_graph) | _properties(core_graph)
    extension_entities = _classes(extension_graph) | _properties(extension_graph)
    islands = find_islands(core_graph, extension_graph)
    return IslandReport(
        core_entity_count=len(core_entities),
        extension_entity_count=len(extension_entities),
        islands=islands,
    )
