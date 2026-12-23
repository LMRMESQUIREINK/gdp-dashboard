# Analysis: "The $800k AI Skill Stanford Just Open-Sourced And Why Your
Agents Still Crash" (levelup.gitconnected.com)

**Source:** pasted in full, no accompanying instruction — this project's
standing convention: a bare article paste is itself the instruction to
run the deep-analysis-and-ship loop. Levelup.gitconnected.com is the same
publication this project has analyzed before (e.g. the Ralph-loop
orchestration-workflows round), a different author/article this time.

## Repeat-upload check

Grepped `/notes/*.md` and `CLAUDE.md`'s status log for "CS329A,"
"reflection circuit," "Stanford" before touching anything. Two incidental
hits (an unrelated "Stanford" mention in the memory-engineering round, and
two real-but-unrelated Stanford GitHub orgs — `stanfordnlp/dspy`,
`stanford-oval/storm` — in an OSS-survey round) — neither is this source.
Genuinely new.

## Verification

This sandbox's egress proxy blocked every domain tried for primary
verification — `cs329a.stanford.edu`, `sparsenotes.com`,
`kenhuangus.github.io`, and `www.youtube.com` all failed with
`getaddrinfo ENOTFOUND`, extending this project's long-documented
blocked-domain list to Stanford's own course site and YouTube itself.
Checked via web search instead:

- **CS329A: Self-Improving AI Agents is a real Stanford course**, taught
  Autumn 2025 by Azalia Mirhoseini and Aakanksha Chowdhery, with lecture
  recordings posted to Stanford Online's YouTube channel and an official
  syllabus at `cs329a.stanford.edu`. The article's basic premise —
  Stanford really did post a free course on self-improving agents — holds
  up.
- **The real 9-part syllabus structure** (per secondary sources, not the
  primary page): overview → test-time compute scaling → robust
  verification → learning from feedback (tools, unit tests, AI critique)
  → planning (tree search, parallel plans) → train-time scaling/RL →
  self-improvement with deep research agents → agentic evaluations →
  future research. "Test-time compute" really is a named course unit
  (Part 2) — the article's framing of it as "the new moat" is grounded in
  real course content, not invented. "Learning from feedback" (tools,
  unit tests, AI critique) is the closest real match to the article's
  "Evaluator" node. One secondary source's lecture-7 title conflicts with
  the others' — reported as a minor, unresolved discrepancy between
  third-party summaries, not something attributable to the article itself.
- **"Reflection circuit" is the article's own coined term, honestly
  disclosed as such** — its own text says "We call this a reflection
  circuit," not "Stanford calls this a reflection circuit." Re-read
  fairly: this isn't a false attribution, just the author's own branding
  of real underlying course content. Credited directly, since several
  earlier rounds in this project have flagged the opposite failure
  (a source implying its own invented term is the primary source's).
- **The instructors' "Anthropic credentials" (plural) overstate what's
  confirmed.** Azalia Mirhoseini has real, but PAST, Anthropic work (she's
  now Stanford faculty and a co-founder of Ricursive Intelligence, per
  independent sources) — not current Anthropic employment. Aakanksha
  Chowdhery has no confirmed Anthropic connection at all in anything this
  search turned up; independent sources instead link her to Reflection AI
  and her earlier roles at Google Brain/DeepMind (the PaLM paper). The
  article's "aggregators fixated on the instructors' Anthropic
  credentials" reads as true of online buzz but doesn't hold up as a
  claim about both instructors' real backgrounds — only one has a real,
  non-current tie.
- **The "$800k"/"$850,000" salary framing is unsourced and internally
  inconsistent.** The headline states "$800k"; the body, two paragraphs
  later, states "$850,000" for the same claimed phenomenon
  ("self-improving AI agents" compensation), with neither number tied to
  a named company, job posting, survey, or any other checkable source —
  only "recruiters started spamming timelines." Two different numbers for
  the same unsourced claim, never reconciled anywhere in the piece.

## The real cross-project finding

The article's "reflection circuit" — Generator writes a draft, Evaluator
critiques it (ideally backed by real, deterministic code execution before
any LLM judgment), Router decides to ship or loop back with the critique
appended — is structurally the same mechanism as the **Evaluator-
optimizer** workflow pattern this project built literally one round
earlier, from a completely different primary source: Anthropic's own
"Building Effective Agents" (`/notes/building-effective-agents-analysis.
md`, `/builds/orchestrator-evaluator-primitives/evaluator_optimizer.py`).
Two independent sources — an academic Stanford course via a third-party
retelling, and Anthropic's own foundational engineering post — converge
on the identical pattern, strengthening the case that this mechanism is
genuinely load-bearing rather than one author's pet framing.

## What's genuinely new versus what this project already has

Checked `evaluator_optimizer.py` directly before building anything: it
only ever threads the single most recent feedback string into the next
attempt, never accumulating a growing transcript — so it was never
actually exposed to the article's own named failure mode ("you have
dumped forty thousand tokens of failures into the prompt... the model
gets confused by its own bad code and completely loses the plot"). That
failure mode, and its fix — compress the accumulated history into a
dense summary after N consecutive failures, wipe the raw history, start
the generator fresh — names a real, specific, buildable mechanism this
project didn't have. Checked `/builds/` further: `/builds/managed-
session-log/compaction_loss_check.py` (built from an unrelated earlier
round, "You Don't Need Long Context") already has exactly the right
verification primitive — given a session's real failed attempts and a
proposed compacted text, does the compaction actually preserve every
attempt's own failure reason — but nothing in this project combined that
check with a live trigger-and-compress loop.

## Built

`/builds/orchestrator-evaluator-primitives/compressing_evaluator_
optimizer.py` — `run_compressing_evaluator_optimizer()`, extending the
existing build (same source family — Evaluator-optimizer — not a new
directory): accumulates the real, growing failure transcript between
compressions (reproducing the article's own described growth problem on
purpose, so the compression step has something real to fix), triggers
compression at a configurable consecutive-failure threshold, and —
closing the one gap the article's own prose doesn't specify a mechanism
for — verifies the compression's output against `managed-session-log`'s
own `check_compaction_preserves_failure_reasons()` (copied in unmodified)
before trusting it, raising `CompressionDroppedAReason` on a lossy
summary rather than silently wiping the history anyway.

8 new tests pass (17/17 across the whole build, up from 9), including
proof the raw context genuinely grows before the threshold fires, the
consecutive-failure counter correctly resetting after a compression (so
the next one needs a full new run of failures, never re-triggering
immediately), a lossy `compress_fn` rejected and a faithful one accepted,
and a generator that can only succeed by reading a fact back out of the
compressed summary — proving the summary is genuinely usable as input,
not merely a bookkeeping artifact that doesn't crash. No bug found in
this round's extension, stated plainly rather than manufactured.

## Deliberately not built this round

- A reimplementation of the real Stanford course's other named units
  (planning/tree search, train-time RL, deep-research self-improvement,
  agentic evaluations) — each a real, separate topic needing either a
  live model or a much larger scope than one article's own clickbait
  retelling actually describes; the article itself only engages with
  test-time compute and the feedback/critique loop in any depth.
- A live multi-model demo of the compression trigger — this sandbox has
  no live model access (the standing restriction documented throughout
  this project); the mechanism is model-agnostic by design.
