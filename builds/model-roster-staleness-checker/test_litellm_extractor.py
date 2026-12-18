import unittest
from datetime import date

from catalog import CURRENT_CATALOG
from litellm_extractor import extract_litellm_mentions
from model_roster_checker import CatalogEntry, check_staleness, extract_mentions

# The real `beefcake/llm.py` from MarinaWyss/evaluating-ai-systems, copied
# verbatim (confirmed against the cloned repo before writing this fixture).
REAL_BEEFCAKE_LLM_PY = '''\
"""One small wrapper around LiteLLM, so the course works with any provider.

Set ONE of these environment variables (or put it in a .env file):
    OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY

The bot picks a default model for whichever key it finds, and judges default to a
stronger model from the same provider. To choose models yourself, set BEEFCAKE_MODEL
(the bot) and BEEFCAKE_JUDGE_MODEL (judges), using LiteLLM's "provider/model" names,
for example "openai/gpt-6-luna". If you set only BEEFCAKE_MODEL, judges use it too.
"""

from __future__ import annotations

import os
from pathlib import Path

# Default model per provider. Model names change often: if one of these has been
# retired, set BEEFCAKE_MODEL instead of editing this file.
DEFAULT_MODELS = [
    ("OPENAI_API_KEY", "openai/gpt-6-luna"),  # gpt-4o-mini shuts down on January 14, 2027
    ("ANTHROPIC_API_KEY", "anthropic/claude-haiku-5-5"),
    ("GEMINI_API_KEY", "gemini/gemini-3.5-flash-lite"),
]
# Default judge per provider: a stronger model than the bot's, because a model grading its own answers
# tends to go easy on them (M5).
DEFAULT_JUDGE_MODELS = {
    "OPENAI_API_KEY": "openai/gpt-6-sol",
    "ANTHROPIC_API_KEY": "anthropic/claude-sonnet-5",
    "GEMINI_API_KEY": "gemini/gemini-3.8-flash",
}
'''


class TestExtractLitellmMentions(unittest.TestCase):
    def test_zero_mentions_from_human_prose_extractor(self):
        # The gap this module exists to close, reconfirmed: the existing
        # prose-oriented extractor finds nothing in this real LiteLLM text.
        self.assertEqual(extract_mentions(REAL_BEEFCAKE_LLM_PY), [])

    def test_finds_all_seven_real_mentions_six_distinct_names(self):
        # The real file's own module docstring gives "openai/gpt-6-luna" as
        # a worked example, in addition to its real occurrence in
        # DEFAULT_MODELS -- confirmed directly in the source text above,
        # not a bug: "gpt-6-luna" genuinely appears twice.
        mentions = extract_litellm_mentions(REAL_BEEFCAKE_LLM_PY)
        raw_names = sorted(m.raw_name for m in mentions)
        self.assertEqual(
            raw_names,
            sorted(
                [
                    "gpt-6-luna",
                    "gpt-6-luna",
                    "claude-haiku-5-5",
                    "gemini-3.5-flash-lite",
                    "gpt-6-sol",
                    "claude-sonnet-5",
                    "gemini-3.8-flash",
                ]
            ),
        )
        self.assertEqual(len(mentions), 7)
        self.assertEqual(len({m.raw_name for m in mentions}), 6)

    def test_anthropic_mentions_parsed_correctly(self):
        mentions = extract_litellm_mentions(REAL_BEEFCAKE_LLM_PY)
        by_raw = {m.raw_name: m for m in mentions}
        haiku = by_raw["claude-haiku-5-5"]
        self.assertEqual((haiku.vendor, haiku.family, haiku.version), ("anthropic", "haiku", (5, 5)))
        sonnet = by_raw["claude-sonnet-5"]
        self.assertEqual((sonnet.vendor, sonnet.family, sonnet.version), ("anthropic", "sonnet", (5, 0)))

    def test_openai_mentions_parsed_with_no_minor_digit(self):
        mentions = extract_litellm_mentions(REAL_BEEFCAKE_LLM_PY)
        by_raw = {m.raw_name: m for m in mentions}
        luna = by_raw["gpt-6-luna"]
        self.assertEqual((luna.vendor, luna.family, luna.version), ("openai", "luna", (6, 0)))
        sol = by_raw["gpt-6-sol"]
        self.assertEqual((sol.vendor, sol.family, sol.version), ("openai", "sol", (6, 0)))

    def test_gemini_mentions_parsed_as_distinct_family_from_gemma(self):
        mentions = extract_litellm_mentions(REAL_BEEFCAKE_LLM_PY)
        by_raw = {m.raw_name: m for m in mentions}
        lite = by_raw["gemini-3.5-flash-lite"]
        self.assertEqual(lite.vendor, "google")
        self.assertEqual(lite.family, "gemini")
        self.assertEqual(lite.version, (3, 5))
        self.assertEqual(lite.variant, "flash-lite")
        flash = by_raw["gemini-3.8-flash"]
        self.assertEqual((flash.vendor, flash.family, flash.version, flash.variant),
                          ("google", "gemini", (3, 8), "flash"))

    def test_optional_openai_minor_digit_form_also_parses(self):
        # Defensive extension, not evidenced by any real source this round --
        # confirms the regex doesn't break on a hypothetical minor-version form.
        mentions = extract_litellm_mentions("openai/gpt-6-1-sol")
        self.assertEqual(len(mentions), 1)
        self.assertEqual(mentions[0].version, (6, 1))


