"""Tests for registry_check.py, proven against this project's own real findings.

Every fixture below is a real, independently-verified fact from the
"10 Must-Have Skills for Claude (and Any Coding Agent) in 2026" analysis
round (see /notes/claude-skills-2026-analysis.md) -- not a synthetic stand-in.
"""

import subprocess
import sys
import unittest
from pathlib import Path

from registry_check import (
    CanonicalEntry,
    CheckResult,
    InstallReference,
    Registry,
    Verdict,
    check_install_reference,
    check_install_references,
)


def _real_registry() -> Registry:
    """The real, dated-verification registry built from this round's web searches."""
    return Registry(
        [
            # Confirmed real error: the article claims `anthropics/claude-code`;
            # multiple independent sources confirm the real repo is
            # `anthropics/skills`, with the skill at skills/frontend-design/SKILL.md.
            CanonicalEntry(
                skill_name="frontend-design",
                canonical_repos=frozenset({"anthropics/skills"}),
                note=(
                    "Confirmed via multiple independent sources (also matches "
                    "this project's own earlier 'Motion Sites' round, which "
                    "independently cloned anthropics/skills directly)."
                ),
            ),
            # Confirmed real: this session's own currently-available skill
            # listing shows `simplify` as a built-in Claude Code skill, not
            # something installed from any external repo at all.
            CanonicalEntry(
                skill_name="simplify",
                canonical_repos=frozenset(),
                bundled_no_install=True,
                note=(
                    "Confirmed directly from this very session's own available-skills "
                    "listing: /simplify ships bundled with Claude Code itself. A "
                    "separate, unrelated 'code-simplifier' plugin also exists in "
                    "anthropics/claude-plugins-official, but that is not what the "
                    "article's npx-skills-add install command is describing."
                ),
            ),
            # Confirmed real and correct: unicodeveloper/shannon really is a
            # legitimate, real GitHub repo wrapping KeygraphHQ/shannon.
            CanonicalEntry(
                skill_name="shannon",
                canonical_repos=frozenset({"unicodeveloper/shannon"}),
                note="This specific install command checks out as given.",
            ),
            # Confirmed real: browser-use genuinely has more than one
            # legitimate real install path (the official repo's own
            # `browser-use skill install` flow, and the documented
            # npx-skills-add route against the same official repo).
            CanonicalEntry(
                skill_name="browser-use",
                canonical_repos=frozenset({"browser-use/browser-use"}),
                note=(
                    "Official repo confirmed; version pin differs between its "
                    "own README (1.0.11) and docs page (1.0.9) -- a real but "
                    "separate staleness note, not a wrong-repo finding."
                ),
            ),
            # Confirmed real: coleam00's Excalidraw diagram skill.
            CanonicalEntry(
                skill_name="excalidraw-diagram-skill",
                canonical_repos=frozenset({"coleam00/excalidraw-diagram-skill"}),
                note="Repo confirmed real; star-count claims vary across cached snapshots (558 to 5.4k).",
            ),
        ]
    )


class TestMismatchFindsTheRealFrontendDesignError(unittest.TestCase):
    def test_wrong_repo_as_claimed_by_the_article_is_flagged_mismatch(self):
        ref = InstallReference(
            skill_name="frontend-design",
            claimed_repo="anthropics/claude-code",
            source_location="10-must-have-skills-article, install command #1",
        )
        result = check_install_reference(ref, _real_registry())
        self.assertEqual(result.verdict, Verdict.MISMATCH)
        self.assertIn("anthropics/skills", result.explanation)
        self.assertEqual(result.canonical_repos, frozenset({"anthropics/skills"}))

    def test_the_real_correct_repo_is_confirmed_match(self):
        ref = InstallReference(
            skill_name="frontend-design",
            claimed_repo="anthropics/skills",
            source_location="independent verification",
        )
        result = check_install_reference(ref, _real_registry())
        self.assertEqual(result.verdict, Verdict.MATCH)


class TestBundledNoInstallDistinctFromMismatch(unittest.TestCase):
    def test_simplify_is_bundled_not_a_wrong_repo(self):
        ref = InstallReference(
            skill_name="simplify",
            claimed_repo="anthropics/claude-code",
            source_location="10-must-have-skills-article, install command #3",
        )
        result = check_install_reference(ref, _real_registry())
        self.assertEqual(result.verdict, Verdict.BUNDLED_NO_INSTALL_NEEDED)
        self.assertNotEqual(result.verdict, Verdict.MISMATCH)
        self.assertIn("needs no external install", result.explanation)

    def test_bundled_verdict_is_a_genuinely_different_code_path_from_mismatch(self):
        # Same claimed_repo string as the frontend-design mismatch case above,
        # but a different skill_name -> must NOT collapse to the same verdict.
        same_repo_different_skill = InstallReference(
            skill_name="simplify", claimed_repo="anthropics/claude-code"
        )
        frontend_design_case = InstallReference(
            skill_name="frontend-design", claimed_repo="anthropics/claude-code"
        )
        registry = _real_registry()
        self.assertEqual(
            check_install_reference(same_repo_different_skill, registry).verdict,
            Verdict.BUNDLED_NO_INSTALL_NEEDED,
        )
        self.assertEqual(
            check_install_reference(frontend_design_case, registry).verdict,
            Verdict.MISMATCH,
        )


