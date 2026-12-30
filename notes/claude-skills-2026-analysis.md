# Analysis: "10 Must-Have Skills for Claude (and Any Coding Agent) in 2026"

**Source:** Medium article by unicodeveloper
(`https://medium.com/@unicodeveloper/10-must-have-skills-for-claude-and-any-coding-agent-in-2026-b5451b013051`),
pasted in full with no accompanying instruction — per this project's standing
convention, the paste itself is the instruction to run the deep-analysis-and-ship
loop.

Same author as two earlier rounds this project has analyzed —
`/notes/codex-skills-2026-analysis.md` ("9 Must-Have Skills for Codex") —
confirmed as a genuinely different article (different subject, different
platform framing, different skill list) before reading it for meaning, not
assumed from the shared byline.

## Measured

- Saved to a scratch file: 93 lines / 735 words / 5,444 bytes (condensed
  copy of the pasted text), sha256 `6d63c0506f48b6d08f262aadccafd50a4bd541e...`.
- 10 numbered skills, each with an install command, an example
  workflow/code snippet, and a "the real value" framing paragraph: Frontend
  Design, Browser Use, Code Reviewer/`simplify`, Remotion, Google
  Workspace/`gws`, Valyu, Antigravity Awesome Skills, PlanetScale Database
  Skills, Shannon, Excalidraw Diagram Generator.
- A system-reminder correctly flagged that the pasted text contains the
  string `/simplify` but clarified this is the article's own content, not a
  live instruction to invoke the Skill tool — no skill was invoked for it.

## Verified

### Confirmed real error: `frontend-design`'s install command names the wrong repo

