# label-referent-resolver

A small, dependency-free Python module that resolves whether a bare,
unlinked descriptive label — "PM Skills," "Claude SEO," "Google Workspace
CLI" — names one real, uniquely-identifiable GitHub project, or is
genuinely ambiguous across several independently-authored real projects
that happen to share the label.

## Where this came from

A pasted screenshot of "12 GitHub Skills That Turn Claude Code Into an
Entire Company" (Adarsh Subham, Medium) shows an org-chart infographic: 12
roles (Co-founder, Product manager, Designer, Design director, Marketing
team, SEO agency, Sales team, Support desk, Legal desk, Executive
assistant, Company brain, The C-suite), each attached to a short tool name
and a specific GitHub star count, totaling a claimed "700K+ GitHub stars."
The Medium article itself and a found mirror (`contardi.eu`) were both
unreachable from this sandbox (`getaddrinfo ENOTFOUND`, the same
egress-restriction class documented throughout this project for dozens of
other domains), so every figure below was verified directly against the
image (cropped and upscaled 4-20x with ImageMagick for legibility) and
independent web search, not the article's own prose.

## What checking the 12 entries actually found

Three of the twelve roles map to one real, famous, singular project each,
and checking their claimed star counts against independently-dated sources
on or near the infographic's own stated check date (14 Dec 2026) found
**near-exact matches**:

| Role | Label | Claimed | Independently verified | Date |
|---|---|---|---|---|
| Co-founder | gstack (Garry Tan) | 144,000 | 142,958 (GitRanks) | Dec 14, 2026 — same day |
| Design director | Impeccable (`pbakaus/impeccable`) | 126,000 | ~126,300 (back-calculated from Star History's 129.2k on Dec 21 minus that week's ~2.9k growth) | Dec 14, 2026 |
| Marketing team | Marketing Skills (`coreyhaines31/marketingskills`) | 66,000 | 67,017 (GitRanks) | Dec 18, 2026 — after the check date, consistent with real growth |

`gstack` itself was cloned and read in full for this round: MIT-licensed,
copyright Garry Tan (2026) — the attribution is accurate. Its own README
discloses an unusually rigorous public self-benchmark ("We test gstack in
public against the same model without it, and remove skills that lose")
with five named skills genuinely removed on honestly-reported, confidence-
interval-bearing evidence, including one case where the plain baseline
*tied or slightly beat* gstack itself (82 of 120 bugs fixed with the skill
against 83 of 120 without) — a level of public self-critique this project
has credited before (Jev's Bitcoin test, i-have-adhd's honest FAIL gate)
and a real, independent instance of the same destructive-command-guard
mechanism this project's own `/builds/claude-code-mods/blast-radius`
builds, with real production replay numbers (930 of 948 known-destructive
commands caught; 981 of 253,084 known-harmless commands false-positived).
The repo's own self-reported skill count — "all 64 shipped top-level
skills" — was independently re-derived by directly counting `SKILL.md`
files in the clone (65 total, with the docs explicitly tracking the root
`/gstack` router skill separately from "the 64" — an exact match once
that stated exclusion is applied), resolving three conflicting secondary-
source skill counts (35, 31, 23) found via web search as stale snapshots
of a fast-moving project (VERSION 1.115.0.0 at clone time), not disputed
analyses.

**One role has a real, substantial count mismatch, not a timing artifact**:
"Designer" claims "UI UX Pro Max" at 104,000 stars, but a dated source
puts the real `nextlevelbuilder/ui-ux-pro-max-skill` count at **163,486 on
Dec 14, 2026** — the exact stated check date, not a different snapshot
that growth could explain. That is a ~36% understatement on the
infographic's single flagship "Designer" entry, the same direction (and a
similar order of magnitude) this project's own earlier round on the same
repo found for a *different* article's claimed style/palette/font-pairing
counts (`/notes/10k-website-claude-code-analysis.md`) — a second,
independent instance of this one repo being undercounted by a source
describing it.

**Three roles use bare, generic labels that match several real,
independently-authored projects with no single canonical one**, making
their attached star-count claims unverifiable by construction, a
different finding from "wrong":

