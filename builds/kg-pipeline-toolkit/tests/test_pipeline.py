import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from chunking import chunk_text
from triple_extraction import parse_triples_from_llm_response, RawTriple
from normalize import normalize_and_dedup
from graph_build import build_graph
from reconcile import PipelineSummary, reconcile_summary


# The real 324-word Marie Curie biography, copied verbatim from
# code.ipynb's own input cell (cell 16/exec_count=7) -- not reconstructed
# from the pasted article's own truncated display of it, which cuts the
# middle out with "[... rest of the text prints here ...]". This is the
# real, complete source text the real notebook actually chunked.
REAL_MARIE_CURIE_TEXT = """
Marie Curie, born Maria Skłodowska in Warsaw, Poland, was a pioneering physicist and chemist.
She conducted groundbreaking research on radioactivity. Together with her husband, Pierre Curie,
she discovered the elements polonium and radium. Marie Curie was the first woman to win a Nobel Prize,
the first person and only woman to win the Nobel Prize twice, and the only person to win the Nobel Prize
in two different scientific fields. She won the Nobel Prize in Physics in 1903 with Pierre Curie
and Henri Becquerel. Later, she won the Nobel Prize in Chemistry in 1911 for her work on radium and
polonium. During World War I, she developed mobile radiography units, known as 'petites Curies',
to provide X-ray services to field hospitals. Marie Curie died in 1934 from aplastic anemia, likely
caused by her long-term exposure to radiation.

Marie was born on November 7, 1867, to a family of teachers who valued education. She received her
early schooling in Warsaw but moved to Paris in 1891 to continue her studies at the Sorbonne, where
she earned degrees in physics and mathematics. She met Pierre Curie, a professor of physics, in 1894,
and they married in 1895, beginning a productive scientific partnership. Following Pierre's tragic
death in a street accident in 1906, Marie took over his teaching position, becoming the first female
professor at the Sorbonne.

The Curies' work on radioactivity was conducted in challenging conditions, in a poorly equipped shed
with no proper ventilation, as they processed tons of pitchblende ore to isolate radium. Marie Curie
established the Curie Institute in Paris, which became a major center for medical research. She had
two daughters: Irène, who later won a Nobel Prize in Chemistry with her husband, and Eve, who became
a writer. Marie's notebooks are still radioactive today and are kept in lead-lined boxes. Her legacy
includes not only her scientific discoveries but also her role in breaking gender barriers in academia
and science.
"""

# The real raw LLM output for chunk 1, copied verbatim from code.ipynb's
# own committed cell 34 output -- the real response that produced the real
# 18 triples reported in cell 36/42/48.
REAL_RAW_LLM_OUTPUT_CHUNK_1 = """[
  { "subject": "marie curie", "predicate": "born as", "object": "maria skłodowska" },
  { "subject": "marie curie", "predicate": "born in", "object": "warsaw, poland" },
  { "subject": "marie curie", "predicate": "was", "object": "physicist" },
  { "subject": "marie curie", "predicate": "was", "object": "chemist" },
  { "subject": "marie curie", "predicate": "conducted", "object": "research on radioactivity" },
  { "subject": "marie curie", "predicate": "discovered", "object": "polonium" },
  { "subject": "marie curie", "predicate": "discovered", "object": "radium" },
  { "subject": "marie curie", "predicate": "was", "object": "first woman to win nobel prize" },
  { "subject": "marie curie", "predicate": "was", "object": "first person to win nobel prize twice" },
  { "subject": "marie curie", "predicate": "was", "object": "only woman to win nobel prize twice" },
  { "subject": "marie curie", "predicate": "was", "object": "only person to win nobel prize in two scientific fields" },
  { "subject": "marie curie", "predicate": "won", "object": "nobel prize in physics" },
  { "subject": "marie curie", "predicate": "won", "object": "nobel prize in chemistry" },
  { "subject": "marie curie", "predicate": "developed", "object": "mobile radiography units" },
  { "subject": "marie curie", "predicate": "died in", "object": "1934" },
  { "subject": "marie curie", "predicate": "died from", "object": "aplastic anemia" },
  { "subject": "marie curie", "predicate": "born on", "object": "november 7, 1867" },
  { "subject": "marie curie", "predicate": "born to", "object": "family of teachers" }
]"""


