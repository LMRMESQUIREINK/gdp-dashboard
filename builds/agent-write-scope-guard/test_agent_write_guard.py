import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))

from agent_write_guard import ScopeConfig, decide, default_config, path_matches, run

SCRIPT = Path(__file__).parent / "agent_write_guard.py"


def _payload(tool_name="Write", file_path="/repo/workspace/specs/orders/TC001.json",
             agent_type=None, agent_id=None, extra_tool_input=None):
    tool_input = {"file_path": file_path}
    if extra_tool_input:
        tool_input.update(extra_tool_input)
    payload = {
        "tool_name": tool_name,
        "tool_input": tool_input,
        "tool_use_id": "toolu_test",
        "session_id": "sess_test",
    }
    if agent_type is not None:
        payload["agent_type"] = agent_type
    if agent_id is not None:
        payload["agent_id"] = agent_id
    return payload


class TestPathMatches(unittest.TestCase):
    def test_double_star_pattern_matches_anywhere_under_directory(self):
        self.assertTrue(path_matches("/repo/workspace/specs/orders/TC001.json", "workspace/specs/**"))
        self.assertTrue(path_matches("/repo/workspace/specs/TC002.json", "workspace/specs/**"))

    def test_double_star_pattern_does_not_match_sibling_directory(self):
        self.assertFalse(path_matches("/repo/workspace/test-data/orders.json", "workspace/specs/**"))

    def test_fnmatch_pattern_matches_final_segment(self):
        self.assertTrue(path_matches("/repo/.env", "*.env"))
        self.assertFalse(path_matches("/repo/.env.example.txt", "*.env"))

    def test_windows_style_backslashes_are_normalized(self):
        self.assertTrue(path_matches(r"C:\repo\workspace\specs\orders\TC001.json", "workspace/specs/**"))


class TestDecideRealArticleScenario(unittest.TestCase):
    """Reproduces the article's own stated rule exactly: 'Only one agent
    can create or change a spec' -- the authorized agent here is named
    'spec-writer' per default_config(), matching the article's own
    description of a single designated writer agent."""

    def setUp(self):
        self.config = default_config()

    def test_authorized_agent_writing_to_spec_is_not_denied(self):
        payload = _payload(agent_type="spec-writer")
        self.assertIsNone(decide(payload, self.config))

    def test_unauthorized_subagent_writing_to_spec_is_denied(self):
        # The article's own named subagent "test-diagnoser" is explicitly
        # read-only in its own frontmatter (tools: Read, Grep, Glob) -- but
        # this guard must deny it even if it somehow attempted a Write,
        # which is the defense-in-depth point: don't rely on the tool list
        # alone.
        payload = _payload(agent_type="test-diagnoser")
        result = decide(payload, self.config)
        self.assertIsNotNone(result)
        self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(result["hookSpecificOutput"]["hookEventName"], "PreToolUse")
        self.assertIn("test-diagnoser", result["hookSpecificOutput"]["permissionDecisionReason"])

    def test_main_session_direct_edit_with_no_agent_type_is_denied(self):
        # The real docs give no presence/absence guarantee for agent_type
        # on a main-session call -- this guard treats "absent" the same as
        # "wrong agent," since a direct main-session edit to a protected
        # spec is exactly the violation "only one agent may change a spec"
        # is meant to catch.
        payload = _payload(tool_name="Edit", agent_type=None)
        result = decide(payload, self.config)
        self.assertIsNotNone(result)
        self.assertIn("main session", result["hookSpecificOutput"]["permissionDecisionReason"])

    def test_unrelated_file_is_never_denied_regardless_of_agent(self):
        payload = _payload(file_path="/repo/engine/keywordRegistry.ts", agent_type="test-diagnoser")
        self.assertIsNone(decide(payload, self.config))

    def test_unrelated_tool_is_never_denied(self):
        payload = _payload(tool_name="Read", agent_type=None)
        self.assertIsNone(decide(payload, self.config))

    def test_selectors_directory_is_also_protected(self):
        payload = _payload(file_path="/repo/workspace/selectors/orders.json", agent_type="test-diagnoser")
        result = decide(payload, self.config)
        self.assertIsNotNone(result)

    def test_only_denies_never_actively_allows(self):
        """This guard's entire output surface is None or a deny decision --
        it must never emit permissionDecision: allow, since that would
        actively skip Claude Code's own normal permission prompt, a
        stronger effect than this hook is meant to have."""
        authorized_payload = _payload(agent_type="spec-writer")
        unrelated_payload = _payload(file_path="/repo/README.md", agent_type=None)
        for payload in (authorized_payload, unrelated_payload):
            result = decide(payload, self.config)
            self.assertIsNone(result)


