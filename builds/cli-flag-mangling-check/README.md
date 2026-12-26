# CLI flag mangling check

A standalone, dependency-free Python module that flags when a document's
code blocks show the "`--flag` became `- flag`" corruption — a long
double-hyphen CLI flag rendered with a space inserted where the second
hyphen should be — recurring across multiple, otherwise-unrelated
commands. Built from a real finding in "The Complete DevOps Learning
Hub" (devopslesson.com's own Medium index article), analyzed in
`/notes/devops-learning-hub-analysis.md`.

## What was found

The article's own multi-stage Dockerfile and `.gitlab-ci.yml` snippets,
as received in this session, show:

- `COPY --from=build /app/dist ./dist` rendered as
  `COPY - from=build /app/dist ./dist` (twice)
- `HEALTHCHECK --interval=30s --timeout=3s` rendered as
  `HEALTHCHECK - interval=30s - timeout=3s`
- `trivy image --exit-code 1 --severity HIGH,CRITICAL $IMAGE` rendered
  as `trivy image - exit-code 1 - severity HIGH,CRITICAL $IMAGE`

Confirmed by actually parsing both the as-received and a corrected
version with real parsers, not eyeballed: `dockerfile-parse` shows
`COPY - from=build ...` tokenizes as a `COPY` instruction with literal
source paths `-`, `from=build`, `/app/dist` — never a `--from` flag at
all, so the multi-stage copy this Dockerfile exists to demonstrate would
not actually happen if run as given.

One typo in one command wouldn't be worth a detector. The same exact
substitution recurring **6 times, across 2 independent code blocks and
3 unrelated commands** (Docker's `COPY`, Docker's `HEALTHCHECK`, and
Trivy's CLI) is real evidence of a systematic transcription or rendering
artifact — most likely a markdown "smart dash" conversion somewhere in
how this text reached this session, not three independent authoring
mistakes. Reported plainly as a finding about **the text as received**;
confirming whether the live, rendered Medium page shows the same thing
would need a direct fetch of `medium.com`, which is blocked from this
sandbox (the standing egress restriction this project has documented for
dozens of other domains).

## The mechanism

`check_dash_mangling(code_blocks, min_occurrences_for_systematic=3)`
scans caller-supplied `CodeBlock(label, text)` objects — never raw
prose, which uses " - " as an ordinary dash constantly (this very
article's own bullet descriptions do it dozens of times) — for the
regex shape `\s-\s<lowercase-word>(=value)?`, deliberately requiring a
real word of 3+ letters so a genuine single-letter short flag (`-t`,
`-v`) or a capitalized comment divider (`# - - Build stage - -`) never
false-positives.

Three verdicts:

- `CLEAN` — nothing found.
- `ISOLATED_OCCURRENCE` — found, but confined to one block below the
  count threshold. Consistent with one real typo, not yet systematic.
- `LIKELY_SYSTEMATIC_MANGLING` — the count threshold is reached, **or**
  the occurrences spread across 2+ different blocks even below the
  threshold (two independent commands breaking the same way is stronger
  evidence than one command breaking twice).

## Proven against the real case

14/14 tests pass. Run directly against the real as-received Dockerfile
and `.gitlab-ci.yml` text: 6 occurrences, `LIKELY_SYSTEMATIC_MANGLING`.
Run against the identical commands with real double-hyphen flags
restored: `CLEAN`, zero false positives. Run against the article's real
bash backup script (which uses genuine single-letter flags like `-C`,
`-czf`, `-mtime +7`): `CLEAN`. Run against the article's own two
Dockerfile stage-divider comments (`# - - Build stage - -`): `CLEAN`,
correctly distinguishing a capitalized English phrase from a lowercase
flag name. A single-letter short flag with stray spacing (`ls - l`) is
also correctly never flagged — the detector only targets word-shaped
long-flag names.

**One real bug found and fixed on the first test run, in this round's
own test fixtures, not the module**: two discrimination tests used
`"rm"` as a stand-in mangled flag name, which is only 2 letters — below
the regex's deliberate 3-letter minimum for a plausible long-flag name.
Fixed by using a realistic 3+ letter flag name (`force`) instead of
loosening the regex, since the 3-letter minimum is itself a deliberate
design choice stated in the module's own docstring.

## Deliberately not built

- Auto-detection of *which* code blocks in a document are code (this
  module takes caller-identified code blocks as input, the same
  "caller supplies what it already knows" discipline as
  `pitch_cost_disclosure_check`'s feature keyword and
  `assessment.AssessmentRequest.gate_declined_scopes`). Guessing at
  code-block boundaries from raw markdown would risk false positives
  on ordinary prose.
- Detecting the mirror-image corruption (em-dash/en-dash replacing a
  single hyphen, or other markdown "smart typography" substitutions
  beyond the specific "--flag became ' - word'" shape this round
  actually found) — a real, related family of corruption, left as a
  named next-move rather than built speculatively.
- A live fetch of the Medium article to confirm whether the corruption
  exists on the rendered page itself (blocked — `medium.com` is on this
  project's standing list of unreachable domains).