- "SEO agency" / Claude SEO (claimed 36,000): at least 8 real, separately-
  authored repos share the concept (`davidamom/claude-seo`,
  `rudycelekli/claude-seo`, `dajiaohuang/claude-seo`,
  `AgriciDaniel/claude-seo`, `arnoldwender/claude-seo`,
  `threadali/claude-seo-agency`, `seranking/seo-skills`,
  `Bhanunamikaze/Agentic-SEO-Skill`), several of them literal forks of one
  another with drifting self-reported sub-skill/sub-agent counts (one,
  `AgriciDaniel/claude-seo`, was independently indexed at three different
  counts — 25+18, 26+19, and 30+20 sub-skills/sub-agents — across
  different crawl snapshots of the *same* repo).
- "Executive assistant" / Google Workspace CLI (claimed 33,000): the
  sharpest case. One real candidate, the official `googleworkspace/cli`
  (confirmed to exist via `git ls-remote`), has an independently-reported
  star count of 32,894 — a near-exact match to the claim. But a bare
  search for the same label also surfaces a completely different,
  structurally unrelated real candidate: a `google-workspace-cli`
  sub-skill folder inside `alirezarezvani/claude-skills`, a large,
  separate, 435-skill marketplace (see below) — plus a third, tiny,
  genuinely unrelated project at 13 stars. A close numeric match to one
  candidate does **not** by itself resolve a bare label when other
  structurally different real candidates exist for it; this module is
  built to say so rather than quietly pick the convenient match.
- "Product manager" / PM Skills (claimed 29,000): at least 7 real,
  separately-authored repos (`product-on-purpose/pm-skills`,
  `aroyburman-codes/pm-skills`, `pratikshadake/claude-product-management-
  skills`, `Mehdibargach/claude-code-pm-skills`, `Digidai/product-manager-
  skills`, `rampstackco/claude-skills-pm`, `aminerhanemi/pm-skills`).

**One role resolves uniquely via a distinctive qualifier, with a separate,
secondary finding about the matched repo itself**: "The C-suite" / "Claude
Skills · 435" (claimed 31,000) is distinctive enough (the "435") to name
exactly one real repo, `alirezarezvani/claude-skills` — whose own
`CLAUDE.md` states "435 production-ready skills... 21 domains" as of
Dec 3, 2026, even though that same repo's public GitHub title/description
is stale at "410" skills. That is a cross-surface mismatch *within* the
one matched repo, a different kind of finding from whether the label
resolves — already covered by this project's existing
`/builds/self-pitch-fact-check/`, not rebuilt here.

**A real cross-role overlap, found only by reading two labels' candidate
lists together**: one of "PM Skills"'s own real candidates,
`rampstackco/claude-skills-pm`, describes itself in its own GitHub
description as "a PM-focused 12-skill curated subset of claude-skills" —
i.e. a subset of the *same* `alirezarezvani/claude-skills` marketplace
matched for the separate "The C-suite" role. The infographic presents
"Product manager" and "The C-suite" as two unrelated departments with two
separate, unreconciled star-count claims (29,000 and 31,000), when at
least part of what backs one may be drawn from the other.

## What was checked and not built from

`anthropics/knowledge-work-plugins` (Apache 2.0, confirmed real via clone)
is the genuine source behind the infographic's three "Anthropic plugin —
OFFICIAL" rows (Sales team, Support desk, Legal desk): its real README
states "We're open-sourcing 11 plugins," with `sales/`, `customer-
support/`, and `legal/` as three distinct, separate plugin directories —
so unlike the "Google Workspace CLI" case, these three rows correctly
reflect three genuinely distinct official plugins, not one repo triple-
counted. That same repo *also* ships an official `marketing/` and
`product-management/` plugin of its own — yet the infographic chose
third-party tools (Marketing Skills, PM Skills) for exactly those two
roles while using Anthropic's own official plugin for Sales/Support/
Legal, with no stated reason visible from what's observable. Noted as an
internal inconsistency in the source, not something this module checks.

## Checked `/builds/` first

