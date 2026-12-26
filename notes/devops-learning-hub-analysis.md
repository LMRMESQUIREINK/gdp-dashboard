# Analysis: "The Complete DevOps Learning Hub" (devopslesson.com, Medium)

Source: a pasted Medium article, "The Complete DevOps Learning Hub —
200+ Practical Guides for Cloud, Infrastructure, Automation & Databases
(2026 Edition)" (DevopsLesson, Aug 15 2026) — a master index of ~130
individual tutorial pages on the author's own site, devopslesson.com,
organized into 15 topic sections (Linux, Networking, Git, Shell
Scripting, Docker, Kubernetes, Terraform, Ansible, CI/CD, AWS, Azure,
Monitoring, DevSecOps, Databases, SRE), plus cheat sheets, interview-prep
links to other Medium posts, certification links, a roadmap, and five
real infrastructure-code snippets (bash, Dockerfile, Kubernetes YAML,
Terraform, `.gitlab-ci.yml`).

## Measured first

Saved the complete pasted text to a file and measured it directly
(`wc`, `grep`) rather than trusting the article's own self-description:
366 lines, 3,347 words, 37,721 characters. 233 total markdown links.
140 point at `devopslesson.com` — of those, 135 are `/tutorials/...`
pages (the actual individual guides) and 5 are `/tools/cheatsheets/...`
pages (a separate section the article itself distinguishes from
"guides"). Deduplicating (seven pages are deliberately cross-linked
from two different topic sections — e.g. "AWS VPC networking" appears
under both Networking and AWS — reasonable editorial cross-referencing,
not padding): **128 unique `/tutorials/...` guide pages**, 133 if the 5
cheat sheets are folded in too. 72 links point at genuine external
official documentation (Cloudflare, AWS, Kubernetes, NGINX, Ansible,
Prometheus, Grafana, PostgreSQL, etc.) and 20 point at other Medium
articles, apparently by the same author/network.

## The central finding

The article's own headline claims **"200+ Practical Guides."** A direct
count of the complete pasted text — not an excerpt, not a partial
capture — finds 128 unique guide pages (133 including cheat sheets),
both well short of 200. This isn't a partial-capture situation the way
several earlier rounds in this project have hit (a screenshot with a
visible scroll cutoff, a PDF with a skipped page range) — the full
article was pasted and saved, so there is nothing left uncaptured that
could explain the shortfall. Run through this project's existing
`/builds/partial-capture-count-check/check_count_claim(claimed_count=200,
confirmed_count=128, capture=CaptureEvidence(is_partial=False))`: a
clean `CONTRADICTED`, with zero code changes needed.

## A cross-surface spread, checked with real caution about what's confirmed

`devopslesson.com` itself is fully blocked from this sandbox — confirmed
two independent ways: a direct `curl` returned `403 connect_rejected`
at the egress-proxy level, and a dedicated `web-fetch` agent dispatch
against both the homepage and the `/tutorials` index page failed with
`getaddrinfo ENOTFOUND`, extending this project's long-documented
blocked-domain list to this site. Via web search instead (not an
independent primary-text fetch, reported as such): the site's own
current homepage is said to list "free tutorials 250+ in-depth
guides" — a real, unreconciled 50-count spread against this article's
own dated (Aug 15, 2026) "200+" headline. The more charitable, and
probably more likely, explanation is ordinary growth: this project has
found the same "a repo or site outgrew an earlier article's own
snapshot" pattern before (`bytedance/deer-flow`'s star count,
`morluto/rea`'s star count, the Colibrì model list), and a learning
site that's been live and updating since this article's August
publication date plausibly grew by 50 guides in the months since.
Reported as a real finding, not an accusation.

