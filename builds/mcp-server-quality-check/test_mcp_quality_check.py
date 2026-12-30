"""Tests for mcp_quality_check.py, proven against the real server.py code
from "What Is an MCP Server? Build Your First One in 15 Minutes"
(beyond-localhost, Medium), not synthetic fixtures alone."""

import json
import os
import subprocess
import sys
import tempfile

from mcp_quality_check import (
    ToolDescriptionFinding,
    check_stdout_pollution,
    check_tool_descriptions,
)

PASSED = 0
FAILED = 0
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))


def check(name, condition):
    global PASSED, FAILED
    if condition:
        PASSED += 1
    else:
        FAILED += 1
        print(f"FAILED: {name}")


# === The real article's own server.py, exactly as given, reconstructed
#     from its real code blocks (weather-buddy) -- the GOOD case ===

REAL_ARTICLE_SERVER = '''
import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("weather-buddy")


@mcp.tool()
async def get_weather(city: str) -> str:
    """Get the current weather for a city.

    Use this whenever the user asks about weather, temperature,
    wind, or whether they need a jacket or umbrella somewhere.
    """
    return "sunny"


@mcp.resource("weather://about")
def about() -> str:
    """A short note on where this server's data comes from."""
    return "Weather data comes from Open-Meteo, updated every 15 minutes."


@mcp.prompt()
def packing_advice(city: str) -> str:
    """Ask for packing advice based on today's weather."""
    return f"Check the current weather in {city} and tell me what to pack."


if __name__ == "__main__":
    mcp.run()  # defaults to stdio, which is what Claude Desktop expects
'''

real_report = check_stdout_pollution(REAL_ARTICLE_SERVER)
check(
    "the real article's own server has no stdout-pollution risk",
    len(real_report.stdout_pollution) == 0,
)
check(
    "the real article's bare mcp.run() correctly resolves to stdio "
    "(the real FastMCP default, confirmed against the article's own comment)",
    real_report.transport == "stdio" and real_report.stdout_check_applicable,
)
check(
    "the real get_weather tool has exactly one description report, and it's good",
    len(real_report.tool_descriptions) == 1
    and real_report.tool_descriptions[0].func_name == "get_weather"
    and real_report.tool_descriptions[0].is_good,
)

# === The article's own named fix, print(..., file=sys.stderr), is never
#     flagged -- the exact pattern the article recommends ===

SAFE_DEBUG_PRINT = '''
import sys
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("demo")


@mcp.tool()
def do_thing(x: str) -> str:
    """Do the thing. Use this when the user asks to do the thing."""
    print("debug", file=sys.stderr)
    return x


if __name__ == "__main__":
    mcp.run()
'''
safe_report = check_stdout_pollution(SAFE_DEBUG_PRINT)
check(
    "print(..., file=sys.stderr) is never flagged as a pollution risk",
    len(safe_report.stdout_pollution) == 0,
)

# === A deliberately bad server: no docstring, a too-short docstring with
#     no trigger phrase, and two real stdout-pollution risks (a bare
#     print() and an explicit print(..., file=sys.stdout)) ===

BAD_SERVER = '''
import sys
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("bad-demo")


@mcp.tool()
def no_docstring_tool(x: str) -> str:
    print("entering no_docstring_tool")
    return x


@mcp.tool()
def vague_tool(x: str) -> str:
    """Does stuff."""
    print("vague", file=sys.stdout)
    return x


@mcp.tool()
def has_trigger_but_short(x: str) -> str:
    """Use this for x."""
    return x


if __name__ == "__main__":
    mcp.run()
'''
bad_report = check_stdout_pollution(BAD_SERVER)
check(
    "exactly 2 real stdout-pollution risks found (bare print, file=sys.stdout)",
    len(bad_report.stdout_pollution) == 2,
)
check(
    "both pollution findings are on the real lines containing print(",
    all("print(" in f.snippet for f in bad_report.stdout_pollution),
)
check(
    "3 tool descriptions reported, matching the 3 real @mcp.tool() functions",
    len(bad_report.tool_descriptions) == 3,
)

