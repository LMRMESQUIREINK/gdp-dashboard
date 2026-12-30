"""Tests for extract_claims.py -- the raw-article-text auto-extraction
mode. tests/fixtures/12-repo-learning-path-article.txt is a condensed
reconstruction of the real article this build came from (same repo
links, same lesson-count figures, same byline wording, same archived
notice, in the same numbered-heading shape) -- not a byte-for-byte copy
of the full ~2,500-word article, which also carries a lot of prose
(prerequisites, mini-projects, "why now") this module was never meant
to parse. What matters for these tests is that the extractable facts
are worded exactly as the real article worded them.
"""

import os
import unittest

from curriculum_auditor import RepoClaim, audit_manifest
from extract_claims import (
    auto_extract_manifest,
    extract_archived_claim,
    extract_author_byline,
    extract_lesson_count_claim,
    extract_repo_links,
    split_into_sections,
)

FIXTURES = os.path.join(os.path.dirname(__file__), "tests", "fixtures")

with open(os.path.join(FIXTURES, "12-repo-learning-path-article.txt"), encoding="utf-8") as f:
    ARTICLE_TEXT = f.read()

with open(os.path.join(FIXTURES, "12-repo-learning-path-part2-article.txt"), encoding="utf-8") as f:
    PART2_ARTICLE_TEXT = f.read()

with open(os.path.join(FIXTURES, "oss-agent-stack-25-projects-2027-article.txt"), encoding="utf-8") as f:
    OSS_AGENT_STACK_ARTICLE_TEXT = f.read()

# A third, independently-written listicle -- 9 categories of AI-agent
# tooling rather than a learning curriculum -- transcribed directly
# from the real pasted article (headings, GitHub links and surrounding
# sentences preserved verbatim; "why it matters" prose trimmed). Named
# "BrowserSkill/BrowserSkill" is the article's own real link text --
# the real repo lives at a different owner (Tencent), confirmed by web
# search and a live git ls-remote, both run before writing this
# fixture (see TestLiveExistenceCheck.
# test_the_real_browserskill_link_in_the_article_is_broken below).
OSS_AGENT_STACK_EXPECTED_REPOS = [
    "pydantic/pydantic-ai",
    "deepset-ai/haystack",
    "stanfordnlp/dspy",
    "Skyvern-AI/skyvern",
    "BrowserSkill/BrowserSkill",
    "livekit/agents",
    "hexgrad/kokoro",
    "docling-project/docling",
    "datalab-to/marker",
    "Unstructured-IO/unstructured",
    "getzep/graphiti",
    "topoteretes/cognee",
    "promptfoo/promptfoo",
    "UKGovernmentBEIS/inspect_ai",
    "confident-ai/deepeval",
    "openlit/openlit",
    "langfuse/langfuse",
    "Helicone/helicone",
    "ServiceNow/BrowserGym",
    "xlang-ai/OSWorld",
    "SWE-agent/mini-swe-agent",
    "stanford-oval/storm",
    "sinaptik-ai/pandas-ai",
]

PART2_EXPECTED_REPOS = [
    "openai/openai-cookbook",
    "anthropics/claude-cookbooks",
    "Shubhamsaboo/awesome-llm-apps",
    "huggingface/agents-course",
    "NirDiamant/GenAI_Agents",
    "KalyanM45/AI-Project-Gallery",
    "asgeirtj/system_prompts_leaks",
    "priyanshop754/vibe-coding-playbook",
    "ombharatiya/ai-system-design-guide",
    "donnemartin/system-design-primer",
    "florinpop17/app-ideas",
    "The-Cool-Coders/Project-Ideas-And-Resources",
]

EXPECTED_REPOS = [
    "mml-book/mml-book.github.io",
    "microsoft/AI-For-Beginners",
    "microsoft/generative-ai-for-beginners",
    "dair-ai/Prompt-Engineering-Guide",
    "mlabonne/llm-course",
    "rasbt/LLMs-from-scratch",
    "FareedKhan-dev/train-llm-from-scratch",
    "karpathy/nanochat",
    "huggingface/ml-intern",
    "harvard-edge/cs249r_book",
    "labmlai/annotated_deep_learning_paper_implementations",
    "rohitg00/ai-engineering-from-scratch",
]


