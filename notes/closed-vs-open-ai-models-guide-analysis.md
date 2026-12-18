# Analysis: "My Practical Guide to Choosing Between Closed and Open AI Models" (vijayasekhardeepak.com)

Source: a pasted article, no accompanying instruction beyond the text
itself — per this project's standing convention, the bare paste is the
instruction to run the deep-analysis-and-ship loop. Same newsletter/author
this project has analyzed repeatedly (the "Week N" OSS-repo-survey series,
"AI Engineer vs AI Forward Deployed Engineer"), but a different genre: a
personal LLM model-selection workflow piece, no code, no repo, no linked
external claim beyond the model names themselves.

Since the prompt names Claude/Anthropic models explicitly (Claude Opus
5.5, Claude Sonnet 5.5, Fable 5.2) and is model-selection-shaped content,
the `claude-api` skill was loaded first, per this session's own standing
trigger rule, rather than answering from memory — its cached model table
(cached 2026-11-03) became the primary source for verifying the article's
three Anthropic model claims.

## What the article describes

A personal two-by-two model-selection framework: closed vs. open models,
crossed with "thinking tasks" (complex reasoning, architecture, debugging)
vs. "standard tasks" (everyday generation, boilerplate, small refactors).
Twelve specific models are named across the four cells, with a closing set
of five principles (match model to problem, keep alternatives, treat AI as
an assistant not an oracle, reevaluate regularly, don't over-rely on one
model).

## Verification: all 12 named models checked individually, all real

This is the most important finding of the round, and it's a clean one —
stated plainly rather than manufactured into a false negative. Every
single model name was checked, not assumed:

| Model | Status | Source |
|---|---|---|
| Claude Opus 5.5 | real, current, "the current Opus and the default model" | `claude-api` skill's cached table |
| Claude Sonnet 5.5 | real, current | `claude-api` skill's cached table |
| Claude Fable 5.2 | real, current, "most capable widely released model" | `claude-api` skill's cached table |
| GPT 6.1 Sol | real — OpenAI's own announcement page, performs close to GPT-6 Astra at a fraction of the cost | web search |
| GPT 6 Luna | real — launched 2026-09-22 alongside GPT-6 Sol, OpenAI's low-cost/high-throughput tier | web search |
| Grok 4.6 | real — xAI (now operating as "SpaceXAI"), released 2026-08-12 | web search, x.ai's own announcement |
| Kimi K3 | real — corroborated independently via a Grok 4.6 comparison article naming it a current peer model | web search |
| GLM 5.3 Flash | real — Zhipu/Z.ai, open weights on Hugging Face | web search, Z.ai's own docs |
| Qwen 3.8 | real — Alibaba, released 2026-08-03, open weights (Max/27B/Flash variants) | web search, Alibaba's own announcement |
| DeepSeek V4.1 Flash | real — released 2026-09-10, retired V4-Pro in its favor | web search, DeepSeek's own news page |
| Gemma 4 | real — Google, released 2026-04-02, Apache 2.0 | web search, Google's own blog |
| MiniMax M3 | real — released 2026-06-01, open weights | web search, MiniMax's own blog |

A genuinely precise, correctly-made choice worth crediting directly: the
article's "thinking tasks" closed-model category uses Claude Opus 5.5 and
GPT 6.1 Sol as primary choices, with Fable 5.2 only "occasional" — this
matches Anthropic's own internal guidance almost exactly (the `claude-api`
skill states "ALWAYS use `claude-opus-5-5` unless the user explicitly
names a different model," reserving Fable 5.2 for when the user explicitly
asks for Anthropic's most capable model). The article arrived at the same
default-vs-escalation pattern independently, from real day-to-day use
rather than from reading Anthropic's own guidance. Similarly, OpenAI's own
announcement states GPT-6.1 Sol "performs close to GPT-6 Astra" at a
fraction of GPT-6 Astra's cost — the article skips GPT-6 Astra entirely in
favor of Sol, a real, sensible, cost-conscious choice consistent with
vendor's own stated positioning, even though the article never states the
reasoning explicitly.

One small precision the article doesn't give, found only by reading the
primary source directly: OpenAI's own GPT-6.1 Sol announcement states an
average task cost of $5.47, compared with $23.21 for Claude Opus 5.5 and
$23.80 for GPT-6 Astra (OpenAI's own figures) — meaning Sol and Opus 5.5,
grouped together in the article as peer "primary thinking" choices, aren't
cost-equivalent in practice. Not an error (the article never claims cost
parity), just an added precision worth having.

## Build decision

Checked `/builds/` first: `listicle-integrity-checker` does self-
referential-ranking/link-collision/cross-snapshot-metric-drift checking
for GitHub-repo-style listicles — a different shape (numeric metrics like
star counts, not version-numbered model names) and not a natural fit to
extend. `jev-pattern-router` and `ai-system-design-toolkit`'s existing
cost-cascade material (`capacity_planner.py`, from an earlier round's
"try a cheap model, escalate if quality threshold isn't met" discussion)
already cover "route by task complexity" — building another router from
this article's thinking/standard split would be duplicative.

The one genuinely new, narrow, buildable idea is the article's own stated
principle with no mechanism behind it: *"Reevaluate your choices
regularly... don't stick with a model simply because you've used it for a
long time."* **Built**: `/builds/model-roster-staleness-checker/` — a
standalone tool that extracts named model versions from text and flags
any that a time-stamped, caller-maintained catalog records as superseded
within the same vendor family. Rather than invent a synthetic "stale"
example, the central discrimination test reproduces a real case from this
project's own history: an earlier round's `CLAUDE.md` entry correctly
described "GLM-5.2," "Kimi K3," and "DeepSeek V4 Flash" as real and
current at the time — checked against today's real catalog, two of those
three have genuinely been superseded since (GLM-5.2 → GLM-5.3 →
GLM-5.3-Flash; DeepSeek V4 Flash → DeepSeek V4.1-Flash, which also retired
the V4-Pro variant), while Kimi K3 is correctly still current. 16/16
tests pass, including the real article's full 12-model roster producing
zero findings (the honest clean result) and two real CLI subprocess
calls. One real bug was found and fixed during verification: a first-draft
test wrongly assumed "GLM 5.3 Flash" appears once in the real article,
when it's genuinely repeated twice (heading + opening sentence, the same
pattern the article uses for "Kimi K3:"/"Qwen 3.8:") — fixed the test to
match the real text rather than the extractor's logic.

## Deliberately not built

- A live staleness feed polling each vendor's own site/API directly — no
  single source aggregates all eight vendors here, and most of their
  sites are unreachable from this sandbox's egress policy; the tool's
  catalog is explicit, caller-maintained, dated data instead, stated as
  such rather than oversold as live.
- Another model-routing/cascade tool for the thinking-vs-standard split —
  already covered by `jev-pattern-router` and `ai-system-design-toolkit`.
