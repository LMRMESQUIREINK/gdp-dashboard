# Analysis: `deepseek-ai/deepseek-harness`

A bare GitHub link, no accompanying text -- per this project's standing
convention, that is itself the instruction to run the deep-analysis-
and-ship loop.

## Source and measurement

Cloned fresh (`git clone --depth 1`), not summarized from the README
alone.

- Repo: `deepseek-ai/deepseek-harness`, 25,267 files (not counting
  `.git/`), 7,770 TypeScript files, 86 Python files.
- Latest commit: `da0d9842`, "Merge pull request #9900 from
  deepseek-harness/worktree-release-dsh-0.2.3-alpha.4", dated
  **the same day as this analysis** (2026-12-05) -- an actively,
  continuously shipping project, not a dormant upload.
- `package.json`: `@deepseek-ai/dsh-root`, version `0.2.3-alpha.4`.
- License: real MIT, `Copyright (c) 2026 DeepSeek`.
- `SAFETY.md` states its own experimental status plainly: "has not
  undergone a security audit and must not be treated as secure or
  production-ready," names exactly what it can touch (network,
  processes, credentials, files) and what sandboxing can and can't
  guarantee -- a direct, unhedged safety disclosure, credited as such.

**Confirmed distinct from this project's earlier DeepSeek-related
round**, not assumed either way: `/notes/dsh-superagent-analysis.md`
and `/builds/dsh-thread-mandate/` cover `deepseek-ai/
dsh-superagent-prototype`, a *different* repo whose own domain model
(Thread/Ticket/Mandate/Subscription, Main Session/Executor Session)
was checked directly against this repo's docs and `packages/` tree via
`grep` -- zero hits for any of that terminology anywhere here. The
shared `dsh` string is coincidental: there it was the prototype's own
internal naming; here it's simply this harness's CLI binary name
(`dsh` = **D**eep**S**eek **H**arness).

## What this actually is

DeepSeek AI's own open-source coding-agent harness -- a direct peer to
Claude Code itself, not a wrapper around it: a Web UI, a desktop app,
an SSH-launchable mode, a Python SDK, a JSON-RPC SDK, subagent
delegation (including backends for ACP, Codex, and **Claude Code**
itself as one of several providers it can delegate to), MCP tool
support, sandboxed process confinement, durable sessions, and a
~60-package monorepo (`packages/core`, `packages/llm`,
`packages/shell`, `packages/sandbox`, `packages/subagent`,
`packages/mcp`, and dozens more) under an "everything-is-a-plugin"
architecture built on a separate open-source meta-framework, Cordis.

The `AGENTS.md` (symlinked as `CLAUDE.md` at the repo root and under
every `packages/*` directory) is one of the most carefully, precisely
written engineering-conventions documents this project has read from
any source -- rules like "Model-visible iff logged: anything that
reaches a model request must be reconstructable from the session log;
a new model-visible input requires a session event," a `HarnessError`
convention for coded/expected failures, an explicit ban on bare
`as unknown` casts, and "an empty `catch` names the error and why; keep
its `try` to one statement" (enforced by a real
`scripts/verify-empty-catch.ts` checker named directly, not just
described).

## Claims checked directly rather than repeated

- **"Built on... Cordis, whose design is described in _A Programming
  Paradigm for Spatiotemporal Composability_"** -- confirmed real via
  web search: arXiv:2608.25512, cs.PL, authors Shi/Zhang/Cui, a real
  preprint describing exactly the mechanism the README implies
  (temporal composability = cleanly reverting a component's effects on
  removal; spatial composability = declaring/reactively managing
  inter-component dependencies; unified under revertible effects +
  reactive coeffects in one "context paradigm"). `arxiv.org` itself is
  blocked from this sandbox (the same standing restriction already
  documented for this domain), so this was confirmed via search rather
  than a direct fetch.
- **The Cordis package itself** -- `@deepseek-ai/cordis` is a real,
  published npm package (`npm view` confirms version `4.1.0`), and the
  *unscoped* upstream `cordis` package's own npm description reads,
  verbatim, "Meta-framework of spatiotemporal composability" --
  independently corroborating the arXiv paper's exact title/framing
  without needing arxiv.org at all. `git ls-remote` against
  `github.com/cordiverse/cordis` also resolves cleanly (a direct
  `curl` of the GitHub web page returns 403 from this sandbox, the
  same page-fetch-vs-git-clone split already documented in this
  project; `git ls-remote`/`git clone` work regardless).
