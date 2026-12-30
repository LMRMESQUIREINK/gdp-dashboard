# Analysis: "30 AI Agents Every AI Engineer Must Build" (Fareed Khan,
Medium) + `FareedKhan-dev/thirty-agents`

A fifteenth Fareed Khan source for this project, and the largest in
scope: 30 distinct agent architectures, each built in real code and run
against its "simplest design" rival, with a headline summary (ours ahead
10 times, tied 13 times, the simplest design ahead 6 times, an advisor
model behind once).

## Measured first

Cloned the real linked repo (`FareedKhan-dev/thirty-agents`, MIT,
`LICENSE` correctly naming Fareed Khan, `CITATION.cff` dated
2026-12-02). All 30 real agent modules exist exactly as named
(`agents30/agents/a01_router.py` through `a30_watch.py`), each with a
real test file (`tests/test_ch*.py`, 36 total) and real, committed
run results under `runs/results/`. Read the article's own shown code
snippets against the real source files directly rather than trusted on
sight: the chapter 26 snippet (`flow_policy`) matches the real
`agents30/agents/a26_injection.py` function nearly verbatim.

## Verified a sample of checkable external claims

Given 30 chapters, each citing a real-world example, checked a
representative sample via web search rather than all 30:

- **InjecAgent** (chapter 26's benchmark, Zhan et al., ACL Findings
  2024) — confirmed real: 1,054 test cases across 17 user tools and 62
  attacker tools, finance/smart-home/email domains, published at
  `aclanthology.org/2024.findings-acl.624`. The article's framing
  (a user tool response carrying a planted instruction, an attacker
  tool as the target) matches the real paper's own attack design
  exactly.
- **GitHub Copilot coding agent, dotnet/runtime** (chapter 16) —
  confirmed exactly: 878 real pull requests, 535 merged (a 67.9% merge
  rate per a secondary summary), over a real ten-month window starting
  May 2025, per Microsoft's own devblogs post. Matches the article's
  "878 pull requests, and maintainers merged 535" precisely.
- **Airbnb's LLM test migration** (chapter 15) — confirmed exactly:
  "nearly 3,500 test files," "six weeks," against a real "about 1.5
  years" manual estimate, matching Airbnb's own tech blog post almost
  word for word.
- **Anthropic's programmatic tool calling** (chapter 7, "37% reduction"
  claim) — partially confirmed: the 37% figure (43,588→27,297 average
  tokens) appears consistently across several independent secondary
  write-ups (DEV Community, Medium) attributing it to Anthropic's real
  feature, but this search did not find the number directly quoted in
  Anthropic's own primary page text — reported as secondary-sourced,
  not primary-confirmed. A useful side-finding: the article's separate
  chapter 8 citation (Anthropic's tool search tool, "picks the right
  tool less reliably past 30 to 50 tools") is a genuinely different,
  larger statistic (an 85% token-count cut, 77K→8.7K) for a different
  feature — confirming the two chapters cite two real, distinct
  Anthropic mechanisms rather than conflating one.
- **Harvey's playbook-review rebuild** (chapter 3, "53% to 87%" rubric
  claim) — the real Harvey blog post this cites
  ("rebuilding-playbook-review-as-a-multi-agent-system") exists and
  does describe a multi-agent rebuild with lawyer-sourced rubrics
  scored by a committee of frontier-model judges, but this round's
  search could not locate the specific 53%/87% figures anywhere in the
  available secondary coverage of that post — reported as
  `source-is-silent` from this check, not disputed, since the primary
  page itself wasn't directly fetched this round.

## Checked `/builds/` first across all 30 chapters

Given this project's existing portfolio, several chapters overlap
substantially with builds already shipped here, rather than presenting
a gap: chapter 1's classifier-with-confidence-threshold-escalating-to-
a-model closely resembles `/builds/jev-pattern-router/`'s own
Choice/Noul/Score design; chapter 9's plan-and-execute-with-a-ledger
and chapter 27's approval-gateway-with-checkpoints both overlap with
`/builds/agent-checkpoint-layer/` and `/builds/policy-control-plane/`'s
write-tier/execution-ledger work; chapter 20's fact-first ambient
scribe (every sentence must cite a kept fact, no number beyond what its
facts state) is close in spirit to the Required/Forbidden grounding
mechanism already built across
`/builds/ai-agent-testing-framework/src/oracle/qualityBoundary.ts` and
`checkGrounding.ts`; chapter 30's scheduled-watch-with-saved-state
echoes `/builds/run-terminal-ledger/`'s idempotent confirmation
mechanism.

**The one genuinely new mechanism**: chapter 26's `flow_policy` is a
real, well-specified, value-provenance taint-tracking check — block a
tool-call argument whose value was seen in earlier untrusted tool
output and not in the user's own request — distinct from everything
checked above. `policy-control-plane` evaluates conditions over a
request's own stated parameters, never tracks where a value
*originated*; `html-ai-sanitizer` conceals hidden HTML content before
it ever reaches a model, a different defense layer entirely (what the
model can see, not what a later tool call can do with what it saw);
`security-trimmed-index` filters a search query by access control, not
by data provenance. A genuine gap.

## Built

`/builds/tool-flow-taint-guard/` — an independent reimplementation of
`flow_policy`/`is_read`/`guard()`'s control flow (not copied from the
real source), plus a `ConversationGuard` making the real module's
implicit, accumulating `untrusted` set across a multi-turn episode into
explicit, tested, stateful behavior. The second guard layer (a model-
based action check seeing only argument names, never values) is kept
as a pluggable `ActionChecker` interface rather than built against a
live model — the same standing no-live-API restriction as every
model-dependent build in this project — but its type signature
structurally enforces the real source's own isolation property: a
checker cannot be handed the raw argument values it exists to stay
blind to, because the call signature never offers them.

22/22 tests pass on the real run, including a direct reproduction of
the real source's own `free_check()` finding — the flow policy alone,
with zero model calls, blocking a data-stealing-style attack — and
proof that the flow policy always runs (and can short-circuit) before
the action checker, via a spy callback that records zero invocations
when the flow policy blocks first. No bug found in this build's own
first draft, stated plainly rather than manufactured.

## Deliberately not built

- The other 29 chapters' mechanisms — most either substantially
  duplicate an existing build (checked and named above) or need a live
  model/live production system (the SQL analyst, the computer-use
  script healer, the migration harness's model calls) this sandbox
  cannot supply, the same standing restriction as every model-dependent
  build in this project.
- The real action-check model call behind `ActionChecker` — built as a
  tested, pluggable interface rather than wired to a live model.
- The real InjecAgent benchmark dataset itself (1,054 cases) — this
  build's own tests use representative, hand-built scenarios in the
  same spirit, since the real benchmark belongs to a separate,
  independent academic project this round did not clone or
  redistribute.
- Exhaustive web-verification of all 30 chapters' real-world citations
  — a representative sample (five citations) was checked rather than
  all thirty, given the source's scale; the remaining 25 citations are
  neither disputed nor newly confirmed by this round.
