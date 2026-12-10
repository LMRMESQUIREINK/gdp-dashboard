"""A real, dependency-free RDF/RDFS/OWL-lite triple store and reasoner.

Built from "Ontology in AI: The Semantic Layer That Turns Data into
Reliable Intelligence" (DhanushKumar, Medium) -- reimplementing exactly
the inference rules and consistency checks the article itself states,
and verified against every one of the article's own worked examples (see
test_reasoner.py), not an invented generic description-logic engine.

Scope, stated plainly: this is "RDFS-plus-OWL-lite," not a real OWL DL/EL
reasoner. It implements subclass-closure, rdfs:domain/range inference,
owl:disjointWith / owl:FunctionalProperty consistency checking,
owl:inverseOf, and owl:TransitiveProperty closure -- the exact mechanisms
the article worked through by hand -- and nothing beyond them (no
equivalentClass, no cardinality restrictions, no SWRL-style custom
rules, no full description-logic classification).
"""

from __future__ import annotations

from dataclasses import dataclass, field


# A "literal" is any value that is not an IRI the schema knows as a class
# or individual -- for this reasoner's purposes, simply a Python str/int/
# float wrapped so it is never mistaken for a resource during range
# inference ("rdfs:range inference only fires for object properties
# pointing at a resource, never for a literal value").
@dataclass(frozen=True)
class Literal:
    value: object

    def __repr__(self) -> str:
        return f"Literal({self.value!r})"


Resource = str
Value = object  # Resource (str) or Literal


@dataclass(frozen=True)
class Triple:
    subject: Resource
    predicate: Resource
    obj: Value


TYPE = "rdf:type"


@dataclass
class Schema:
    """The RDFS/OWL axioms that govern how a Graph's triples are read."""

    subclass_of: dict[Resource, set[Resource]] = field(default_factory=dict)
    domain: dict[Resource, Resource] = field(default_factory=dict)
    range_: dict[Resource, Resource] = field(default_factory=dict)
    disjoint_with: set[frozenset[Resource]] = field(default_factory=set)
    functional_properties: set[Resource] = field(default_factory=set)
    transitive_properties: set[Resource] = field(default_factory=set)
    inverse_of: dict[Resource, Resource] = field(default_factory=dict)

    def declare_subclass(self, child: Resource, parent: Resource) -> None:
        self.subclass_of.setdefault(child, set()).add(parent)

    def declare_domain(self, prop: Resource, cls: Resource) -> None:
        self.domain[prop] = cls

    def declare_range(self, prop: Resource, cls: Resource) -> None:
        self.range_[prop] = cls

    def declare_disjoint(self, a: Resource, b: Resource) -> None:
        self.disjoint_with.add(frozenset((a, b)))

    def declare_functional(self, prop: Resource) -> None:
        self.functional_properties.add(prop)

    def declare_transitive(self, prop: Resource) -> None:
        self.transitive_properties.add(prop)

    def declare_inverse(self, prop: Resource, inverse_prop: Resource) -> None:
        self.inverse_of[prop] = inverse_prop
        self.inverse_of[inverse_prop] = prop

    def all_superclasses(self, cls: Resource) -> set[Resource]:
        """Transitive closure of subclass_of -- rdfs:subClassOf is
        itself transitive (confirmed against the article's own worked
        chain: ExpressShipment -> Shipment -> LogisticsEvent)."""
        seen: set[Resource] = set()
        frontier = set(self.subclass_of.get(cls, set()))
        while frontier:
            seen.update(frontier)
            nxt: set[Resource] = set()
            for c in frontier:
                nxt.update(self.subclass_of.get(c, set()) - seen)
            frontier = nxt
        return seen


class Inconsistency(Exception):
    """Raised by Graph.require_consistent(); never raised silently."""


@dataclass(frozen=True)
class Violation:
    kind: str
    detail: str