class TestDecideCustomConfig(unittest.TestCase):
    def test_multiple_authorized_agents(self):
        config = ScopeConfig(
            protected_patterns=["secrets/**"],
            authorized_agent_types={"ops-agent", "release-agent"},
        )
        self.assertIsNone(decide(_payload(file_path="/repo/secrets/key.txt", agent_type="ops-agent"), config))
        self.assertIsNone(decide(_payload(file_path="/repo/secrets/key.txt", agent_type="release-agent"), config))
        result = decide(_payload(file_path="/repo/secrets/key.txt", agent_type="random-agent"), config)
        self.assertIsNotNone(result)

    def test_custom_protected_tools_excludes_write_if_configured(self):
        config = ScopeConfig(
            protected_patterns=["workspace/specs/**"],
            authorized_agent_types={"spec-writer"},
            protected_tools=("Edit",),
        )
        # Write is not in protected_tools for this config, so it must never
        # be denied even to a protected path by an unauthorized agent.
        payload = _payload(tool_name="Write", agent_type="intruder")
        self.assertIsNone(decide(payload, config))
        payload_edit = _payload(tool_name="Edit", agent_type="intruder")
        self.assertIsNotNone(decide(payload_edit, config))


class TestRunFunction(unittest.TestCase):
    def test_run_prints_deny_json_for_denied_call(self):
        import io
        from contextlib import redirect_stdout

        payload = _payload(agent_type="intruder")
        buf = io.StringIO()
        with redirect_stdout(buf):
            exit_code = run(json.dumps(payload))
        self.assertEqual(exit_code, 0)
        output = json.loads(buf.getvalue())
        self.assertEqual(output["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_run_prints_nothing_for_allowed_call(self):
        import io
        from contextlib import redirect_stdout

        payload = _payload(agent_type="spec-writer")
        buf = io.StringIO()
        with redirect_stdout(buf):
            exit_code = run(json.dumps(payload))
        self.assertEqual(exit_code, 0)
        self.assertEqual(buf.getvalue(), "")

    def test_run_fails_open_on_malformed_json(self):
        import io
        from contextlib import redirect_stderr

        buf = io.StringIO()
        with redirect_stderr(buf):
            exit_code = run("not valid json {{{")
        self.assertEqual(exit_code, 0)
        self.assertIn("invalid JSON", buf.getvalue())


class TestRealSubprocessCLI(unittest.TestCase):
    """Drives the actual script as a real subprocess, piping JSON to stdin
    exactly as Claude Code's hook runner would, rather than only calling
    Python functions directly."""

    def _run_script(self, payload: dict):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            timeout=15,
        )
        return result

    def test_cli_denies_unauthorized_agent_editing_a_spec(self):
        result = self._run_script(_payload(tool_name="Edit", agent_type="test-diagnoser"))
        self.assertEqual(result.returncode, 0)
        output = json.loads(result.stdout)
        self.assertEqual(output["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_cli_stays_silent_for_authorized_agent(self):
        result = self._run_script(_payload(tool_name="Edit", agent_type="spec-writer"))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "")

    def test_cli_stays_silent_for_unrelated_path(self):
        result = self._run_script(_payload(file_path="/repo/CLAUDE.md", agent_type="anyone"))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()
