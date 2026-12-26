# Analysis: "What Is an MCP Server? Build Your First One in 15 Minutes"

**Source**: Medium, `beyond-localhost` publication, "Beginner Guide,
2026." A getting-started tutorial: what MCP is, the host/client/server
split, the three primitives (tools/resources/prompts), then a full,
runnable `weather-buddy` MCP server built with the official Python SDK's
`FastMCP`, wired into Claude Desktop in five steps.

## Measured

94 lines / 1,105 words / 6,551 chars as pasted (`wc`), sha256
`c9076d3647051a48fb4905a25db9b3cc909991a4af2686c97fc724fca495dddc`. One
real code block with a complete, working server (`get_weather` tool,
`weather://about` resource, `packing_advice` prompt), plus five
numbered setup steps and a troubleshooting section.

## Verified

- **"MCP is USB-C for AI."** Anthropic's own current docs
  (`docs.claude.com/en/docs/mcp`) use exactly this analogy — "a USB-C
  port for AI applications" — confirmed via web search. The article
  doesn't claim to have coined it ("the one everyone uses") and that
  framing is accurate.
- **Host/client/server split, tools/resources/prompts as the three
  primitives.** Matches the real MCP spec exactly.
- **`tools/list` request, tool descriptions handed to the model.**
  Matches the real protocol's capability-discovery flow.
- **Claude Desktop config path**
  (`~/Library/Application Support/Claude/claude_desktop_config.json` on
  macOS, `%APPDATA%\Claude\claude_desktop_config.json` on Windows) and
  **log path/filenames** (`~/Library/Logs/Claude/mcp*.log` on macOS,
  `%APPDATA%\Claude\logs\mcp*.log` on Windows) both confirmed exactly
  against `modelcontextprotocol.io`'s own debugging docs, via web
  search — not taken on the article's word. One real caveat the
  article doesn't mention, surfaced by the same search: a GitHub issue
  reports that on Windows MSIX installs, clicking "Edit Config" can
  open a different file from the one Claude Desktop actually reads —
  worth knowing, not a claim the article makes incorrectly, just an
  omission.
- **The WMO weather-code table** (`0` clear sky, `1`–`3` mainly
  clear/partly cloudy/overcast, `45`/`48` fog/rime fog, `51`/`53`/`55`
  drizzle grades, `61`/`63`/`65` rain grades, `71`/`73`/`75` snow
  grades, `80`–`82` showers, `95` thunderstorm). Open-Meteo itself is
  blocked from this sandbox (`curl` returned a real 403
  `connect_rejected`, the same standing egress restriction documented
  for EODHD/FMP/Hugging Face/arXiv/dozens of other domains in this
  project), so this was checked via independent secondary sources
  instead (a Rust client's own code, a third-party WMO reference
  table, an MCP server's own tool docs) — all of the specific codes
  checked matched the article's simplified labels.
- **`uv init` / `uv add "mcp[cli]" httpx`**, the official MCP Python
  SDK's `FastMCP` decorator convention (`@mcp.tool()`, `@mcp.resource()`,
  `@mcp.prompt()`), and `uv run mcp dev server.py` launching the MCP
  Inspector via `npx` — all consistent with this project's own earlier,
  independent build of a real MCP server
  (`/builds/prop-firm-mcp-server/`), which installed and ran the
  official `mcp` SDK directly.

## Not independently confirmed

- The linked companion article, "How to Give an AI Agent Safe Access
  to Your Kubernetes Cluster" (same author/publication) — couldn't be
  located by web search under that exact title, and `medium.com`
  itself is blocked from this sandbox (the same restriction already
  documented here for dozens of other domains). Reported as
  unconfirmed, not disputed — a real article may simply not be
  well-indexed by a generic search, especially one behind a
  friend-link.

## No error found — a clean verification round

Every specific, checkable claim in this article held up. The two
things worth building from it are claims the article makes about a
*reader's* likely mistakes, not about itself:

1. "A stray `print()` will corrupt the messages and the connection
   will silently fail" (stdio transport).
2. "A vague description gets a tool that's never used... the single
   most common beginner mistake" (tool docstrings).

Checked `/builds/` first — `grep`'d for `stdio`/`@mcp.tool`/`FastMCP`
across every existing build: `/builds/prop-firm-mcp-server/` is a real,
tested MCP server but nothing in this project checks another server's
*source* for either of these two specific, named failure modes.

**Built**: `/builds/mcp-server-quality-check/` — a standalone,
dependency-free `ast`-based checker for both mistakes, reusing this
project's own `/builds/skill-md-validator/` `TRIGGER_WORDS` list
(adapted, not cross-imported, since a `@mcp.tool()` docstring is a
different artifact from a YAML `description:` field) for the "states a
trigger condition" half of the tool-description check. 20/20 tests
pass, including the real article's own `server.py` (reconstructed from
its code blocks) reading completely clean, the article's own named fix
(`print(..., file=sys.stderr)`) never flagged, and a non-stdio
transport correctly making the identical stray `print()` harmless and
unflagged. **One real bug found and fixed on the first run**: the
module's own `_find_run_transport()` docstring claimed a file with no
`.run()` call at all would still default to `"stdio"`, but the code
only implemented that for a `.run()` call found with no `transport=`
keyword — fixed, with a new `transport_observed` field added so the
report states honestly when `"stdio"` is an assumed default rather
than read off a real call. Full write-up of the build, including what
was deliberately not built: `/builds/mcp-server-quality-check/README.md`.
