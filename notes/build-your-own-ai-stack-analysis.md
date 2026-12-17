# Analysis: "Build Your Own AI Architecture From Scratch / Complete Open Source AI Stack"

Source: blog.vijayasekhardeepak.com, pasted in full. A conceptual
architecture guide naming six recommended "open-source" components
(Hugging Face, LangGraph, Qdrant, Mem0, Firecrawl, Braintrust) plus
three "additional tools worth knowing" (LlamaIndex, Ollama, Hermes
Agent). Same author/site as this project's many prior "Week N"
newsletter-survey rounds, the "AI Engineer vs FDE" round, "Zerolang,"
"You Don't Need Long Context," and others.

## What's checked, and against what

Hermes Agent (`NousResearch/hermes-agent`) is a repeat appearance from
this project's own earlier round, `/notes/five-beginner-ai-projects-
analysis.md` — already cloned and confirmed real there (a documented
eight-layer security model, a real `approvers`/`approvers_only` human-
in-the-loop system, a visible `/yolo` toggle). Not re-cloned this
round; the earlier confirmation stands.

The four other named self-hostable components were cloned fresh
(`firecrawl/firecrawl`, `mem0ai/mem0`, `qdrant/qdrant`,
`langchain-ai/langgraph`) and checked directly against their own
primary source rather than the article's paraphrase or secondary
blogs:

- **LangGraph's checkpointer/store persistence claim** ("Checkpointers
  preserve thread-level execution state, while stores can hold
  information across threads") matches LangGraph's own official docs
  precisely: a checkpointer is thread-scoped (`compile(checkpointer=
  ...)`, addressed by `thread_id`), a store holds cross-thread
  key-value data (`compile(store=...)`). Confirmed accurate.
- **Qdrant's hybrid search and metadata filtering claim** matches —
  dense/sparse vectors in one collection, RRF/DBSF fusion, filters
  applied during HNSW traversal. Qdrant's own `LICENSE` is a plain
  Apache 2.0 text with nothing else attached.
- **Mem0's "open-source implementation can be self-hosted" claim** is
  technically accurate but, checked against Mem0's own `README.md`,
  materially incomplete (see below).
- **Firecrawl's "open-source codebase... check the licensing and
  deployment requirements" hedge** is accurate as far as it goes, but
  checked against Firecrawl's own `SELF_HOST.md`, the hedge never names
  either of the two real things a self-hoster would actually need to
  know (see below).
- **Braintrust's own disclosure** ("a managed observability platform,
  not a fully self-hosted open-source replacement... evaluate its
  deployment and data-handling options") was checked against
  independent secondary sources (this sandbox's egress restrictions
  made a direct `braintrust.dev` docs fetch unreliable this round) —
  multiple independent comparison sites agree: the platform and its
  proprietary trace database ("Brainstore") are closed source; the
  SDKs and `autoevals` are open source; self-hosted/BYOC deployment,
  where offered at all, is Enterprise-plan-only. The article's own
  caveat holds up.

## The real finding: inconsistent disclosure across three structurally similar gaps

Mem0, Firecrawl, and Braintrust all have a real, documented open-core/
proprietary split. The article discloses this three different ways,
with no stated reason for the difference:

| Tool | Article's own text | Real limitation (primary source) | Disclosure level |
|---|---|---|---|
| Braintrust | "a managed observability platform, not a fully self-hosted open-source replacement... evaluate its deployment and data-handling options" | Platform + Brainstore proprietary; SDKs/autoevals open (secondary-corroborated) | **Explicit** — names the actual gap |
| Firecrawl | "also has an open-source codebase. However, check the licensing and deployment requirements of the specific components you use" | Fire-engine (the production scraping backend) excluded from self-hosting; self-hosted API ships `USE_DB_AUTHENTICATION=false` — unauthenticated by default | **Vague** — hedges without naming either real gap |
| Mem0 | "Mem0's open-source implementation can be self-hosted, giving developers control over their memory infrastructure" | Self-hosted server's "Advanced Features" are "Teasers" vs. Cloud Platform's "All included"; published benchmarks "reflect Mem0's managed platform, which includes proprietary optimizations not available in the open-source SDK" | **None** — no caveat at all |
| Qdrant (control) | "an open-source vector search engine... supports metadata filtering and hybrid search" | No split found anywhere in Qdrant's own README | *(no limitation exists — correctly gets no caveat)* |

Mem0's case is the sharpest: its own README is at least as explicit
about the split as Braintrust's self-description is (a real
Library/Self-Hosted-Server/Cloud-Platform comparison table, with
"Advanced Features" marked "Teasers" for self-hosted vs. "All
included" for the paid tier) — yet the article treats it as if no
caveat were warranted at all, the opposite treatment from Braintrust's
functionally equivalent gap.

A second, separate finding inside Firecrawl's own self-hosting docs: a
genuine security-relevant default the article never mentions under
either reading of its hedge. `SELF_HOST.md` states plainly, "The
default API is unauthenticated," paired with `USE_DB_AUTHENTICATION=
false` as the default config value — a self-hoster following only the
article's advice ("check the licensing and deployment requirements")
would have no reason to go looking for an authentication setting at
all, since the hedge reads as being about licensing, not security
defaults. Checked directly: Mem0's own self-hosted server has the
*opposite* default ("Self-hosted auth is on by default") — a real,
checkable contrast between two of the article's own recommended
self-hostable tools that the article itself never discusses.

## Credited

The article's own honesty about Braintrust (section 7 and again in
section 9: "Braintrust can remain an optional managed component") is
real and specific, not boilerplate — it's the one of the three gaps
the article actually names correctly. The "Don't introduce every
component on day one" incremental-build advice (sections 9-10) is
sound and matches this project's own Software Factory discipline. The
LangGraph checkpointer/store distinction and the Qdrant hybrid-search
claim are both precisely accurate, not just directionally right.

## Checked `/builds/` first

Nothing in this project's existing portfolio checks whether a pitch's
disclosure quality is *consistent* across several named components with
structurally similar real limitations — the closest fit,
`/builds/pitch-cost-disclosure-check/`, already generalizes "does a
pitch disclose a named integration's real cost/limitation," built from
an earlier, unrelated round (Blotato/`contentskills`). Extended that
build rather than creating a new one (see its own README for the full
write-up of `check_limitation_disclosure()` and
`check_disclosure_consistency()`, including the real bug this round's
first test run caught — a sentence-level check missed Firecrawl's real
hedge entirely because the article phrases it as a trailing sentence
that doesn't repeat the tool's name).

## Deliberately not built this round

- A live `braintrust.dev` fetch to replace the secondary-sourced
  Braintrust fixture with a primary one — this sandbox's egress
  restrictions made that unreliable this round; the secondary sources
  agree closely enough with each other and with the article's own
  disclosure that the finding doesn't depend on it.
- A rebuild of LangGraph/Qdrant/Mem0/Firecrawl's own mechanisms —
  nothing here needed reimplementing; the round's value is entirely in
  the disclosure-consistency finding, not a new algorithm.
- Re-checking LlamaIndex/Ollama (well-known, no specific claim to
  check beyond common knowledge) or Hermes Agent (already confirmed in
  an earlier round).
