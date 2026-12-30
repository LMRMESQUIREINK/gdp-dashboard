# Fast Anything V4 — analysis

Source: a bare zip upload, `fast-anything-main.zip` (1037 files, 15MB
extracted), no accompanying text — per this project's own "a bare
upload with no instruction is itself the instruction to run the full
deep-analysis-and-ship loop" convention.

## What it is

**Fast Anything V4** — a real, substantial, actively-developed hybrid
Rust/TypeScript CLI performance-profiling and optimization tool
(`EL4CTEO/fast-anything`, npm package `@el4cteo/fast-anything`, MIT OR
Apache-2.0 dual-licensed, sponsored by Neon per a disclosed README
badge). Its pitch: "Give Fast Anything a command that feels slow. It
profiles the run, tries a change in a private copy and shows you the
diff, the time saved and the memory cost." A guided-menu CLI
(`inspect`, `scan --script bench`, `context`, `demo speed`/`demo
leaks`, `resources -- node app.js`, `size --artifact dist --compare
previous`, `pr --base main --head HEAD --dry-run`, `studio`) plus an
MCP server (`fast-anything mcp --config json --cwd ../my-app`) and four
shipped Claude Code skills (`fast-anything`, `fast-optimize`,
`fast-resources`, `fast-verify`).

## Authenticity, checked before reading anything for meaning

- `git ls-remote https://github.com/EL4CTEO/fast-anything.git` —
  succeeded, returned real refs and several active branches (`brand/
  new-logo`, `ccr-426a3db0-apneaq`, `contributors-add`,
  `fix-coygeek-issues`). A real, live, actively-developed repo.
- `https://registry.npmjs.org/@el4cteo/fast-anything` — HTTP 200, real
  JSON confirming `dist-tags.latest == "4.0.1"` and a real version
  history (`3.1.0`→`3.1.1`→`3.2.0`→`3.5.0`→`4.0.1`), exactly matching
  the uploaded `package.json`'s own `"name"`/`"version"` fields.
- `crates.io`'s API returned HTTP 403 when queried directly — likely a
  sandbox egress restriction on that specific host (consistent with,
  though not yet formally added to, this project's long-documented
  blocked-domain list). The README's `crates.io/crates/fast-anything`
  badge is left `source-is-silent` rather than disputed.

## What was read in full

Per this project's established large-codebase discipline (read one
concrete, fully-specified mechanism in full rather than survey
everything — the same move as `morluto/rea`, `bytedance/deer-flow`,
`deepseek-ai/deepseek-harness`): `crates/fa-stats/` (6 files, 1,619
lines total) — the smallest and most tractable of the repo's 11 Rust
crates, and the one whose filenames (`bootstrap.rs`, `verdict.rs`,
`schedule.rs`) most directly back the README's own benchmark-
methodology claim ("Each row measures one workload. The times are
medians of 11 whole-command runs per revision, interleaved with an
unchanged control").

Two real, well-engineered, independently-verifiable mechanisms:

1. **A noise-adaptive significance gate** (`bootstrap.rs`/`verdict.rs`).
   `bootstrap_ratio()` is a percentile-bootstrap (2000 resamples, 95%
   interval) of the ratio of medians between two independent sets of
   wall-clock timings, with the interval always clamped to contain the
   point estimate. `noise()` runs this same bootstrap between the base
   code and a live control (more runs of the SAME base code, taken in
   the same session) to measure how far two honest runs of unchanged
   code land from each other on this machine, right now — never below
   a 0.5% floor. `decide()` then requires the WHOLE interval of the
   candidate's speedup to clear `max(1 + noise, 1 / (1 - min_gain))`
   before calling anything "faster," and the mirror condition before
   calling anything "slower." This is a materially different, more
   sophisticated design than a fixed significance threshold: a noisy
   machine this session needs a bigger measured gap; a quiet one needs
   less. The module's own test suite backs this with a real 500-seed
   Monte Carlo false-alarm-rate check across three distinct noise
   shapes (lognormal, bimodal, heavy-tailed Pareto) confirming <5%
   false positives even with as few as 3-4 runs a side, and a real
   statistical-power test (a genuine 15% gain found in ≥150/200
   trials).

2. **A counterbalanced interleaving scheduler** (`schedule.rs`).
   `interleave()`/`interleave_seeded()` decide the order base/candidate/
   control runs are taken in. The six-permutation table
   (`[A,B,C],[C,B,A],[B,C,A],[A,C,B],[C,A,B],[B,A,C]`) is built from
   pairs that are exact reversals of each other, so over a full
   six-round block every side sits in every slot position exactly
   twice — defeating both a cold-start warm-up bias (no side is
   systematically first) and a monotonic drift bias (thermal
   throttling, rising background load — no side is systematically
   last, and the average slot position is exactly equal across sides).
   `interleave_seeded()` additionally rotates which side plays which
   role across separate sessions, so no one side is always "the one
   that goes first" across many separate invocations of the tool.

Also read: `README.md` (the CLI quick-reference, the benchmark table
and its stated methodology, the `npm run evidence:verify` claim, the
MCP/agent-integration section), `package.json` (confirmed version/
license/repo URL), the repo's top-level structure (11 Rust crates, ~50
TypeScript source files, 4 shipped Claude Code skills each with
`SKILL.md`+`references/`+`agents/`), and one skill file
(`skills/fast-anything/SKILL.md`) — no misleading install commands or
claims found there.

