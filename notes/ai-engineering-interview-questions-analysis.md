# Analysis: "Real-World AI Engineering Interview Questions (RAG, Agents, Evals & Scale)"

**Source:** Medium article by shravani14100
(medium.com/@shravani14100/real-world-ai-engineering-interview-questions-rag-agents-evals-scale-cce1f29d07f6)
**Kind:** a purely educational/conceptual piece — a simulated 13-round AI
engineering interview walkthrough. No code is shown, no repository is
linked, and no specific product, person, or company is named beyond
generic tool mentions (Chroma, Pinecone, Weaviate, Qdrant, Milvus,
pgvector, LangSmith, Langfuse, RAGAS, Unsloth, CLIP, HNSW, IVF).

## 0. Repeat-upload check

```
grep -il "shravani\|ai-engineering-interview\|rag, agents, evals" notes/*.md CLAUDE.md
```
Zero matches. This author/article has not been analyzed anywhere in this
project before — a genuinely new source.

## What the article covers

Thirteen rounds, each posed as an interviewer question with a worked
answer: RAG pipeline design → chunking strategies → embeddings/cosine
similarity → HNSW/IVF vector indexing → vector database selection →
hybrid search (dense + sparse + Reciprocal Rank Fusion) → latency
optimization → evaluation metrics (Recall@k, Precision@k, MRR, NDCG,
faithfulness, LLM-as-judge) → multimodal/CLIP image search → prompt vs.
RAG vs. fine-tuning decisions → LoRA/QLoRA fine-tuning and SFT vs. DPO →
agentic tool-calling loops → error handling (retries/backoff/circuit
breakers/idempotency) → tracing/observability, closing with a
consolidated checklist.

Unlike most sources this project analyzes, there is no code to run, no
repo to clone, and no company-specific claim to fact-check against a
primary source. The article is a synthesis of well-established,
widely-documented ML-engineering practice — closer in kind to this
project's earlier "AI System Design: A Practical Guide to Production
AI," "Agentic Harness Frameworks," and "Data Science Is Changing" rounds
than to the code-repo or vendor-pitch rounds that make up most of this
project's history.

## Checkable claims verified

Four of the article's most specific, checkable technical assertions were
verified via web search rather than taken on the article's word:

1. **CLIP's training scale ("~400 million image-caption pairs").**
   Confirmed real — OpenAI's own CLIP paper describes a web-scraped
   dataset (WebImageText, WIT) of 400 million (image, text) pairs,
   built from 500,000 search queries capped at 20,000 pairs each. The
   open, independently-built `LAION-400M` dataset was explicitly
   constructed as an attempt to reproduce this same scale and process.

2. **Normalized embedding vectors give identical rankings under
   cosine similarity, dot product, and Euclidean distance.** Confirmed
   exactly against the primary source — OpenAI's own Embeddings FAQ
   states this directly for `text-embedding-3` outputs: because they
   are unit-length, cosine similarity reduces to a plain dot product,
   and cosine similarity and Euclidean distance rank identically. Two
   real caveats the article's general framing doesn't necessarily
   need but are worth naming: the equivalence breaks the moment a
   vector is transformed (scaled, concatenated, truncated) without
   re-normalizing, and vectors from different models/dimensionalities
   (`text-embedding-3-small` at 1536 dims vs. `-large` at 3072) can
   never be compared directly regardless of normalization.

3. **Reciprocal Rank Fusion's formula and default `k=60`.** Confirmed —
   RRF sums `1/(k + rank)` across every ranked list a document appears
   in, with `k=60` the widely-used default traced to Cormack et al.
   (2009), who picked it from a pilot study and noted the optimum is
   flat across a wide range (`k ∈ [40, 80]` performs comparably in
   later benchmarks). One real precision nuance found: sources disagree
   on whether `rank` starts at 0 or 1 (giving the top result a score of
   `1/60` vs. `1/61`) — a genuine convention ambiguity in the
   literature itself, not an error in this article specifically, since
   the article's own exact wording of the formula wasn't independently
   checked against this nuance.

4. **DPO reaching results "comparable to classic RLHF without training
   a separate reward model."** Confirmed as the claim made by DPO's
   own original paper and widely repeated — DPO trains the policy
   directly on chosen/rejected pairs via a classification-style loss,
   using the policy's own log-probability ratio against a frozen
   reference model as an implicit reward, with no reward model, value
   network, or on-policy sampling needed. One real nuance: the
   "comparable" framing is the original paper's own claim, repeated
   secondhand by nearly every source found, not independently
   re-verified against primary benchmark numbers in this round — and
   at least one secondary source notes DPO's offline/fixed-preference-
   data approach can underperform along some dimensions relative to
   RLHF's ability to generate fresh on-policy samples during training.
   Stated as `source-is-silent` on the specific magnitude of "comparable,"
   not as an error.