The article's install command (`npx skills add anthropics/claude-code —
skill frontend-design`) names `anthropics/claude-code` as the source repo.
Multiple independent sources confirm the real, correct repo is
**`anthropics/skills`**, with the skill file at
`skills/frontend-design/SKILL.md` — not `anthropics/claude-code`, which is
Claude Code's own CLI repo, not a skills repository at all.

This directly parallels an earlier round this project ran (the "Motion
Sites Method" round, documented in CLAUDE.md's status log), which
independently cloned `anthropics/skills` directly and confirmed the real
install commands for the exact same skill from a completely different
source — two unrelated rounds, two unrelated sources, the same confirmed
correct repo.

### A second, more precise finding: `simplify` doesn't need an external install at all

The article gives the identical wrong-repo install command
(`anthropics/claude-code`) for a second skill, `simplify` — framing it as
something you install from an external skills repo, the same way
`frontend-design` is installed.

Checked directly and conclusively, with first-hand evidence rather than a
secondary web source: **this very session's own available-skills listing
shows `simplify` as a built-in Claude Code skill** — bundled inside the CLI
itself, needing no `npx skills add` step from any repo, correct or
otherwise. A separate, unrelated "code-simplifier" plugin does exist in
`anthropics/claude-plugins-official`, confirmed via web search, but that is
a different thing from the bundled `/simplify` command the article is
actually describing.

This is a sharper, more precise finding than a second instance of the
`frontend-design` "wrong repo" error would be — the article isn't just
pointing at the wrong address, it's describing an install step for
something that was never installable in the first place. Treating both as
the same kind of mismatch would have understated what's actually wrong,
which is why they're kept as two distinct, separately-named findings (and
two distinct verdicts in the build below) rather than folded into one.

### Confirmed accurate: `shannon`, `excalidraw-diagram-skill`, `browser-use`

- `unicodeveloper/shannon` is a real, legitimate GitHub repo wrapping
  `KeygraphHQ/shannon` — this specific install command checks out exactly
  as given.
- `coleam00/excalidraw-diagram-skill` is real and confirmed
  (`SKILL.md`, a Playwright-based render-and-inspect loop, a
  `color-palette.md` branding file). Its claimed star count couldn't be
  pinned down exactly — cached snapshots range from ~558 to ~5.4k, with
  several forks in circulation — reported as unconfirmed rather than
  disputed, since the article doesn't make a specific star-count claim for
  this entry to begin with.
- `browser-use/browser-use` is real, with multiple legitimate install
  routes genuinely documented by the official project itself (a
  `browser-use skill install` CLI step after `uv tool install`, and a
  separate `npx skills add` route pointed at the same official repo). One
  real, minor inconsistency found: the official README pins
  `browser-use==1.0.11` for this step while the official docs page pins
  `browser-use==1.0.9` for the identical step — a real version-mismatch
  between two of the project's own pages, not an error in the article.

### Shannon's 96.15% figure is real but omits a material caveat

KeygraphHQ's own repo states this result comes from a **modified,
"cleaned, hint-free" version of the XBOW benchmark run in white-box
(source-available) mode** — not the original benchmark as published. The
original black-box XBOW results were around 85% for leading AI
agents/human pentesters, and a third-party source separately cites XBOW's
own proprietary agent at 86% black-box — making any direct black-box-vs-
white-box comparison invalid. The article presents 96.15% cleanly, without
this caveat.

### Confirmed accurate: Valyu's benchmark figures

Valyu's cited FreshQA/Finance/MedAgent figures (79%/39%/24%) match Valyu's
own blog posts exactly — vendor-reported and accurate to the vendor's own
claims, consistent with this project's standing treatment of
vendor-self-reported benchmarks (reported, not independently reproduced).

### Unconfirmed, not disputed: Antigravity Awesome Skills and GWS specifics

- **Antigravity Awesome Skills**: genuine volatility found across
  different forks/mirrors of this actively-forked project — skill counts
  ranging from "150+" to "1,935+", star counts as high as 42.6k★ on one
  aggregator against the article's own "22,034". One source suggests the
  original project may have been renamed to
  `sickn33/agentic-awesome-skills` (the old URL redirects). Not confirmed
  as an error in the article — this project's own search couldn't settle
  on one authoritative current snapshot to check the article's figures
  against.
- **Google Workspace / `gws`**: the official repo is real, but the
  article's specific claim ("4,900 GitHub stars in its first 3 days")
  couldn't be matched to any source found — a different third-party source
  instead states "over 10,000 GitHub stars in its first week" (a different
  number, a different timeframe). A separate, possibly-stale claim: one
  third-party project states the built-in MCP server "was removed in
  v0.8.0 because it exposed 200-400 tools," which may contradict the
  article's claim that `gws mcp -s drive,gmail,calendar,sheets` works as
  described — not independently confirmed either way this round.

## Checked `/builds/` first

`ls builds/ | grep -iE "skill|install|registry|repo"` found
`ds-2027-skills-scorecard`, `github-repo-manager-safety-wrapper`, and
`skill-md-validator` — none of which checks a claimed install-repo path
against a known-canonical repo. The immediately preceding round's
`/builds/platform-instruction-mismatch-checker/` is adjacent but checks a
different thing: wrong-*platform* install syntax (e.g. `/plugins` given to
a Codex user), not a wrong *repo name* within the same, correct platform's
own syntax — the two findings in this round (frontend-design, simplify)
are both `npx skills add`, the correct Claude-ecosystem syntax, just naming
the wrong — or an unnecessary — repo.

## Built

`/builds/skill-repo-registry-check/` — a standalone module implementing a
`Registry` of `CanonicalEntry` objects (skill name → verified real repo(s),
or a `bundled_no_install` flag), and `check_install_reference()` /
`check_install_references()` returning one of four verdicts: `MATCH`,
`MISMATCH`, `BUNDLED_NO_INSTALL_NEEDED`, or the honest `UNKNOWN_SKILL`
(never a fabricated answer for a skill nobody has verified). Proven against
this round's own real findings: `frontend-design`'s real mismatch and its
real correct-repo match; `simplify`'s real bundled-no-install case, proven
as a genuinely distinct code path from an otherwise identical mismatch
case (same claimed repo string, different skill, different verdict);
Shannon and Excalidraw as real positive controls (a correct citation stays
quiet); and a real unofficial third-party `browser-use` wrapper repo
(found during this round's own search) correctly reading as `MISMATCH`
against the official repo. 15/15 tests pass. No bug found in this module's
own first draft, stated plainly rather than manufactured.

## Deliberately not built

- Auto-extraction of claimed install references from raw article text —
  same "the caller supplies what it already knows, the module never
  guesses" discipline as `pitch_cost_disclosure_check`'s caller-supplied
  feature keyword.
- A live GitHub-existence check for a claimed repo — already covered, as a
  distinct concern, by `/builds/curriculum-link-auditor/`'s
  `check_repo_exists_live()`.
- A rebuild or deeper check of Remotion, PlanetScale Database Skills, or
  the four showcase-app repos the article links
  (`unicodeveloper/globalthreatmap`, `yorkeccak/finance`, `yorkeccak/bio`,
  `yorkeccak/polyseer`) — none of the article's specific claims about these
  rose to the level of a checkable, decision-relevant fact distinct from
  "this repo exists," and this round's verification effort was better
  spent on the two confirmed install-command errors above.