class TestChunkingMatchesRealNotebook(unittest.TestCase):
    def test_real_text_splits_into_the_real_three_chunks(self):
        chunks = chunk_text(REAL_MARIE_CURIE_TEXT, chunk_size=150, overlap=30)
        self.assertEqual(len(chunks), 3)
        # The real notebook's own cell 26 output: 150, 150, 84 words.
        self.assertEqual([c.word_count for c in chunks], [150, 150, 84])
        self.assertEqual(chunks[0].chunk_number, 1)
        self.assertEqual(chunks[2].chunk_number, 3)

    def test_overlap_must_be_smaller_than_chunk_size(self):
        with self.assertRaises(ValueError):
            chunk_text("a b c", chunk_size=10, overlap=10)

    def test_empty_text_produces_no_chunks(self):
        self.assertEqual(chunk_text("", chunk_size=10, overlap=2), [])


class TestTripleParsing(unittest.TestCase):
    def test_parses_the_real_chunk_1_response_into_18_triples(self):
        triples = parse_triples_from_llm_response(REAL_RAW_LLM_OUTPUT_CHUNK_1, chunk_number=1)
        self.assertEqual(len(triples), 18)
        self.assertEqual(triples[0].subject, "marie curie")
        self.assertEqual(triples[0].predicate, "born as")
        self.assertEqual(triples[0].object, "maria skłodowska")
        self.assertTrue(all(t.chunk == 1 for t in triples))

    def test_dict_wrapped_array_fallback(self):
        raw = '{"triples": [{"subject": "a", "predicate": "b", "object": "c"}]}'
        triples = parse_triples_from_llm_response(raw)
        self.assertEqual(len(triples), 1)
        self.assertEqual(triples[0].object, "c")

    def test_regex_fallback_for_prose_or_fence_wrapped_json(self):
        raw = (
            "Here is the JSON:\n```json\n"
            '[{"subject": "a", "predicate": "b", "object": "c"}]'
            "\n```"
        )
        triples = parse_triples_from_llm_response(raw)
        self.assertEqual(len(triples), 1)

    def test_malformed_response_returns_no_triples(self):
        self.assertEqual(parse_triples_from_llm_response("not json at all"), [])

    def test_objects_missing_a_required_key_are_dropped(self):
        raw = '[{"subject": "a", "predicate": "b"}, {"subject": "x", "predicate": "y", "object": "z"}]'
        triples = parse_triples_from_llm_response(raw)
        self.assertEqual(len(triples), 1)
        self.assertEqual(triples[0].subject, "x")


class TestNormalizeAgainstRealFixture(unittest.TestCase):
    def _real_18_triples(self):
        return parse_triples_from_llm_response(REAL_RAW_LLM_OUTPUT_CHUNK_1, chunk_number=1)

    def test_real_18_triples_normalize_to_exactly_18_with_zero_removed(self):
        # Reproduces code.ipynb's own cell 42 output exactly: 0 empty
        # removed, 0 duplicates removed, 18 final.
        result = normalize_and_dedup(self._real_18_triples())
        self.assertEqual(result.original_count, 18)
        self.assertEqual(result.empty_removed_count, 0)
        self.assertEqual(result.duplicates_removed_count, 0)
        self.assertEqual(result.final_count, 18)

    def test_a_real_duplicate_under_different_casing_is_caught(self):
        # Discrimination test: a planted near-duplicate (different case and
        # surrounding whitespace, same real fact) must collapse to the
        # existing entry, not add a 19th.
        triples = self._real_18_triples() + [
            RawTriple(subject="  Marie Curie ", predicate=" WON  ", object="Nobel Prize In Physics", chunk=1)
        ]
        result = normalize_and_dedup(triples)
        self.assertEqual(result.duplicates_removed_count, 1)
        self.assertEqual(result.final_count, 18)

    def test_empty_field_after_stripping_is_removed(self):
        triples = [RawTriple(subject="  ", predicate="p", object="o", chunk=1)]
        result = normalize_and_dedup(triples)
        self.assertEqual(result.empty_removed_count, 1)
        self.assertEqual(result.final_count, 0)


class TestGraphBuildAgainstRealFixture(unittest.TestCase):
    def test_real_18_normalized_triples_build_the_real_19_node_18_edge_graph(self):
        # Reproduces code.ipynb's own cell 48 output exactly: 19 nodes,
        # 18 edges (one subject, "marie curie", with 18 distinct objects).
        raw = parse_triples_from_llm_response(REAL_RAW_LLM_OUTPUT_CHUNK_1, chunk_number=1)
        normalized = normalize_and_dedup(raw).triples
        graph = build_graph(normalized)
        self.assertEqual(graph.number_of_nodes(), 19)
        self.assertEqual(graph.number_of_edges(), 18)
        self.assertEqual(graph.degree("marie curie"), 18)

    def test_digraph_overwrite_semantics_on_a_repeated_source_target_pair(self):
        # Reproduces the real notebook's own explicit warning: "DiGraph
        # overwrites edges with same source/target."
        from normalize import NormalizedTriple

        triples = [
            NormalizedTriple(subject="a", predicate="first label", object="b"),
            NormalizedTriple(subject="a", predicate="second label", object="b"),
        ]
        graph = build_graph(triples)
        self.assertEqual(graph.number_of_nodes(), 2)
        self.assertEqual(graph.number_of_edges(), 1)  # not 2 -- overwritten
        self.assertEqual(graph.edges()[0][2], "second label")


