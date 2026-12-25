# explainable-weights analysis

**Source**: a bare GitHub repo link, `FareedKhan-dev/explainable-weights.git`
— a twelfth Fareed Khan source for this project, confirmed genuinely
new by title/content before touching anything. Cloned fresh
(`GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1`, commit `1cd067f`, dated
2026-11-25).

## Measure first

- `LICENSE`: MIT, copyright Fareed Khan, 2026 — same pattern as the
  langgraph-101 and train-deepseek-r1 rounds (genuinely his own repo,
  not a relabeled third-party one).
- `README.md`: 1,198 lines / 8,586 words / 58,612 chars — one of the
  most substantial READMEs this project has read from this author,
  including a full walkthrough reproduced inline.
- `wsp/` (the package): 1,711 lines across 16 real modules —
  `agent.py` (the weight-writing loop), `client.py` (a standard-
  library-only streaming OpenAI-compatible chat client), `sandbox.py`
  (the agent's restricted tool set and attempt snapshots), `tasks.py`/
  `model.py`/`evaluate.py` (ported from the paper), `switchoff.py`
  (ablation), `programs.py` (hand-written explanation programs),
  `verify.py` (hidden/extra/exhaustive accuracy checks), `rebuild.py`
  (the describe-and-rebuild test), `audit.py` (a code-scan + data-use
  test).
- `tests/`, `runs/`, `results/`: real, present, and — per the README's
  own stated design — no test anywhere calls a live model; the agent-
  loop and rebuild tests drive the loop with a scripted client instead.

## This is a real, peer-reviewed paper's companion code

Confirmed via web search rather than taken on the README's word: the
cited paper, "Interpretable weight-space programming builds
transparent transformers and brain encoding models" (arXiv:2611.18114,
13 Nov 2026, cs.CE/cs.AI), is real — authored by researchers at
Microsoft Research, Johns Hopkins, Columbia, and NYU — and the real
companion repo it's built on, `csinva/weight-space-programming-
autoresearch`, is real too, matching the README's exact pinned-commit
instructions (`git checkout 4f8eb615`). Independent coverage (DAIR.AI,
Emergent Mind) corroborates the paper's own headline results (perfect
held-out accuracy across 26 algorithmic runs; weaker results on
language tasks; a found confound in language fMRI data) — this
project's own check stopped at confirming the paper and its named
authors/institutions are real, not re-deriving the paper's own
neuroscience results.

Two of the README's own headline numbers were spot-checked against
the real, committed `results/` files rather than trusted from prose:
"11,450 weights, 128 of which are not zero" appears verbatim across
`results/hero_answers.py`, `results/explain_predicts.json`, and
`results/qwen_network.json`; "326,960 weights" for the no-description
control (28.6× more than the described rebuild) appears in
`results/rebuild_word-reversal-3x3.json`. Both check out as real,
committed numbers, not numbers that only exist in the README's own
prose.

## The real mechanism, read in full before building anything

`wsp/switchoff.py` states its own central rule directly in its module
docstring: "If an explanation is true, every part it names should
matter, and should matter the way the explanation says." It
implements this with two real PyTorch mechanisms:

1. `zeroed(model, names)` — a context manager zeroing a whole named
   weight tensor, or one numbered weight inside it (`(name, index)`),
   saving the original values first and restoring them exactly on
   exit, success or exception alike.
2. `off(model, path=None, channels=None, params=None)` — a forward-
   hook variant for zeroing a whole module's output, or a pre-hook
   variant for zeroing specific input channels just before a module
   (e.g. switching off one attention head before its output
   projection).

`drops(model, task, parts)` runs both: for each named part, ablate it,
measure a held-out accuracy via the paper's own evaluator
(`wsp.verify.hidden`), and report the drop against the intact
network's accuracy. The real `wsp/programs.py` complements this with
hand-written arithmetic programs (for the specific word-reversal, GCD,
and pointer-network tasks the paper's agent solved) that predict the
network's *exact* output, a stronger test than an accuracy drop — but
task-specific, not generalizable the way `switchoff.py`'s mechanism is.

## Why build the ablation mechanism, not the whole repo

The real toolkit's actual results depend on a live LLM agent
(Qwen3.7-Max, run against a real OpenAI-compatible endpoint) and the
paper's own pinned companion repo and template transformer, none of
which this sandbox can run — the same standing restriction as every
other model-dependent build here. But the zero-and-restore ablation
mechanism, and the "every named part should matter" verification rule
it exists to serve, are both fully specified and fully testable with
nothing but plain Python — and neither is specific to transformers or
to this paper's own toy tasks; the same mechanism applies to verifying
any claimed explanation of any parameterized system's behavior.

**A real, checked limitation, not a silent workaround**: `torch`
itself is blocked from this sandbox. Installing from the real PyTorch
CPU wheel channel (`download.pytorch.org`) returned a real 403 at this
sandbox's egress-proxy CONNECT-tunnel level; a fallback install from
plain PyPI was also tried and timed out without completing within a
reasonable window. Confirmed directly (`python3 -c "import torch"`
still fails afterward) rather than assumed. This is why the build below
reimplements the parameter-level ablation mechanism over a plain
`dict`-based parameter store instead of against a real `nn.Module`, and
why the module-output/input-channel hook variant — which only makes
sense against a real differentiable framework — is a stated scope cut
rather than faked with a toy stand-in.

## Built

`/builds/weight-ablation-verifier/` — see that build's README for the
full mechanism and the real discrimination proof: a hand-computed toy
linear classifier (`w=[2.0, 0.5]`, `bias=[-1.0]`, a `decoy` weight the
score function never reads) where ablating the load-bearing weight
drops accuracy from 1.0 to 0.56, ablating the minor weight drops it
only to 0.93, and ablating the irrelevant decoy weight changes nothing
at all — numbers computed by a standalone script before any test was
written, not guessed. The real addition beyond the source: every
`drops()`-style measurement now gets held to an explicit, caller-
stated `min_drop` claim, turning "should matter" into an actual
pass/fail rather than a table a person has to eyeball — proven to
discriminate correctly against both an overclaiming explanation and a
falsely-claimed-load-bearing irrelevant weight. 15/15 tests pass. No
bug found in this build's own first draft, stated plainly rather than
manufactured.

## Deliberately not built

The module-output/input-channel forward-hook ablation variant (needs
`torch`, confirmed blocked from this sandbox); the paper's own task-
specific explanation programs (`wsp/programs.py`, tied to the specific
word-reversal/GCD/pointer toy tasks, not a generalizable mechanism);
the describe-and-rebuild test (`wsp/rebuild.py`, needs a live LLM agent
loop); and the agent-writing loop itself (`wsp/agent.py`/`client.py`,
needs a live OpenAI-compatible endpoint, the same standing restriction
as every model-dependent build in this project).