class Graph:
    def __init__(self, schema: Schema | None = None) -> None:
        self.schema = schema or Schema()
        self._triples: set[Triple] = set()

    def add(self, s: Resource, p: Resource, o: Value) -> None:
        self._triples.add(Triple(s, p, o))

    def triples(self) -> frozenset[Triple]:
        return frozenset(self._triples)

    def query(
        self,
        s: Resource | None = None,
        p: Resource | None = None,
        o: Value | None = None,
    ) -> list[Triple]:
        """A tiny SPARQL-style basic-graph-pattern match: None means
        'match anything' in that position."""
        return [
            t
            for t in self._triples
            if (s is None or t.subject == s)
            and (p is None or t.predicate == p)
            and (o is None or t.obj == o)
        ]

    def types_of(self, resource: Resource) -> set[Resource]:
        return {t.obj for t in self.query(s=resource, p=TYPE) if isinstance(t.obj, str)}

    def has_property(self, subject: Resource, predicate: Resource) -> str:
        """Open-world query: "TRUE" if at least one asserted-or-inferred
        value exists, "UNKNOWN" otherwise -- NEVER "FALSE". Confirmed
        directly against the article's own stated open-world example
        (a missing hasEmail value means unknown, not that no email
        exists)."""
        return "TRUE" if self.query(s=subject, p=predicate) else "UNKNOWN"

    def materialize(self) -> int:
        """Apply the schema's inference rules to fixpoint. Returns the
        number of NEW triples added across every pass (0 means the graph
        was already closed under these rules)."""
        added_total = 0
        while True:
            added = 0
            added += self._apply_subclass_closure()
            added += self._apply_domain_range_inference()
            added += self._apply_inverse_of()
            added += self._apply_transitive_closure()
            added_total += added
            if added == 0:
                break
        return added_total

    def _apply_subclass_closure(self) -> int:
        added = 0
        for t in list(self._triples):
            if t.predicate != TYPE or not isinstance(t.obj, str):
                continue
            for superclass in self.schema.all_superclasses(t.obj):
                new_t = Triple(t.subject, TYPE, superclass)
                if new_t not in self._triples:
                    self._triples.add(new_t)
                    added += 1
        return added

    def _apply_domain_range_inference(self) -> int:
        added = 0
        for t in list(self._triples):
            domain_cls = self.schema.domain.get(t.predicate)
            if domain_cls is not None:
                new_t = Triple(t.subject, TYPE, domain_cls)
                if new_t not in self._triples:
                    self._triples.add(new_t)
                    added += 1
            range_cls = self.schema.range_.get(t.predicate)
            # range inference never fires on a literal object -- a data
            # property's value is not a resource that can "be" a class.
            if range_cls is not None and isinstance(t.obj, str):
                new_t = Triple(t.obj, TYPE, range_cls)
                if new_t not in self._triples:
                    self._triples.add(new_t)
                    added += 1
        return added

    def _apply_inverse_of(self) -> int:
        added = 0
        for t in list(self._triples):
            inv = self.schema.inverse_of.get(t.predicate)
            if inv is not None and isinstance(t.obj, str):
                new_t = Triple(t.obj, inv, t.subject)
                if new_t not in self._triples:
                    self._triples.add(new_t)
                    added += 1
        return added

    def _apply_transitive_closure(self) -> int:
        added = 0
        for prop in self.schema.transitive_properties:
            edges = [(t.subject, t.obj) for t in self._triples if t.predicate == prop]
            by_subject: dict[Resource, set[Value]] = {}
            for s, o in edges:
                by_subject.setdefault(s, set()).add(o)
            for s, o in edges:
                if not isinstance(o, str):
                    continue
                for o2 in by_subject.get(o, set()):
                    new_t = Triple(s, prop, o2)
                    if new_t not in self._triples:
                        self._triples.add(new_t)
                        added += 1
        return added

    def check_consistency(self) -> list[Violation]:
        """OWL-level checks RDFS alone cannot express. Call AFTER
        materialize() so inferred types/values are checked too, not only
        asserted ones -- the article's own disjoint-class example is
        exactly this: the contradiction isn't visible on raw asserted
        triples alone if either type arrived via inference."""
        violations: list[Violation] = []
        violations.extend(self._check_disjoint_classes())
        violations.extend(self._check_functional_properties())
        return violations

    def require_consistent(self) -> None:
        violations = self.check_consistency()
        if violations:
            raise Inconsistency(
                "; ".join(f"{v.kind}: {v.detail}" for v in violations)
            )

    def _check_disjoint_classes(self) -> list[Violation]:
        violations = []
        resources = {t.subject for t in self._triples if t.predicate == TYPE}
        for resource in resources:
            types = self.types_of(resource)
            for pair in self.schema.disjoint_with:
                if pair.issubset(types):
                    a, b = sorted(pair)
                    violations.append(
                        Violation(
                            "disjoint_class_violation",
                            f"'{resource}' is asserted/inferred to be both "
                            f"'{a}' and '{b}', which are declared disjoint",
                        )
                    )
        return violations

    def _check_functional_properties(self) -> list[Violation]:
        violations = []
        for prop in self.schema.functional_properties:
            by_subject: dict[Resource, set[Value]] = {}
            for t in self._triples:
                if t.predicate == prop:
                    by_subject.setdefault(t.subject, set()).add(t.obj)
            for subject, values in by_subject.items():
                if len(values) > 1:
                    violations.append(
                        Violation(
                            "functional_property_violation",
                            f"'{subject}' has {len(values)} distinct values "
                            f"for functional property '{prop}': {sorted(map(str, values))}",
                        )
                    )
        return violations