class TestReconcileSummary(unittest.TestCase):
    """The central new mechanism this round adds, proven against this
    round's own real finding."""

    def _real_pipeline_data(self):
        raw = parse_triples_from_llm_response(REAL_RAW_LLM_OUTPUT_CHUNK_1, chunk_number=1)
        norm_result = normalize_and_dedup(raw)
        graph = build_graph(norm_result.triples)
        return raw, norm_result, graph

    def test_flags_the_real_article_discrepancy(self):
        # The article's own "Summary of Extraction" prose numbers,
        # explicitly commented "# <--- Example total" / "# <--- Example:
        # some duplicates found" / "# <--- Example final count" in the
        # pasted source, framed by surrounding prose as "based on the
        # full notebook run" -- checked here against the REAL underlying
        # triple list the real, committed code.ipynb actually produced
        # (18 triples from a single-chunk demo, not 45 from a full run).
        article_example_summary = PipelineSummary(
            chunks_defined=3,
            chunks_processed=3,
            failed_chunks=0,
            total_extracted=45,
            empty_removed=0,
            duplicates_removed=3,
            final_count=42,
        )
        raw, norm_result, graph = self._real_pipeline_data()

        report = reconcile_summary(
            article_example_summary,
            raw_triples_before_normalization=raw,
            normalized_triples=norm_result.triples,
            graph=graph,
        )

        self.assertFalse(report.ok)
        self.assertTrue(
            any("total_extracted (45)" in m and "18" in m for m in report.mismatches)
        )
        self.assertTrue(
            any("final_count (42)" in m and "18" in m for m in report.mismatches)
        )

    def test_passes_on_the_real_self_consistent_numbers(self):
        # The honest discrimination case: the REAL numbers the real
        # notebook actually produced (18 total, 0 removed, 18 final,
        # 19 nodes/18 edges) must reconcile cleanly against themselves --
        # this checker does not just always fail.
        real_summary = PipelineSummary(
            chunks_defined=3,
            chunks_processed=3,
            failed_chunks=0,
            total_extracted=18,
            empty_removed=0,
            duplicates_removed=0,
            final_count=18,
        )
        raw, norm_result, graph = self._real_pipeline_data()

        report = reconcile_summary(
            real_summary,
            raw_triples_before_normalization=raw,
            normalized_triples=norm_result.triples,
            graph=graph,
        )
        self.assertTrue(report.ok)
        self.assertEqual(report.mismatches, [])

    def test_catches_an_internal_arithmetic_error_even_with_no_data_supplied(self):
        # A summary can be self-contradictory even before it's checked
        # against any real underlying list at all.
        bad_summary = PipelineSummary(
            chunks_defined=3,
            chunks_processed=3,
            failed_chunks=0,
            total_extracted=20,
            empty_removed=1,
            duplicates_removed=1,
            final_count=20,  # should be 18
        )
        report = reconcile_summary(bad_summary)
        self.assertFalse(report.ok)
        self.assertTrue(any("final_count (20)" in m for m in report.mismatches))

    def test_catches_chunks_processed_plus_failed_exceeding_defined(self):
        bad_summary = PipelineSummary(
            chunks_defined=3,
            chunks_processed=3,
            failed_chunks=1,  # 3 + 1 > 3
            total_extracted=18,
            empty_removed=0,
            duplicates_removed=0,
            final_count=18,
        )
        report = reconcile_summary(bad_summary)
        self.assertFalse(report.ok)
        self.assertTrue(any("exceeds chunks_defined" in m for m in report.mismatches))

    def test_graph_with_more_edges_than_final_count_is_flagged(self):
        from normalize import NormalizedTriple

        # Impossible by construction, but the check must still fire if it
        # were ever handed data claiming it.
        graph = build_graph(
            [
                NormalizedTriple(subject="a", predicate="p1", object="b"),
                NormalizedTriple(subject="c", predicate="p2", object="d"),
            ]
        )
        summary = PipelineSummary(
            chunks_defined=1,
            chunks_processed=1,
            failed_chunks=0,
            total_extracted=1,
            empty_removed=0,
            duplicates_removed=0,
            final_count=1,  # graph actually has 2 edges
        )
        report = reconcile_summary(summary, graph=graph)
        self.assertFalse(report.ok)
        self.assertTrue(any("graph edge count" in m for m in report.mismatches))


if __name__ == "__main__":
    unittest.main()