`skill-repo-registry-check` checks whether an install command names the
*wrong* repo for an *already-identified* skill (one canonical identity is
assumed known going in). `curriculum-link-auditor` and
`listicle-integrity-checker` check a claim against one already-linked
repo's real README, or across several dated snapshots of the same
curated list. `self-pitch-fact-check`'s `check_cross_surface_counts()`
checks one entity's own self-description across several self-published
surfaces. `partial-capture-count-check` checks a count claim against an
already-confirmed count with explicit partial-capture evidence. None of
them handle the case this round surfaced: a bare label with **no repo URL
at all**, where the first question isn't "is the number right" but "does
this label even name one specific project."

## The mechanism

`label_referent_resolver.py`:

- `Candidate(name, stars=None, note="", same_entity_as=None,
  subset_of=None)` — one real project the caller found that could
  plausibly be what a label refers to. The module never calls a search
  engine itself; the caller supplies what it already found (the same
  discipline as `pitch_cost_disclosure_check`'s caller-supplied feature
  keyword, or `orchestrator-evaluator-primitives`' caller-supplied
  `evaluate_fn`) — deciding whether two name-strings are "the same
  project" needs semantic judgment this module shouldn't fake.
- `resolve_label_referent(label, claimed_stars, candidates,
  tolerance_pct=0.15)` → a `ReferentResolution` with one of three
  verdicts:
  - `NO_CANDIDATES_FOUND` — nothing plausible located at all.
  - `UNIQUELY_IDENTIFIED` — exactly one distinct real project matches
    (after collapsing any candidates the caller has explicitly marked
    `same_entity_as` each other — e.g. two aggregator pages reporting
    different counts for the literal same repo). If a star count is
    available, it's checked against the claim within `tolerance_pct`
    (default 15%, loose enough to absorb ordinary organic growth between
    a stated check date and independent re-verification, tight enough to
    still catch a real, substantial gap) and reported as a match,
    overstatement, or understatement — with direction always named, per
    this project's standing discipline.
  - `AMBIGUOUS_MANY_CANDIDATES` — two or more genuinely distinct real
    projects remain after collapsing duplicates. The claim is reported as
    unverifiable by construction, never as wrong.
- `find_cross_label_overlaps(resolutions: dict[str, ReferentResolution])`
  — scans several labels' resolutions together for a candidate the
  caller has marked `subset_of` OR `same_entity_as` another label's
  matched project, flagging the pair as a possible shared-source
  overlap. Each `OverlapFinding` carries a `relationship` field naming
  which of the two it was: `subset_of` says a separate, smaller project
  is a curated subset of the other; `same_entity_as` says there is no
  second project at all — it is the identical repository, just found and
  listed under a different descriptive name. Extended from an earlier
  round that only checked `subset_of` (see "Same-day move" below) — a
  within-label `same_entity_as` reference, used elsewhere to collapse
  two aggregator readings of one repo before judging ambiguity, is NOT
  reported here; only a reference crossing into a different label's own
  matched project counts.

## Proof

`test_label_referent_resolver.py` — 42/42 checks pass on the real run
(up from 35), every fixture drawn from this round's own real research,
not synthetic data: the three near-exact matches, the one real
substantial mismatch (UI UX Pro Max), the two genuinely ambiguous cases
(Claude SEO, Google Workspace CLI — the latter proving a close numeric
match to one candidate doesn't by itself resolve ambiguity), the one
uniquely-resolved-via-distinctive-qualifier case (Claude Skills · 435),
TWO real cross-label overlaps now — PM Skills / Claude Skills · 435 via
`rampstackco/claude-skills-pm`'s real `subset_of` relationship, and
Google Workspace CLI / Claude Skills · 435 via the real
`same_entity_as` relationship (a `google-workspace-cli` sub-skill
folder that is not a separate repo at all, just a part of
`alirezarezvani/claude-skills` found under a different name) — plus
structural discrimination tests (no candidates, no claim given,
overstatement direction, same-entity collapse, an exact-boundary
tolerance check proving the threshold is real rather than cosmetic, a
5-candidate spread staying ambiguous, a clean negative control proving
the overlap finder doesn't fire without a real relationship, and a
second negative control proving a within-label `same_entity_as`
reference — used for duplicate collapsing — is never mistaken for a
cross-label overlap). No bug was found in this module's own first
draft, or in extending `find_cross_label_overlaps` to `same_entity_as`
later — stated plainly rather than manufactured.

## Deliberately not built

A live web-search backend wired directly into this module — the
candidate-gathering step stays the caller's job, same discipline as
every other caller-supplies-what-it-knows mechanism in this project.
A semantic "are these two name-strings the same project" classifier —
`same_entity_as`/`subset_of` are explicit, caller-stated facts, not
inferred ones, since getting that inference wrong silently would be
worse than requiring it to be stated.

## Three suggested next moves

- **Same-day, done**: wired `resolve_label_referent` into
  `/builds/listicle-integrity-checker/` as a fourth check alongside its
  existing self-referential-ranking and metric-drift detectors — see
  that build's own README for the write-up (`Entry.candidates`, the
  real `gstack`/UI-UX-Pro-Max/Claude-SEO cases reproduced through it).
