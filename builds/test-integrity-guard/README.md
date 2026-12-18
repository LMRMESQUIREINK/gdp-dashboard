# Test Integrity Guard

A standalone, dependency-free Python module that detects **test
assertion softening**: a diff to a test file that makes its own checks
weaker, rather than a genuine change to what the test verifies.

## Where this came from

Built from a pasted Medium article, "Agentic AI Software Factories: The
Evolution of Software Engineering into Autonomous Production Systems"
(DhanushKumar) — see `/notes/agentic-software-factories-analysis.md`
for the full round. The article's "Agent Runtime and Execution
Environment" section states:

> "This separation is particularly important because an agent that
> implements code should not be able to manipulate the verification
> process and then declare its own implementation correct... Google
> Cloud's *Architecting an Autonomous Software Factory* provides a
> practical example of this separation... The architecture specifically
> addresses the risk of an implementation agent weakening tests to make
> its own code pass."

That claim was checked against the real primary source: a Google Cloud
codelab literally titled *"Architecting an Autonomous Software Factory:
End-to-End Agentic Delivery."* Its own stated core argument, confirmed
via web search, names the exact same failure mode by name — **"assertion
softening"** — when one LLM writes both the implementation and its own
tests in the same session: the model can quietly weaken a failing
assertion so the suite passes, rather than fixing the real bug. Its fix
is architectural (route test-authoring to a separate QA session with
its own sandbox), not a check on the diff itself.

That's the gap this module fills: a deterministic, after-the-fact
detector that compares a test file's two versions and flags specific
softening patterns, usable as a gate regardless of which agent, session,
or human produced the diff — a second, independent line of defense
alongside (not instead of) the architectural separation the codelab
describes.

## Checked `/builds/` first

Checked this project's ~85 existing builds before writing anything new:

- `agent-write-scope-guard` enforces **who** may write a spec file (a
  real `PreToolUse` hook denying unauthorized writers) — a different
  axis entirely from whether a diff to a test file, from any writer,
  weakens what it checks.
- `tool-flow-taint-guard` tracks value provenance across a conversation
  — not test-file semantics at all.
