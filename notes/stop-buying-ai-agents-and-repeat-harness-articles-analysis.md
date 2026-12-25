# Analysis: a three-article PDF bundle — "AI Agents (07): Agentic
Harness (Frameworks)" (fuller version), "Stop Buying AI Agents. Start
Building Harnesses.", and "The Harness Is the Product" (repeat)

## Source and measurement

A bare PDF upload, no accompanying instruction — per this project's
standing convention, that is itself the instruction to run the deep-
analysis-and-ship loop.

- File: `0120e422-r_AI_Agents_07__Agentic_Harness_Frameworks3________________mm.pdf`
- 51 pages, Letter size, PDF 1.7, Producer "PDFTron built-in office
  converter" — a print-to-PDF export, same producer/pattern as the
  "5 Boring B2B" bundle analyzed earlier the same day — CreationDate/
  ModDate `2026-12-04T20:01:47Z`.
- SHA-256: `57c21026d760e716ded2a0b91a7fc5ff8a92eccfbf0f096ccfa49dfa0700055e`
- `pdftotext -layout`: 1,907 lines, 14,248 words, 93,176 characters.

Reading past the first article's own closing section confirmed this is
**three concatenated Medium articles**, not one — the same multi-
article-bundle pattern hit repeatedly in this project (the OKF bundle,
the three Cloudera bundles, the same-day "5 Boring B2B"/open-source-
listicle bundle):

1. **"AI Agents (07): Agentic Harness (Frameworks)"** (the `0s & 1s —
   All About Software` Medium publication) — a **much fuller version**
   of an article this project already analyzed in
   `/notes/agentic-harness-frameworks-analysis.md`.
2. **"Stop Buying AI Agents. Start Building Harnesses."** (Andrii
   Tkachuk, `data-science-collective`) — **genuinely new** to this
   project, though by an author already covered three times before
   (Agent Plugins, MCP Apps, and "The Harness Is the Product" rounds).
3. **"The Harness Is the Product: How Agents Are Actually Built in
   2026"** (Andrii Tkachuk) — **byte-identical in substance** to the
   article already fully analyzed in
   `/notes/harness-is-the-product-analysis.md`, down to the same
   quoted sentences, the same Viktor/OpenAI dots/Meta Muse examples,
   the same two Jev citations (Parallel, Hindsight), and the same
   closing Unibrow plug.

## Articles 1 and 3: reconciled, not redone

Per this project's own "diff before redoing" rule: article 3's text was
checked line-for-line against what the existing note already quotes —
the market examples, the Jev section, the twelve numbered harness
pieces, and the closing "For Claude Code people" / Unibrow section all
match. Nothing new to correct or build from a third pass over the same
content.

Article 1's fuller text was checked the same way. Every specific finding
from the earlier (shorter) analysis is present verbatim in this fuller
version — the "Agentic AI = Generative AI (LLMs) + Tools + Auth"
equation, the "OpenAI's SDK tightly integrates with the Azure-ChatGPT
ecosystem" claim, the exact seven-step checkpoint/pause/resume list, and
the ROOTS acronym (RAG, Observability, Orchestration, Tools, Skills,
with Skills explicitly named as "skipped... to prevent redundancy"). The
extra material this fuller version actually adds — CrewAI's concrete
state/knowledge/memory backends (SQLite for state, ChromaDB for
knowledge, LanceDB for memory, OpenAI/Ollama for embedding), a worked
`NL2SQLTool` internal-tool example, the RAG pipeline's eight named
steps, and the LOMEO (Logging/Monitoring/Evaluation/Optimization)
observability acronym — is description of real, named, well-known
library defaults (CrewAI's own documented integrations), not a new
checkable claim or a correction to anything already written. No change
needed to `/builds/agent-checkpoint-layer/` or the existing note.

## Article 2: "Stop Buying AI Agents. Start Building Harnesses." — the
real new source this round

A company-scale companion to the already-analyzed "The Harness Is the
Product" and "The Local Harness Is Part of Your SDLC" (an earlier piece
in the same personal series, referenced but not itself uploaded). Its
core move: a company choosing an "enterprise harness" is really choosing
which of five boundaries to own — Interface, Coding engine, Model plane,
Execution plane, Governance/orchestration — and the article walks
through nine concrete setups from cheapest (a private plugin
marketplace) to most expensive (a hybrid multi-engine platform), each
with a stated trade-off and a "when I'd choose it" line.

### Claims checked directly rather than repeated

- **AWS Lambda's maximum timeout is "30 minutes at the time of
  writing."** Checked — and this is correct and precisely dated, not an
  error: AWS Lambda's on-demand Event Function timeout was doubled from
  15 to 30 minutes in a real, recent 2026 change (independently
  confirmed via an AWS Compute Blog post and an InfoQ article dated
  2026-11). The article's own "at the time of writing" hedge is exactly
  the right caveat for a limit that had just changed — credited as a
  precisely accurate, well-timed technical detail, the kind of claim
  this project usually finds wrong or stale, not right.
