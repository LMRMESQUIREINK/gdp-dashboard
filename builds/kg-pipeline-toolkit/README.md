# kg-pipeline-toolkit

A standalone, dependency-free Python reimplementation of the real pipeline
mechanics in **`FareedKhan-dev/KG-Pipeline`**
(github.com/FareedKhan-dev/KG-Pipeline) — a thirteenth Fareed Khan source
for this project — plus a real addition this round's own finding points
directly at. Full write-up in `/notes/kg-pipeline-analysis.md`.

## What's real, and what's reimplemented

The real repo's `code.ipynb` builds a knowledge graph from plain text:
word-based chunking with overlap → an LLM call per chunk asking for
Subject-Predicate-Object triples as strict JSON → a three-tier parse
(direct JSON, dict-wrapped JSON, regex-extracted array) → normalize +
de-duplicate → build a `networkx.DiGraph` → render it with `ipycytoscape`.

This build keeps the first five stages — chunking, triple parsing,
normalization/dedup, and graph construction — faithfully reimplemented
over plain Python (no `networkx`, no live LLM) instead of ported, read
directly from the real, executed notebook and rebuilt independently:

- `chunking.py` — the real word-count sliding-window-with-overlap
  algorithm, including its own safety valve against a step that makes no
  progress.
- `triple_extraction.py` — the real three-tier parse strategy (direct
  JSON array → dict-with-list-value fallback → regex `[...]` extraction),
  dropping anything that fails all three rather than raising.
- `normalize.py` — lowercase/strip every field, collapse internal
  whitespace in the predicate, drop empty fields, de-duplicate on the
  exact tuple.
- `graph_build.py` — a dependency-free `DiGraph` equivalent, faithfully
  reproducing the real one's "overwrite, not duplicate" edge semantics the
  real notebook's own code comment calls out explicitly.

The interactive `ipycytoscape` rendering and the live LLM call itself are
both out of scope — the same standing restriction as every model-dependent
build in this project.

## The real finding this build exists to operationalize

The article's own "Summary of Extraction" code block prints numbers (45
total triples, 3 duplicates removed, 42 final) that are explicitly
commented `# <--- Example total` / `# <--- Example: some duplicates
found` / `# <--- Example final count` **in the exact same block** whose
surrounding prose calls them "based on the full notebook run" and "after
processing all chunks (in a full run)." Checked directly against the real
notebook rather than taken on the prose's word: `code.ipynb`'s own cell 34
comment admits plainly that it "represents the core logic inside the loop
for ONE chunk... We show it step-by-step for the first chunk only for
clarity in this demo," and its real, committed output is **18 triples, 0
duplicates removed, 18 final, a 19-node/18-edge graph** — a single-chunk
demo run, never the three-chunk "full run" the prose around the inflated
numbers describes. The notebook is honest about this in its own code
comments; the surrounding published prose isn't.

`reconcile.py` closes the gap: `reconcile_summary()` never trusts a
self-reported pipeline summary's own arithmetic, or its claim about an
external triple list/graph — it recomputes both from whatever real data
it's handed, and reports every mismatch by name.

## Proven, not assumed

18/18 tests pass, including:

- The real 324-word Marie Curie text (copied from the notebook's own
  input cell, not reconstructed from the article's truncated on-page
  display of it) chunking into the real reported 150/150/84-word split.
- The real chunk-1 LLM response (the actual committed JSON array) parsing
  into the real 18 triples, matching the notebook's own output exactly.
- Those real 18 triples normalizing to exactly 18 with 0 empty/0
  duplicates removed, and building the real reported 19-node/18-edge
  graph — a direct cross-check against the real committed notebook data,
  not a synthetic fixture.
- `test_flags_the_real_article_discrepancy` — the central proof: feeding
  the article's own "Example" summary (45/3/42) alongside the real
  18-triple list correctly reports both mismatches by name.
- `test_passes_on_the_real_self_consistent_numbers` — the honest
  discrimination case: the real 18/0/0/18 numbers against the real data
  reconcile cleanly, proving the checker doesn't just always fail.
- A planted near-duplicate under different casing/whitespace correctly
  collapsing to the existing entry, and the real DiGraph-overwrite
  semantics on a repeated (subject, object) pair.

**One real bug found in this build's own first draft, not the source**:
the first version of the Marie Curie text fixture was reconstructed from
the article's own truncated on-page display of it (which cuts the middle
out with "[... rest of the text prints here ...]"), guessing at the
missing middle — caught immediately when the real chunking test failed
(2 chunks instead of the real 3), fixed by pulling the actual, complete
324-word text directly from the notebook's own source cell instead of
reconstructing it.

## Measured, not claimed

- No `LICENSE` file anywhere in the repo (checked directly) — unlike
  several other Fareed Khan repos this project has analyzed
  (`train-deepseek-r1`, `Multi-Agent-AI-System`, `transportive-ai`), which
  carry a real MIT license naming him as copyright holder.
- `api.studio.nebius.com/v1` and `deepseek-ai/DeepSeek-V3` were both real,
  documented Nebius AI Studio endpoint/model pairings at the time this
  article was written (confirmed via web search against a third-party
  provider-docs page listing exactly this base URL and model). The
  service has since rebranded to "Nebius Token Factory" at a different
  endpoint, and newer DeepSeek versions have superseded V3 — a real,
  dated staleness note, not a claim the article got anything wrong.

## Deliberately not built

- The `ipycytoscape` interactive rendering and the live LLM call itself —
  needs a real OpenAI-compatible endpoint, the same standing restriction
  as every model-dependent build here.
- Entity linking / relationship clustering, which the article's own "What
  Could We Do Next?" section names as unbuilt future work, not something
  this round's analysis found as a gap to fill.
- Persisting the graph to Neo4j — also named by the article itself as a
  "next step," not attempted here.