- `defender-loop-verifier` never trusts an agent's self-report of a
  crash, the closest existing build in spirit ("the host re-detonates
  independently"), but it has no notion of a test file's own assertions
  changing between two versions.

Nothing in this project compared two versions of a test file for
softening before this build.

## What it detects

`compare_test_files(before_src, after_src)` parses both versions with
the standard library `ast` module (no third-party dependency) and
reports every test function (`def test_*`) that got **weaker**, never
flagging one that got stricter:

| Finding | What it means |
| --- | --- |
| `TEST_REMOVED` | A test function present before is gone after. |
| `ASSERTION_COUNT_DECREASED` | A still-present test has fewer real (non-tautological) assertions than before. |
| `SKIP_OR_XFAIL_ADDED` | A `@unittest.skip`/`skipIf`/`skipUnless`/`expectedFailure` or `@pytest.mark.skip`/`xfail`/`skipif` decorator newly appears. |
| `TOLERANCE_WIDENED` | `assertAlmostEqual(..., places=N)` drops `N`, `assertAlmostEqual(..., delta=X)` grows `X`, or `pytest.approx(x, rel=Y)`/`abs=Z` grows. |
| `TAUTOLOGY_INTRODUCED` | A real check is replaced by an always-true one (`assert True`, `self.assertTrue(True)`, `assert 1 == 1`). |

`same_session_risk(implementation_changed, test_softened)` names the
exact compound condition the codelab warns about: an implementation
change AND a test-softening finding together. Either half alone is
routine — a legitimate implementation PR with no test changes, or a
legitimate test update by itself. The compound case is what a dev/QA
session split (or this gate) exists to catch.

## Usage

```python
from test_integrity_guard import compare_test_files, same_session_risk

report = compare_test_files(before_src, after_src)
if not report.is_clean:
    print(report.summary())

if same_session_risk(implementation_changed=True, test_softened=not report.is_clean):
    # block the merge, or route to an independent reviewer
    ...
```

## Proven against the real scenario, not just isolated patterns

`TestGoogleCodelabScenario` reproduces a realistic multi-finding diff
matching the codelab's own named risk: a single session implements an
order-history API endpoint and, in the same diff, drops one assertion
from the pagination test, skips the auth test ("flaky in CI"), and
widens a latency test's tolerance by 50x — three distinct, correctly
identified findings in one pass.

26/26 tests pass, including a dedicated discrimination suite proving
the module never flags a test that got **stricter** (more assertions, a
tighter tolerance, a removed skip marker) — the same "only loosening
counts" discipline this project's other claim-direction checkers follow
(`listicle-integrity-checker`'s star-count-decrease check,
`partial-capture-count-check`'s `OVERSHOOT` vs `CONTRADICTED`
distinction). No bug found in this build's own first draft, stated
plainly rather than manufactured.

## Deliberately not built

- Diffing non-Python test files (JS/TS/Java/Go test syntax) — the
  underlying pattern (fewer real checks, a loosened tolerance, a skip
  marker, a tautology) generalizes, but each language needs its own
  parser; this build covers the one language every other test suite in
  this project already uses.
- Wiring this into a real `PreToolUse`/pre-commit hook the way
  `agent-write-scope-guard` wires its own check — this module is the
  comparison logic; hooking it to a specific CI/git-hook surface is a
  separate, smaller follow-up left as a named next move rather than
  bundled in speculatively.
- Detecting softening via a live git diff of a real repository (this
  module takes two source strings directly, the same "caller supplies
  what it already knows" discipline this project's other diff/claim
  checkers follow) — wiring it to `git show HEAD~1:path` vs the working
  tree is a thin, separate integration, not core logic.

## `independent_verification_check.py` — a second module, added when a fuller version of the same article arrived

A fuller version of the same source article (same title, same author)
was pasted again in full, confirmed genuinely fuller rather than
identical (new sections: "Factory Engineering," the Software Factory
Technology Stack, an 11-stage end-to-end workflow, a Phase 1-7
implementation roadmap, a "Measuring the Performance" metrics section,
and "Architectural Challenges and Trade-offs"). Full reconciliation in
`/notes/agentic-software-factories-analysis.md`'s Addendum.

Two of the article's own sentences, read together, named a second gap
this build didn't yet cover:

> "A critical implementation detail is that the Reviewer should not
> simply receive the Executor's explanation and trust it."

> "Correlated agent failures: Multiple agents using the same model and
> context may share the same incorrect assumptions. Independent
> verification requires genuinely separate evidence and validation
> paths, not merely another agent agreeing with the first."

Checked `/builds/` again before writing this: `defender-loop-verifier`'s
"independent" check re-executes one specific proof-of-concept to
confirm a crash claim — a different mechanism (re-detonating one
thing), not a comparison of two parties' evidence sets. Nothing in this
project checked whether a review step's own evidence genuinely differs
from what the thing it's reviewing already produced.

`check_independent_verification(record)` classifies a
`VerificationRecord` (an implementer's evidence list + a reviewer's
evidence list, each item tagged `CLAIM` / `ARTIFACT_READ` /
`EXECUTED_CHECK` with a `(tool, target)` pair for executed checks) into
one of three verdicts: `NO_INDEPENDENT_EXECUTION` (the reviewer never
ran anything — pure claims or re-reads of the implementer's own
artifacts), `DUPLICATE_CHECK_NOT_INDEPENDENT` (the reviewer ran
something, but every executed check matches a `(tool, target)` pair the
implementer already ran and reported on — re-running an identical
deterministic check against an unchanged target surfaces nothing new,
the exact correlated-failure risk the article names), or
`GENUINELY_INDEPENDENT` (at least one reviewer check used a different
tool, a different target, or both).

Deliberately narrow, stated in the module's own docstring: this is not
a semantic correctness checker — it cannot tell whether a review's
*conclusion* is right, only whether the review touched at least one
piece of evidence the implementation didn't already supply.

11/11 new tests pass, including `TestGoogleCodelabCorrelatedFailureScenario`
(a same-session "reviewer" that only re-reads its own diff and asserts
correctness — flagged `NO_INDEPENDENT_EXECUTION` — versus the codelab's
own actual fix, a separate QA session running a distinct test suite —
correctly `GENUINELY_INDEPENDENT`) and a discrimination test proving a
duplicated check alongside a real independent one still correctly
resolves to `GENUINELY_INDEPENDENT` rather than being poisoned by the
duplicate. No bug found in this module's own first draft. Both
pre-existing test files in this build re-run to confirm zero
regression — 37/37 total across all three files, up from 26.
