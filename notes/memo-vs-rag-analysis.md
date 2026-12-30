# `FareedKhan-dev/memo-vs-rag` — a sealed, sign-corrected pre-registration

A bare GitHub repo link, no accompanying instruction. Per this project's
standing "a bare link is the instruction" convention, run the full
deep-analysis-and-ship loop against it. A 16th Fareed Khan source for
this project — checked first via `grep -il "memo-vs-rag"` against
`/notes/*.md` and `CLAUDE.md`, confirmed not a repeat.

## Measured first

Cloned fresh (`git clone --depth 1`, `GIT_LFS_SKIP_SMUDGE=1`). One
squashed commit (`b88ba608`, 2026-11-28, "Run from a fresh clone, rerun
the study as documented"), `LICENSE` correctly names Fareed Khan (MIT) —
unlike several prior rounds in this project's history where a Fareed
Khan repo's own license turned out to credit someone else (`rag-ecosystem`)
or not exist at all, here it checks out clean on the first look.

`notebook/memory_as_a_model.ipynb`: 113 of 113 code cells carry a real,
sequential `execution_count` (1 through 113, no gaps) — a genuinely
executed notebook, not one presented with placeholder "example" numbers,
the opposite finding from several earlier Fareed Khan rounds in this
project (`KG-Pipeline`, `train-deepseek-r1`'s sibling article).

Two sealed-hash files, both recomputed directly rather than trusted from
the README:

- `notes/hypotheses.sha256`: `a109f832baa9fe049db908b1866d0a3f4238cccd5c816a6f7c8d17e8e409cfb5` —
  `sha256sum notes/hypotheses.md` reproduces this exactly.
- `notes/hypotheses_erratum.sha256`: `5b6b853ba243d028c1e8f3200d4cd9371338d9b66af50f4f1784a1a43b30de3e` —
  `sha256sum notes/hypotheses_erratum.md` reproduces this exactly too.
  The same file states a *superseded* hash from before a timestamp
  correction (`11f81370...`), disclosed rather than discarded.

## Verified externally

"MeMo: Memory as a Model," arXiv:2605.15156, confirmed real via web
search: the real author list (Ryan Wei Heng Quek and co-authors, matching
`CITATION.cff`'s first author exactly), a real ICML 2026 virtual listing,
and the original authors' own public repo, `arunv3rma/MeMo`. This repo is
an independent third-party rebuild of that paper's method, not a copy of
the authors' code — stated as such in the README and consistent with
everything found in the clone.

## Internal arithmetic checked, not just trusted

Every verdict in the README's own hypotheses table was recomputed
directly from the README's own system-comparison table before being
accepted:

- H1: `memo-main-haiku` (0.315 EM) minus `direct-haiku` (0.055 EM) =
  0.260 = 26.0 points, matching "met: +26.0 points" exactly.
- H2 (primary): `memo-main-haiku` (0.315) minus `agentic-haiku-1N`
  (0.410) = -0.095 = -9.5 points, matching "not met, the opposite holds:
  -9.5 points" exactly — the single clearest finding in the whole study:
  MeMo's own paper is tested against the exact comparison it names as
  its primary claim, and loses.
- H7: the authors' own released Memory, run under this repo's protocol
  with the paper's own Executive, scores 49.0% judged against the
  paper's own 42.90% — a 6.1-point gap, inside the pre-registered
  7-point tolerance, correctly "met."

All of it checks out. This is one of the most carefully, verifiably
self-consistent sources this project has analyzed — sealed hypotheses,
a hash that actually matches, an honestly reported primary-hypothesis
loss, and a disclosed correction to the one place the sealed rules
themselves turned out ambiguous.

## The one real finding

`notes/hypotheses.md`'s own stated rule for **H5b** ("The Memory adds
less to Sonnet than to the main Executive") is:

> interval above 0, else unresolved

But the measure is `(memo-main-sonnet - direct-sonnet) - (memo-main-haiku
- direct-haiku)` — Sonnet's gain from the Memory minus Haiku's gain from
the Memory. If the claim is true (Sonnet gains *less*), that quantity is
**negative**, not positive. The sealed rule's own wording says the
opposite sign from the claim it exists to decide.

The repo does not quietly fix this. `notes/hypotheses_erratum.md` is a
separate, separately-sealed file stating the inconsistency plainly,
dated *before* any MeMo answer on the 200 test questions had been
scored (so the correction was made with no stake in which way it would
cut), and giving the corrected reading: "met" when the interval sits
*below* 0. The original `notes/hypotheses.md` is never touched — its
hash stays valid. All seven other hypotheses were explicitly rechecked
for the same sign mistake and found correct as sealed.

## Build decision

Checked `/builds/` first. `/builds/fingerprinted-ledger-prereg/prereg.py`
(built from a different Fareed Khan source, `dynamic-workflow-agents`)
already implements `Preregistration` — a hash-locked hypothesis set
whose `verify_unchanged()` raises if the rule set drifts after results
exist. But it has no way to express *this* repo's actual discipline: a
disclosed, separately-sealed correction to how a rule is **read**, which
keeps the original seal byte-identical rather than editing it, and which
tracks its own hash history across a later non-substantive edit (the
erratum's own timestamp was corrected, which changed its bytes and its
hash, and the superseded hash was kept rather than discarded). That is a
genuinely new mechanism, not a duplicate of anything already built.

Extended `/builds/fingerprinted-ledger-prereg/prereg.py` with
`Amendment` and `decide_amended()`:

- `Amendment(preregistration_sha256, hypothesis_id, reason,
  corrected_rule)` — its own canonical-JSON sha256, independent of the
  Preregistration's.
- `verify_against(preregistration)` — refuses to apply unless the exact
  sealed document it targets is unchanged and still registers the named
  hypothesis.
- `reseal(reason=..., corrected_rule=...)` — edits the amendment's own
  text while appending the prior hash to `superseded_hashes`, in order,
  reproducing the real repo's own "state both hashes" discipline exactly.
- `decide_amended(preregistration, amendment, hid, measured_interval_sign,
  measured)` — decides a hypothesis through the amendment's corrected
  direction rather than the sealed text's own (in this one case, wrong)
  wording.

Tested against the real H5b scenario as a permanent regression fixture
(12 new tests, 65/65 total across the whole build, zero regression):
the real reported outcome (an interval of exactly 0.0 points, correctly
`REPORTED` rather than forced into a verdict either way), both
synthetic below-zero/above-zero cases, `reseal()`'s hash-history
behavior across two successive corrections, both `verify_against()`
failure modes, and a dedicated test proving the sealed text's literal
(wrong) reading and the amendment's corrected reading reach *opposite*
verdicts on the identical measured interval — not a cosmetic difference.

No bug found in this round's extension — every test passed on the
first real run.

## Deliberately not built

MeMo's own training/merging/questioning pipeline (needs a live GPU and
model APIs this sandbox doesn't have, the same standing restriction as
every model-dependent build here) and the paired-bootstrap/McNemar
statistics behind the confidence intervals (already covered, from a
different Fareed Khan source, by `/builds/paired-bootstrap-ratchet/` —
a second implementation would add nothing). This round's extraction is
scoped to the one genuinely new mechanism: a disclosed, hash-chained
correction to a sealed hypothesis's own wording.

## Addendum 1 — the full source article arrived, reconciled rather than redone

The user pasted the full published article behind this exact repo,
"Building a New Kind of RAG System With No Search Step" (Fareed Khan,
levelup.gitconnected.com). Confirmed via `grep` against `/notes/`,
`CLAUDE.md`, and `/builds/*/README.md` that this round's source traces
to the already-shipped repo-only round above — this is a reconciliation,
not a fresh analysis.

**Everything numeric cross-checks exactly.** The article's own system
table (EM/F1/judge for no-context, BM25, dense, MeMo, agentic RAG, the
right passages) matches the real README's table figure for figure, and
its H2 gap ("-9.5 points... 95% interval 0.035 to 0.155... McNemar
p 0.0043") matches the already-verified "not met, the opposite holds:
-9.5 points... McNemar p = 0.004" exactly (0.0043 rounds to 0.004).

**The article's own Limits section directly corroborates this project's
central finding, from the primary source itself rather than only this
project's own reading of the repo**: "A written erratum fixed one rule's
reversed sign before any MeMo answer was scored" — independent
confirmation, from the author, of the exact H5b sign-flip finding the
repo-only round found by reading `notes/hypotheses_erratum.md` directly
and built `Amendment`/`decide_amended()` to generalize.

**A real, precisely-reconciled count discrepancy found by checking the
article's own summary against the real sealed file, not assumed
consistent**: the article's figure is captioned "Eight predictions under
one seal," and its Limits section tallies "Two were met, the second came
out the opposite way, four stayed unresolved, and the near-copy one was
not met" (2+1+4+1 = 8). But the real sealed `notes/hypotheses.md` (hash
re-confirmed exact at `a109f832...`) lists **nine** distinct hypothesis
rows — H1, H2, H3, H4, **H5a**, **H5b**, H6, H7, H8 — with real verdicts
met={H1,H7} (2), opposite={H2} (1), **unresolved={H3,H4,H5a,H5b,H6} (5)**,
not-met={H8} (1), summing to 9. The reconciliation is precise, not a
sloppy miscount: H5a and H5b are two separately-sealed rows with two
different measures and two different "met when" rules, both of which
happen to resolve "unresolved" — narrating them as one combined "H5"
in the article's prose drops the total from 9 to 8 and the unresolved
count from 5 to 4, exactly the two numbers stated. Both the sealed file
and the article's own narrative are internally correct; the article's
prose simply collapses a real, deliberate two-rule split into one for
readability, without saying so.

**Built**: `/builds/ties-weight-merge/` — checked `/builds/` first,
nothing reimplements a model-weight merge algorithm. TIES (TRIm, Elect
Sign, Merge), read directly from the article's own shown
`memory/merge.py` code (not copied), is a genuinely new, fully-specified,
narrow mechanism: independently reimplemented over plain `list[float]`
arithmetic rather than torch tensors (torch confirmed blocked from this
sandbox in an earlier round, `weight-ablation-verifier` — both the
official CPU-wheel channel and plain PyPI failed). 19/19 tests pass on
the real run, including a direct reproduction of the article's own
hand-described four-entry example (its three described properties:
both-agree-and-average, one-agrees-and-is-kept, trimmed-to-zero — the
article shows this only as an image with no transcribable numbers, so
the four weight values are this build's own construction, stated
plainly as such) and an exact sign-cancellation case. No bug found in
this round's build, stated plainly rather than manufactured.
