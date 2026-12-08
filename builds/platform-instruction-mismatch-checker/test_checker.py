import unittest

from checker import MismatchFinding, Platform, ToolEntry, check_entries, check_entry


class TestRealCodexArticleSuperpowersMismatch(unittest.TestCase):
    """The real, motivating finding: item #8 in the source article claims
    to be a Codex skill, but its given install steps are Claude Code's
    plugin-marketplace mechanism."""

    def test_superpowers_entry_is_flagged_as_claude_code_instructions(self):
        entry = ToolEntry(
            name="Superpowers",
            claimed_platform=Platform.CODEX,
            install_text=(
                "Open the plugin search interface\n"
                "/plugins\n"
                "Search for Superpowers\n"
                "superpowers\n"
                "Select Install Plugin and then it installs."
            ),
        )
        findings = check_entry(entry)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].found_platform, Platform.CLAUDE_CODE)
        self.assertEqual(findings[0].claimed_platform, Platform.CODEX)
        self.assertEqual(findings[0].tool_name, "Superpowers")

    def test_the_other_eight_real_entries_in_the_same_article_are_all_clean(self):
        """Discrimination check across the rest of the SAME article: every
        other entry's real install text, run through the same checker,
        must NOT be flagged -- proving this isn't a pattern across the
        whole piece, just one isolated entry."""
        clean_entries = [
            ToolEntry(
                "WarpGrep",
                Platform.CODEX,
                "# Add to ~/.codex/config.toml\n[mcp_servers.morph-mcp]\n"
                'command = "npx"\nargs = ["-y", "@morphllm/morphmcp"]',
            ),
            ToolEntry(
                "Valyu",
                Platform.CODEX,
                '# Add to codex json file\n{"mcpServers": {"valyu": {"type": "http", '
                '"url": "https://mcp.valyu.ai/mcp?valyuApiKey=<KEY>"}}}',
            ),
            ToolEntry("create-plan", Platform.CODEX, "$skill-installer create-plan"),
            ToolEntry("gh-fix-ci", Platform.CODEX, "$skill-installer gh-fix-ci"),
            ToolEntry(
                "gh-address-comments", Platform.CODEX, "$skill-installer gh-address-comments"
            ),
            ToolEntry(
                "frontend-skill",
                Platform.CODEX,
                "mkdir -p ~/.agents/skills\n"
                "git clone https://github.com/vipulgupta2048/codex-skills.git\n"
                "cp -r codex-skills/frontend-design ~/.agents/skills/",
            ),
            ToolEntry(
                "stop-slop",
                Platform.CODEX,
                "mkdir -p ~/.codex/skills\n"
                "git clone https://github.com/hardikpandya/stop-slop.git ~/.codex/skills/stop-slop",
            ),
            ToolEntry(
                "Codex Security",
                Platform.CODEX,
                "You have to signup for Codex Cloud first. Then follow the "
                "instructions to connect your repo, start a security scan "
                "and build a threat model.",
            ),
        ]
        results = check_entries(clean_entries)
        self.assertEqual(results, {})


class TestGeneralMechanics(unittest.TestCase):
    def test_a_claude_code_entry_with_claude_code_instructions_is_not_flagged(self):
        entry = ToolEntry(
            "some-skill",
            Platform.CLAUDE_CODE,
            "claude plugin install some-skill@claude-plugins-official",
        )
        self.assertEqual(check_entry(entry), [])

    def test_a_claude_code_entry_with_codex_instructions_is_flagged(self):
        entry = ToolEntry(
            "mislabeled-skill",
            Platform.CLAUDE_CODE,
            "cp -r mislabeled-skill ~/.agents/skills/",
        )
        findings = check_entry(entry)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].found_platform, Platform.CODEX)

    def test_an_entry_with_no_platform_specific_text_at_all_is_not_flagged(self):
        entry = ToolEntry(
            "generic-skill",
            Platform.CODEX,
            "Clone the repo and copy the files into your skills directory.",
        )
        self.assertEqual(check_entry(entry), [])

    def test_a_bare_mention_of_the_other_platforms_name_is_not_enough_to_flag(self):
        """Signatures are commands/paths, not brand names -- an entry that
        merely mentions 'Claude Code' in passing (e.g. a benchmark
        comparison) must not be flagged just for saying the word."""
        entry = ToolEntry(
            "WarpGrep",
            Platform.CODEX,
            "Claude Code Explore subagent takes 75 seconds on the same task.",
        )
        self.assertEqual(check_entry(entry), [])

    def test_check_entries_only_returns_entries_with_findings(self):
        entries = [
            ToolEntry("clean", Platform.CODEX, "$skill-installer clean"),
            ToolEntry("dirty", Platform.CODEX, "/plugins then Install Plugin"),
        ]
        results = check_entries(entries)
        self.assertEqual(list(results.keys()), ["dirty"])

    def test_multiple_markers_from_the_same_wrong_platform_still_yield_one_finding(self):
        """Caught by this test's own first run, not assumed: an entry
        whose text matches TWO different Claude Code markers (CLAUDE.md
        AND claude plugin install) still gets exactly one finding -- the
        signature is one combined pattern per platform, so this counts
        as one platform mismatch, not two. (With only two platforms
        currently defined, there's no way to exercise more than one
        finding on a single entry yet -- see check_entry's docstring.)"""
        entry = ToolEntry(
            "doubly-wrong",
            Platform.CODEX,
            "Edit CLAUDE.md, then run claude plugin install doubly-wrong",
        )
        findings = check_entry(entry)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].found_platform, Platform.CLAUDE_CODE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
