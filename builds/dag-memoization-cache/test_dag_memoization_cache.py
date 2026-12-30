"""Tests for signature.py / cache.py. Run with:
python3 -m unittest test_dag_memoization_cache -v
"""
from __future__ import annotations

import unittest

from signature import (
    ChangedCache,
    DynamicGraph,
    GraphNode,
    Link,
    Unhashable,
    get_ordered_ancestry,
    node_signature,
    to_hashable,
)
from cache import DagMemoCache


def linear_graph(const_value="seed=1"):
    """A -> B -> C, A has one constant input."""
    g = DynamicGraph()
    g.add(GraphNode("A", "LoadImage", {"path": const_value}))
    g.add(GraphNode("B", "Blur", {"image": Link("A")}))
    g.add(GraphNode("C", "Save", {"image": Link("B")}))
    return g


class TestAncestorIndexInvariance(unittest.TestCase):
    """The central, real property this whole mechanism exists for:
    renaming/renumbering nodes without changing the graph's STRUCTURE
    must not change the cache key -- a link is recorded by the
    ancestor's position in the ancestry list, never by its raw id."""

    def test_two_differently_numbered_but_structurally_identical_graphs_share_a_key(self):
        g1 = DynamicGraph()
        g1.add(GraphNode("1", "LoadImage", {"path": "x.png"}))
        g1.add(GraphNode("2", "Blur", {"image": Link("1")}))

        g2 = DynamicGraph()
        g2.add(GraphNode("node_a", "LoadImage", {"path": "x.png"}))
        g2.add(GraphNode("node_b", "Blur", {"image": Link("node_a")}))

        key1 = node_signature(g1, "2", ChangedCache(g1))
        key2 = node_signature(g2, "node_b", ChangedCache(g2))
        self.assertEqual(key1, key2)

    def test_different_constant_value_changes_the_key(self):
        g1 = linear_graph("x.png")
        g2 = linear_graph("y.png")
        key1 = node_signature(g1, "B", ChangedCache(g1))
        key2 = node_signature(g2, "B", ChangedCache(g2))
        self.assertNotEqual(key1, key2)


class TestTransitiveInvalidation(unittest.TestCase):
    """An upstream change must bust a DOWNSTREAM node's key too, even
    though the downstream node's own immediate inputs never changed --
    the entire point of folding ancestor signatures in recursively
    instead of hashing only a node's own direct inputs."""

    def test_changing_the_root_busts_every_downstream_key(self):
        g1 = linear_graph("x.png")
        g2 = linear_graph("y.png")
        changed1, changed2 = ChangedCache(g1), ChangedCache(g2)
        self.assertNotEqual(node_signature(g1, "B", changed1), node_signature(g2, "B", changed2))
        self.assertNotEqual(node_signature(g1, "C", changed1), node_signature(g2, "C", changed2))

    def test_unrelated_sibling_branch_does_not_affect_an_untouched_branch(self):
        g = DynamicGraph()
        g.add(GraphNode("A", "LoadImage", {"path": "x.png"}))
        g.add(GraphNode("B", "Blur", {"image": Link("A")}))
        g.add(GraphNode("SiblingRoot", "LoadImage", {"path": "unrelated.png"}))
        changed = ChangedCache(g)
        key_before = node_signature(g, "B", changed)

        g.add(GraphNode("SiblingRoot", "LoadImage", {"path": "DIFFERENT.png"}))
        changed2 = ChangedCache(g)
        key_after = node_signature(g, "B", changed2)
        self.assertEqual(key_before, key_after)


class TestDiamondSharedAncestor(unittest.TestCase):
    """A shared ancestor reached by two different paths must appear
    exactly once in the ancestry list, at its first-discovered
    position -- not duplicated."""

    def test_shared_ancestor_listed_once(self):
        g = DynamicGraph()
        g.add(GraphNode("Root", "LoadImage", {"path": "x.png"}))
        g.add(GraphNode("Left", "Blur", {"image": Link("Root")}))
        g.add(GraphNode("Right", "Sharpen", {"image": Link("Root")}))
        g.add(GraphNode("Merge", "Composite", {"a": Link("Left"), "b": Link("Right")}))
        ancestors, order_mapping = get_ordered_ancestry(g, "Merge")
        self.assertEqual(ancestors.count("Root"), 1)
        self.assertEqual(sorted(ancestors), ["Left", "Right", "Root"])