## Checked against `/builds/` before building anything

This project already has `/builds/paired-bootstrap-ratchet/`, built
from an entirely different source (Fareed Khan's
`agentic-warehouse-analyst` article). Read that build's own README
before deciding whether `fa-stats`' mechanism duplicates it:
`paired-bootstrap-ratchet` is a **paired** bootstrap of per-item deltas
against a **fixed zero boundary** (`ci_lo > 0` for "significantly
improved," `ci_hi < -epsilon` for "significantly worse"). `fa-stats`'
`decide()` is an **independent two-sample** bootstrap of a **ratio of
medians**, gated against a threshold that **moves with a live,
same-session A/A noise measurement** rather than a fixed boundary —
the right shape for "did this whole-command wall-clock measurement
actually get faster," not "did this specific paired per-item metric
improve." Also grepped the whole repo for `interleav`/`counterbalanc`/
`noise.adaptive`/`a/a comparison` — the one hit
(`sequential-numbering-guard/README.md`) turned out, on reading the
line in context, to be an unrelated use of "interleaving" describing
thread-race timing inside a concurrency test, not a measurement
scheduler. Confirmed: a genuinely new mechanism for this project.

## Built

`/builds/noise-adaptive-speedup-gate/` — a standalone, dependency-free
Python reimplementation of both mechanisms (`speedup_gate.py`), proving
the real source's own documented properties directly: the exact
pinned six-round pattern string (`"ABCCBABCAACBCABBAC"`), every named
`decide()` test scenario from the real Rust suite reconstructed as a
real numeric assertion, and the real 500-seed false-alarm-rate and
15%-gain statistical-power checks reproduced against this independent
implementation. Full test details and the module's documented scope
cuts (no Rust `fastrand`-bit-identical resampling claimed; the real
tool's own CLI/MCP/skills surface deliberately not cloned, per this
project's "extract the pattern, never duplicate the vendor's own
branded instance" rule) are in that build's own README.

**2751/2751 checks pass on the real run.** No bug was found in this
build's own first draft, stated plainly rather than manufactured.

## Deliberately not verified or built this round

- The repo's own four-row benchmark table (NetworkX 2.36×, VS Code
  2.34×, Pygments 1.52×, Zod 1.36×) and its `npm run evidence:verify`
  reproducibility claim — checking these would mean running the real
  tool against the real named workloads (NetworkX graph clustering, VS
  Code path ranking, etc.), which is a materially larger undertaking
  than extracting the generalizable statistical mechanism the table's
  own methodology rests on. The mechanism itself (medians of 11
  interleaved runs, a noise-adaptive gate) is what this round verified
  and reimplemented.
- The four shipped Claude Code skills' own content in depth (beyond
  confirming no misleading install text) — a candidate for a future
  round's `/builds/skill-md-validator/` pass, per this project's
  established "run the existing validator against new real skill
  material" pattern, but not pursued this round in favor of the
  statistical mechanism.
- The `fa-proof` crate (18 files, 10,997 lines — the likely correctness/
  output-verification machinery behind "Fast Anything verified matching
  output") — measured (file list, line count) but not read in depth
  this round; a real candidate for a follow-up round.
