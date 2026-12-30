"""Real fixtures, not synthetic stand-ins, for two genuinely different sources:

1. vincanger/linkly-api-mcp-cli (cloned fresh, commit 4d639a4 at analysis time) -
   the Wasp⇄MCP coverage map from src/mcp/parity.test.ts, the MCP⇄CLI coverage
   map from tests/cliParity.test.ts, and the OpenAPI/MCP/CLI destructive-flag
   agreement table from tests/destructiveFlags.test.ts, reproduced verbatim
   from the real source files.

2. This project's own /builds/trading-jarvis/, /builds/prop-firm-mcp-server/
   and /builds/trading-jarvis/run_strategy.py - a real, already-deliberate
   three-way asymmetry (jarvis_orchestrator.py's 3 Claude tools vs. the MCP
   server's 5 tools vs. run_strategy.py's 4 CLI action flags), confirmed by
   grepping the real files directly before writing this fixture, not assumed
   from the CLAUDE.md status-log prose describing the decision.
"""

# --- 1a. Linkly: Wasp operations -> MCP tools (src/mcp/parity.test.ts) -----

LINKLY_WASP_OPERATIONS = [
    "getLinks", "getLink", "createLink", "updateLink", "deleteLink",
    "getLinkStats", "getTopLinks",
    "getPats", "createPat", "revokePat",
    "getAuthorizeRequest", "approveAuthorization", "denyAuthorization",
    "getGrants", "updateGrant", "revokeGrant",
    "getPendingAction", "confirmPendingAction", "cancelPendingAction",
]

LINKLY_OPERATION_COVERAGE = {
    "getLinks": "list_links",
    "getLink": "get_link",
    "createLink": "create_link",
    "updateLink": "update_link",
    "deleteLink": "delete_link",
    "getLinkStats": "get_link_stats",
    "getTopLinks": "get_top_links",
    "getPats": "dashboard-only: personal access tokens are managed by the human in a session; tokens can't mint or list tokens",
    "createPat": "dashboard-only: personal access tokens are managed by the human in a session; tokens can't mint or list tokens",
    "revokePat": "dashboard-only: personal access tokens are managed by the human in a session; tokens can't mint or list tokens",
    "getAuthorizeRequest": "dashboard-only: consent has to come from the human, not from the app asking for access",
    "approveAuthorization": "dashboard-only: consent has to come from the human, not from the app asking for access",
    "denyAuthorization": "dashboard-only: consent has to come from the human, not from the app asking for access",
    "getGrants": "dashboard-only: an app can't inspect or change its own permissions (whoami shows them)",
    "updateGrant": "dashboard-only: an app can't inspect or change its own permissions (whoami shows them)",
    "revokeGrant": "dashboard-only: an app can't inspect or change its own permissions (whoami shows them)",
    "getPendingAction": "dashboard-only: the confirm page is where the human approves what an app asked for",
    "confirmPendingAction": "dashboard-only: the confirm page is where the human approves what an app asked for",
    "cancelPendingAction": "dashboard-only: the confirm page is where the human approves what an app asked for",
}

LINKLY_MCP_TOOLS = [
    "list_links", "get_link", "create_link", "update_link", "delete_link",
    "get_link_stats", "get_top_links",
    "whoami", "search_docs", "read_doc", "get_dashboard_url",
]

LINKLY_MCP_ONLY_TOOLS = {
    "whoami": "agents need to self-orient; the dashboard shows the logged-in user in the header",
    "search_docs": "the dashboard's docs pages read the same content directly (no operation needed)",
    "read_doc": "the dashboard's docs pages read the same content directly (no operation needed)",
    "get_dashboard_url": "it points agents at the dashboard itself",
}

# --- 1b. Linkly: MCP tools -> CLI commands (tests/cliParity.test.ts) -------
# Note: cliParity.test.ts never checks the reverse direction (every CLI
# command accounted for) - the CLI legitimately has "auth login"/"auth
# logout" with no backing tool at all (cli/src/manifest.ts, tool: null).
# Reproducing target_accounting here would be a false positive the real
# test suite never asserts, so this fixture is used only with
# check_source_coverage + check_mapped_targets_exist, not the third check.

LINKLY_TOOL_TO_CLI = {
    "whoami": "whoami",
    "list_links": "links list",
    "get_link": "links get",
    "create_link": "links create",
    "update_link": "links update",
    "delete_link": "links delete",
    "get_link_stats": "stats",
    "get_top_links": "top-links",
    "search_docs": "docs search",
    "read_doc": "docs read",
    "get_dashboard_url": "no-cli: every JSON result already includes dashboardUrl, and human output prints it",
}