- **AgentCore Runtime's default maximum session lifetime is 8 hours.**
  Confirmed exactly against AWS's own current docs: `maxLifetime`
  defaults to 28,800 seconds (8 hours) for a microVM-based runtime, with
  a separate, longer ceiling (14 days) for capacity-provider-backed
  runtimes — the article's "8 hours" figure matches the microVM default
  precisely, which is the configuration its own cited AWS sample uses.
- **The AWS sample repo and blog post.** "Extend Claude Code to remote
  sessions on Amazon Bedrock AgentCore with security controls" is a
  real AWS Machine Learning Blog post, and its description (one
  AgentCore runtime session per task, Claude Code's only model provider
  is Bedrock, Claude Opus plans) matches the article's own summary.
  The article's more specific claim — Opus plans, **Sonnet implements**,
  Opus reviews with at most three attempts — is corroborated by an
  independent secondary write-up describing the same sample, though the
  exact repo name used in the article ("sample-remote-coding-agent")
  wasn't independently matched against GitHub search results, which
  surfaced a differently-named but closely related AWS sample repo for
  a companion blog post (live web-app preview, not remote task
  execution) — plausible as a second, differently-scoped sample from
  the same AWS team rather than a naming error, but not independently
  confirmed either way from this sandbox.
- **AgentCore Identity tokens expire after 8 hours.** Confirmed via an
  independent secondary source describing the same sample, consistent
  with the article's claim.
- **The Jev/Parallel/Hindsight claims, Viktor's Series A, OpenAI dots,
  Meta Muse, and the `andriitk/unibrow` Homebrew install** are the same
  claims already independently verified in the "Harness Is the Product"
  and "Agent Plugins" rounds, reused here by the same author across
  articles — consistent, not re-verified from scratch.

### The one real, buildable mechanism: cost-per-accepted-outcome

The article's §12 ("Measure delivery, not generation") states a formula
and two explicit rules directly, with a worked invented example (Setup
A: $120 total cost, 30 accepted PRs, $4.00/accepted-PR; Setup B: $200
total cost, 80 accepted PRs, $2.50/accepted-PR) making a real,
non-obvious point: the setup with the **higher total cost** is the
**cheaper one per accepted result**. Rule 1, stated directly: "If no PRs
are accepted, the metric is undefined. Don't let a zero in the numerator
hide that." Rule 2, stated directly: "establish the baseline before the
rollout, or you'll end up crediting the platform for a change in team
behavior that had nothing to do with it."

Checked `/builds/` first: `ai-system-design-toolkit/capacity_planner.py`
sizes AI infrastructure from workload assumptions (a different
question — "how much capacity do I need," not "was this rollout worth
it"). `gate-floor-checker` distinguishes an improvable failure from a
structural one, a different distinction. `paired-bootstrap-ratchet`
checks statistical significance of an *accuracy* claim, not an
*economics* claim. Nothing in this project computed a cost-per-accepted-
outcome metric with these two specific guards enforced as code rather
than left as reader advice.

**Extended `/builds/ai-system-design-toolkit/`** (the closest existing
build, same domain) with `delivery_economics.py`: `cost_per_accepted_outcome()`
sums all six of the article's own cost categories and raises
`NoAcceptedOutcomes` on a zero-accepted-outcomes run rather than
returning `$0`/`inf`/`NaN`; `compare_setups()` reproduces the article's
own Setup A/B example exactly, reporting the cheaper-total and
cheaper-per-outcome winners independently rather than collapsing them
into one verdict; `compare_to_baseline()` raises `NoBaselineRecorded`
rather than defaulting a missing baseline to zero, enforcing the
article's second rule as a precondition rather than a reminder.

13/13 new tests pass (42/42 across the whole toolkit, up from 29),
including the article's own Setup A/B numbers reproduced exactly, a
real improvement case and a real regression case against a supplied
baseline (not forced to read either way), and an exact-tie case
correctly read as "not improved." No bug found in this round's
extension, stated plainly rather than manufactured.

## Deliberately not built

- The nine-setup enterprise-architecture decision tree itself (plugin
  marketplace → model routing → direct Bedrock → gateway → self-hosted
  models → remote cloud harness → thin CLI → custom engine → hybrid
  platform) — this is an organizational decision framework, not an
  algorithm with testable behavior; its individual mechanisms (durable
  task state, idempotency keys, policy-as-manifest, credential
  isolation) already have real, tested builds elsewhere in this project
  (`/builds/run-terminal-ledger/`, `/builds/policy-control-plane/`,
  `/builds/agent-checkpoint-layer/`).
- Independent confirmation of the exact AWS sample repo name — a real,
  honest limitation stated above rather than guessed at either way.
