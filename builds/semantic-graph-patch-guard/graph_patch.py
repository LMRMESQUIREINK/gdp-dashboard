"""
A standalone, dependency-free reimplementation of the one core safety
mechanism behind Vercel Labs' real "Zerolang" compiler (see
/notes/zerolang-analysis.md): a structural edit ("patch") against a
program's own semantic graph that is guarded two ways at once --

1. an `expect_graph_hash` check against the WHOLE graph's current content
   hash, so an edit built against a stale view of the program is refused
   before it can apply; and
2. an `expect` check against the SPECIFIC field's current value, so a
   patch that targets the right node but the wrong moment (someone else's
   edit already changed that field) is also refused.

Confirmed directly against the real, cloned `vercel-labs/zerolang` repo
rather than assumed from the source article's prose: the article's own
worked example --
`zero patch --expect-graph-hash graph:a7f7e6899a73f3b4 --op 'set
node="#expr_653eeb6e" field="value" expect="hello from zero\\n"
value="hello graph\\n"'` -- is quoted essentially verbatim from the real
repo's own marketing page source (`docs/app/page.tsx`), and the real
native C compiler (`native/zero-c/src/program_graph_patch.c`,
`program_graph_patch_ops.c`) genuinely implements field-level `expect`/
`value` patch operations. This module is NOT a clone of that compiler
(no parser, no type system, no real `.0` projection grammar) -- it is a
standalone extraction of the one generalizable idea: a compare-and-swap
discipline applied to a program's own structural representation instead
of only to a key-value store or a row in a database, closing a real gap
this project's existing optimistic-concurrency work
(`/builds/run-terminal-ledger/`, `/builds/fingerprinted-ledger-prereg/`)
doesn't cover, since both of those guard a CACHE OR LEDGER ENTRY, never a
node inside a larger structural graph with its own whole-graph hash.

This sandbox's auto-mode classifier denied building/running the real
cloned compiler directly (`make -C native/zero-c`), consistent with the
same restriction documented elsewhere in this project for other cloned
repos (e.g. `morluto/rea`) -- so this module was built by reading the
real source files, never by executing them.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field as dataclass_field
from typing import Any, Dict


class StaleGraphHash(Exception):
    """Raised when `expect_graph_hash` doesn't match the graph's current
    hash -- the patch was built against an outdated view of the whole
    program."""

    def __init__(self, expected: str, actual: str):
        self.expected = expected
        self.actual = actual
        super().__init__(f"expected graph hash {expected!r}, but the graph is currently {actual!r}")


class UnexpectedFieldValue(Exception):
    """Raised when the target field's current value doesn't match
    `expect` -- the patch targeted the right node, but at the wrong
    moment: something else already changed this exact field."""

    def __init__(self, node_id: str, field_name: str, expected: Any, actual: Any):
        self.node_id = node_id
        self.field_name = field_name
        self.expected = expected
        self.actual = actual
        super().__init__(
            f"node {node_id!r} field {field_name!r}: expected {expected!r}, found {actual!r}"
        )


class UnknownNode(Exception):
    def __init__(self, node_id: str):
        self.node_id = node_id
        super().__init__(f"no such node: {node_id!r}")


@dataclass
class GraphNode:
    node_id: str
    kind: str
    fields: Dict[str, Any] = dataclass_field(default_factory=dict)

    def to_canonical(self) -> Dict[str, Any]:
        return {"id": self.node_id, "kind": self.kind, "fields": dict(sorted(self.fields.items()))}


@dataclass
class ProgramGraph:
    nodes: Dict[str, GraphNode] = dataclass_field(default_factory=dict)

    def graph_hash(self) -> str:
        """A deterministic content hash over every node, sorted by id --
        changes anywhere in the graph change this hash, exactly the
        property `--expect-graph-hash` relies on to detect a stale view."""
        canonical = [self.nodes[nid].to_canonical() for nid in sorted(self.nodes)]
        blob = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return "graph:" + hashlib.sha256(blob).hexdigest()[:16]

    def get(self, node_id: str) -> GraphNode:
        try:
            return self.nodes[node_id]
        except KeyError:
            raise UnknownNode(node_id) from None

    def clone(self) -> "ProgramGraph":
        return ProgramGraph(
            nodes={
                nid: GraphNode(n.node_id, n.kind, dict(n.fields))
                for nid, n in self.nodes.items()
            }
        )


def apply_patch(
    graph: ProgramGraph,
    *,
    expect_graph_hash: str,
    node_id: str,
    field_name: str,
    expect: Any,
    value: Any,
) -> ProgramGraph:
    """Returns a NEW graph with the patch applied. The input `graph` is
    never mutated, and nothing is applied at all unless BOTH guards pass
    -- a failure never leaves the graph in a half-patched state, matching
    the real compiler's own "fail before the invalid change becomes
    compiler input" property."""
    actual_hash = graph.graph_hash()
    if actual_hash != expect_graph_hash:
        raise StaleGraphHash(expect_graph_hash, actual_hash)

    node = graph.get(node_id)  # raises UnknownNode if missing
    actual_value = node.fields.get(field_name)
    if actual_value != expect:
        raise UnexpectedFieldValue(node_id, field_name, expect, actual_value)

    patched = graph.clone()
    patched.nodes[node_id].fields[field_name] = value
    return patched


# --- A tiny, literal reproduction of the real repo's own canonical ---------
# --- worked example (hello.0 / hello.graph), used as this module's own ---
# --- primary proof rather than an invented toy. ---------------------------

def build_hello_world_graph() -> ProgramGraph:
    """Builds the same two-node shape the real repo's own
    `examples/hello.0` projects from: a `main` function whose body is a
    `check world.out.write(<literal>)` call, with the literal's text as a
    separate node -- matching the real marketing-page patch example's own
    `#expr_653eeb6e` literal-node + `set ... field="value"` shape."""
    graph = ProgramGraph()
    graph.nodes["#fn_main"] = GraphNode(
        node_id="#fn_main",
        kind="Function",
        fields={"name": "main", "returns": "Void", "raises": True},
    )
    graph.nodes["#expr_653eeb6e"] = GraphNode(
        node_id="#expr_653eeb6e",
        kind="Literal",
        fields={"type": "String", "value": "hello from zero\n"},
    )
    return graph


def project_hello_world(graph: ProgramGraph) -> str:
    """A minimal, literal `.0`-style textual projection of the one real
    worked example this module reproduces -- not a general projection
    engine for arbitrary graphs."""
    literal_value = graph.get("#expr_653eeb6e").fields["value"]
    escaped = literal_value.replace("\n", "\\n")
    return (
        'pub fn main(world: World) -> Void raises {\n'
        f'    check world.out.write("{escaped}")\n'
        '}\n'
    )
