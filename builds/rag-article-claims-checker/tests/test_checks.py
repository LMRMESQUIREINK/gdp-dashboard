import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from syntax_check import check_snippet_syntax
from dataset_match import check_claimed_query_in_dataset
from model_claim_check import check_claimed_model_usage


# The two real code lines from the pasted Fareed Khan article's own
# "Knowledge Graph" section (its `build_knowledge_graph` snippet),
# copied verbatim.
ARTICLE_ADD_NODE_LINE = (
    'graph.add_node(i, text=chunk["text"], concepts := extract_concepts(chunk["text"]), embedding=emb)'
)
ARTICLE_SIMILARITY_LINE = (
    'sim = np.dot(embeddings[i], embeddings[j]) / '
    '(np.linalg.norm(embeddings[i])  np.linalg.norm(embeddings[j]))'
)

# The real, equivalent lines from the actual, committed repo
# (`FareedKhan-dev/all-rag-techniques`, cloned via the `hemmydev` and
# `forkgitss` forks after the original repo returned a 404), cell 12 of
# `17_graph_rag.ipynb` -- copied verbatim, not rewritten.
REAL_ADD_NODE_CALL = (
    'graph.add_node(i, \n'
    '              text=chunk["text"], \n'
    '              concepts=concepts,\n'
    '              embedding=embeddings[i])'
)
REAL_SIMILARITY_LINE = (
    'similarity = np.dot(embeddings[i], embeddings[j]) / '
    '(np.linalg.norm(embeddings[i]) * np.linalg.norm(embeddings[j]))'
)

# The real `data/val.json`'s 10 questions, copied verbatim from the real,
# committed repo.
REAL_VAL_JSON_QUESTIONS = [
    {"question": "What is 'Explainable AI' and why is it considered important?"},
    {"question": "Can AI be used to predict earthquakes?"},
    {"question": "What are some of the ethical concerns related to AI-powered facial recognition?"},
    {"question": "How does AI contribute to personalized medicine?"},
    {"question": "Does the document mention any specific companies developing AI technology?"},
    {"question": "What is the role of AI in smart grids?"},
    {"question": "Can AI write a complete, original novel?"},
    {"question": "What is a 'cobot'?"},
    {"question": "What is Direct Air Capture (DAC) used for?"},
    {"question": "Is AI currently being used to control nuclear weapons systems?"},
]

# The article's own claimed test query, quoted verbatim.
ARTICLE_CLAIMED_QUERY = (
    "How does AI's reliance on massive data sets act as a double-edged sword?"
)

# A real line from the real repo's `1_simple_rag.ipynb`, copied verbatim --
# the default embedding model the real notebooks actually call.
REAL_CODEBASE_FILES = {
    "1_simple_rag.ipynb": 'def create_embeddings(text, model="BAAI/bge-en-icl"):\n'
    '    model (str): The model to be used for creating embeddings. '
    'Default is "BAAI/bge-en-icl".',
}


class TestSnippetSyntax(unittest.TestCase):
    def test_articles_add_node_line_is_a_real_syntax_error(self):
        result = check_snippet_syntax(ARTICLE_ADD_NODE_LINE)
        self.assertFalse(result.valid)
        self.assertIn("positional argument follows keyword argument", result.error_message)

    def test_articles_similarity_line_is_a_real_syntax_error(self):
        result = check_snippet_syntax(ARTICLE_SIMILARITY_LINE)
        self.assertFalse(result.valid)
        self.assertIsNotNone(result.error_message)

    def test_the_real_repos_equivalent_add_node_call_is_valid(self):
        # Wrapped in a dummy function body since the real snippet is an
        # indented statement, not a bare expression.
        wrapped = f"def f():\n    {REAL_ADD_NODE_CALL}"
        result = check_snippet_syntax(wrapped)
        self.assertTrue(result.valid)

    def test_the_real_repos_equivalent_similarity_line_is_valid(self):
        result = check_snippet_syntax(REAL_SIMILARITY_LINE)
        self.assertTrue(result.valid)

    def test_a_plain_valid_snippet_passes(self):
        self.assertTrue(check_snippet_syntax("x = 1 + 2").valid)


class TestDatasetMatch(unittest.TestCase):
    def test_articles_claimed_query_does_not_exist_in_the_real_val_json(self):
        result = check_claimed_query_in_dataset(
            ARTICLE_CLAIMED_QUERY, REAL_VAL_JSON_QUESTIONS
        )
        self.assertFalse(result.found)
        self.assertEqual(result.checked_entries, 10)
        # Not just "no exact match" -- the closest real entry is also a
        # genuinely weak match, not a near-miss hiding under the surface.
        self.assertLess(result.best_fuzzy_ratio, 0.3)
        self.assertFalse(result.close_match(threshold=0.5))

    def test_a_real_entrys_own_question_matches_itself_exactly(self):
        # Discrimination test: the checker isn't just always reporting
        # "not found" -- a genuine match is found when one exists.
        real_query = REAL_VAL_JSON_QUESTIONS[0]["question"]
        result = check_claimed_query_in_dataset(real_query, REAL_VAL_JSON_QUESTIONS)
        self.assertTrue(result.found)
        self.assertEqual(result.exact_match_index, 0)

    def test_case_and_whitespace_differences_still_match(self):
        result = check_claimed_query_in_dataset(
            "  CAN ai   be used to predict EARTHQUAKES?  ",
            REAL_VAL_JSON_QUESTIONS,
        )
        self.assertTrue(result.found)
        self.assertEqual(result.exact_match_index, 1)

    def test_empty_dataset_reports_no_match_and_zero_checked(self):
        result = check_claimed_query_in_dataset("anything", [])
        self.assertFalse(result.found)
        self.assertEqual(result.checked_entries, 0)


class TestModelClaimCheck(unittest.TestCase):
    def test_claimed_taylorai_model_never_appears_in_the_real_notebook(self):
        result = check_claimed_model_usage(
            "TaylorAI/gte-tiny",
            REAL_CODEBASE_FILES,
            alternative_models=["BAAI/bge-en-icl"],
        )
        self.assertTrue(result.claim_unsupported)
        self.assertEqual(result.claimed_model_occurrences, 0)
        self.assertEqual(result.file_count_with_claimed_model, 0)
        self.assertEqual(result.dominant_alternative, "BAAI/bge-en-icl")
        self.assertGreater(result.alternative_counts["BAAI/bge-en-icl"], 0)

    def test_a_model_that_really_is_used_is_not_flagged_unsupported(self):
        # Discrimination test: a real, present claim passes cleanly.
        result = check_claimed_model_usage("BAAI/bge-en-icl", REAL_CODEBASE_FILES)
        self.assertFalse(result.claim_unsupported)
        self.assertGreater(result.claimed_model_occurrences, 0)
        self.assertEqual(result.file_count_with_claimed_model, 1)

    def test_no_alternatives_supplied_gives_no_dominant_alternative(self):
        result = check_claimed_model_usage("BAAI/bge-en-icl", REAL_CODEBASE_FILES)
        self.assertIsNone(result.dominant_alternative)

    def test_empty_codebase_reports_claim_unsupported(self):
        result = check_claimed_model_usage("anything", {})
        self.assertTrue(result.claim_unsupported)


if __name__ == "__main__":
    unittest.main()
