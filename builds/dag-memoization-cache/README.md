# dag-memoization-cache

A standalone, dependency-free Python reimplementation of
[comfy-org/ComfyUI](https://github.com/comfy-org/ComfyUI)'s real
node-execution caching algorithm, analyzed in
`/notes/comfyui-dag-memoization-analysis.md`. ComfyUI's own real source
(`comfy_execution/caching.py`, `execution.py`) was read directly, not
guessed from the README's own feature bullets.

## The real mechanism, and why it's worth extracting

ComfyUI is a node-graph UI for generative-media workflows (Stable
Diffusion, video, audio, 3D). Re-running a workflow after tweaking one
node shouldn't re-run every node upstream of it that didn't actually
change — but the data flowing between nodes is mostly large tensors,
which are far too expensive to hash directly on every tick just to
decide whether to recompute them.

ComfyUI's real answer: never hash the data. Build each node's cache key
from a **structural signature** instead — its own class type, plus the
same signature, recursively, for every node it transitively depends on
through linked inputs. An upstream change busts every downstream node's
key without ever touching the data, because the signature is built from
node *shape*, not node *output*.

Three details make this robust rather than merely clever, all read
directly from the real source and reproduced here as tested behavior,
not assumed from the design:

1. **A linked input is recorded by the ancestor's position in its own
   discovery-ordered ancestry list, not by the ancestor's raw id.**
   Renumbering or renaming nodes in a workflow — moving them around,
   reloading from a differently-serialized JSON file — never busts the
   cache, because the signature never references an id directly.
2. **A node can opt in to being treated as potentially volatile** (the
   real `IS_CHANGED`/`fingerprint_inputs` hook — think a random-seed
   source, or a node that reads a file that might have changed with no
   input change at all) by returning a value that gets folded into its
   own signature. If that hook raises, the real code stores
   `float("nan")` instead of crashing — and because `nan != nan`, that
   sentinel can never match itself across two evaluations, so a
   crashing volatility check fails toward "always recompute," never
   toward "silently cache something wrong."
3. **A constant input of a type the signature algorithm doesn't know how
   to represent faithfully** (not a primitive, dict, or list/tuple)
   becomes a fresh, unique sentinel object each time it's converted —
   with no custom equality, so two such sentinels are never `==` to each
   other. The same fail-safe-to-recompute discipline as point 2, applied
   to inputs instead of volatility checks.

## What this reimplements, and what it deliberately doesn't

Reimplemented, independently, from reading the real algorithm (not
copied): `to_hashable()`, `get_ordered_ancestry()`,
`immediate_node_signature()`/`node_signature()` (`signature.py`), and a
flat memoization cache with the real `BasicCache`'s preserve-keys-across-
live-ticks eviction rule (`cache.py`'s `DagMemoCache`).

Deliberately **not** reimplemented, each for a stated reason:

- ComfyUI's real multi-tier cache backends (`HierarchicalCache` for
  nested/looped dynamic prompts, `LRUCache`, `RAMPressureCache`) — none
  of them change the signature algorithm itself; they're eviction
  *policy* on top of the same keys this build already computes
  correctly.
- The actual node execution/tensor-processing pipeline — this sandbox
  has no GPU workload to run, and the point of this build is the cache
  mechanism, not a diffusion engine.
- ComfyUI's broader product surface (Desktop app, Cloud, Agent, MCP
  server, CLI, Enterprise) — all real per the repo's own README
  (`comfy.org`'s product table), but none of it is this specific
  caching mechanism.

## Proven

17/17 tests pass (`test_dag_memoization_cache.py`), including:

- Two structurally identical graphs with completely different node-id
  numbering produce the exact same cache key — the central, real
  property the ancestor-by-index design exists for.
- Changing a constant value on a root node busts the cache key of every
  node downstream of it, even though those downstream nodes' own direct
  inputs never literally changed — direct proof of transitive
  invalidation through structure, not data.
- An unrelated sibling branch changing has **zero** effect on an
  untouched branch's key (the discrimination half of the above).
- A shared ancestor reached by two different paths (a diamond-shaped
  graph) is listed exactly once in the ancestry, at its first-discovered
  position, never duplicated.
- A volatility hook's return value really does change the signature,
  really is memoized once per tick (not re-called every time it's
  asked), and — the fail-safe property, proven directly rather than
  just described — a hook that raises produces two independently-
  computed signatures that are **never** equal to each other, even
  though it's the exact same crashing function both times.
- An opaque, structurally-unhashable constant input forces a cache
  miss on a second, otherwise-identical evaluation; a genuinely
  hashable set of inputs (numbers, nested dicts, lists) does **not**
  force a miss — proving the fail-safe behavior is scoped to actually
  unrepresentable types, not applied indiscriminately.
- A node that opts in to including its own id in its signature (the
  real `NOT_IDEMPOTENT`/`UNIQUE_ID`-hidden-input escape hatch) does
  **not** share a cache key with a structurally-identical sibling node,
  while a non-opted-in identical sibling correctly does.
- An end-to-end memoization run: an identical re-run of a 3-node linear
  graph produces zero re-executions; changing the root's own constant
  forces exactly the root and everything downstream of it to
  re-execute; `clean_unused()` evicts entries from a tick that has
  ended, but correctly preserves entries still referenced by another
  tick that's still live.

No bug found in this build's own first draft — every test passed on the
first real run, stated plainly rather than manufactured to match this
project's usual pattern.

## Next moves

1. **Same-day** — wire `DagMemoCache` into one of this project's own
   existing DAG-shaped builds as a real demonstration, the same move
   `okf-navigator` got wired into `trading-jarvis`/`interface-lift-
   toolkit`: `okf-navigator`'s own module-dependency graph is a natural
   fit (its `impact_report()` calls are already pure functions of a
   fixed import graph — exactly the shape this cache memoizes).
2. **Within a week** — a real `HierarchicalCache`-style subcache layer
   for nested/looped sub-graphs (the one deliberately-cut piece most
   likely to matter for a real workflow-engine use, not just ComfyUI's
   own), scoped to the same signature algorithm already proven here.
3. **2-3 weeks** — an LRU/size-bounded eviction policy on top of
   `DagMemoCache` (ComfyUI's own real `RAMPressureCache` for large
   intermediate tensors), with a real synthetic workload proving
   eviction order rather than just unit-testing the policy in
   isolation.