class TestIsChangedVolatility(unittest.TestCase):
    """A node that opts in to a changed_fn (the IS_CHANGED equivalent)
    must get a different signature whenever that function's return
    value differs -- and a changed_fn that RAISES must fail toward
    "never cache," not crash and not silently cache a wrong result."""

    def test_changed_fn_return_value_feeds_the_signature(self):
        g1 = DynamicGraph()
        g1.add(GraphNode("Seed", "RandomSeed", {}, changed_fn=lambda: 42))
        g2 = DynamicGraph()
        g2.add(GraphNode("Seed", "RandomSeed", {}, changed_fn=lambda: 43))
        self.assertNotEqual(
            node_signature(g1, "Seed", ChangedCache(g1)),
            node_signature(g2, "Seed", ChangedCache(g2)),
        )

    def test_changed_fn_memoized_once_per_cache_instance(self):
        calls = {"n": 0}

        def flaky():
            calls["n"] += 1
            return calls["n"]

        g = DynamicGraph()
        g.add(GraphNode("Seed", "RandomSeed", {}, changed_fn=flaky))
        changed = ChangedCache(g)
        v1 = changed.get("Seed")
        v2 = changed.get("Seed")
        self.assertEqual(v1, v2)
        self.assertEqual(calls["n"], 1)

    def test_raising_changed_fn_never_equals_itself_across_two_fresh_calls(self):
        def boom():
            raise RuntimeError("external resource unavailable")

        g1 = DynamicGraph()
        g1.add(GraphNode("Seed", "RandomSeed", {}, changed_fn=boom))
        g2 = DynamicGraph()
        g2.add(GraphNode("Seed", "RandomSeed", {}, changed_fn=boom))
        # Two completely independent evaluations of the SAME crashing
        # hook must still never produce equal signatures -- the fail-
        # safe-to-recompute property, proven, not merely "doesn't crash."
        key1 = node_signature(g1, "Seed", ChangedCache(g1))
        key2 = node_signature(g2, "Seed", ChangedCache(g2))
        self.assertNotEqual(key1, key2)


class TestUnhashableConstantForcesMiss(unittest.TestCase):
    """A constant input whose type to_hashable doesn't know how to
    represent (not a primitive, Mapping, or Sequence) must force a
    cache miss rather than being silently dropped or crashing."""

    def test_two_unhashable_sentinels_are_never_equal(self):
        self.assertNotEqual(Unhashable(), Unhashable())

    def test_node_with_opaque_object_input_never_matches_a_second_evaluation(self):
        class Opaque:
            pass

        g1 = DynamicGraph()
        g1.add(GraphNode("A", "Custom", {"thing": Opaque()}))
        g2 = DynamicGraph()
        g2.add(GraphNode("A", "Custom", {"thing": Opaque()}))
        key1 = node_signature(g1, "A", ChangedCache(g1))
        key2 = node_signature(g2, "A", ChangedCache(g2))
        self.assertNotEqual(key1, key2)

    def test_primitive_and_mapping_and_sequence_inputs_DO_match_across_evaluations(self):
        # The discrimination half: ordinary hashable shapes must NOT
        # be forced to miss -- only genuinely-unhashable ones.
        g1 = DynamicGraph()
        g1.add(GraphNode("A", "Custom", {"n": 3, "opts": {"x": 1, "y": [1, 2, 3]}}))
        g2 = DynamicGraph()
        g2.add(GraphNode("A", "Custom", {"n": 3, "opts": {"x": 1, "y": [1, 2, 3]}}))
        key1 = node_signature(g1, "A", ChangedCache(g1))
        key2 = node_signature(g2, "A", ChangedCache(g2))
        self.assertEqual(key1, key2)


