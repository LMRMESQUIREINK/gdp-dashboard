"""
A real, dated catalog of "latest known version per vendor model family,"
built from facts independently verified during the round that built this
tool (2026-12-07): the Anthropic entries from the `claude-api` skill's own
cached model table (cached 2026-11-03); every other vendor's entry from a
live web search run the same day, with its confirming source noted.

This is a snapshot, not a live feed -- see model_roster_checker.py's module
docstring for why no single live source covers every vendor here. Re-check
and update `as_of`/`latest_version` by hand when the facts change; the tool
itself does not detect its own catalog going stale.
"""

from datetime import date

from model_roster_checker import CatalogEntry

CURRENT_CATALOG = [
    CatalogEntry(
        vendor="anthropic", family="opus", latest_version=(5, 5),
        as_of=date(2026, 11, 3),
        source_note="claude-api skill's cached model table",
    ),
    CatalogEntry(
        vendor="anthropic", family="fable", latest_version=(5, 2),
        as_of=date(2026, 11, 3),
        source_note="claude-api skill's cached model table",
    ),
    CatalogEntry(
        vendor="anthropic", family="sonnet", latest_version=(5, 5),
        as_of=date(2026, 11, 3),
        source_note="claude-api skill's cached model table",
    ),
    CatalogEntry(
        vendor="anthropic", family="haiku", latest_version=(5, 5),
        as_of=date(2026, 12, 18),
        source_note="this session's own system-prompt model reference table",
    ),
    CatalogEntry(
        vendor="openai", family="sol", latest_version=(6, 1),
        as_of=date(2026, 12, 7),
        source_note="OpenAI's own 'introducing-gpt-6-1-sol' announcement page",
    ),
    CatalogEntry(
        vendor="openai", family="luna", latest_version=(6, 0),
        as_of=date(2026, 12, 7),
        source_note="OpenAI docs (developers.openai.com/docs/models/gpt-6-luna), launched 2026-09-22",
    ),
    CatalogEntry(
        vendor="xai", family="grok", latest_version=(4, 6),
        as_of=date(2026, 12, 7),
        source_note="x.ai's own announcement, corroborated by VentureBeat/SiliconANGLE, released 2026-08-12",
    ),
    CatalogEntry(
        vendor="moonshot", family="kimi-k", latest_version=(3, 0),
        as_of=date(2026, 12, 7),
        source_note="corroborated via an independent Grok 4.6 comparison article naming Kimi K3 as a current peer model",
    ),
    CatalogEntry(
        vendor="zhipu", family="glm", latest_version=(5, 3),
        as_of=date(2026, 12, 7),
        source_note="Z.ai's own docs (docs.z.ai/guides/llm/glm-5.3-flash) plus Hugging Face (zai-org/GLM-5.3-Flash)",
    ),
    CatalogEntry(
        vendor="alibaba", family="qwen", latest_version=(3, 8),
        as_of=date(2026, 12, 7),
        source_note="Alibaba Group's own announcement of the Qwen3.8 series, released 2026-08-03",
    ),
    CatalogEntry(
        vendor="deepseek", family="v", latest_version=(4, 1),
        as_of=date(2026, 12, 7),
        source_note="DeepSeek's own news page (deepseek.com/en/news/deepseek-v4-1-flash), released 2026-09-10, which also retired V4-Pro",
    ),
    CatalogEntry(
        vendor="google", family="gemma", latest_version=(4, 0),
        as_of=date(2026, 12, 7),
        source_note="Google's own blog.google announcement, released 2026-04-02",
    ),
    CatalogEntry(
        vendor="minimax", family="minimax-m", latest_version=(3, 0),
        as_of=date(2026, 12, 7),
        source_note="MiniMax's own blog (minimax.io/blog/minimax-m3) and Hugging Face, released 2026-06-01",
    ),
]