class TestStalenessAgainstRealCatalog(unittest.TestCase):
    """Runs the real BeefCake mentions through the existing, unmodified
    `check_staleness()` against the project's real, current catalog."""

    def setUp(self):
        self.mentions = extract_litellm_mentions(REAL_BEEFCAKE_LLM_PY)
        self.findings_by_raw = {
            f.mention.raw_name: f for f in check_staleness(self.mentions, CURRENT_CATALOG)
        }

    def test_anthropic_haiku_bot_default_is_current_no_finding(self):
        # claude-haiku-5-5 matches the catalog's latest (5, 5) exactly --
        # not strictly less, so check_staleness produces no finding for it.
        # (Requires CURRENT_CATALOG to actually carry a haiku entry -- it
        # didn't until this round: extracting these real mentions surfaced
        # that the pre-existing catalog had no Anthropic Haiku row at all,
        # a genuine gap from an earlier round whose source material never
        # named Haiku, fixed here with the same real evidence class as the
        # catalog's other Anthropic rows.)
        self.assertIn(("anthropic", "haiku"), {(c.vendor, c.family) for c in CURRENT_CATALOG})
        self.assertNotIn("claude-haiku-5-5", self.findings_by_raw)

    def test_anthropic_sonnet_judge_default_is_superseded(self):
        # The well-evidenced finding: BeefCake's own default JUDGE model for
        # Anthropic users is a real but non-current identifier. Confirmed via
        # this session's own system-prompt model table, which lists both
        # "claude-sonnet-5-5" (current) and, as a separate real row,
        # "claude-sonnet-5" (the prior, superseded generation) -- not an
        # alias for the latest 5.x snapshot.
        finding = self.findings_by_raw["claude-sonnet-5"]
        self.assertEqual(finding.status, "SUPERSEDED")
        self.assertEqual(finding.catalog_entry.latest_version, (5, 5))

    def test_openai_luna_bot_default_is_current_no_finding(self):
        # openai/sol -> (6, 1) and openai/luna -> (6, 0) per catalog.py.
        # gpt-6-luna reads as (6, 0), an exact match -- no finding.
        self.assertNotIn("gpt-6-luna", self.findings_by_raw)

    def test_openai_sol_judge_default_reads_as_superseded_but_is_flagged_ambiguous(self):
        # Mechanically: gpt-6-sol parses to (6, 0) under this module's
        # convention (no minor digit present = 0), and the catalog's
        # openai/sol entry records (6, 1) as current, so check_staleness
        # reports SUPERSEDED. This is reported as what the tool's literal,
        # mechanical reading produced -- NOT as a confirmed fact the way
        # the Anthropic finding above is. See litellm_extractor.py's module
        # docstring, limitation 1: whether an OpenAI LiteLLM identifier
        # with no minor digit actually means "version 6.0 specifically" is
        # unresolved from the identifier string alone.
        finding = self.findings_by_raw["gpt-6-sol"]
        self.assertEqual(finding.status, "SUPERSEDED")
        self.assertEqual(finding.catalog_entry.latest_version, (6, 1))

    def test_gemini_mentions_are_not_assessable_not_falsely_matched_to_gemma(self):
        # No "google/gemini" entry exists in CURRENT_CATALOG (only
        # "google/gemma", a different model family) -- both real Gemini
        # mentions must report NOT_ASSESSABLE, never a false match.
        for raw in ("gemini-3.5-flash-lite", "gemini-3.8-flash"):
            finding = self.findings_by_raw[raw]
            self.assertEqual(finding.status, "NOT_ASSESSABLE")
            self.assertIsNone(finding.catalog_entry)

    def test_catalog_genuinely_has_no_gemini_entry(self):
        families = {(c.vendor, c.family) for c in CURRENT_CATALOG}
        self.assertIn(("google", "gemma"), families)
        self.assertNotIn(("google", "gemini"), families)


class TestCombinedWithProseExtractor(unittest.TestCase):
    def test_mentions_from_both_extractors_can_be_checked_together(self):
        # check_staleness() takes a plain List[ModelMention] -- proving the
        # two extractors' outputs combine with no special-casing needed.
        prose_text = "We're using Claude Sonnet 5 as our judge and GPT 6 Sol for the bot."
        combined = extract_mentions(prose_text) + extract_litellm_mentions(REAL_BEEFCAKE_LLM_PY)
        findings = check_staleness(combined, CURRENT_CATALOG)
        raw_names = {f.mention.raw_name for f in findings}
        # Both the prose and LiteLLM forms of the same stale Sonnet should
        # independently surface as findings.
        self.assertIn("Claude Sonnet 5", raw_names)
        self.assertIn("claude-sonnet-5", raw_names)


if __name__ == "__main__":
    unittest.main()
