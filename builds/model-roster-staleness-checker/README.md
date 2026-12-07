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

## Files

- `model_roster_checker.py` — `extract_mentions()`, `check_staleness()`,
  `format_findings()`, plus a small CLI (`python3 model_roster_checker.py
  <text-file>`).
- `catalog.py` — the real, dated catalog built this round.
- `test_model_roster_checker.py` — 16 tests.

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
