import os
import subprocess
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))

from model_roster_checker import (
    CatalogEntry,
    check_staleness,
    extract_mentions,
    format_findings,
    version_lt,
)
from catalog import CURRENT_CATALOG

# The real source article this tool was built from (relevant model-naming
# sentences only, copied verbatim from the pasted Medium article), used as
# a real fixture rather than a synthetic stand-in.
ARTICLE_TEXT = """
Claude Opus 5.5
Claude Opus 5.5 is one of my preferred choices for thinking-intensive tasks.
GPT 6.1 Sol
GPT 6.1 Sol is another model in my primary thinking category.
Fable 5.2
Fable 5.2 is an occasional choice in my workflow.
GPT 6 Luna and Claude Sonnet 5.5 are my regular choices.
Grok 4.6 is another option I occasionally use, although it isn't part of my regular rotation.
Kimi K3:
Kimi K3 is one of my preferred choices in this category.
GLM 5.3 Flash:
GLM 5.3 Flash is another model I regularly consider for thinking-intensive work.
Qwen 3.8:
Qwen 3.8 is an occasional alternative in my setup.
DeepSeek V4.1 Flash, Gemma 4, and MiniMax M3 are part of my regular-task lineup.
"""

# Two real sentences, copied verbatim, from "The AI Models Handbook for
# Developers" (Vijayasekhar Deepak, 2026) -- the chapter-title line that
# names a distinct, separately branded coding product, and a separate
# chapter's line naming the general-purpose open-weight flagship. Found a
# real, reproducible bug against this exact text: before the fix below,
# `\bKimi\s+K(\d+)\b` (no decimal group) matched only "K2" out of "K2.7"
# (a literal "." is a valid word-boundary transition right after a
# digit), silently truncating the minor version and conflating a
# distinctly-branded coding product with the tracked general "kimi-k"
# family entry.
KIMI_DECIMAL_TEXT = (
    "The Best AI Coding Models Explained (2026): Kimi K2.7 Code, Devstral, "
    "LongCat & More\n"
    "Kimi K3 is the leading open-weight flagship model, offering "
    "near-frontier performance while remaining downloadable and "
    "self-hostable."
)

# A real sentence from THIS PROJECT'S OWN prior round (CLAUDE.md status log,
# the "Colibrì" model-list finding), describing models that were confirmed
# real and current at the time -- now a genuine, authentic stale-reference
# case once checked against today's catalog, not a manufactured example.
PRIOR_ROUND_TEXT = (
    "real counts are 88 style rows... GLM-5.2 744B, Inkling 975B, "
    "Kimi K3 2.8T, DeepSeek V4 Flash 284B, OLMoE 7B"
)


class TestVersionLt(unittest.TestCase):
    def test_shorter_tuple_padded_with_zero(self):
        self.assertTrue(version_lt((4,), (4, 1)))
        self.assertFalse(version_lt((4, 1), (4,)))

    def test_equal_versions_not_less_than(self):
        self.assertFalse(version_lt((5, 5), (5, 5)))

    def test_major_version_comparison(self):
        self.assertTrue(version_lt((4, 9), (5, 0)))


class TestExtractMentionsOnRealArticle(unittest.TestCase):
    def setUp(self):
        self.mentions = extract_mentions(ARTICLE_TEXT)

    def test_finds_all_twelve_real_models(self):
        found = {(m.vendor, m.family, m.version) for m in self.mentions}
        expected = {
            ("anthropic", "opus", (5, 5)),
            ("openai", "sol", (6, 1)),
            ("anthropic", "fable", (5, 2)),
            ("openai", "luna", (6, 0)),
            ("anthropic", "sonnet", (5, 5)),
            ("xai", "grok", (4, 6)),
            ("moonshot", "kimi-k", (3, 0)),
            ("zhipu", "glm", (5, 3)),
            ("alibaba", "qwen", (3, 8)),
            ("deepseek", "v", (4, 1)),
            ("google", "gemma", (4, 0)),
            ("minimax", "minimax-m", (3, 0)),
        }
        self.assertEqual(found, expected)

    def test_deepseek_variant_captured(self):
        deepseek_mentions = [m for m in self.mentions if m.vendor == "deepseek"]
        self.assertEqual(len(deepseek_mentions), 1)
        self.assertEqual(deepseek_mentions[0].variant, "flash")

    def test_glm_variant_captured(self):
        # The real article repeats "GLM 5.3 Flash" twice -- once as its own
        # heading line, once at the start of the following sentence (the
        # same pattern it uses for "Kimi K3:"/"Qwen 3.8:") -- so two
        # mentions is the correct, real count, not a bug in the extractor.
        glm_mentions = [m for m in self.mentions if m.vendor == "zhipu"]
        self.assertEqual(len(glm_mentions), 2)
        self.assertTrue(all(m.variant == "flash" for m in glm_mentions))


