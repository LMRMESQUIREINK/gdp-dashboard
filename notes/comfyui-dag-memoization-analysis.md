# Analysis: `comfy-org/ComfyUI` (github.com/comfy-org/ComfyUI)

Source: a bare repo link, given with no accompanying instruction — per
this project's standing convention, the link itself is the instruction
to run the deep-analysis-and-ship loop.

## Measured first

Cloned fresh (`git clone --depth 1`, commit `459abce`, dated the same
day as this analysis — 2026-12-10). Real, substantial, GPL-3.0-licensed
repository: 1,388 tracked files in the shallow clone, with a real
commercial company behind it (Comfy Org — Desktop app, Developer
Platform, Cloud, Agent, MCP server, CLI, Enterprise, all named in the
repo's own README product table).

This is one of the most famous open-source generative-media tools (a
node-graph UI for Stable Diffusion/video/audio/3D workflows), not an
obscure or claim-heavy source, so the round's real work was reading one
concrete, fully-specified, independently verifiable mechanism inside it
in full, rather than auditing marketing claims in the README — the same
move this project took with `bytedance/deer-flow`'s terminal-outcome
protocol and `NVIDIA/auto-ontology`'s skill signatures.

## The mechanism read and verified

`comfy_execution/caching.py` (661 lines) and `execution.py`'s
`IsChangedCache` class, read directly rather than inferred from the
README's "Efficient local execution with... partial graph
re-execution" bullet. The real algorithm:

- A node's cache key is a **structural signature**, never a hash of its
  actual input data (which is mostly large tensors, far too expensive
  to hash per tick). `CacheKeySetInputSignature.get_node_signature()`
  builds a node's signature from its own `[class_type, is_changed_value]`
  plus the same signature, recursively, for every node it depends on
  through a linked input — so an upstream change invalidates every
  downstream cache key structurally, without the signature ever
  touching the data.
- `get_ordered_ancestry_internal()` does a DFS over linked inputs
  (sorted by input key for determinism), recording each newly-
  discovered ancestor's index in a `order_mapping` dict — and a linked
  input in `get_immediate_node_signature()` is recorded as
  `(key, ("ANCESTOR", ancestor_index, socket))`, referencing the
  ancestor by this **position**, never by its raw node id. Checked
  directly: this means two structurally identical workflows with
  completely different node-id numbering produce the identical
  signature — renaming/renumbering nodes in a saved workflow JSON never
  busts the cache.
- `IsChangedCache.get()` (execution.py): a node class can define
  `IS_CHANGED` or `fingerprint_inputs` to opt in to being treated as
  potentially volatile (a random-seed source, a node reading an
  external file). If that hook raises, the real code catches the
  exception and stores `node["is_changed"] = float("NaN")` instead of
  propagating it — and because `nan != nan`, that sentinel can never
  equal itself across two separate evaluations, so a crashing
  volatility check fails toward "always recompute," never toward a
  silently-wrong cache hit.
- `to_hashable()`: primitives pass through; a `Mapping` becomes a
  `frozenset` of sorted `(key, value)` pairs; a `Sequence` becomes a
  `frozenset` of `(index, value)` pairs; anything else becomes a fresh
  `Unhashable()` instance each time, whose `.value` is `float("NaN")` —
  the identical fail-safe property as the `IS_CHANGED`-exception path,
  now applied to constant inputs the algorithm doesn't know how to
  represent faithfully.

Also read, and correctly scoped out of this round's build (see below):
`BasicCache`'s subcache/hierarchical-cache system for nested dynamic
prompts (loops, subgraphs) — a real, separate concern layered on top of
the same signature algorithm, not a change to it.

## Checked `/builds/` before deciding whether to build

`manifest-drift-guard` (file-hash drift detection), `run-terminal-
ledger`/`fingerprinted-ledger-prereg` (idempotent singleton
confirmation), and `semantic-graph-patch-guard` (whole-graph-hash-gated
compare-and-swap, from an unrelated Zerolang round) are all adjacent —
each deals with hashes, graphs, or caching in some form — but none of
them implement ancestry-aware memoization over a dependency graph where
a node's own cache key depends recursively on every node it transitively
depends on. This is a genuinely new mechanism to this project's
portfolio: structurally-keyed memoization for a DAG of computation
nodes, closer to a build system's action cache (Bazel, Make) than
anything already built here.

## Built

`/builds/dag-memoization-cache/` — see that build's own README for the
full writeup. `signature.py` reimplements the real algorithm
independently (not copied, read and rebuilt from understanding the
format, same convention as `go-buildinfo-extractor`/`run-terminal-
ledger`): `to_hashable()`, `get_ordered_ancestry()`,
`immediate_node_signature()`/`node_signature()`. `cache.py`'s
`DagMemoCache` reimplements `BasicCache`'s flat memoization and its
preserve-keys-across-live-ticks eviction rule.

17/17 tests pass, including a direct proof of the central
ancestor-by-index property (two differently-numbered, structurally
identical graphs share a cache key), transitive invalidation through
structure rather than data, the diamond-shared-ancestor dedup rule, both
fail-safe-to-recompute properties (a crashing volatility hook, an
unhashable constant input) proven to actually force a miss rather than
merely described as doing so, and a real end-to-end memoization run
(an identical re-run produces zero re-executions; changing a root
forces exactly the root and everything downstream of it to re-run).
No bug found in this build's own first draft — every test passed on the
first real run, stated plainly rather than manufactured to match this
project's usual "found and fixed a real bug" pattern.

Deliberately not built: ComfyUI's multi-tier cache backends (LRU,
RAM-pressure eviction, the hierarchical subcache system for nested
dynamic prompts) — none of them change the signature algorithm itself,
and reimplementing them would mean building eviction *policy*, not the
genuinely new mechanism this round set out to extract; the actual node
execution/tensor pipeline, since this sandbox has no GPU workload to
run and the point of this build is the cache mechanism, not a diffusion
engine; and an audit of ComfyUI's own README product-table claims
(Desktop/Platform/Cloud/Agent/MCP/CLI/Enterprise), which are a real
company's real self-description of real, separately-documented products
rather than claims this round found any reason to doubt.
