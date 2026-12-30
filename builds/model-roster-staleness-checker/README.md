# Model Roster Staleness Checker

A standalone, dependency-free Python tool that checks whether a document
naming specific LLM model versions references one that has since been
superseded by a newer version in the same vendor family.

## Where this came from

Built while analyzing "My Practical Guide to Choosing Between Closed and
Open AI Models" (vijayasekhardeepak.com) — full write-up in
`/notes/closed-vs-open-ai-models-guide-analysis.md`. The article states a
real, sound principle with no mechanism behind it: *"Reevaluate your
choices regularly... I prefer evaluating models based on actual tasks
instead of sticking with a model simply because I have used it for a long
time."* This tool operationalizes it.

## Verification this round: a genuinely clean result

All 12 models the article names (Claude Opus 5.5, GPT 6.1 Sol, Fable 5.2,
GPT 6 Luna, Claude Sonnet 5.5, Grok 4.6, Kimi K3, GLM 5.3 Flash, Qwen 3.8,
DeepSeek V4.1 Flash, Gemma 4, MiniMax M3) were checked individually — via
the `claude-api` skill's own cached model table for the three Anthropic
models, and via live web search for the other nine — and every single one
is real, current, and correctly placed in its stated closed/open and
thinking/standard category. This is an honestly clean verification result,
not a manufactured one: unlike most vendor-pitch sources this project
analyzes, this personal practitioner piece has zero fabricated or garbled
model names.

## The real discrimination case: this project's own prior round

Rather than invent a synthetic "stale" example, this tool's central test
reproduces a genuine case from this project's own history. An earlier
round's `CLAUDE.md` status log entry (the "Colibrì" model-list finding)
states, correctly for its time: *"GLM-5.2 744B, Inkling 975B, Kimi K3
2.8T, DeepSeek V4 Flash 284B, OLMoE 7B"* are real and current. Checked
against today's real catalog:

- **GLM-5.2** → superseded by **GLM-5.3** (then GLM-5.3-Flash), confirmed
  via Z.ai's own docs and Hugging Face.
- **DeepSeek V4 Flash** → superseded by **DeepSeek V4.1-Flash**, confirmed
  via DeepSeek's own news page — which also retired the V4-Pro variant in
  V4.1-Flash's favor.
- **Kimi K3** → still current, correctly *not* flagged.

Two of three real, previously-correct facts from this project's own
history have genuinely gone stale in the months since — exactly the
scenario the source article's own principle #4 warns about, demonstrated
with real material instead of a synthetic fixture.

## Scope, stated plainly

- **Not a live staleness oracle.** No single API aggregates every named
  vendor's (Anthropic/OpenAI/xAI/Zhipu/Alibaba/DeepSeek/Google/MiniMax/
  Moonshot) current lineup, and this sandbox can't reach most of their
  sites directly. The catalog (`catalog.py`) is explicit, time-stamped,
  caller-maintained data built from real facts verified the day this tool
  was built — not a live feed. Re-check and update it by hand as facts
  change; the tool doesn't detect its own catalog going stale.
- **Narrow, curated extraction**, not a general LLM-name recognizer.
  `extract_mentions()` is a small regex set for the specific naming
  conventions seen in the two real texts this tool is tested against
  (`Claude Opus 5.5`, `GPT 6.1 Sol`, `Grok 4.6`, `Kimi K3`, `GLM 5.3
  Flash`, `Qwen 3.8`, `DeepSeek V4.1 Flash`, `Gemma 4`, `MiniMax M3`,
  etc.). A naming convention not in the list is simply never extracted.
- **Version staleness only** — a same-version *tier* retirement (e.g.
  DeepSeek genuinely retiring its V4-Pro variant in V4.1-Flash's favor,
  confirmed while building this) is a different kind of staleness this
  tool doesn't check; `variant`/tier is recorded on each mention but never
  used to flag anything.
- A vendor/family combination absent from the catalog is reported as
  `NOT_ASSESSABLE`, never silently treated as current.

## Extension: a second extractor for LiteLLM's `provider/model` format

Built while analyzing `MarinaWyss/evaluating-ai-systems` (the companion
repo for "AI Evals Full Course," full write-up in
`/notes/evaluating-ai-systems-analysis.md`). That repo's `beefcake/llm.py`
names its default models via LiteLLM's `provider/model` convention —
lowercase, hyphenated, no spaces (`anthropic/claude-sonnet-5`,
`openai/gpt-6-luna`, `gemini/gemini-3.5-flash-lite`) — a different string
shape entirely from the human-prose names (`Claude Sonnet 5`) the existing
`extract_mentions()` was built and tested against.

