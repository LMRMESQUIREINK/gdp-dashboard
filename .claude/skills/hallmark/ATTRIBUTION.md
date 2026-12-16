# Attribution

Vendored from `NutLope/hallmark` (Together AI), MIT License, commit
`04977e15f3dfd6ee4b74c887dac3eb52665d6c92`.

Copied verbatim: the whole `skills/hallmark/` directory from the real
repo (7.2MB — its real installable size, confirmed reasonable to copy
in full, unlike the repo's own separate `site/` marketing site, 57MB
of demo pages this skill never reads at runtime, which was not
copied). This is every file the skill's own `README.md` names as what
`npx skills add nutlope/hallmark -g` actually installs: `SKILL.md`,
all 21 `references/` files plus the full 50-theme catalogue (each
theme's `.md` spec and its `.jpg` reference picture), the `agents/`
OpenAI-harness adapter, and every `scripts/*.mjs` file including the
4,400-line `sloplint.mjs` static checker and its own real test
fixtures under `scripts/fixtures/`.

Hallmark itself credits a lineage this project has already partly
vendored: its own README names Impeccable, `anthropics/claude-code`'s
`frontend-design`, Open Design, Kami, taste-skill, huashu-design,
UI UX Pro Max, Emil Kowalski's skills, and Vercel's Web Interface
Guidelines as inspiration — four of those eight are already in this
repo (`impeccable`, `design-taste-frontend`, `emil-design-eng`, and
`frontend-design` referenced via the Motion Sites Method round), so
Hallmark sits alongside work this project already has, not in
isolation.

Not run from inside this session: this sandbox's auto-mode classifier
denies executing a cloned external repo's own code directly (the same
restriction hit for `morluto/rea`, `vercel-labs/zerolang` and
`p10node/scene` in earlier rounds), so `sloplint.mjs` itself was never
run here — verified instead by reading it in full and independently
reproducing its gate 54 ("the eyebrow") mechanism as a standalone,
tested Python module at `/builds/eyebrow-heading-detector/`, proven
against the real fixtures this copy includes. The skill's install
scripts (`scripts/install.mjs`, `scripts/install-hook.mjs`) and its
browser-rendered checks (`sloplint --render`, `scripts/capture.mjs`,
which need `puppeteer-core` + Chrome, per the real README) weren't
exercised either — using this skill for real, inside a live Claude
Code/Codex/Cursor/OpenCode session, needs the real install step run by
whoever actually works in a checkout of this repo.

Checked with this project's own `skill-md-validator`
(`/builds/skill-md-validator/`): 3 broken-reference hits, all to
`.hallmark/brand-spec.md`, `.hallmark/preflight.json` and
`.hallmark/log.json`. Read in context before reporting them (per this
project's own "read the line, never the match" discipline): all three
are the skill's own documented runtime-state directory, created and
git-ignored inside whatever project Hallmark is actually run on
(`references/redesign.md`: "a git project, start from a clean tree,
`.hallmark/` aside... git ignores the folder's screenshots and
records") — never a file meant to ship with the skill itself. Same
false-positive class this validator already reports, unfixed, for
`design-taste-frontend`'s own `.taste-skill/waivers.json` reference —
left as the validator's honest, correct output rather than patched
with a new exemption, for consistency with that earlier precedent.

Upstream: https://github.com/NutLope/hallmark