LINKLY_CLI_COMMANDS = [
    "whoami", "links list", "links get", "links create", "links update", "links delete",
    "stats", "top-links", "docs search", "docs read", "auth login", "auth logout",
]

# --- 1c. Linkly: destructive-flag agreement (tests/destructiveFlags.test.ts)
# operation -> {openapi x-destructive, mcp destructiveHint, cli --yes requirement}
# Only deleteLink/delete_link/"links delete" is destructive; every other
# operation in this table is false on all three surfaces.

LINKLY_DESTRUCTIVE_AGREEMENT = {
    "whoami": {"openapi": None, "mcp": False, "cli": False},
    "listLinks": {"openapi": False, "mcp": False, "cli": False},
    "createLink": {"openapi": False, "mcp": False, "cli": False},
    "getLink": {"openapi": False, "mcp": False, "cli": False},
    "updateLink": {"openapi": False, "mcp": False, "cli": False},
    "deleteLink": {"openapi": True, "mcp": True, "cli": True},
    "getLinkStats": {"openapi": None, "mcp": False, "cli": False},
    "getTopLinks": {"openapi": None, "mcp": False, "cli": False},
    "searchDocs": {"openapi": None, "mcp": False, "cli": False},
    "readDoc": {"openapi": None, "mcp": False, "cli": False},
}

# --- 2. trading-jarvis: Claude tools vs. MCP server vs. CLI action flags --
# Confirmed by direct grep of the real files, not assumed from CLAUDE.md's
# own prose description of the decision:
#   builds/trading-jarvis/jarvis_orchestrator.py  -> 3 Claude tools
#   builds/prop-firm-mcp-server/server.py          -> 5 MCP tools
#   builds/trading-jarvis/run_strategy.py          -> 4 CLI action flags

JARVIS_CLAUDE_TOOLS = [
    "prop_firm_size_check", "prop_firm_session_report", "prop_firm_pass_probability",
]

JARVIS_MCP_TOOLS = [
    "prop_firm_size_check", "prop_firm_session_report", "prop_firm_pass_probability",
    "prop_firm_compare_sizes", "prop_firm_refresh_compare_sizes",
]

JARVIS_CLI_FLAGS = [
    "--prop-size-check", "--prop-session", "--prop-pass-prob", "--prop-compare",
]

# Claude tools -> MCP tools: all 3 exist verbatim in the MCP surface, no
# exclusions needed (the MCP surface is a superset here, not a sibling with
# its own concerns, so this direction has nothing to exclude).
JARVIS_CLAUDE_TO_MCP = {
    "prop_firm_size_check": "prop_firm_size_check",
    "prop_firm_session_report": "prop_firm_session_report",
    "prop_firm_pass_probability": "prop_firm_pass_probability",
}

# MCP tools -> Claude tools, the real, deliberate exclusion from CLAUDE.md's
# own documented decision: prop_firm_compare_sizes is "deliberately CLI-only,
# not added as a fourth Claude tool", and prop_firm_refresh_compare_sizes is
# an app-only tool (visibility: ["app"]) the model's own tool list never
# shows at all, per the MCP Apps round that added it.
JARVIS_MCP_TO_CLAUDE = {
    "prop_firm_size_check": "prop_firm_size_check",
    "prop_firm_session_report": "prop_firm_session_report",
    "prop_firm_pass_probability": "prop_firm_pass_probability",
    "prop_firm_compare_sizes": "claude-tool-excluded: deliberately CLI-only (CLAUDE.md), its {contracts:(avg_pnl,pnl_std)} input shape fits a CLI's repeated-flag list better than one NL tool call",
    "prop_firm_refresh_compare_sizes": "claude-tool-excluded: app-only tool (visibility=[\"app\"]), never shown to the model's tool list at all",
}

# MCP tools -> CLI flags: 3 of 5 map directly; prop_firm_refresh_compare_sizes
# has no CLI exposure either (it only exists for the MCP Apps UI resource's
# own internal refresh button); prop_firm_compare_sizes maps to --prop-compare.
JARVIS_MCP_TO_CLI = {
    "prop_firm_size_check": "--prop-size-check",
    "prop_firm_session_report": "--prop-session",
    "prop_firm_pass_probability": "--prop-pass-prob",
    "prop_firm_compare_sizes": "--prop-compare",
    "prop_firm_refresh_compare_sizes": "cli-excluded: exists only to back the MCP Apps UI resource's own refresh button, no standalone CLI use",
}
