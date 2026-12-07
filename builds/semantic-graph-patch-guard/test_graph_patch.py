import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

from graph_patch import (
    GraphNode,
    ProgramGraph,
    StaleGraphHash,
    UnexpectedFieldValue,
    UnknownNode,
    apply_patch,
    build_hello_world_graph,
    project_hello_world,
)


class TestGraphHash(unittest.TestCase):
    def test_identical_graphs_hash_the_same(self):
        g1 = build_hello_world_graph()
        g2 = build_hello_world_graph()
        self.assertEqual(g1.graph_hash(), g2.graph_hash())

    def test_changing_any_field_changes_the_whole_graph_hash(self):
        g1 = build_hello_world_graph()
        g2 = build_hello_world_graph()
        original_hash = g1.graph_hash()
        g2.nodes["#expr_653eeb6e"].fields["value"] = "something else\n"
        self.assertNotEqual(original_hash, g2.graph_hash())

    def test_hash_format_matches_the_real_cli_s_own_prefix(self):
        # The real repo's own patch example uses "graph:<16 hex chars>"
        # (docs/app/page.tsx: "graph:a7f7e6899a73f3b4") -- reproduced here
        # as the same shape, not the same literal value.
        g = build_hello_world_graph()
        h = g.graph_hash()
        self.assertTrue(h.startswith("graph:"))
        self.assertEqual(len(h), len("graph:") + 16)


class TestApplyPatchRealWorkedExample(unittest.TestCase):
    """Reproduces the real Zerolang repo's own canonical worked example
    (examples/hello.0, and the identical patch shown on docs/app/page.tsx)
    exactly: changing the greeting from "hello from zero" to "hello
    graph", the literal change used throughout the real docs and the
    source article alike."""

    def setUp(self):
        self.graph = build_hello_world_graph()
        self.correct_hash = self.graph.graph_hash()

    def test_correct_guards_apply_the_patch(self):
        patched = apply_patch(
            self.graph,
            expect_graph_hash=self.correct_hash,
            node_id="#expr_653eeb6e",
            field_name="value",
            expect="hello from zero\n",
            value="hello graph\n",
        )
        self.assertEqual(patched.get("#expr_653eeb6e").fields["value"], "hello graph\n")

    def test_original_graph_is_never_mutated(self):
        apply_patch(
            self.graph,
            expect_graph_hash=self.correct_hash,
            node_id="#expr_653eeb6e",
            field_name="value",
            expect="hello from zero\n",
            value="hello graph\n",
        )
        self.assertEqual(self.graph.get("#expr_653eeb6e").fields["value"], "hello from zero\n")

    def test_patched_graph_has_a_different_hash(self):
        patched = apply_patch(
            self.graph,
            expect_graph_hash=self.correct_hash,
            node_id="#expr_653eeb6e",
            field_name="value",
            expect="hello from zero\n",
            value="hello graph\n",
        )
        self.assertNotEqual(patched.graph_hash(), self.correct_hash)

    def test_projection_before_and_after_matches_the_real_literal_text(self):
        before = project_hello_world(self.graph)
        self.assertIn('check world.out.write("hello from zero\\n")', before)

        patched = apply_patch(
            self.graph,
            expect_graph_hash=self.correct_hash,
            node_id="#expr_653eeb6e",
            field_name="value",
            expect="hello from zero\n",
            value="hello graph\n",
        )
        after = project_hello_world(patched)
        self.assertIn('check world.out.write("hello graph\\n")', after)


class TestStaleGraphHashGuard(unittest.TestCase):
    """The first of the two real guards: a patch built against an
    outdated view of the WHOLE graph must be refused before anything is
    touched, exactly the real compiler's own "fail before the invalid
    change becomes compiler input" property."""

    def test_wrong_graph_hash_is_refused(self):
        graph = build_hello_world_graph()
        with self.assertRaises(StaleGraphHash) as ctx:
            apply_patch(
                graph,
                expect_graph_hash="graph:0000000000000000",
                node_id="#expr_653eeb6e",
                field_name="value",
                expect="hello from zero\n",
                value="hello graph\n",
            )
        self.assertEqual(ctx.exception.expected, "graph:0000000000000000")
        self.assertEqual(ctx.exception.actual, graph.graph_hash())

    def test_a_concurrent_unrelated_edit_invalidates_a_pending_patch(self):
        """Simulates the real-world race the whole-graph hash guards
        against: agent A reads the graph, agent B patches an UNRELATED
        field first, then agent A's own stale patch (built from its
        earlier read) must be refused even though A never touched the
        field B changed."""
        graph = build_hello_world_graph()
        hash_seen_by_agent_a = graph.graph_hash()

        # Agent B edits something else first (the function's own name).
        graph.nodes["#fn_main"].fields["name"] = "renamed"

        with self.assertRaises(StaleGraphHash):
            apply_patch(
                graph,
                expect_graph_hash=hash_seen_by_agent_a,
                node_id="#expr_653eeb6e",
                field_name="value",
                expect="hello from zero\n",
                value="hello graph\n",
            )

    def test_refused_patch_leaves_graph_completely_untouched(self):
        graph = build_hello_world_graph()
        original_value = graph.get("#expr_653eeb6e").fields["value"]
        try:
            apply_patch(
                graph,
                expect_graph_hash="graph:0000000000000000",
                node_id="#expr_653eeb6e",
                field_name="value",
                expect="hello from zero\n",
                value="hello graph\n",
            )
        except StaleGraphHash:
            pass
        self.assertEqual(graph.get("#expr_653eeb6e").fields["value"], original_value)


class TestUnexpectedFieldValueGuard(unittest.TestCase):
    """The second real guard: even with a correct whole-graph hash, a
    patch whose `expect` doesn't match the field's actual current value
    is refused -- a stale read targeted at exactly the right node."""

    def test_wrong_expect_value_is_refused(self):
        graph = build_hello_world_graph()
        correct_hash = graph.graph_hash()
        with self.assertRaises(UnexpectedFieldValue) as ctx:
            apply_patch(
                graph,
                expect_graph_hash=correct_hash,
                node_id="#expr_653eeb6e",
                field_name="value",
                expect="some other stale text\n",
                value="hello graph\n",
            )
        self.assertEqual(ctx.exception.node_id, "#expr_653eeb6e")
        self.assertEqual(ctx.exception.field_name, "value")

    def test_refused_field_patch_leaves_graph_untouched(self):
        graph = build_hello_world_graph()
        correct_hash = graph.graph_hash()
        try:
            apply_patch(
                graph,
                expect_graph_hash=correct_hash,
                node_id="#expr_653eeb6e",
                field_name="value",
                expect="wrong\n",
                value="hello graph\n",
            )
        except UnexpectedFieldValue:
            pass
        self.assertEqual(graph.get("#expr_653eeb6e").fields["value"], "hello from zero\n")


class TestUnknownNode(unittest.TestCase):
    def test_patching_a_nonexistent_node_raises_unknown_node(self):
        graph = build_hello_world_graph()
        with self.assertRaises(UnknownNode):
            apply_patch(
                graph,
                expect_graph_hash=graph.graph_hash(),
                node_id="#does_not_exist",
                field_name="value",
                expect="x",
                value="y",
            )


if __name__ == "__main__":
    unittest.main()