class TestExtractRepoLinks(unittest.TestCase):
    def test_finds_all_12_real_repos_in_order_no_duplicates(self):
        self.assertEqual(extract_repo_links(ARTICLE_TEXT), EXPECTED_REPOS)

    def test_strips_utm_query_params(self):
        repos = extract_repo_links("See https://github.com/foo/bar?utm_campaign=x&utm_source=y")
        self.assertEqual(repos, ["foo/bar"])

    def test_a_link_into_a_repo_subpath_still_resolves_to_that_repo(self):
        # .../issues/12 and .../blob/main/x.py are both still about
        # repo foo/bar -- a listicle linking to a repo's issues page
        # is citing that repo, not a different, nonexistent one.
        repos = extract_repo_links("https://github.com/foo/bar/issues/12 and https://github.com/foo/bar/blob/main/x.py")
        self.assertEqual(repos, ["foo/bar"])

    def test_a_real_repo_link_alongside_a_sub_path_link_is_still_found_once(self):
        repos = extract_repo_links(
            "https://github.com/foo/bar and also https://github.com/foo/bar/tree/main/docs"
        )
        self.assertEqual(repos, ["foo/bar"])


class TestSplitIntoSections(unittest.TestCase):
    def test_splits_into_exactly_12_sections(self):
        sections = split_into_sections(ARTICLE_TEXT)
        self.assertEqual(len(sections), 12)

    def test_each_section_starts_with_its_own_numbered_heading(self):
        sections = split_into_sections(ARTICLE_TEXT)
        self.assertTrue(sections[4].lstrip().startswith("5. LLM Course"))
        self.assertTrue(sections[8].lstrip().startswith("9. Hugging Face ML Intern"))


class TestLessonCountExtraction(unittest.TestCase):
    def test_extracts_the_real_24_lesson_claim_from_its_section(self):
        sections = split_into_sections(ARTICLE_TEXT)
        self.assertEqual(extract_lesson_count_claim(sections[1]), 24)

    def test_extracts_the_real_21_lesson_claim_from_its_section(self):
        sections = split_into_sections(ARTICLE_TEXT)
        self.assertEqual(extract_lesson_count_claim(sections[2]), 21)

    def test_none_for_a_section_with_no_lesson_count(self):
        sections = split_into_sections(ARTICLE_TEXT)
        self.assertIsNone(extract_lesson_count_claim(sections[0]))


class TestArchivedClaimExtraction(unittest.TestCase):
    def test_the_real_ml_intern_section_is_flagged_archived(self):
        sections = split_into_sections(ARTICLE_TEXT)
        self.assertTrue(extract_archived_claim(sections[8]))

    def test_an_ordinary_active_section_is_not_flagged(self):
        sections = split_into_sections(ARTICLE_TEXT)
        self.assertIsNone(extract_archived_claim(sections[1]))


class TestAuthorBylineExtraction(unittest.TestCase):
    def test_extracts_the_real_misattributed_byline(self):
        sections = split_into_sections(ARTICLE_TEXT)
        self.assertEqual(extract_author_byline(sections[4]), "Maarten Grootendorst")

    def test_no_byline_on_a_heading_with_no_by_clause(self):
        sections = split_into_sections(ARTICLE_TEXT)
        self.assertIsNone(extract_author_byline(sections[0]))

    def test_does_not_mistake_a_body_sentence_for_a_byline(self):
        # "by" appears in body prose elsewhere in the article (e.g.
        # "written by the community") -- only the heading line counts.
        section = "9. Some Tool\nRepository: foo/bar\nThis was reviewed by Jane Smith last year."
        self.assertIsNone(extract_author_byline(section))


