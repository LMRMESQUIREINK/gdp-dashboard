# Blocklist discrimination check

A reusable test harness for shell-command blocklist scripts — the kind a
Claude Code `PreToolUse` hook uses to decide whether to block a Bash
command (e.g. "block destructive git commands before Claude runs them").

## Where this came from

`github.com/mattpocock/skills` has already been analyzed twice in this
project (`/notes/matt-pocock-skills-analysis.md`,
`/notes/matt-pocock-agentic-engineering-workflow-analysis.md`). A bare
link to the same repo arrived again with no new article attached. Per
this project's "diff a repeat upload before touching anything" rule, the
repo was re-cloned fresh rather than assumed unchanged — and it had grown
substantially: 27 shipped skills at the last check → **39** now (commit
`c00d7366b3`, dated the day of this check, same package version `1.3.2`),
reorganized into `engineering/`, `in-progress/`, `misc/`, and
`productivity/` categories.

One of the genuinely new skills, `skills/misc/git-guardrails-claude-code`,
ships a real `PreToolUse` hook script
(`scripts/block-dangerous-git.sh`) that blocks destructive git commands —
directly comparable to this project's own, already-shipped
`/builds/claude-code-mods/blast-radius` mod, which solves the identical
problem (and was itself built and tested in an earlier round).

## The real bug

`block-dangerous-git.sh`'s own README section ("What Gets Blocked") says
it blocks `git checkout .` / `git restore .` — the "discard every
uncommitted change in the working tree" operation. Its actual
implementation is a bash loop over `grep -qE` against a list of plain
substrings, including the literal patterns `git checkout \.` and
`git restore \.`. Neither has an end anchor, so each matches **any**
command that happens to contain that literal text as a substring — not
just the bare `git checkout .` form it's meant to catch.

Reproduced directly, not inferred from reading the regex:

```
$ echo "git checkout .env" | grep -qE 'git checkout \.' && echo MATCHED
MATCHED
$ echo "git restore .eslintrc.js" | grep -qE 'git restore \.' && echo MATCHED
MATCHED
```

`git checkout .env` and `git restore .eslintrc.js` are both narrow, safe
operations on one specific dotfile — nothing like the "wipe the whole
working tree" operation the rule is meant to stop — and both get blocked
anyway, with the hook's own message telling Claude it "does not have
authority" to run a perfectly safe command.

This project's own `blast-radius` mod solves the exact same problem and
doesn't have this bug: its checkout/restore patterns anchor the dot at
the end of the string (`\.\s*$`), so `git checkout .env` never matches —
the dot has to be the last non-whitespace character. This was true before
this round touched it; no fix was needed there. The point of this build
isn't to patch the external script (no write access to that repo, and
this project already has a correctly-anchored version of the same check)
— it's to turn the specific mistake into a reusable, generalizable check
other blocklist scripts can be run through.

## What this builds

`blocklist_check.py`:

- `BlocklistRule` — a regex + the reason it blocks a match, with an
  explicit `case_sensitive` flag (both real sources care about this:
  `-D` vs `-d` on `git branch` is deliberately case-sensitive in both).
- `run_blocklist(rules, command)` — runs every rule in order, returns the
  first match or `None`. Reproduces the real bash script's own
  first-match-wins loop.
- `DiscriminationCase` — a command plus **what the caller already knows**
  the correct answer is (`should_block: bool`). This module never tries
  to guess which commands a hook author intended to allow — the same
  "caller supplies what it already knows" discipline this project uses
  throughout (e.g. `pitch_cost_disclosure_check`'s feature keyword) —
  because there's no way to infer that from a bare regex alone.
- `run_discrimination(rules, cases)` / `summarize(results)` — classifies
  every case as a true positive, true negative, false positive, or false
  negative, and reports whether the ruleset made any mistakes at all.

## Proof, not just design

`test_blocklist_check.py` reproduces both real rulesets verbatim, with
attribution:

- **`GIT_GUARDRAILS_RULES`** — all 9 patterns from the real
  `block-dangerous-git.sh`, copied exactly.
- **`BLAST_RADIUS_RULES`** — the git-related patterns from this project's
  own `blast-radius/hooks/rules.ts`, copied exactly (its `rm -rf`/wildcard
  rules are left out — git-guardrails has no counterpart for those).

Run against the same 16 real discrimination cases:

- `GIT_GUARDRAILS_RULES` produces **exactly the three dotfile false
  positives** found above (`git checkout .env`, `git restore .eslintrc.js`,
  `git checkout .gitignore`) and **zero false negatives** — the bug is
  over-broad matching, not a gap that lets anything dangerous through.
- `BLAST_RADIUS_RULES` run against the identical 16 cases makes **zero**
  mistakes — the discrimination proof that this harness isn't just a
  checker that always reports a problem regardless of input.

One real, honest scope difference was found and deliberately **not**
scored as a bug either way: `git checkout -- .` and
`git restore --worktree .` are explicitly caught by `blast-radius`
(its own test file names both) but fall outside `git-guardrails`' own
stated scope ("What Gets Blocked" never mentions either form) — a
narrower feature set, not a wrong answer to a question it claimed to
answer. A separate, un-asserted design difference is also noted rather
than scored: `git-guardrails` blocks **every** `git push`, including a
plain push with no force flag; `blast-radius` only blocks a forced one.
Neither is "correct" — they're different risk tolerances, and nothing in
either script's own stated intent says otherwise.

9/9 checks pass. No bug found in this build's own code — the one real
bug this round found lives in the external source, reproduced and
isolated as a permanent regression fixture here.

## What this doesn't do

- It doesn't fix `block-dangerous-git.sh` (read-only clone access to an
  external repo) or rebuild a destructive-git-command detector
  (`blast-radius` already does this correctly).
- It doesn't auto-detect "this regex is unanchored and therefore
  dangerous" from the pattern text alone — a purely syntactic linter for
  that would risk both false alarms (an unanchored pattern that's fine
  because nothing legitimate shares its prefix) and missed cases (an
  anchored pattern that's still wrong in some other way). The caller
  supplying real discrimination cases is the honest way to find out
  whether a specific ruleset is over- or under-broad.