- **Within a week, done**: extended `find_cross_label_overlaps` to also
  flag a `same_entity_as` relationship *across* labels, with each
  `OverlapFinding` now naming which of `subset_of`/`same_entity_as` it
  found — proven against the real Google Workspace CLI /
  Claude Skills · 435 case (a `same_entity_as` reference to a sub-skill
  folder that isn't a separate repo at all), plus a negative control
  proving a within-label `same_entity_as` reference (used for duplicate
  collapsing) doesn't get mistaken for a cross-label overlap. See
  "Proof" above — 42/42 checks, up from 35.
- **2-3 weeks, done**: `build_full_verdict_table.py` — the complete,
  single verdict table for all 12 infographic roles, not just the 8
  hand-researched rows. Live `gh api` star-count lookups were tried and
  declined for the same reason stated under "Checked `/builds/` first"
  in `curriculum-link-auditor`'s own README: this session's GitHub
  access is scoped to one repo (`lmrmesquireink/gdp-dashboard`), and
  minting push-capable credentials to 12 unrelated external repos just
  to read their star counts is disproportionate. Web search — the
  substitute this whole project has used throughout for every
  "needs a live GitHub API" situation — completed the remaining 4 rows
  instead: "Sales team"/"Support desk"/"Legal desk" (all three
  "Anthropic plugin / OFFICIAL," no numeric claim given) each resolve
  uniquely to the exact same single repo,
  `anthropics/knowledge-work-plugins` (~37,624 stars, OSS Charts,
  dated Dec 5 2026), and "Company brain" / "Obsidian Skills" (claimed
  59k) resolves `AMBIGUOUS_MANY_CANDIDATES` despite a near-exact match
  to the real official `obsidianmd/obsidian-skills` (~59,800) —
  structurally the same lesson as the earlier Google Workspace CLI
  finding: a dominant, near-exact-match candidate does not by itself
  resolve a bare label when 4 other genuinely distinct, if tiny, real
  repos (`conorluddy/ObsidianSkills`, `phelps-sg/claude-code-obsidian-
  skills`, `sunnyhasija/obsidian-plugin-skills`,
  `qhuang20/obsidian-skills`) also answer to it. **A real gap found
  purely by completing the table, not researched for its own sake**:
  Sales/Support/Legal all resolving to the identical repo is a shape
  `find_cross_label_overlaps` couldn't detect before this round — its
  two existing relationship kinds both need a caller-supplied
  `subset_of`/`same_entity_as` annotation on a *candidate*, but here
  three labels' own `matched_candidate.name` values are simply, directly
  equal, with no annotation needed to see it. Added a third relationship
  kind, `shares_matched_project`, computed straight from the
  resolutions dict (grouping by `matched_candidate.name`, deduplicated
  so 3 labels sharing one match produce exactly 3 unordered pairs, not
  6) — found and correctly reported for real on the first run against
  this exact case, alongside the two previously-proven overlaps
  (Product manager/The C-suite via `subset_of`, Executive assistant/The
  C-suite via `same_entity_as`), for 5 total overlap findings across
  all 12 roles. 33/33 new tests pass (75/75 total across the whole
  build, up from 42), including a direct reproduction of the real
  5-overlap/12-role result and a discrimination test proving the new
  relationship stays silent when every label resolves to a different
  project. No bug found in this round's extension, stated plainly
  rather than manufactured.