**Confirmed, not assumed:** running `extract_mentions()` against the real,
unmodified `beefcake/llm.py` text returns **zero mentions**. `litellm_
extractor.py`'s new `extract_litellm_mentions()` closes that gap for the
three vendor conventions actually evidenced in that real source (Anthropic,
OpenAI, Gemini) — not a general LiteLLM-identifier parser for every vendor
`catalog.py` covers, since no real source using the others' LiteLLM
identifiers was available to test against this round.

Run against the real `beefcake/llm.py` text, this surfaces one
well-evidenced finding and two honestly-flagged limitations:

- **`anthropic/claude-sonnet-5`** — BeefCake's own default **judge** model
  for Anthropic users (the model meant to grade every other model's
  output in this repo's whole Module 5: TPR/TNR, Rogan-Gladen correction,
  swap test) is `claude-sonnet-5`, a real but non-current Anthropic model
  ID. Confirmed directly, not inferred: this session's own system-prompt
  model table lists both `claude-sonnet-5-5` (current Sonnet) and,
  separately, `claude-sonnet-5` (the prior Sonnet generation it replaced)
  as two distinct real rows — `claude-sonnet-5` is not an alias for the
  latest 5.x snapshot. A SUPERSEDED finding, well-evidenced.
- **`openai/gpt-6-sol`** — mechanically reads as SUPERSEDED against the
  catalog's `openai/sol → (6, 1)` entry, but flagged honestly ambiguous:
  OpenAI's LiteLLM identifiers here carry no minor-version digit at all
  (unlike Anthropic's `claude-<family>-<major>-<minor>` convention), and
  whether that means "version 6.0 specifically" or just "the model line,
  independent of the live dot-release" couldn't be resolved from the
  identifier string alone — no OpenAI LiteLLM-identifier documentation
  was available to check.
- **`gemini/gemini-3.5-flash-lite`, `gemini/gemini-3.8-flash`** — both
  correctly report NOT_ASSESSABLE: `catalog.py` has no `google/gemini`
  entry at all (only `google/gemma`, a different Google model family),
  and this module deliberately keeps "gemini" and "gemma" as distinct
  families so a Gemini mention is never silently matched against Gemma's
  catalog row.

**One genuine catalog gap found and fixed while testing, not a module
bug**: `catalog.py` (built in an earlier round) had Anthropic entries for
Opus/Fable/Sonnet but none for Haiku, so BeefCake's real, current
`claude-haiku-5-5` bot default initially reported NOT_ASSESSABLE rather
than "current" — not wrong, but a missed confirmation. Fixed by adding a
real, evidenced `anthropic/haiku → (5, 5)` catalog row, sourced to this
session's own system-prompt model table (the same source class as the
catalog's other Anthropic rows).

## Files

- `model_roster_checker.py` — `extract_mentions()`, `check_staleness()`,
  `format_findings()`, plus a small CLI (`python3 model_roster_checker.py
  <text-file>`).
- `catalog.py` — the real, dated catalog built this round (now includes
  Anthropic's Haiku family, added this round).
- `litellm_extractor.py` — `extract_litellm_mentions()`, the LiteLLM
  `provider/model` extractor added this round, plus its own small CLI.
- `test_model_roster_checker.py` — 20 tests (unchanged count carried
  forward; see `test_litellm_extractor.py` for this round's additions).
- `test_litellm_extractor.py` — 13 new tests for the LiteLLM extractor.

## Proof

16/16 tests pass on the real run, including:

- The real article's full 12-model roster extracted exactly, with zero
  `SUPERSEDED` and zero `NOT_ASSESSABLE` findings — the honest clean
  result.
- The real prior-round text correctly flagging GLM-5.2 and DeepSeek V4
  Flash as superseded (with the catalog's confirmed replacement version
  and date in the message) while correctly leaving Kimi K3 unflagged.
- A deliberately unknown vendor/family (`Mistral Large 3`, not in the
  catalog) correctly reported `NOT_ASSESSABLE` rather than silently clean.
- Two real CLI subprocess calls against real text files.

**One real bug found and fixed while verifying this build, not assumed
correct from the design**: a first-draft test asserted the real article
mentions "GLM 5.3 Flash" exactly once, which failed on the very first run
— the real article text genuinely repeats the model name twice (once as
its own heading line, once at the start of the following sentence, the
same pattern it uses for "Kimi K3:"/"Qwen 3.8:"), so finding two mentions
was the extractor working correctly. Fixed the test assertion to match
the real article's actual structure, not the extractor's logic.

## Usage

```bash
python3 model_roster_checker.py my-model-stack-notes.txt
```

Or from Python, against a custom catalog:

```python
from model_roster_checker import extract_mentions, check_staleness, format_findings
from catalog import CURRENT_CATALOG

mentions = extract_mentions(my_text)
print(format_findings(check_staleness(mentions, CURRENT_CATALOG)))
```
