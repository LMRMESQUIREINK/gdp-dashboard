# MCP server quality check

A standalone, dependency-free Python module that checks an MCP server's
Python source for the two beginner mistakes named in "What Is an MCP
Server? Build Your First One in 15 Minutes" (beyond-localhost, Medium),
analyzed in `/notes/mcp-beginner-guide-analysis.md`.

## What was verified

The article's core technical claims were checked against primary
sources rather than taken on trust, and all held up:

- Anthropic's own current docs (`docs.claude.com/en/docs/mcp`) really
  do describe MCP as "a USB-C port for AI applications" — the article's
  "the one everyone uses, because it's genuinely accurate" framing is
  fair, not an invented analogy.
- The real host/client/server split and the three primitives (tools,
  resources, prompts) match the MCP spec exactly.
- The real `claude_desktop_config.json` path (macOS:
  `~/Library/Application Support/Claude/`, Windows: `%APPDATA%\Claude\`)
  and the real log location/filenames (`~/Library/Logs/Claude/mcp*.log`
  on macOS, `%APPDATA%\Claude\logs\` on Windows) both matched
  `modelcontextprotocol.io`'s own debugging docs exactly — one real
  caveat the article doesn't mention: a GitHub issue reports that on
  Windows MSIX installs, "Edit Config" can open a different file than
  the one Claude Desktop actually reads.
- The weather-code table (`0` clear sky, `45`/`48` fog/rime fog, `61`
  rain, `95` thunderstorm, etc.) matches the real WMO present-weather
  scheme Open-Meteo documents, confirmed via independent secondary
  sources (Open-Meteo itself is blocked from this sandbox, the standing
  egress restriction documented for dozens of other domains here).
- The linked companion article ("How to Give an AI Agent Safe Access to
  Your Kubernetes Cluster," same author) couldn't be independently
  located by web search — `medium.com` is also blocked from this
  sandbox — reported as unconfirmed, not disputed.

No claim in this source came back wrong. The two things worth building
are claims the article makes about its *own readers'* likely mistakes,
not about itself.

## The two mistakes, operationalized

1. **"A stray `print()` will corrupt the messages and the connection
   will silently fail."** stdio is also the real, documented default
   transport for `FastMCP.run()` when `transport=` is omitted — so a
   server that never sets it explicitly is still at risk, not just one
   that says `transport="stdio"` out loud.
2. **"A vague description gets a tool that's never used... the single
   most common beginner mistake."** The model only ever sees a tool's
   name, docstring, and input schema — never its body — so a thin
   docstring is a silent failure with no error message anywhere.

## The mechanism

`check_stdout_pollution(source)` parses the file with `ast`, finds any
`<name>.run(...)` call (not hardcoded to the variable name `mcp` — a
different server naming its FastMCP instance `server` or `app` is still
detected), and reads its `transport=` keyword. No explicit keyword, or
no `.run()` call anywhere in the file, both resolve to `"stdio"` — the
real SDK default — with `transport_observed=False` in the second case,
so the report states plainly when that's an assumption rather than
something read off an actual call. Only when the resolved transport is
`"stdio"` does it then scan for `print()` calls with no `file=` keyword
(or an explicit `file=sys.stdout`) — the article's own exact failure
mode — and skip the whole check when a real `print()` would be harmless
(any other transport).

`check_tool_descriptions(source)` finds every `@mcp.tool()`-decorated
function (same name-independent detection) and classifies its docstring
as `MISSING_DOCSTRING`, `TOO_SHORT` (under 6 words), and/or
`NO_TRIGGER_CONDITION` (reuses this project's own
`/builds/skill-md-validator/`'s `TRIGGER_WORDS` list — "use when," "use
this," "triggers on," etc. — copied and adapted rather than cross-
imported, since a docstring on a decorated Python function is a
genuinely different artifact from a YAML `description:` field, even
though the underlying question, "does this state when to use it," is
the same one).

## Proven against the real case

20/20 tests pass, including:

- The real article's own `server.py` (reconstructed from its own code
  blocks) reads completely clean — zero stdout-pollution findings, the
  real `get_weather` docstring correctly reads as good.
- The article's own named fix, `print("debug", file=sys.stderr)`, is
  never flagged.
- A deliberately bad fixture (a tool with no docstring, one with `"""Does
  stuff."""` — too short and no trigger phrase — and one with `"""Use
  this for x."""` — states a trigger phrase but is still too short, 4
  words) is flagged correctly and distinctly for each.
- Two real stdout-pollution risks (a bare `print()`, an explicit
  `print(..., file=sys.stdout)`) are both caught; a non-stdio transport
  (`mcp.run(transport="streamable-http")`) with the identical stray
  `print()` correctly produces zero findings, since stdout isn't the
  protocol channel there.
- A real CLI (`mcp_quality_check.py <file> [--json]`, exit 1 on any
  finding, 0 when clean, the same pass/fail convention as a linter)
  proven as a real subprocess call against real files on disk, not just
  in-process function calls.

**One real bug found and fixed on the first test run, in this module's
own first draft**: `_find_run_transport()`'s docstring claimed "no
`.run()` call found at all" would also resolve to the real `stdio`
default, but the code only implemented that for a `.run()` call that
*was* found with no `transport=` keyword — a file with zero `.run()`
calls fell through to a bare `return None, False`, so the stray
`print()` in that case was silently never checked. Caught immediately
by the test for exactly that scenario, fixed by making the fallthrough
case also resolve to `"stdio"`, with a new `transport_observed: bool`
field added so the report states honestly when `"stdio"` was assumed
rather than read off a real call.

## Deliberately not built

- A live Claude Desktop/MCP Inspector integration test (no Claude
  Desktop GUI or live MCP client exists in this sandbox).
- Checking `mcp.resource()`/`mcp.prompt()` docstrings the same way —
  the article's own "the single most common beginner mistake" claim is
  specifically about tools (the only primitive the model actively
  *chooses* to call), so resources/prompts were left out rather than
  padding the scope speculatively.
- A live fetch of the article's own linked Kubernetes-access companion
  piece to verify its content — `medium.com` is blocked from this
  sandbox, the same standing restriction documented for dozens of other
  domains here; the piece's mere existence couldn't be independently
  confirmed via web search either, stated as unconfirmed rather than
  disputed.