class TestOwnIdOptIn(unittest.TestCase):
    """A node that opts in to including its own id in its signature
    (the real NOT_IDEMPOTENT / UNIQUE_ID-hidden-input escape hatch)
    must NOT share a cache key with a structurally-identical sibling
    -- the one case where the ancestor-index-invariance property is
    deliberately overridden."""

    def test_opted_in_node_does_not_share_a_key_with_an_identical_sibling(self):
        g = DynamicGraph()
        g.add(GraphNode("A", "ReadRandomUniqueThing", {}, include_own_id_in_signature=True))
        g.add(GraphNode("B", "ReadRandomUniqueThing", {}, include_own_id_in_signature=True))
        changed = ChangedCache(g)
        self.assertNotEqual(node_signature(g, "A", changed), node_signature(g, "B", changed))

    def test_non_opted_in_identical_siblings_DO_share_a_key(self):
        g = DynamicGraph()
        g.add(GraphNode("A", "LoadImage", {"path": "x.png"}))
        g.add(GraphNode("B", "LoadImage", {"path": "x.png"}))
        changed = ChangedCache(g)
        self.assertEqual(node_signature(g, "A", changed), node_signature(g, "B", changed))


class TestDagMemoCache(unittest.TestCase):
    """End-to-end: the cache actually memoizes real "executions" and
    actually re-executes when the signature changes."""

    def test_identical_graph_rerun_is_a_cache_hit(self):
        cache = DagMemoCache()
        calls = []

        def run(graph, node_ids):
            cache.set_graph(graph, node_ids)
            results = []
            for nid in node_ids:
                hit = cache.get(nid)
                if hit is not None:
                    results.append(hit)
                    continue
                calls.append(nid)
                output = f"output-of-{nid}"
                cache.set(nid, output)
                results.append(cache.get(nid))
            return results

        g = linear_graph("x.png")
        run(g, ["A", "B", "C"])
        cache.end_tick()
        self.assertEqual(calls, ["A", "B", "C"])

        results2 = run(g, ["A", "B", "C"])
        cache.end_tick()
        self.assertTrue(all(r.cache_hit for r in results2))
        # No new executions happened on the second, identical tick.
        self.assertEqual(calls, ["A", "B", "C"])

    def test_changing_the_root_forces_downstream_re_execution(self):
        cache = DagMemoCache()
        calls = []

        def run(graph, node_ids):
            cache.set_graph(graph, node_ids)
            out = []
            for nid in node_ids:
                hit = cache.get(nid)
                if hit is not None:
                    out.append(hit)
                    continue
                calls.append(nid)
                cache.set(nid, f"output-of-{nid}")
                out.append(cache.get(nid))
            return out

        run(linear_graph("x.png"), ["A", "B", "C"])
        cache.end_tick()
        calls.clear()

        run(linear_graph("y.png"), ["A", "B", "C"])
        cache.end_tick()
        # Changing the root's own constant must re-run A AND every
        # downstream node that depends on it, even though B's and C's
        # own direct inputs (a link, not a value) never literally changed.
        self.assertEqual(calls, ["A", "B", "C"])

    def test_clean_unused_evicts_entries_from_a_tick_that_already_ended(self):
        cache = DagMemoCache()
        g = linear_graph("x.png")
        cache.set_graph(g, ["A"])
        cache.set("A", "output")
        self.assertEqual(cache.size(), 1)
        cache.end_tick()

        evicted = cache.clean_unused()
        self.assertEqual(evicted, 1)
        self.assertEqual(cache.size(), 0)

    def test_clean_unused_preserves_entries_still_referenced_by_a_live_tick(self):
        cache = DagMemoCache()
        g = linear_graph("x.png")
        cache.set_graph(g, ["A", "B"])
        cache.set("A", "a-out")
        cache.set("B", "b-out")
        # A second, still-live tick references the SAME graph/keys
        # (e.g. a second concurrent request against identical input) --
        # ending the first tick alone must not evict what the second
        # still needs.
        cache.set_graph(g, ["A", "B"])
        cache.end_tick()  # ends only the second set_graph's own key-set binding

        evicted = cache.clean_unused()
        self.assertEqual(evicted, 0)
        self.assertEqual(cache.size(), 2)


if __name__ == "__main__":
    unittest.main()