- **The paper's own case study, Koishi** ("over 4000 community
  plugins," per the web-search summary) -- not independently
  re-verified further this round; noted as the real-world chatbot
  framework Cordis was originally built for, with DeepSeek Harness
  applying the same meta-framework to a coding-agent harness instead.
  A genuinely well-grounded architectural choice, credited directly.
- **`@deepseek-ai/dsh` is a real, published npm package** -- `npm view`
  confirms version `0.2.2-rc.5`, a few patch releases behind this
  clone's own in-development `0.2.3-alpha.4`, exactly the relationship
  a published release vs. an actively-developing alpha branch should
  have.
- **`deepseek-harness.github.io`** -- blocked from this sandbox (403 at
  the egress-proxy level), a one-off GitHub Pages domain rather than a
  pattern worth adding to this project's general blocked-domain list.

## The real, buildable mechanism: subagent admission control

Read `packages/subagent/subagent/src/names.ts` (113 lines) and the
relevant parts of `activation.ts`/`manager.ts` in full, rather than
trusting the package README's prose summary. Two small, precisely
specified primitives underlie every multi-agent delegation feature in
the harness:

1. **`SiblingNameReservations`** -- a creator claims a child's name
   synchronously, before any await, so concurrent siblings can't race
   onto the same name. A requested name must match
   `^[a-z][a-z0-9-]{0,31}$` and not already be taken (committed or
   pending); omission picks the first free `agent-N`. The source's own
   code comment flags a real subtlety: a release firing after a later
   reservation for the same creator has replaced the pending set must
   not delete that newer set -- guarded by checking the map still
   holds the *exact* set object the release closes over.
2. **`ActivationPool`** (in `activation.ts`) -- one shared capacity
   pool per subagent-tree root (`default maxActiveSubagents = 8`,
   documented in `AGENTS.md`'s companion package README).
   `reserve(capacity)` throws `ACTIVATION_LIMIT_REACHED` immediately on
   a full pool -- deliberately with **no queue**, for a stated reason:
   "a parent waiting for descendants must not wait for its own
   occupied slot." Only descendants ever reserve a slot; the root
   itself never does, so a capacity of N always admits N descendants,
   not N-1.

Checked `/builds/` first: nothing in this project implements
synchronous per-creator name reservation with duplicate/invalid
rejection, or a shared, intentionally-non-queueing capacity pool with
idempotent release. `agent-checkpoint-layer` checkpoints one linear
workflow's own stage transitions (a different shape); `dsh-thread-mandate`
(from the unrelated earlier DeepSeek source, confirmed above) governs
Mandate/Subscription authorization fan-out, not capacity; `interface-lift-toolkit`
is a tool registry with no admission-control concept at all.

**Built**: `/builds/subagent-admission-pool/` -- a standalone,
dependency-free Python reimplementation of both primitives (not
ported or copied from the real TypeScript), proven against every real
documented edge case above, including the stale-release subtlety
reproduced as a real failing-then-passing sequence and the
"`running` can exceed `limit` after a decrease" behavior the real
source states explicitly rather than leaves implicit. 29/29 tests
pass on the real run. No bug found in this round's build, stated
plainly rather than manufactured.

## Deliberately not built

- The surrounding `SubagentManager`/`Activation` lifecycle itself
  (`manager.ts`, 1,589 lines) -- materializing a real local/external
  child process, cold resume, delivery semantics, catalog persistence.
  Reproducing that needs a real process/session layer this sandbox has
  no reason to fake; the two primitives it's built on are the
  generalizable, fully-testable part.
- The ACP/Codex/Claude-Code external-provider backends -- each is a
  real wire protocol to a separately-running agent process, not a
  portable algorithm.
- A broader audit of the other ~55 packages (sandbox process
  confinement, the LSP integration, the SSH execution provider, the
  Python SDK) -- out of proportion to one round given the repo's scale;
  the one mechanism read in full and verified here is representative
  of the documentation's own precision, not cherry-picked for being
  unusually careful.
