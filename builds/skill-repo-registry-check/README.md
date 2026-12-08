# Skill Repo Registry Check

A small, dependency-free Python module that checks a claimed skill-install
source (a repo path quoted in an article, tutorial, or listicle) against a
registry of what has actually, independently been verified.

Built from `/notes/claude-skills-2026-analysis.md` — the "10 Must-Have
Skills for Claude (and Any Coding Agent) in 2026" round, which found the
article's own install command for `frontend-design` names the wrong repo
(`anthropics/claude-code` instead of the real `anthropics/skills`), and
separately found that `simplify` doesn't need an external install at all —
it ships bundled inside Claude Code itself.

## Why two verdicts, not one

An earlier round's sibling build,
[`/builds/platform-instruction-mismatch-checker/`](../platform-instruction-mismatch-checker/),
checks for a different failure: install *syntax* copied from the wrong
*platform* entirely (e.g. telling a Codex user to run `/plugins`, a Claude
Code–only command). This module checks something narrower and different:
the *repo path* named within the same platform's own install syntax.

Within that, two distinct failure modes exist and must not collapse into
one:

- **`MISMATCH`** — the named repo is real syntax for a real tool, but it's
  the *wrong* repo for this specific skill (frontend-design's case: the
  command shape is correct `npx skills add`, the repo name is wrong).
- **`BUNDLED_NO_INSTALL_NEEDED`** — there is no "right" repo to name at
  all, because the skill is already built into the agent/CLI and installing
  it from anywhere is a category error, not a wrong-address error
  (`simplify`'s case).

Treating `simplify` as a `MISMATCH` would have been a weaker, less precise
finding than what's actually true — the article didn't just get the
address wrong, it described an install step for something that doesn't
need installing.

## Honest "can't check" state

`UNKNOWN_SKILL` is returned whenever the registry has no verified entry for
a given skill name. This is deliberate: the module never fabricates a
canonical answer for a skill nobody has actually confirmed yet. The
registry is built entirely from direct, dated verification (a real clone,
a real docs page, or — for `simplify` — this very session's own
available-skills listing), never guessed or auto-derived from the claimed
text itself, per this project's standing "the caller supplies what it
already knows, the module never guesses" discipline.

## What was checked this round, and the verdicts

| Skill | Claimed repo | Verdict | Why |
|---|---|---|---|
| `frontend-design` | `anthropics/claude-code` | `MISMATCH` | Real repo is `anthropics/skills` — confirmed by multiple independent sources, and matches an earlier "Motion Sites" round's own direct clone. |
| `simplify` | `anthropics/claude-code` | `BUNDLED_NO_INSTALL_NEEDED` | Confirmed directly: this session's own available-skills listing shows `simplify` as a built-in Claude Code skill. A separate, unrelated "code-simplifier" plugin exists in `anthropics/claude-plugins-official`, but that isn't what the article's command installs. |
| `shannon` | `unicodeveloper/shannon` | `MATCH` | Confirmed real and correctly cited — a genuine positive control. |
| `excalidraw-diagram-skill` | `coleam00/excalidraw-diagram-skill` | `MATCH` | Confirmed real and correctly cited. |
| `browser-use` | `browser-use/browser-use` | `MATCH` | Confirmed real (official repo, with its own `browser-use skill install` and documented `npx skills add` routes both pointing here). |

Of the article's 10 skills, 2 of 2 install commands checked against a
registry entry this round came back unsound (one `MISMATCH`, one
`BUNDLED_NO_INSTALL_NEEDED`) — the other claims either checked out clean or
weren't the kind of claim this module exists to check (benchmark figures,
star counts, etc., covered in the `/notes/` write-up directly rather than
by this module).

## Tests

`test_registry_check.py` — 15/15 pass, including:
- the real frontend-design mismatch and its real correct-repo positive case
- the real simplify bundled-vs-mismatch distinction, proven as a genuinely
  different code path (not just a different string) from an otherwise
  identical mismatch case
- Shannon as a real positive control (a correct citation must stay quiet)
- an unverified skill correctly returning `UNKNOWN_SKILL`, never a
  fabricated match or mismatch
- a known real *unofficial* third-party wrapper repo (found during this
  round's web search) correctly reading as `MISMATCH` against the official
  repo, since the registry only ever contains what's actually verified as
  canonical
- a real subprocess import check

No bug found in this module's own first draft — stated plainly rather than
manufactured.

## Deliberately not built

- Auto-extraction of claimed install references from raw article text
  (same "caller supplies what it already knows" discipline as
  `pitch_cost_disclosure_check`'s caller-supplied feature keyword — a
  general NLP extractor would guess rather than know).
- A live GitHub-existence check for the claimed repo itself. That's already
  covered, as a separate and distinct concern, by
  [`/builds/curriculum-link-auditor/`](../curriculum-link-auditor/)'s
  `check_repo_exists_live()` — this module is about whether a *real,
  existing* repo is the *right* one for a given skill, not whether a repo
  exists at all.
