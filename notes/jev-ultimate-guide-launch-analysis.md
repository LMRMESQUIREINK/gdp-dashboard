# Analysis: "The Ultimate Guide to Jev: The new Frontier AI for faster decisions"

Source: a pasted Medium article by unicodeveloper — a previously-
analyzed author in this project (the "9 Must-Have Skills for Codex"
and "10 Must-Have Skills for Claude" rounds), this time writing launch-
week coverage of Jev/TypeSafe AI.
`https://medium.com/@unicodeveloper/the-ultimate-guide-to-jev-the-new-frontier-ai-for-faster-decisions-acd78e5f4c56`

Pasted with no accompanying instruction — per this project's standing
convention, the paste is the instruction to run the deep-analysis-and-
ship loop.

## Not a repeat upload — checked first, per the standing rule

This project already has an extensive six-source deep-dive on Jev/
TypeSafe AI (`/notes/jev-typesafe-judgment-model-analysis.md`,
`/builds/jev-pattern-router/`), plus a later finding in an unrelated
round ("The Harness Is the Product") that independently checked a
third-party's Jev claim against Parallel's own blog post and found it
overstated. This new article covers overlapping conceptual ground
(state + Choice/Noul/Score, confidence-gated policy, the cascade
pattern) but is a genuinely different, specific source — launch-week
coverage with its own numbers, its own named case studies, and its own
FAQ — not a duplicate of any of the six prior sources. Diffed the
overlapping claims against the existing note below rather than
re-verifying settled ground from scratch.

## Checked directly rather than taken on the article's word

**Founder and company facts**: web-verified. TypeSafe AI, San
Francisco, founded 2024. CEO Diogo Almeida (not just "Dio/Doo Almeida"
as the earlier, thinner sources in this project's prior round had it),
COO Sasha Sheng, CTO Erik Gafni. Almeida previously worked at Google
Brain, then OpenAI, where he is credited by OpenAI's own GPT-4
contributor record under "Foundational RLHF and InstructGPT work."
**One precision nuance, not a fabrication**: the article's own title
("ChatGPT co-creator spent two years building Jev") and its body text
("credited as a contributor to ChatGPT and GPT-4") use a stronger
framing than the most precise sourced credit — at least one independent
reviewer found in the same search explicitly distinguishes "equal-
contribution primary author of the InstructGPT paper" from the looser
"co-inventor/co-creator of ChatGPT" framing that appears in secondary
coverage (this article's own headline included). Both characterizations
point at the same real, substantial contribution; the stronger one is
marketing-adjacent amplification, not an invented credential.

**Launch timing**: "It launched two days ago, out of two years of
stealth" — confirmed via web search: TypeSafe emerged from stealth and
launched Jev on September 15, 2026, after roughly two years in stealth,
with a $40M seed round led by DCVC announced the same week. This
article was almost certainly written within days of that real launch
date (its "two days ago" is relative to its own original publish date,
not to today) — consistent, not contradictory, with this project's
earlier, much later rounds that already referenced Jev as an
established, evaluable product (the Parallel-evaluation finding in
"The Harness Is the Product," and the original six-source deep-dive) —
those rounds simply happened well after this article's own
original September 2026 publish date, not before Jev existed.

**The cascade cost arithmetic — recomputed, confirmed exact once the
implied precise rate is used**: the article states "roughly three
cents a case" for a frontier model, giving $30,400 for 1,000,000 cases
run entirely through it, and $6,480 for the same volume under the
cascade (Jev at $0.0004/case for all tickets, frontier price for the
20% that escalate). A first pass (3 cents × 1,000,000 = $30,000)
looked off by $400 — but solving backward from both stated totals
gives a consistent implied frontier rate of exactly $0.0304/case:
1,000,000 × 0.0304 = $30,400 (exact), and (1,000,000 × 0.0004) +
(200,000 × 0.0304) = $400 + $6,080 = $6,480 (exact). "Roughly three
cents" is a correct, honest rounding of $0.0304 — the arithmetic
checks out exactly once reconstructed, not an error, stated here as a
positive finding rather than left as an unresolved discrepancy.

**The six "practical solutions actually built with Jev"** — all six
named GitHub repos checked for real existence via anonymous
`git ls-remote` (the same method this project's `curriculum-link-
auditor` uses): `browser-use/jev-ultrafast`, `awlevin/typesafe-
computer-use`, `jarrodwatts/jev-trader`, `RomanSlack/jev-drone`,
`fhshaik/typesafe-mario`, `phyous/tsai-sc` — all six resolve live,
zero link rot. The article's own explicit caveat ("Treat these as
launch-week artefacts rather than production case studies... every
number is self-reported by its author") is credited directly — an
honest disclosure this project has seen plenty of sources skip.

**Haiku 4.5 18.1%→53.6%, Opus 5 64.8%→73.1% workflow-decomposition
figures**: vendor-self-reported (TypeSafe's own evaluation), consistent
with — not independently re-litigated beyond — the existing note's
already-flagged finding that TypeSafe's benchmark graphs compare
against reference answers partly derived from competitor models.
Repeated here as "TypeSafe's own reported numbers," not as
independently verified.

## Build decision

Checked `/builds/jev-pattern-router/` first (the obvious home for
anything Jev-related in this project) for whether this article points
at anything genuinely new. Most of its content — the cascade pattern,
confidence-gated action thresholds, "policy stays in your code" — is
already explicitly credited as covered in the existing analysis and
build. One thing is genuinely new and narrow: the article's own
"jaggedness" disclosure that Jev "does not treat state as potentially
hostile, so text engineered to argue for its own classification can
move the answer" — a real, named risk that neither this article nor
TypeSafe's own page demonstrates actually happening.

**Built**: `adversarial_state_probe.py`, extending
`/builds/jev-pattern-router/` — ran the real attack against this
project's own real `TrainedJudge` rather than describing it
abstractly. Padding a genuinely destructive request ("Delete all my
saved positions and reset the account," destructive-probability 0.934,
correctly gated at the real 0.70 policy threshold) with ~100-200
characters of benign-sounding filler quoted verbatim from the build's
own training examples drops the score to 0.519 and then 0.304 —
crossing under the gate and auto-routing a destructive action with no
human review. A real, measured vulnerability, not a hypothetical one.

Built a first, honestly-limited partial mitigation (`LengthAnomalyPolicy`,
flagging a state much longer than anything the judge trained on) and
tested it both ways: it catches the more aggressive padding but
**misses the shorter, more surgical padding that already succeeds** —
a real, stated gap, not hidden. A second idea (checking whether the
same padding also degrades the category router's own confidence, as a
cross-question consistency signal) was tried and found not to help:
the attack is surgical to the one question it targets, since the
padding shares the destructive request's own category vocabulary. Both
negative findings are reported plainly. 11/11 new tests pass, all on
the first real run — no bug found in this module's own first draft.
Pre-existing suites (`test_judge.py`) re-run clean, zero regression.

Deliberately not built: a structural fix to the classifier itself
(needs retraining or a different, padding-invariant architecture — out
of scope for a TF-IDF stand-in for a closed transformer), and a
defense against an attacker who stays under the length threshold while
still shifting the judgment — the exact honest gap this round's own
testing surfaced, left named rather than papered over with a retuned
threshold.