class TestAutoExtractManifest(unittest.TestCase):
    def test_extracts_exactly_12_claims_matching_the_real_repos(self):
        claims = auto_extract_manifest(ARTICLE_TEXT)
        self.assertEqual([c.repo for c in claims], EXPECTED_REPOS)

    def test_the_real_claim_shape_matches_the_hand_written_manifest(self):
        """The test that matters: auto-extraction from raw text should
        reproduce the same facts this build's hand-written
        manifest_12_repo_learning_path.json encodes for the same 5
        claims, without a human transcribing them."""
        claims = {c.repo: c for c in auto_extract_manifest(ARTICLE_TEXT)}

        self.assertEqual(claims["microsoft/AI-For-Beginners"].claimed_lesson_count, 24)
        self.assertEqual(claims["microsoft/generative-ai-for-beginners"].claimed_lesson_count, 21)
        self.assertEqual(claims["mlabonne/llm-course"].claimed_author, "Maarten Grootendorst")
        self.assertTrue(claims["huggingface/ml-intern"].claimed_archived)
        # A repo with no stated lesson count, author byline, or archived
        # notice should extract no false claims about it either.
        self.assertIsNone(claims["karpathy/nanochat"].claimed_lesson_count)
        self.assertIsNone(claims["karpathy/nanochat"].claimed_author)
        self.assertIsNone(claims["karpathy/nanochat"].claimed_archived)

    def test_end_to_end_auto_extracted_claims_audit_the_same_as_hand_written_ones(self):
        """Full pipeline: raw article text in, audit results out, with
        no RepoClaim written by hand -- and the result matches exactly
        what the hand-written manifest produced in the original round
        (4 clean matches + 1 real misattribution)."""
        claims = auto_extract_manifest(ARTICLE_TEXT)
        readmes = {}
        for fname, repo in [
            ("ml-intern-README.md", "huggingface/ml-intern"),
            ("ai-for-beginners-README.md", "microsoft/AI-For-Beginners"),
            ("llm-course-README.md", "mlabonne/llm-course"),
        ]:
            with open(os.path.join(FIXTURES, fname), encoding="utf-8") as f:
                readmes[repo] = f.read()

        results = {r.repo: r for r in audit_manifest(claims, readmes)}

        self.assertTrue(results["microsoft/AI-For-Beginners"].clean)
        self.assertTrue(results["huggingface/ml-intern"].clean)
        llm_course = results["mlabonne/llm-course"]
        self.assertFalse(llm_course.clean)
        self.assertEqual(len(llm_course.mismatches), 1)
        self.assertIn("author attribution", llm_course.mismatches[0])


class TestGeneralizationToASecondIndependentArticle(unittest.TestCase):
    """tests/fixtures/12-repo-learning-path-part2-article.txt is Part 2
    of the same newsletter series this build's own source article
    (Part 1) came from -- a different, independently-written piece
    with a different author's-own wording throughout, no lesson-count
    claims, and no "by <Name>" bylines anywhere in it (a real structural
    difference from Part 1). This class proves the extractor generalizes
    to a source it wasn't built from, not just the one it was."""

    def test_extracts_all_12_part2_repos_correctly(self):
        claims = auto_extract_manifest(PART2_ARTICLE_TEXT)
        self.assertEqual([c.repo for c in claims], PART2_EXPECTED_REPOS)

    def test_no_false_positive_claims_on_an_article_with_none_to_find(self):
        """The honest-negative-result test: Part 2 states no lesson
        counts and no author bylines for any of its 12 repos, so a
        correct extractor should report none -- not invent one from
        unrelated numbers or names that appear elsewhere in the prose
        (e.g. "1,000 users", "smolagents", "LangGraph")."""
        claims = auto_extract_manifest(PART2_ARTICLE_TEXT)
        for claim in claims:
            self.assertIsNone(claim.claimed_lesson_count, claim.repo)
            self.assertIsNone(claim.claimed_author, claim.repo)
            self.assertIsNone(claim.claimed_archived, claim.repo)


class TestGeneralizationToAThirdIndependentArticle(unittest.TestCase):
    """OSS_AGENT_STACK_ARTICLE_TEXT is a third, independently-written
    article (a different author, a different genre -- a 9-category
    agent-tooling stack survey, not a learning curriculum -- and a
    different link style: a "<Name> -- GitHub <url>" pattern instead of
    a markdown-link "[GitHub](<url>)" one). Proves extract_repo_links
    doesn't depend on markdown link syntax at all, since it only ever
    scans for the literal "github.com/owner/repo" substring regardless
    of what wraps it."""

    def test_extracts_all_23_repos_in_order_no_duplicates(self):
        self.assertEqual(
            extract_repo_links(OSS_AGENT_STACK_ARTICLE_TEXT),
            OSS_AGENT_STACK_EXPECTED_REPOS,
        )

    def test_no_false_positive_claims_on_an_article_with_none_to_find(self):
        """Same honest-negative-result shape as Part 2 above: this
        article states no lesson counts, no archived/retired notices,
        and no "by <Name>" bylines for any of its 23 repos."""
        claims = auto_extract_manifest(OSS_AGENT_STACK_ARTICLE_TEXT)
        for claim in claims:
            self.assertIsNone(claim.claimed_lesson_count, claim.repo)
            self.assertIsNone(claim.claimed_author, claim.repo)
            self.assertIsNone(claim.claimed_archived, claim.repo)


if __name__ == "__main__":
    unittest.main(verbosity=2)
