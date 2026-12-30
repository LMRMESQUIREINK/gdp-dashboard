# Analysis: "12 GitHub Skills That Turn Claude Code Into an Entire Company"

**Source**: a pasted screenshot of a Medium article by Adarsh Subham
(`@adarsh.subham55`), posted ~11 days before this analysis. The screenshot
shows the article's own org-chart infographic: 12 roles under BUILD/GROW/
RUN/THINK, each mapped to a one-or-two-word tool label and a specific
GitHub star count, with a footer claiming "700K+ GitHub stars · 12 hires ·
$0 payroll · Free · Open source" and "Stars checked 14 Dec 2026."

## Measured first

The article itself (`medium.com/@adarsh.subham55/...`) and a found mirror
(`contardi.eu/12-github-skills-that-turn-claude-code-into-an-entire/`)
were both unreachable from this sandbox — `getaddrinfo ENOTFOUND` for
both, the same egress-restriction class already documented in this
project for dozens of other domains (now extended to both `medium.com`
and `contardi.eu`). Every figure below comes from reading the screenshot
directly, not the article's prose: the image (1356x549px) was cropped to
its embedded infographic and upscaled 4-20x with ImageMagick to make the
small print legible, confirming all 12 role/tool/star-count rows exactly.

The infographic's full, legible content:

| # | Group | Role | Tool | Claimed stars / tag |
|---|---|---|---|---|
| 01 | BUILD | Co-founder | gstack · Garry Tan | 144k |
| 02 | BUILD | Product manager | PM Skills | 29k |
| 03 | BUILD | Designer | UI UX Pro Max | 104k |
| 04 | BUILD | Design director | Impeccable | 126k |
| 05 | GROW | Marketing team | Marketing Skills | 66k |
| 06 | GROW | SEO agency | Claude SEO | 36k |
| 07 | GROW | Sales team | Anthropic plugin | OFFICIAL |
| 08 | RUN | Support desk | Anthropic plugin | OFFICIAL |
| 09 | RUN | Legal desk | Anthropic plugin | OFFICIAL |
| 10 | RUN | Executive assistant | Google Workspace CLI | 33k |
| 11 | THINK | Company brain | Obsidian Skills | 59k |
| 12 | THINK | The C-suite | Claude Skills · 435 | 31k |

Summing the 9 rows with an explicit star count: 144+29+104+126+66+36+33+
59+31 = **628,000** — short of the claimed "700K+" by 72,000, a gap
plausibly made up by the three unstated "Anthropic plugin OFFICIAL"
entries, which is consistent rather than contradictory once their real
backing repo is identified below.

## Three of twelve resolve to one real project each, near-exactly