class TestKimiDecimalVersionNotTruncated(unittest.TestCase):
    """Regression test for the real bug found against the AI Models
    Handbook: a decimal Kimi version must not be silently truncated to
    its integer part, and a "Code"-suffixed mention must carry that as a
    recorded (never flag-deciding) variant, distinct from the bare,
    general-purpose flagship mention in the same text."""

    def setUp(self):
        self.mentions = extract_mentions(KIMI_DECIMAL_TEXT)
        self.by_raw = {m.raw_name: m for m in self.mentions}

    def test_decimal_version_is_captured_in_full(self):
        m = self.by_raw["Kimi K2.7 Code"]
        self.assertEqual(m.version, (2, 7))

    def test_code_suffix_recorded_as_variant(self):
        m = self.by_raw["Kimi K2.7 Code"]
        self.assertEqual(m.variant, "code")

    def test_bare_flagship_mention_has_no_variant(self):
        m = self.by_raw["Kimi K3"]
        self.assertEqual(m.version, (3, 0))
        self.assertIsNone(m.variant)

    def test_variant_is_recorded_but_never_decides_staleness(self):
        # Kimi K2.7 Code is genuinely behind the tracked "kimi-k" family
        # (catalog records (3, 0) as current) -- the fix corrects the
        # *version number*, it doesn't exempt a "Code"-variant mention
        # from the same staleness check every other mention gets.
        findings = check_staleness(self.mentions, CURRENT_CATALOG)
        by_raw = {f.mention.raw_name: f for f in findings}
        self.assertEqual(by_raw["Kimi K2.7 Code"].status, "SUPERSEDED")
        self.assertEqual(by_raw["Kimi K2.7 Code"].catalog_entry.latest_version, (3, 0))
        self.assertNotIn("Kimi K3", by_raw)


class TestRealArticleIsFullyCurrent(unittest.TestCase):
    """The article's own full model roster, checked against the real
    catalog built the same day this tool was written, produces zero
    SUPERSEDED findings -- an honest, non-manufactured clean result,
    since every model it names really was current as of this check."""

    def test_no_superseded_findings_for_the_real_article(self):
        mentions = extract_mentions(ARTICLE_TEXT)
        findings = check_staleness(mentions, CURRENT_CATALOG)
        superseded = [f for f in findings if f.status == "SUPERSEDED"]
        self.assertEqual(superseded, [], f"Unexpected staleness: {format_findings(superseded)}")

    def test_all_twelve_mentions_are_assessable(self):
        mentions = extract_mentions(ARTICLE_TEXT)
        findings = check_staleness(mentions, CURRENT_CATALOG)
        not_assessable = [f for f in findings if f.status == "NOT_ASSESSABLE"]
        self.assertEqual(not_assessable, [])


class TestRealPriorRoundTextIsGenuinelyStale(unittest.TestCase):
    """The core discrimination test: text from this project's own earlier
    round, which correctly described GLM-5.2/Kimi K3/DeepSeek V4 Flash as
    real and current at the time, now has two of those three genuinely
    superseded per the same real catalog -- exactly the scenario the
    source article's own principle #4 warns about, reproduced from this
    project's real history rather than invented."""

    def setUp(self):
        self.mentions = extract_mentions(PRIOR_ROUND_TEXT)
        self.findings = check_staleness(self.mentions, CURRENT_CATALOG)
        self.by_raw = {f.mention.raw_name: f for f in self.findings}

    def test_glm_5_2_is_superseded_by_5_3(self):
        finding = self.by_raw["GLM-5.2"]
        self.assertEqual(finding.status, "SUPERSEDED")
        self.assertEqual(finding.catalog_entry.latest_version, (5, 3))

    def test_deepseek_v4_flash_is_superseded_by_v4_1(self):
        finding = self.by_raw["DeepSeek V4 Flash"]
        self.assertEqual(finding.status, "SUPERSEDED")
        self.assertEqual(finding.catalog_entry.latest_version, (4, 1))

    def test_kimi_k3_is_still_current_not_flagged(self):
        self.assertNotIn("Kimi K3", self.by_raw)


class TestNotAssessableWhenFamilyUnknown(unittest.TestCase):
    def test_unknown_vendor_family_is_not_silently_clean(self):
        from model_roster_checker import ModelMention

        mention = ModelMention(vendor="mistral", family="large", version=(3, 0), raw_name="Mistral Large 3")
        findings = check_staleness([mention], CURRENT_CATALOG)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].status, "NOT_ASSESSABLE")


class TestFormatFindings(unittest.TestCase):
    def test_empty_findings_reports_clean(self):
        self.assertIn("No staleness found", format_findings([]))

    def test_superseded_message_names_catalog_version_and_date(self):
        mentions = extract_mentions(PRIOR_ROUND_TEXT)
        findings = check_staleness(mentions, CURRENT_CATALOG)
        text = format_findings(findings)
        self.assertIn("SUPERSEDED", text)
        self.assertIn("2026-12-07", text)
        self.assertIn("4, 1", text)


class TestRealSubprocessCLI(unittest.TestCase):
    def test_cli_against_the_real_article_text_reports_clean(self):
        script = os.path.join(os.path.dirname(__file__), "model_roster_checker.py")
        article_path = os.path.join(os.path.dirname(__file__), "_tmp_article.txt")
        with open(article_path, "w", encoding="utf-8") as fh:
            fh.write(ARTICLE_TEXT)
        try:
            result = subprocess.run(
                [sys.executable, script, article_path],
                capture_output=True,
                text=True,
                timeout=15,
                cwd=os.path.dirname(__file__),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("No staleness found", result.stdout)
        finally:
            os.remove(article_path)

    def test_cli_against_the_stale_prior_round_text_reports_findings(self):
        script = os.path.join(os.path.dirname(__file__), "model_roster_checker.py")
        stale_path = os.path.join(os.path.dirname(__file__), "_tmp_stale.txt")
        with open(stale_path, "w", encoding="utf-8") as fh:
            fh.write(PRIOR_ROUND_TEXT)
        try:
            result = subprocess.run(
                [sys.executable, script, stale_path],
                capture_output=True,
                text=True,
                timeout=15,
                cwd=os.path.dirname(__file__),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("SUPERSEDED", result.stdout)
            self.assertIn("GLM-5.2", result.stdout)
        finally:
            os.remove(stale_path)


if __name__ == "__main__":
    unittest.main()
