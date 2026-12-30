# rag-article-claims-checker

A standalone, dependency-free Python toolkit for checking a technical
article's own specific claims against the real, linked source it
describes — built from a pasted Fareed Khan article, "Testing 18 RAG
Techniques to Find the Best," and its real linked repo,
**`FareedKhan-dev/all-rag-techniques`**. Full write-up in
`/notes/rag-techniques-article-analysis.md`.

## Three real findings, three real checks

The article's own GitHub link to `FareedKhan-dev/all-rag-techniques` is a
real 404 today — the original repo is gone, but its real commit history
survives in at least two forks (`hemmydev/all-rag-techniques`,
`forkgitss/fareedkhan-dev-all-rag-techniques`), both carrying the real
`FareedKhan-dev <whereismymind557@gmail.com>` authorship on their
commits. Cloned the more complete fork (21 notebooks, a real MIT license
naming Fareed Khan) to check the article against, rather than trust its
own paraphrase of itself.

1. **`syntax_check.py`** — `check_snippet_syntax()`. The article's own
   "Knowledge Graph" section condenses the real repo's
   `build_knowledge_graph()` loop (`17_graph_rag.ipynb`, cell 12) into two
   one-line rewrites. Both are real, reproducible `SyntaxError`s: a
   positional walrus-operator expression following a keyword argument in
   a function call, and a missing `*` between two `np.linalg.norm(...)`
   calls — confirmed directly with `ast.parse()`, not eyeballed. The real,
   committed notebook's own code has neither problem.
2. **`dataset_match.py`** — `check_claimed_query_in_dataset()`. The
   article names one specific query ("How does AI's reliance on massive
   data sets act as a double-edged sword?") as "our test query... that we
   will use throughout the document," sourced from the real repo's own
   `data/val.json`. The real, committed `val.json` has exactly 10
   entries, and none of them is this query, or close to it (highest
   word-overlap ratio against any real entry: under 0.3).
3. **`model_claim_check.py`** — `check_claimed_model_usage()`. The
   article's "Test Query and LLMs" section states "For embeddings, we
   will be using the `TaylorAI/gte-tiny` model" — a direct grep of every
   real notebook in the repo finds zero occurrences of that name
   anywhere, while `BAAI/bge-en-icl` (which the article only mentions
   later, framed as specific to the one Multi-Modal section) appears 27
   times across all 20 non-RL notebooks — the real default embedding
   model throughout, not a special case.

A fourth finding, not operationalized as a separate check (a one-off
naming slip, not a generalizable pattern): the article's CRAG section
calls `rag_with_compression(pdf_path, query, compression_type="selective")`
to "run CRAG" — the real `20_crag.ipynb` has its own real function,
`crag_process()`; `rag_with_compression` is the Contextual Compression
section's function, reused by mistake.

## Proven, not assumed

13/13 tests pass, including:

- Both real article code lines reproducing a genuine `SyntaxError`, and
  the real notebook's own equivalent lines parsing cleanly — a direct
  discrimination pair, not just "the article's version fails."
- The real, unmodified 10-entry `val.json` question list as a committed
  fixture: the article's claimed query correctly reports no match and a
  weak best-fuzzy-match, while one of the dataset's own real entries
  correctly matches itself exactly (and survives case/whitespace noise).
- A real line from `1_simple_rag.ipynb` as a committed fixture:
  `TaylorAI/gte-tiny` correctly reports zero occurrences and names
  `BAAI/bge-en-icl` as the dominant alternative, while `BAAI/bge-en-icl`
  itself correctly reports as supported, not flagged.

No bug found in this build's own first draft, stated plainly rather than
manufactured.

## Deliberately not built

- A general claim-extraction layer that reads an article's prose and
  auto-derives what to check (every check here takes its claim as
  explicit caller input — the same "the caller supplies what it already
  knows" discipline this project applies throughout).
- Re-running any of the real notebooks against a live LLM endpoint to
  verify the article's reported evaluation scores (Simple RAG 0.3,
  Adaptive RAG 0.86, etc.) — needs a live Nebius AI / OpenAI-compatible
  endpoint, the same standing restriction as every model-dependent build
  here.
