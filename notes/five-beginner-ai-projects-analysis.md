# Analysis: "5 Beginner AI Projects Every Developer Should Build"

Source: a pasted article by the same author as several prior rounds in
this project (vijayasekhardeepak.com), this time on
`blog.vijayasekhardeepak.com` rather than the `read.vijayasekhardeepak.com`
domain seen in earlier rounds — a different subdomain of the same
newsletter, noted as an observation, not an error.
`https://blog.vijayasekhardeepak.com/5-beginner-ai-projects-every-developer-should-build-ee54968233b9`

Pasted with no accompanying instruction — per this project's standing
convention, the paste is the instruction to run the deep-analysis-and-
ship loop.

## What this is

A learning-roadmap article: five AI engineering projects in increasing
difficulty, each teaching a specific set of concepts on top of the
last — RAG document chatbot → local-model web research assistant →
memory-aware agent → tool-calling/MCP workflow agent → a full
production-style agent harness. No code is shown as runnable (one
illustrative `openai.chat.completions.create` snippet and one
illustrative pseudo-trace), and most of the content is project
descriptions, recommended tech stacks, and "what you'll learn" lists —
closer in kind to the earlier "AI System Design" and "Data Science Is
Changing" rounds than to a GitHub-repo or vendor-pitch round.

## Checked rather than taken on the article's word

**"Hermes Agent from Nous Research"** (named in project 5 as a real
open-source agent project worth studying) — cloned
`NousResearch/hermes-agent` directly rather than trusting the
description. Confirmed real and substantial: MIT-licensed (2025, Nous
Research), a real multi-platform agent (CLI/TUI, Telegram/Discord/
Slack/WhatsApp/Signal, a desktop app), six built-in sandboxed execution
backends (local/Docker/SSH/Modal/Daytona/Vercel Sandbox, plus a plugin
backend), subagent delegation, and compatibility with the
`agentskills.io` open skills standard (a domain this project has
previously confirmed is itself unreachable from this sandbox, same
restriction class as arxiv.org/Hugging Face/dozens of others — noted
again here, not newly discovered).

More specifically, read `apps/docs/content/en/user-guide/security.md`
directly: Hermes Agent documents a real, eight-layer security model
(user authorization, dangerous-command human-in-the-loop approval,
file-write safety, container isolation, MCP credential filtering, and
three more), with a configurable `approvers`/`approvers_only` policy,
a three-option approval dialog (Approve Once / Always Approve /
Cancel), and an explicit `/yolo` mode that disables approval
per-session with a visible on/off banner. This closely and concretely
matches the exact thing the article's own project-5 challenge asks the
reader to build from scratch: "Introduce a permission system that
distinguishes between read-only tools and operations that modify
external data. Require explicit approval for the latter." Credited
directly — the article doesn't just name-drop a real project, the real
project's own documented architecture is a genuinely close match for
what the article asks the reader to build toward.

Other named tools (MCP, LangGraph, Mem0, LlamaIndex, Firecrawl, Chroma,
Qdrant, Ollama, Docker, Langfuse, Braintrust, Promptfoo) are all real,
well-known, mature tools correctly described at the level the article
operates at — not independently re-verified one by one, consistent
with this project's practice of spending verification effort on the
claims that are specific and checkable rather than re-deriving public
knowledge about famous tools with nothing at stake in getting slightly
wrong.

## No factual errors found

Every specific, named claim checked came back accurate. This is a
clean, well-sequenced, pedagogically sound piece — credited as such
rather than padded with manufactured findings.

## Build decision

Checked `/builds/` first, against each project's own stated "challenge"
extension, since those are the article's most concrete, buildable
ideas:

- Project 3's "memory management screen (view, edit, delete
  memories)" — `/builds/agent-memory-layer/` already has the real
  lifecycle state machine and a `SQLiteMemoryStore`; the article's
  challenge is a CRUD UI surface on top of that, not a new algorithm.
- Project 4's "add retry handling and prevent duplicate task creation
  when an API request fails or times out" — this exact generalizable
  problem (an ambiguous external-write outcome that a naive retry could
  double-execute) already has FOUR real, tested implementations in this
  project: `provider_breaker.py`'s circuit breaker/backoff,
  `run-terminal-ledger`'s idempotent singleton confirmation,
  `fingerprinted-ledger-prereg`'s hash-locked ledger, and
  `policy-control-plane/execution_ledger.py`'s `AmbiguousOutcome`/
  `reconcile()`. A fifth implementation of the same mechanism would add
  nothing.
- Project 5's "permission system... require explicit approval" — this
  is exactly `/builds/policy-control-plane/`'s whole domain (policy
  evaluation, payload-hash-bound approval, write tiers, execution
  ledger), already built and tested against this project's own
  real tooling.
- A "beginner-AI-project maturity scorecard" (the shape this project
  has built twice before, `agent-readiness-scorecard` and
  `ds-2027-skills-scorecard`) would be a third near-duplicate of that
  pattern for a curriculum this specific article doesn't add a
  genuinely new axis to score.

**No build this round** — every concrete mechanism the article points
at already has a real, tested implementation somewhere in this
project, and nothing in the article itself is narrow and sandbox-
testable in a way those existing builds don't already cover. Same call
as the "AI Engineer vs AI Forward Deployed Engineer" round and the many
Week N newsletter-survey rounds: a clean, accurate source with nothing
new underneath it isn't itself a reason to build something.