A third figure the same search surfaced — the site's own `/tutorials`
index page reportedly showing "8 tutorials · 6 in progress" — was
**deliberately excluded** from the cross-surface comparison. That reads
as a different content type entirely: a small number of structured,
multi-lesson "tutorial series" or interactive courses, distinct from
the ~130 flat, individually-linked article-style guides this specific
Medium hub indexes. Forcing a numeric comparison between two different
metrics just because both use the word "tutorial" would be exactly the
kind of manufactured mismatch this project's own `check_cross_surface_
counts()` avoids by requiring the caller — who can actually read both
claims — to judge whether they describe the same thing, never inferring
it automatically. Run through
`/builds/self-pitch-fact-check/check_cross_surface_counts()` with just
the two genuinely comparable figures (this article's 200+ and the
homepage's 250+): a clean, real spread of 50, correctly flagged
`unreconciled` since neither source cross-references the other, with
zero code changes needed there either.

## A real, demonstrated code-snippet defect — with the right caution about where it lives

The article's own multi-stage Dockerfile and `.gitlab-ci.yml` snippets,
**as received in this session**, show the same corruption three times
across two otherwise-unrelated commands: `COPY --from=build` renders as
`COPY - from=build` (twice), `HEALTHCHECK --interval=30s --timeout=3s`
renders as `HEALTHCHECK - interval=30s - timeout=3s`, and
`trivy image --exit-code 1 --severity HIGH,CRITICAL $IMAGE` renders as
`trivy image - exit-code 1 - severity HIGH,CRITICAL $IMAGE` — a
double-hyphen flag rendered with a space where the second hyphen
belongs, six occurrences in total. Confirmed by actually parsing the
text with real tools rather than eyeballing it: `dockerfile-parse`
shows `COPY - from=build /app/dist ./dist` tokenizes as a plain `COPY`
instruction with literal source paths `-`, `from=build`, `/app/dist` —
never a `--from` flag at all, so the multi-stage copy this Dockerfile
exists to demonstrate would not actually happen if built as given.

The article's own correctly-formed snippets were checked too, for a
fair comparison: the bash backup script passes `bash -n` cleanly and
follows real best practice (`set -euo pipefail`, a 7-day retention
cleanup, temp-file removal); the Kubernetes Deployment+Service manifest
and the rest of the `.gitlab-ci.yml` parse as valid, well-formed YAML;
the Terraform snippet parses as valid HCL2 and correctly avoids a
classic beginner mistake (hardcoding the `backend "s3"` block's
`region` rather than trying to reference `var.region`, since Terraform
backend blocks cannot interpolate variables) — credited directly rather
than only hunting for faults.

**Attribution handled carefully**: this sandbox has no working Docker
daemon (`ulimit: error setting limit (Operation not permitted)` when
attempting to start one — a sandbox restriction, not a finding about
the article), so the exact Docker/Trivy error text a live build would
produce couldn't be captured; the finding rests on direct, confirmed
parsing instead. And `medium.com` itself is on this project's standing
blocked-domain list, so whether the *live, rendered* article shows this
same corruption in its own displayed code block couldn't be checked
directly either. The identical "--" became " - " substitution recurring
across three independent commands in two different code blocks is
strong evidence of a systematic transcription or rendering artifact
(most plausibly a markdown "smart dash" conversion somewhere in the
pipeline that produced the text as it reached this session) rather than
three unrelated authoring typos — reported as a finding about **the
text as received**, not a confident claim about what Medium's own page
renders.

## Checked `/builds/` first

Two of the three findings fit existing, already-tested mechanisms
exactly, with zero code changes: the headline-vs-body count mismatch is
`partial-capture-count-check`'s `check_count_claim()` (a fourth real
case for that build, joining the ReStructure AI, OSS Agent Stack, and
Codex rounds); the cross-surface spread is `self-pitch-fact-check`'s
`check_cross_surface_counts()` (a ninth real case for that build). The
third finding — the identical CLI-flag mangling recurring across
multiple commands and code blocks — was genuinely new (grepped
`/builds/` for "dash", "mangl", "flag": nothing matched).

## Built

`/builds/cli-flag-mangling-check/` — `check_dash_mangling(code_blocks,
min_occurrences_for_systematic=3)` scans caller-supplied code blocks
(never raw prose, which uses " - " as an ordinary dash constantly — this
very article's own bullet descriptions do it dozens of times) for a
long flag rendered as `- word` instead of `--word`, requiring a real
3+-letter lowercase word so a genuine short flag (`-t`) or a capitalized
comment divider (`# - - Build stage - -`) never false-positives. Three
verdicts: `CLEAN`, `ISOLATED_OCCURRENCE` (below threshold, confined to
one block — could be one real typo), and `LIKELY_SYSTEMATIC_MANGLING`
(threshold reached, or spread across 2+ blocks even below it — two
independent commands breaking the same way is stronger evidence than
one command breaking twice). 14/14 tests pass, run directly against the
real as-received Dockerfile/`.gitlab-ci.yml` text (6 occurrences,
correctly `LIKELY_SYSTEMATIC_MANGLING`) and the same commands with real
double-hyphen flags restored (zero occurrences, `CLEAN`), plus the
article's own clean bash script and Dockerfile comments as negative
controls. **One real bug found and fixed on the first test run, in
this round's own test fixtures, not the module**: two discrimination
tests used `"rm"` (2 letters) as a stand-in mangled flag, below the
regex's deliberate 3-letter minimum — fixed by using a realistic
3+-letter flag name instead of loosening the regex.

## Deliberately not built

A live fetch of the Medium article or the devopslesson.com homepage/
`/tutorials` page to independently confirm either the code-rendering
question or the real current guide count (both domains confirmed
blocked from this sandbox by direct `curl` and a dedicated `web-fetch`
agent dispatch); a general detector for every kind of markdown "smart
typography" substitution beyond the specific "--flag became ' - word'"
shape this round actually found and could demonstrate with real
parsers.
