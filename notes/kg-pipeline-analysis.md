# KG-Pipeline analysis

**Source**: a pasted Medium article, "Converting Unstructured Data into a
Knowledge Graph Using an End-to-End Pipeline" (Fareed Khan, Apr 17 2025) —
a thirteenth Fareed Khan source for this project, confirmed genuinely new
by title/content and by checking `/notes/`/`/builds/`/CLAUDE.md for the
repo link before touching anything. The article links a real repo,
`FareedKhan-dev/KG-Pipeline`, cloned fresh rather than trusted on the
article's own code samples (`git clone --depth 1`, commit `ccd365b`, dated
2025-04-14 per `git log`; the full history shows just 3 commits total —
initial commit, a file upload, a README update).

## Measure first

- `README.md`: 2,298 lines / 8,479 words / 78,875 chars. `code.ipynb`:
  3,006 lines / 118,728 chars, nbformat 4.5, 62 total cells, 29 code
  cells, 27 of them with a real `execution_count` and 26 with real
  captured outputs — a genuinely executed notebook, not a hand-typed
  transcript.
- No `LICENSE` file anywhere in the repo — a real, checked difference
  from several other Fareed Khan repos this project has analyzed
  (`train-deepseek-r1`, `Multi-Agent-AI-System`, `transportive-ai`), each
  of which carries a real MIT license naming him as copyright holder.

## The real finding: the article's prose claims a "full run" the real notebook never performed

The article's own pasted text, right after the chunking/extraction loop,
reads: *"Let's summarize the overall result after attempting all chunks
(based on the full notebook run)"* and *"after processing all chunks (in
a full run), we have a combined list of all the triples the LLM
found."* The code block it quotes immediately before and after that prose
prints:

```
Total valid triples extracted across all processed chunks: 45  # <--- Example total
...
Duplicate triples removed: 3  # <--- Example: some duplicates found
Final unique, normalized triple count: 42 # <--- Example final count
```

Those three numbers (45, 3, 42) are explicitly commented `# <---
Example...` **in the very same block** the surrounding prose calls "based
on the full notebook run." Checked directly against the real, committed
`code.ipynb` rather than taken on the prose's word: its own cell 34
comment says plainly, "This cell represents the core logic inside the
loop for ONE chunk... We show it step-by-step for the first chunk only
for clarity in this demo," and its real, committed output (cell 36/42/48)
is **18 triples, 0 duplicates removed, 18 final, a 19-node/18-edge
graph** — a single-chunk demo, never the three-chunk "full run" the
inflated numbers describe. Pulled the exact 18-triple JSON array straight
from the notebook's own committed cell 34 output to confirm this is real
data, not a guess, and independently reconstructed both the chunking
(150/150/84 real word counts) and the graph (19 nodes/18 edges, computed
from the 18 real triples: one subject, "marie curie," with 18 distinct
real objects) to cross-check the real committed numbers against each
other, not just against the prose.

This is not a case of the notebook lying about itself — its own code
comments are honest that it's a one-chunk demo. The gap is between the
notebook's honest internal comment and the surrounding **published
prose**, which twice frames the same block as reflecting "the full
notebook run" while quoting numbers the block's own comments flag as
illustrative examples rather than real output. The article's "Setting up
the stage" and "What Could We Do Next?" sections ("Error Handling,"
"Evaluation") don't name this gap, even though it's exactly the kind of
inconsistency those sections gesture at fixing.

## Checked, not just repeated

Web-searched the `api.studio.nebius.com/v1` base URL and
`deepseek-ai/DeepSeek-V3` model name the real notebook's own cell 10/8
output states it's configured against — both check out as a real,
documented Nebius AI Studio endpoint/model pairing at the time this
article was written (a third-party provider-docs page lists exactly this
base URL and names `deepseek-ai/DeepSeek-V3` as an available model).
Since then the service has rebranded to "Nebius Token Factory" at a
different endpoint, and newer DeepSeek versions (V3.2, V4-Flash) have
superseded V3 in its current catalog — a real, dated staleness note
(the article is from April 2025, ~20 months old now), not a claim the
article got anything wrong at the time it was written.

## Why build the pipeline mechanics, not the whole notebook

The real notebook's actual output depends on a live, OpenAI-compatible
LLM endpoint (Nebius AI Studio, or any equivalent) this sandbox has no
access to — the same standing restriction as every other model-dependent
build here. But chunking, the three-tier triple parse, normalization/
dedup, and DiGraph-equivalent graph construction are all fully specified
and fully testable with nothing but plain Python, and none of them is
specific to this one Marie Curie example — the same mechanism applies to
any SPO-triple-extraction pipeline over any text.

## Built

`/builds/kg-pipeline-toolkit/` — see that build's README for the full
mechanism and proof. 18/18 tests pass, including a direct cross-check
against the real committed notebook's 18 triples, 19 nodes, 18 edges. The
real addition beyond the source: `reconcile_summary()` — a pipeline-
summary reconciliation check that never trusts a self-reported count
against itself or against real underlying data, built directly from this
round's own finding and proven to flag the article's own 45/3/42
"Example" numbers against the real 18-triple list (and to pass cleanly on
the real, self-consistent 18/0/0/18 numbers — the honest discrimination
case). One real bug was found and fixed in this build's own first draft
(a first attempt reconstructed the Marie Curie fixture text from the
article's own truncated on-page display of it and got it wrong — 2
chunks instead of the real 3 — fixed by pulling the actual, complete text
straight from the notebook's own source cell).

## Deliberately not built

The `ipycytoscape` interactive rendering and the live LLM call itself
(needs a real OpenAI-compatible endpoint); entity linking/relationship
clustering and Neo4j persistence, both explicitly named by the article's
own "What Could We Do Next?" section as unbuilt future work, not a gap
this round's analysis found independently.
