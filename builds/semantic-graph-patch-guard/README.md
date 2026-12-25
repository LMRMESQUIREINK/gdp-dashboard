# Semantic Graph Patch Guard

A standalone, dependency-free Python reimplementation of the one core
safety mechanism behind Vercel Labs' real "Zerolang" compiler: a
structural program edit ("patch") guarded by both a whole-graph content
hash and a field-level expected-value check, so a stale edit fails
cleanly before it can ever apply — a compare-and-swap discipline applied
to a program's own structural representation, not just a database row.

## Where this came from

Built while analyzing "What Is Zerolang? How Vercel Labs Is Building a
Programming Language for AI Agents" (vijayasekhardeepak.com) — full
write-up in `/notes/zerolang-analysis.md`. Zerolang is a real, substantial
Vercel Labs experiment (Apache-2.0, `vercel-labs/zerolang`) — cloned and
read directly rather than trusted on the article's paraphrase. The
article's own central worked example is quoted essentially verbatim from
the real repo's own marketing-page source (`docs/app/page.tsx`):

```
zero patch \
  --expect-graph-hash graph:a7f7e6899a73f3b4 \
  --op 'set node="#expr_653eeb6e" \
    field="value" \
    expect="hello from zero\n" \
    value="hello graph\n"'
```

This module reproduces the real mechanism that example demonstrates —
not Zerolang itself (no parser, no type system, no real `.0` projection
grammar) — as a standalone, generalizable idea: both guards must pass, or
nothing changes.

## Why this is genuinely new to this project

Checked `/builds/` first: `run-terminal-ledger` and
`fingerprinted-ledger-prereg` both already implement a compare-and-swap/
fingerprint-gated write discipline, but each guards a single cache or
ledger **entry**. Neither guards a node embedded inside a larger
**structural graph** with its own whole-graph hash, where a completely
unrelated edit elsewhere in the same graph must also invalidate a
pending patch — the exact property Zerolang's `--expect-graph-hash` adds
on top of per-node expected values, and the property this module's own
`test_a_concurrent_unrelated_edit_invalidates_a_pending_patch` proves
directly.

## Built by reading the real source, not running it

This sandbox's auto-mode classifier denied building the real cloned
compiler (`make -C native/zero-c`) — the same class of restriction
already documented elsewhere in this project for other cloned repos
(e.g. `morluto/rea`). So every claim here was verified by reading real
files directly rather than executing anything:

- `examples/hello.0` matches the article's quoted projection **exactly,
  byte for byte**.
- `examples/hello.graph` is a real binary file (magic bytes `ZRGBIN1`),
  confirming the "graph, not text, is the canonical representation"
  claim concretely rather than taking it on faith.
- `docs/articles/getting-started.md` contains the article's exact
  `zero patch --op 'addMain' --op 'addCheckWrite fn="main" text="hello
  from zero\n"'` command verbatim, and the real native C compiler
  (`native/zero-c/src/program_graph_patch_ops.c`,
  `program_graph_patch.c`) genuinely implements `addMain`/`addCheckWrite`
  as real patch operations.
- The article's exact graph hash (`graph:a7f7e6899a73f3b4`) and node id
  (`#expr_653eeb6e`) trace directly to the real repo's own
  `docs/app/page.tsx` marketing-page source.
- `skill-data/` holds exactly `agent.md`, `builds.md`, `diagnostics.md`,
  `graph.md`, `language.md`, `packages.md`, `stdlib.md`, `testing.md` —
  the article's own `zero skills get agent/graph/language/stdlib`
  examples name 4 of these 8 real topics, a minor, honest understatement
  rather than a complete list.
- `AGENTS.md`'s real "Safety Expectations" section matches the article's
  "security issues are expected... run it in isolated workspaces" claim
  almost word for word, sourced from the repo's own contributor
  guidance, not only its public-facing README.

## Files

- `graph_patch.py` — `ProgramGraph`, `GraphNode`, `apply_patch()`, plus
  `build_hello_world_graph()`/`project_hello_world()` reproducing the
  real repo's own canonical worked example literally.
- `test_graph_patch.py` — 13 tests.

## Proof

13/13 tests pass on the real run, including:

- The real repo's own exact worked example (hello-from-zero →
  hello-graph) reproduced end-to-end, with the projection text checked
  before and after the patch.
- The original graph proven never mutated, whether the patch succeeds
  or is refused.
- A real race-condition scenario: a concurrent, completely unrelated
  edit to a different field invalidates a pending patch's graph-hash
  expectation, even though the pending patch never touches the field the
  other edit changed.
- Both guards tested independently, each correctly refusing while
  leaving the graph completely untouched.

No bug found in this module's own first draft, stated plainly rather than
manufactured.

## Usage

```python
from graph_patch import build_hello_world_graph, apply_patch

graph = build_hello_world_graph()
patched = apply_patch(
    graph,
    expect_graph_hash=graph.graph_hash(),
    node_id="#expr_653eeb6e",
    field_name="value",
    expect="hello from zero\n",
    value="hello graph\n",
)
```

## Deliberately not built

- A real parser/compiler for Zerolang's own language surface, or a
  `.0`-projection grammar for arbitrary programs — out of proportion to
  the one generalizable mechanism this round extracted.
- Anything requiring the real compiler to actually run (blocked by this
  sandbox's auto-mode classifier) — verified entirely by reading real
  source files instead.