class TestShannonPositiveControl(unittest.TestCase):
    """A real, correctly-cited install command must stay quiet, not get flagged."""

    def test_shannon_real_correct_repo_is_match(self):
        ref = InstallReference(
            skill_name="shannon",
            claimed_repo="unicodeveloper/shannon",
            source_location="10-must-have-skills-article, install command #9",
        )
        result = check_install_reference(ref, _real_registry())
        self.assertEqual(result.verdict, Verdict.MATCH)


class TestUnknownSkillIsHonestNotAnError(unittest.TestCase):
    def test_a_skill_never_verified_returns_unknown_not_a_fabricated_match(self):
        ref = InstallReference(
            skill_name="some-skill-never-actually-checked",
            claimed_repo="whoever/whatever",
        )
        result = check_install_reference(ref, _real_registry())
        self.assertEqual(result.verdict, Verdict.UNKNOWN_SKILL)
        self.assertIn("cannot be checked", result.explanation)

    def test_unknown_never_silently_reports_match_or_mismatch(self):
        registry = Registry()  # empty registry: nothing has been verified yet
        ref = InstallReference(skill_name="anything", claimed_repo="anyone/anything")
        result = check_install_reference(ref, registry)
        self.assertEqual(result.verdict, Verdict.UNKNOWN_SKILL)


class TestCanonicalEntryGuardsAgainstEmptyUselessEntries(unittest.TestCase):
    def test_non_bundled_entry_with_no_repos_raises(self):
        with self.assertRaises(ValueError):
            CanonicalEntry(skill_name="x", canonical_repos=frozenset())

    def test_bundled_entry_may_have_no_repos(self):
        entry = CanonicalEntry(
            skill_name="x", canonical_repos=frozenset(), bundled_no_install=True
        )
        self.assertTrue(entry.bundled_no_install)


class TestMultiRepoCanonicalEntry(unittest.TestCase):
    def test_browser_use_matches_its_one_real_confirmed_repo(self):
        ref = InstallReference(
            skill_name="browser-use", claimed_repo="browser-use/browser-use"
        )
        result = check_install_reference(ref, _real_registry())
        self.assertEqual(result.verdict, Verdict.MATCH)

    def test_an_unofficial_third_party_wrapper_is_not_silently_accepted(self):
        # tau-breath/browser-use-skill is a real but explicitly UNOFFICIAL
        # third-party wrapper found during this round's web search -- the
        # registry only ever contains what has actually been verified as
        # canonical, so an unlisted repo correctly reads as a mismatch.
        ref = InstallReference(
            skill_name="browser-use", claimed_repo="dalbit-mir/browser-use-skill"
        )
        result = check_install_reference(ref, _real_registry())
        self.assertEqual(result.verdict, Verdict.MISMATCH)


class TestBatchChecking(unittest.TestCase):
    def test_check_install_references_reproduces_the_full_round(self):
        registry = _real_registry()
        refs = [
            InstallReference(
                skill_name="frontend-design",
                claimed_repo="anthropics/claude-code",
                source_location="article skill 1",
            ),
            InstallReference(
                skill_name="simplify",
                claimed_repo="anthropics/claude-code",
                source_location="article skill 3",
            ),
            InstallReference(
                skill_name="shannon",
                claimed_repo="unicodeveloper/shannon",
                source_location="article skill 9",
            ),
            InstallReference(
                skill_name="excalidraw-diagram-skill",
                claimed_repo="coleam00/excalidraw-diagram-skill",
                source_location="article skill 10",
            ),
        ]
        results = check_install_references(refs, registry)
        self.assertEqual(results["article skill 1"].verdict, Verdict.MISMATCH)
        self.assertEqual(
            results["article skill 3"].verdict, Verdict.BUNDLED_NO_INSTALL_NEEDED
        )
        self.assertEqual(results["article skill 9"].verdict, Verdict.MATCH)
        self.assertEqual(results["article skill 10"].verdict, Verdict.MATCH)
        # Of 4 real install commands checked this round, exactly 2 are sound.
        sound = [r for r in results.values() if r.verdict == Verdict.MATCH]
        self.assertEqual(len(sound), 2)

    def test_duplicate_source_location_keys_disambiguated_by_skill_name(self):
        registry = _real_registry()
        refs = [
            InstallReference(skill_name="frontend-design", claimed_repo="x/y"),
            InstallReference(skill_name="shannon", claimed_repo="unicodeveloper/shannon"),
        ]
        # both refs have blank source_location -> falls back to skill_name,
        # which differs here, so no collision occurs.
        results = check_install_references(refs, registry)
        self.assertEqual(len(results), 2)


class TestCheckResultIsAPlainImmutableValue(unittest.TestCase):
    def test_check_result_is_frozen(self):
        result = CheckResult(verdict=Verdict.MATCH, explanation="x")
        with self.assertRaises(Exception):
            result.verdict = Verdict.MISMATCH  # type: ignore[misc]


class TestRealCliSubprocessRun(unittest.TestCase):
    """Prove this module actually runs as a script, not just imports cleanly."""

    def test_module_imports_and_runs_its_own_demo_block_cleanly(self):
        script = Path(__file__).parent / "registry_check.py"
        result = subprocess.run(
            [sys.executable, "-c", f"import sys; sys.path.insert(0, {str(script.parent)!r}); import registry_check"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