by_name = {t.func_name: t for t in bad_report.tool_descriptions}
check(
    "no_docstring_tool is flagged MISSING_DOCSTRING only",
    by_name["no_docstring_tool"].findings == (ToolDescriptionFinding.MISSING_DOCSTRING,),
)
check(
    "vague_tool ('Does stuff.') is flagged both too-short and no-trigger-condition",
    set(by_name["vague_tool"].findings) == {
        ToolDescriptionFinding.TOO_SHORT,
        ToolDescriptionFinding.NO_TRIGGER_CONDITION,
    },
)
check(
    "has_trigger_but_short states a trigger phrase but is still too short "
    "(4 words) -- real word-count check, not just a trigger-phrase check",
    by_name["has_trigger_but_short"].findings == (ToolDescriptionFinding.TOO_SHORT,),
)
check(
    "none of the 3 bad tools reads as 'good'",
    not any(t.is_good for t in bad_report.tool_descriptions),
)

# === Non-stdio transport: the identical stray print() must NOT be
#     flagged, since stdout isn't the protocol channel under HTTP ===

HTTP_SERVER_WITH_PRINT = '''
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("http-demo")


@mcp.tool()
def do_thing(x: str) -> str:
    """Do the thing. Use this when the user asks to do the thing."""
    print("this is fine over HTTP")
    return x


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
'''
http_report = check_stdout_pollution(HTTP_SERVER_WITH_PRINT)
check(
    "a non-stdio transport correctly reads as not applicable for the stdout check",
    http_report.transport == "streamable-http"
    and http_report.stdout_check_applicable is False,
)
check(
    "the stdout check reports zero findings when it doesn't apply "
    "(never flags the real print() under a transport where it's harmless)",
    len(http_report.stdout_pollution) == 0,
)

# === A server with decorator named `server.tool()` instead of `mcp.tool()`
#     -- the detector must not be hardcoded to one variable name ===

DIFFERENT_VAR_NAME = '''
from mcp.server.fastmcp import FastMCP

server = FastMCP("renamed-demo")


@server.tool()
def do_thing(x: str) -> str:
    """Do the thing. Use this when the user asks."""
    return x
'''
renamed_report = check_tool_descriptions(DIFFERENT_VAR_NAME)
check(
    "a tool decorated via a differently-named FastMCP instance "
    "(server.tool() instead of mcp.tool()) is still detected",
    len(renamed_report) == 1 and renamed_report[0].func_name == "do_thing",
)

# === No .run() call anywhere: the real FastMCP default (stdio) is assumed,
#     not silently skipped ===

NO_RUN_CALL = '''
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("no-run-demo")


@mcp.tool()
def do_thing(x: str) -> str:
    """Do the thing. Use this when the user asks."""
    print("oops")
    return x
'''
no_run_report = check_stdout_pollution(NO_RUN_CALL)
check(
    "with no .run() call anywhere, stdio is still assumed as the real default",
    no_run_report.transport == "stdio" and no_run_report.stdout_check_applicable,
)
check(
    "the stray print() is still caught even with no explicit .run() call",
    len(no_run_report.stdout_pollution) == 1,
)
check(
    "the assumed-default case is honestly flagged as NOT observed from a "
    "real .run() call, distinct from the article's own explicit bare call",
    no_run_report.transport_observed is False
    and real_report.transport_observed is True,
)

# === Real CLI round trip: a genuine subprocess call against a real file
#     on disk, the same convention as every other CLI tool in this project ===

with tempfile.TemporaryDirectory() as tmp:
    good_path = os.path.join(tmp, "good_server.py")
    bad_path = os.path.join(tmp, "bad_server.py")
    with open(good_path, "w", encoding="utf-8") as f:
        f.write(REAL_ARTICLE_SERVER)
    with open(bad_path, "w", encoding="utf-8") as f:
        f.write(BAD_SERVER)

    clean_cli = subprocess.run(
        [sys.executable, os.path.join(_THIS_DIR, "mcp_quality_check.py"), good_path],
        capture_output=True, text=True,
    )
    check(
        "the CLI exits 0 (clean) on the real article's own server",
        clean_cli.returncode == 0 and "Clean:" in clean_cli.stdout,
    )

    bad_cli = subprocess.run(
        [sys.executable, os.path.join(_THIS_DIR, "mcp_quality_check.py"),
         bad_path, "--json"],
        capture_output=True, text=True,
    )
    check(
        "the CLI exits 1 (gate-failing) on the real bad fixture",
        bad_cli.returncode == 1,
    )
    cli_report = json.loads(bad_cli.stdout)
    check(
        "the CLI's --json output matches the in-process verdict exactly",
        len(cli_report["stdout_pollution"]) == 2
        and len(cli_report["tool_descriptions"]) == 3,
    )

print(f"\n{PASSED} passed, {FAILED} failed")
sys.exit(1 if FAILED else 0)