No claim in this round came back contradicted. This is a clean
verification result — the article's technical content checks out
against well-documented, widely-corroborated ML-engineering practice,
consistent with a piece written to prepare someone for a real interview
rather than to sell a product or overstate a specific tool's
capability.

## Build decision

Checked `/builds/` first, as this project's standing discipline
requires, across every one of the article's 13 topics:

- RAG pipeline design, chunking, hybrid search, evaluation metrics →
  `/builds/rag-article-claims-checker/`, `/builds/kg-pipeline-toolkit/`,
  `/builds/content-provenance-check/` already cover adjacent RAG/claim-
  checking ground.
- Statistical rigor behind an accuracy/eval claim →
  `/builds/paired-bootstrap-ratchet/`.
- Agentic tool-calling loops, error handling (retries/backoff/circuit
  breakers), idempotency → `/builds/ai-system-design-toolkit/`'s
  `provider_breaker.py` (circuit-breaker/bounded-retry/backoff, built
  specifically from an earlier "AI System Design" round's own deferred
  circuit-breaker idea), `/builds/policy-control-plane/`'s
  `execution_ledger.py` (ambiguous-outcome/idempotent reconciliation),
  `/builds/run-terminal-ledger/` and
  `/builds/fingerprinted-ledger-prereg/` (idempotent singleton
  confirmation), `/builds/agent-checkpoint-layer/` (durable
  checkpoint/resume), `/builds/orchestration-decision-engine/`
  (retry-bounded Observe-Evaluate-Choose-Execute-Verify loop with a
  genuine infinite-loop refusal).
- Tracing/observability → `/builds/managed-session-log/` (a durable
  session event log plus harness-controlled context projection, built
  from a primary Anthropic engineering article on exactly this topic).
- Latency/scale economics → `/builds/ai-system-design-toolkit/`'s
  `capacity_planner.py`/`delivery_economics.py`/
  `context_compaction_economics.py`.

Every mechanism this article touches on is either (a) well-known,
widely-implemented industry practice with nothing narrow or novel
enough to extract (the HNSW/IVF indexing mechanics, the specific vector
database feature comparisons, the LoRA/QLoRA/SFT/DPO fine-tuning
landscape), or (b) already built and tested in this project's own
portfolio from an earlier, more specific round. No single topic in this
article is both genuinely new to this project and narrow/testable
enough on its own to warrant a dedicated build — the same call this
project has made for every prior "clean, accurate, well-known-material"
survey round (the Week 19/20/21/22/24/25/26/27/28 newsletter rounds, the
"AI Engineer vs FDE" round, the "5 Beginner AI Projects" round).

**No build this round.** This is a clean-verification, no-new-build
outcome — the right call when a source is accurate and informative but
has no narrow, generalizable, sandbox-testable gap underneath it that
this project doesn't already cover.

## Addendum 1: the full article text arrived

The full article was pasted (the round above worked from a detailed
description, not the raw text). Confirmed via grep that this traces to
the already-shipped round — same title, same author, same 13-round
structure — so this is a reconciliation, not a fresh analysis.

**A small, genuine oddity, not about the article's content**: the
sharing link accompanying this paste
(`levelup.gitconnected.com/building-a-new-kind-of-rag-system-with-no-
search-step-44c98908a609`) carries the URL slug of a *different* Fareed
Khan article — "Building a New Kind of RAG System With No Search Step,"
the exact piece this project analyzed from `FareedKhan-dev/memo-vs-rag`
earlier in this session — not this shravani14100 interview-prep piece.
Almost certainly a stale clipboard/share-link artifact on the sender's
side (Medium's `?sk=` parameter is a member-link signature, which
doesn't change the slug if a link gets reused), not an error in the
article itself; noted plainly rather than either ignored or treated as
a real finding about the piece's content.

One new specific claim in the full text, not covered by the earlier
round's description: **Unsloth**, cited for LoRA/QLoRA speedups,
"report[s] much faster training with far less memory than a standard
setup." Checked via web search rather than taken at face value — the
article's own phrasing is appropriately hedged: Unsloth's specific
headline figure ("2x faster, 70% less VRAM") is the vendor's own
self-reported benchmark, repeated widely by secondary guides but not
independently reproduced in every case, and at least one 2026 arXiv
preprint ("Chronicals") explicitly disputes Unsloth's benchmark
methodology, reporting a configuration bug where its highest claimed
throughput run showed no actual training occurring (loss unchanged).
The article itself never repeats the specific "2x/70%" numbers as
fact — it only says "much faster... far less memory," which is the
correct level of hedging for a self-reported, now-disputed vendor
benchmark. Credited: the article's own caution here holds up better
under checking than a more specific-sounding version would have.

Every other claim in the full text matches what the summary-level round
already verified (CLIP's ~400M pairs, the normalization/cosine/dot-
product equivalence, RRF's formula and `k=60`, DPO vs. RLHF) — nothing
in the fuller text changes those findings or surfaces a new,
independently checkable factual error. The build decision stands: no
build this round, same reasoning as before.
