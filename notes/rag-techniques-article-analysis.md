# "Testing 18 RAG Techniques to Find the Best" analysis

**Source**: a pasted Medium/gitconnected article, "Testing 18 RAG
Techniques to Find the Best" (Fareed Khan) — a fourteenth Fareed Khan
source for this project, confirmed genuinely new before touching
anything. Links a real repo, `FareedKhan-dev/all-rag-techniques`.

## Measure first — the linked repo itself is gone

`https://github.com/FareedKhan-dev/all-rag-techniques` returns a real
404 today (confirmed via a direct fetch, not assumed from a failed
clone alone). The original repo is gone — renamed, deleted, or made
private. Its real commit history survives in at least two forks, both
carrying the genuine `FareedKhan-dev <whereismymind557@gmail.com>`
authorship on their commits (confirmed via `git log`, not just file
contents): `hemmydev/all-rag-techniques` (stale, stops at commit
"Context Compression," 10 notebooks) and
`forkgitss/fareedkhan-dev-all-rag-techniques` (more complete, 21
notebooks, a real MIT license naming Fareed Khan directly, latest real
commit a PR merge dated Mar 24 2025). Cloned the more complete fork to
check the article against.

The real repo's own README update log: "(07-Mar-2025) Added 20 RAG
techniques," "(20-Mar-2025) Added a new notebook on RAG with
Reinforcement Learning" — 21 real numbered notebooks total. The
article's own title and conclusion both say "18... techniques," which
checks out as an accurate count of what the article's own Table of
Contents actually covers (4 through 21 in its TOC, 18 technique
sections) — but it silently never mentions two real techniques that
exist in the same numbered sequence, `3_chunk_size_selector.ipynb` and
`14_proposition_chunking.ipynb`, plus the later-added
`21_rag_with_rl.ipynb`. An understatement of the real repo's total
technique count, not an inflation of what was tested.

## Three real, mechanically-reproducible findings

1. **Two real `SyntaxError`s in the article's own "simplified" code.**
   The article's Knowledge Graph section condenses the real
   `build_knowledge_graph()` function (`17_graph_rag.ipynb`, cell 12 —
   read in full, not assumed) into two one-line rewrites:
   `graph.add_node(i, text=chunk["text"], concepts := extract_concepts(chunk["text"]), embedding=emb)`
   and
   `sim = np.dot(embeddings[i], embeddings[j]) / (np.linalg.norm(embeddings[i])  np.linalg.norm(embeddings[j]))`.
   Both were run through `ast.parse()` directly (not eyeballed): the
   first raises "positional argument follows keyword argument" (a bare
   walrus-operator expression used as a positional arg after a keyword
   arg), the second raises "invalid syntax. Perhaps you forgot a comma?"
   (a missing `*` between the two `np.linalg.norm(...)` calls). The
   real, committed notebook's own code has neither problem — it calls
   `extract_concepts()` on its own line first, then passes
   `concepts=concepts` as a proper keyword argument, and multiplies the
   two norms with a real `*`.

2. **The article's own central test query doesn't exist in the dataset
   it's sourced from.** The article names one query/answer pair as "our
   test query... that we will use throughout the document": "How does
   AI's reliance on massive data sets act as a double-edged sword?" The
   real, committed `data/val.json` has exactly 10 entries (confirmed by
   loading and counting, not sampling) — none of them this query, or
   close to it by word overlap. Real entry 0 is "What is 'Explainable
   AI' and why is it considered important?", and the real, committed
   evaluation output for notebook 1 (`1_simple_rag.ipynb`, cell 21)
   scores a real response to that real query 0.8 — not the 0.3 the
   article reports for Simple RAG against its own differently-claimed
   query/answer.

3. **A claimed embedding model that never appears in the real repo.**
   The article's "Test Query and LLMs" section states "For embeddings,
   we will be using the TaylorAI/gte-tiny model." A direct grep of every
   real notebook in the repo (`grep -c`, not a single spot check) finds
   zero occurrences of `TaylorAI`/`gte-tiny` anywhere, while
   `BAAI/bge-en-icl` appears 27 times across all 20 non-RL notebooks —
   the real default embedding model `create_embeddings()` uses
   everywhere, not the special case the article's own Multi-Modal
   section implies by naming it there as if distinct ("In this notebook
   we are using BAAI/bge-en-icl embedding model").

A fourth, smaller finding: the CRAG section's own code calls
`rag_with_compression(pdf_path, query, compression_type="selective")`
to "run CRAG" — the real `20_crag.ipynb` has its own real function,
`crag_process()`; `rag_with_compression` is the Contextual Compression
section's function from several sections earlier, called by mistake.

Checked, not assumed: `meta-llama/Llama-3.2-3B-Instruct` (the claimed
response/validation LLM) and `llava-hf/llava-1.5-7b-hf` (the claimed
Multi-Modal captioning model) both check out exactly — 77 real
occurrences of the Llama model name across the notebooks, and `llava`
appearing only in `15_multimodel_rag.ipynb`, matching the article's own
claim that it's specific to that one section.

## Why build a claims checker, not the RAG techniques themselves

This project has no shortage of adjacent RAG/retrieval-pipeline
material already (`kg-pipeline-toolkit` from the immediately preceding
round; `html-ai-sanitizer`; `interface-lift-toolkit`), and re-running 18
real techniques against a live LLM needs a real Nebius AI/OpenAI-
compatible endpoint this sandbox doesn't have — the same standing
restriction as every model-dependent build here. The genuinely new,
fully-testable, generalizable mechanism this round's findings point at
is checking an article's *specific claims* — a pasted code snippet, a
named test artifact, a named model — against the real source it's
nominally illustrating, without needing to execute that source's actual
pipeline at all.

## Built

`/builds/rag-article-claims-checker/` — see that build's README for the
full mechanism. 13/13 tests pass, including a direct discrimination pair
for each of the three checks (the article's own claim correctly fails,
the real repo's own equivalent correctly passes). No bug found in this
build's own first draft, stated plainly rather than manufactured.

## Deliberately not built

Re-running the real notebooks against a live LLM to verify the article's
reported evaluation scores (needs a live endpoint); a general claim-
extraction layer that reads an article's prose and auto-derives what to
check (every check here takes its claim as explicit caller input, same
discipline as every other caller-supplied-claim build in this project).