`gstack` (Co-founder, claimed 144k), `pbakaus/impeccable` (Design
director, claimed 126k, already independently verified by this project in
an earlier round), and `coreyhaines31/marketingskills` (Marketing team,
claimed 66k, also already independently verified by this project) are
each singular, famous-author or previously-confirmed real projects with
no plausible rival candidate. Checking their claimed star counts against
independently-dated web sources on or near the infographic's own stated
check date (14 Dec 2026) found near-exact matches in all three cases (see
the build's own README for the exact figures and dates) — the infographic
got these three right, within normal organic-growth noise.

`gstack` was cloned and read in full for this round, since it's the one
entry attached to a specific named, famous author (Garry Tan, President &
CEO of Y Combinator) whose attribution is independently checkable.
Confirmed: MIT-licensed, copyright Garry Tan (2026) — matches the
infographic's own subtitle exactly. The real repo is an unusually
rigorous, publicly self-benchmarked project: its README states "We test
gstack in public against the same model without it, and remove skills
that lose," and its `docs/cut-skills.md` lists five real skills
(`/qa`, `/qa-only`, `/design-review`, `/cso`, `/investigate`) removed on
honestly-reported, confidence-interval-bearing evidence — including one
case where the *plain* baseline (no gstack) tied or slightly beat gstack
itself (82 of 120 bugs fixed with `/qa` against 83 of 120 without, in a
54-run six-small-app test). This is the kind of honest negative result
this project has credited before (Jev's own Bitcoin buy/hold/sell test,
`i-have-adhd`'s honestly-reported FAIL gate) and deserves the same credit
here. The real destructive-command guard it ships has genuine production
replay statistics disclosed plainly: "Caught 930 of 948 destructive
commands, and stopped 981 of 253,084 harmless ones" — a real, dated,
asymmetric confusion matrix for exactly the mechanism class this
project's own `/builds/claude-code-mods/blast-radius` independently
built and unit-tested (34/34 synthetic tests), now cross-confirmed by a
much larger, production-scale real deployment the same mod class.

Three secondary sources, found via web search, reported conflicting
*skill counts* for gstack (35, 31, 23). Direct measurement of the real
clone resolved this cleanly rather than leaving it disputed: the repo's
own docs state "all 64 shipped top-level skills," and counting `SKILL.md`
files directly in the clone gives 65 — an exact match once the docs'
own stated exclusion (the root `/gstack` router skill is "tracked
separately from the 64 top-level skills") is applied. The three
secondary figures are stale crawl snapshots of a fast-moving project
(VERSION `1.115.0.0` at clone time, over a hundred point releases), not
wrong analyses.

## One entry has a real, substantial count mismatch

"Designer" / UI UX Pro Max claims 104,000 stars. A dated secondary source
puts the real `nextlevelbuilder/ui-ux-pro-max-skill` count at **163,486
on Dec 14, 2026** — the exact date the infographic states it checked
stars, ruling out the "stale snapshot, real growth since" explanation
that resolves the three near-matches above. This is a ~36% understatement
on the infographic's single flagship Designer entry — the same direction,
and the same repo, that an earlier round of this project
(`/notes/10k-website-claude-code-analysis.md`) independently found
undercounted for a *different* claim (its real style/palette/font-pairing
counts, which the earlier round found higher than a video's stated
figures). Two independent sources now undercounting this same repo on two
different axes is worth naming as a pattern, not dismissed as one-off
imprecision. One secondary mirror, found during this check, separately
flags doubt about whether the repo's own huge headline star count is
genuine at all — noted as a caveat from that source, not resolved either
way here.

## Three entries use generic labels matching many real, unrelated projects

"SEO agency" / Claude SEO (claimed 36k), "Executive assistant" / Google
Workspace CLI (claimed 33k), and "Product manager" / PM Skills (claimed
29k) are all bare, unlinked, one-or-two-word labels. Searching each
surfaces, respectively, at least 8, at least 3 structurally different, and
at least 7 real, independently-authored GitHub projects — with no single
one confirmed canonical for any of the three. This makes the attached
star-count claims **unverifiable by construction**, a different finding
from "the number is wrong": there is no one specific project the claim
can be checked against.

The "Google Workspace CLI" case is the sharpest instance: one real
candidate, the official `googleworkspace/cli` (confirmed to exist via
`git ls-remote`), has an independently-reported star count (32,894, per
SkillsLLM) that is a near-exact match to the claimed 33,000. A careless
check would stop there and call the claim verified. But the same bare
label also surfaces a second, structurally unrelated real candidate — a
`google-workspace-cli` sub-skill folder living *inside*
`alirezarezvani/claude-skills`, a completely separate 435-skill
marketplace (see below) — plus a third, genuinely unrelated, 13-star
project. A close numeric match to one candidate does not, by itself,
resolve which real project a bare label actually names.

One of the Claude SEO candidates surfaced a second-order finding on its
own: `AgriciDaniel/claude-seo` was independently indexed at three
different sub-skill/sub-agent counts across different search snapshots
(25+18, 26+19, 30+20) — the *same* repo reporting drifting self-described
scope across different crawl dates, consistent with active, frequent
development rather than contradictory sources.

## One entry resolves uniquely via a distinctive qualifier

"The C-suite" / "Claude Skills · 435" (claimed 31k) is distinctive enough
— the literal "435" — to narrow to exactly one real repo:
`alirezarezvani/claude-skills`, whose own `CLAUDE.md` states "435
production-ready skills... across 21 domains" as of Dec 3, 2026. That
same repo's public-facing GitHub title/description, however, is stale at
"410 Claude Code skills & agent skills & plugins" — a real cross-surface
mismatch *within* the one matched project (its outward title vs. its own
internal, more current documentation), a different axis of finding than
whether the infographic's label resolves, and one this project's existing
`/builds/self-pitch-fact-check/` already generalizes (not rebuilt here).

## A real cross-role overlap, visible only reading two labels together

One of "PM Skills"'s own real candidates, `rampstackco/claude-skills-pm`,
describes itself in its own GitHub description as "a PM-focused 12-skill
curated subset of claude-skills" — i.e., explicitly a subset of the same
`alirezarezvani/claude-skills` marketplace independently matched for the
separate "The C-suite" role. The infographic presents Product Manager and
The C-suite as two unrelated company departments with two separate,
unreconciled star-count claims (29,000 and 31,000) — when at least part
of what plausibly backs one role's tool may be drawn from the other
role's own matched project. Neither role's box discloses this.

## A real internal inconsistency in the infographic's own tool choices

`anthropics/knowledge-work-plugins` (Apache 2.0, cloned and confirmed) is
the genuine source behind the three "Anthropic plugin — OFFICIAL" rows
(Sales team, Support desk, Legal desk): its real README states "We're
open-sourcing 11 plugins built and inspired by our own work," with
`sales/`, `customer-support/`, and `legal/` each a distinct, separate
plugin directory — so these three rows correctly reflect three genuinely
different official plugins, not one repo triple-counted into the "700K+"
total (which, consistent with this, shows no star count for any of the
three). But that same repo also ships an official `marketing/` plugin and
an official `product-management/` plugin of its own — yet the
infographic uses third-party tools (Marketing Skills, PM Skills) for
exactly those two roles while switching to Anthropic's own official
plugin specifically for Sales/Support/Legal. No reason for this split is
visible from what's observable in the screenshot; this is recorded as an
internal inconsistency in the source, not resolved either way.

## Checked `/builds/` first

`skill-repo-registry-check`, `curriculum-link-auditor`,
`listicle-integrity-checker`, `self-pitch-fact-check`, and
`partial-capture-count-check` were all checked before building anything —
each assumes a specific, already-identified repo or entity to check a
claim against. None of them handle the problem this round's own three
generic-label cases surfaced: a bare label with no repo URL, where the
first question is whether it names one project at all, not whether a
given number about it is accurate. This is a genuinely new, generalizable
gap.

## Built

`/builds/label-referent-resolver/` — see that build's own README for the
full mechanism, test suite (35/35 passing, every fixture drawn from this
round's own real research), and suggested next moves.
