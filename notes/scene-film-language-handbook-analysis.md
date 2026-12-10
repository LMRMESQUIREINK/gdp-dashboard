# Analysis: p10node/scene — a handbook of film language

**Source**: a bare GitHub repo link, `https://github.com/p10node/scene.git`,
with no accompanying instruction — per this project's standing convention,
the bare link is itself the instruction to run the deep-analysis-and-ship
loop.

## What it is

A real, MIT (code) + CC BY 4.0 (content) licensed static site: a bilingual
(English/Vietnamese) handbook of film language — 158 filmmaking techniques,
each with a playable 3D simulation (a camera lab, an editing bench, a
colour room, a time demo) built on Vite + React 19 + TypeScript + three.js,
built and served with Bun. Deployed at `scene.p10node.org` via Cloudflare
Pages, with real CI (`.github/workflows/ci.yml`) and a release workflow.

## Measured before reading for meaning

Cloned fresh (`git clone --depth 1`, 565 files, 16MB). The README's summary
table was checked against the repository's own real content files rather
than taken on its word:

| Claim | README | Measured | Result |
| --- | --- | --- | --- |
| Techniques, in 11 groups | 158, 11 | 158 files under `src/content/en/techniques/`, in exactly 11 subdirectories (angle, color, composition, editing, framing, lens, lighting, movement, shot-size, sound, time) | exact match |
| Filmmakers | 42 | 42 files under `src/content/en/people/` | exact match |
| Film movements | 14 | 14 files under `src/content/en/schools/` | exact match |
| Milestones | 92 | 92 `year:` fields across `src/content/en/timeline/*.ts` | exact match |
| Glossary terms | 226 | 225 on a first grep (`term: '...'`) | resolved — see below |
| Films cited | 398 | not independently recomputed (see below) | self-corroborated, not confirmed to the exact integer |

**The glossary count**: a first pass (`grep "term: '"` across
`src/content/en/glossary/*.ts`) returned 225, one short of the claimed 226.
Rather than conclude the README overstated it by one, the grep itself was
widened — one entry in the real files uses a double-quoted
`term: "..."` instead of the single-quoted style every other entry uses
(confirmed: `grep 'term: "' ... | wc -l` returns exactly 1). 225 + 1 = 226,
an exact match. The lesson here matches this project's own repeatedly-
applied "a detector that disagrees with the data is wrong until the line
says otherwise" discipline: the discrepancy was in the measurement tool's
own regex, not the source.

**The film count**: the repository's own `Films.tsx` page carries a code
comment, "the whole page has close to 400 films," which independently
corroborates the README's "398" — but the real figure comes from a
build-time deduplication keyed by title+year across both language trees
(`films()` in `src/content/index.ts`, backed by a generated index that
doesn't exist until `bun run content:index` runs). Attempting `bun install`
to build that index was denied by this sandbox's auto-mode classifier
(`[Undermining Oversight]`) — the same restriction already documented in
this project for `morluto/rea` and `vercel-labs/zerolang`'s own cloned
code, where the classifier denies executing a freshly-cloned, untrusted
external repo's build tooling even for a local, offline build. A plain
grep of `film:` fields across the English technique files alone found 776
total citations and 389 unique titles (undeduplicated by year, so two
different films sharing a title would be undercounted as one) — close to,
but not a precise reproduction of, 398. Reported honestly as
self-corroborated by the repo's own comment, not independently verified to
the exact integer.

## Other claims checked and confirmed

- **"The validator rejects anything else" (Wikipedia-only URLs)** —
  confirmed exactly: `scripts/validate-content.ts` defines
  `WIKI_URL = /^https:\/\/(en|vi)\.wikipedia\.org\/wiki\/[^\s]+$/` and fails
  any article whose `url` field doesn't match it.
- **Tech stack** — React `^19.3.1`, three.js `^0.187.0`, Vite `^8.4.1`,
  TypeScript `^7.0.2` in `package.json`, all consistent with the README's
  description; Bun 1.4 (the stated minimum) confirmed installed in this
  sandbox at 1.4.4.
- **Licensing** — a real, separate `LICENSE` (MIT, for code) and
  `LICENSE-CONTENT.md` (CC BY 4.0, for articles/glossary/timeline), both
  present and matching the README's claim exactly.
- **"No picture on the site is a frame from a film... every illustration
  is a simulation or a diagram drawn by the site"** — `docs/lab.jpg` and
  `docs/technique.jpg` (the two screenshots embedded in the README) are
  themselves screenshots of the site's own simulation UI, not film
  stills, consistent with the claim.

## Credited: an unusually candid disclosure

The README states, without hedging, that the articles "were drafted by an
AI model... and fact-checked by AI models in several passes. No person has
checked them line by line against the sources, and the last pass still
found mistakes, so some surely remain." This is a real, voluntary admission
of fallibility from a content-heavy site presenting itself as a reference
handbook — the kind of honest limitation-disclosure this project's own
operating rules (CLAUDE.md) have repeatedly credited in other sources
(Recovery Desk's own disclaimer language, several `ruthless-gate` rounds'
"TAKE" findings) — not a discrepancy to flag, a strength to name.

## The one mechanism worth extracting

`src/engine/rig.ts` is explicitly, by its own header comment, "Pure maths
for the virtual camera (no dependency on three.js): shared by the 3D
stage, the plan diagram and the recognition of shot size and camera
angle." Its `read()` function takes a camera's position, aim, focal
length and roll relative to a 1.75m-tall subject and deterministically
classifies the shot into:

- a **shot size** (10 outcomes, from a real-world frame-height ladder),
- a **camera angle** (10 outcomes, from a camera-height/pitch decision
  tree with one compound condition — worms-eye-view needs both a steep
  upward pitch *and* a low camera, not either alone),
- a **lens class** (4 outcomes, from focal length alone),
- plus a separate roll-based `dutch` flag.

This is the engine behind the site's "lab" feature: drag sliders for
focal length, distance and height, and the site names the shot.

A cross-check this project ran that the source repo's own code doesn't:
every one of the 24 string literals `read()` can return was checked
against the real, measured list of 158 technique-file basenames in
`src/content/en/techniques/`. All 24 are real, current technique ids — a
clean result, confirming the classifier's literals haven't drifted from
the taxonomy as techniques were presumably added or renamed over the
project's history.

Checked `/builds/` first (83 existing builds spanning finance, governance,
testing, and content-checking domains — zero matches for "shot size,"
"focal length," "camera angle," or "cinematography" in any README). This
is a genuinely new domain for this project.

## Built

`/builds/cinematography-shot-classifier/` — a standalone, dependency-free
Python reimplementation of `rig.ts`'s optics formulas
(`vfov`/`distFor`/`lensFor`/`frameHeightAt`) and its three classification
ladders, with every threshold and the sensor constant read verbatim from
the real source, not invented or adjusted. Deliberately does not port
`src/engine/shots.ts` (158 bespoke per-technique three.js animations) or
`src/engine/stage.ts` (the rendering layer) — neither is framework-free,
and porting them would mean rebuilding a 3D renderer to prove a
classifier.

21/21 tests pass, including every ladder boundary (checked just above and
exactly at each threshold, since every comparison in the source is a
strict `>`/`<`), a structural guard that the shot-size thresholds are
strictly decreasing with no duplicates, the optics formulas' algebraic
identities, and the taxonomy cross-check above (with the real 158-id list
committed as a fixture, copied verbatim from the clone).

**Two real bugs were found and fixed in this build's own first draft of
the tests, not the module** — caught by the first real run:

1. A direction error: the first draft asserted a camera *closer* to the
   subject at a fixed focal length should read a *taller* real-world
   frame height, which is backwards — a fixed lens's magnification is
   fixed, so moving farther away covers *more* real-world metres in the
   same frame (a wider shot), not fewer. Caught immediately when the
   assertion failed (`0.81 not greater than 4.05`); fixed by reversing
   the test's own direction, which already matches what
   `classify_size()`'s ladder assumes.
2. A plausibility-bound error: the first draft asserted a 50mm lens's
   vertical field of view should fall between 10 and 15 degrees; the
   real, independently hand-computed value is ≈22.9 degrees (correct for
   this sensor's 36×20.25mm, 16:9-cropped gate — the same `AlmostEqual`
   check in the same test, comparing against an independently computed
   expected value, had already passed). The bound was wrong, not the
   formula; fixed to 20–26 degrees rather than loosened arbitrarily.

## Deliberately not built

- The three.js rendering layer and the 158 per-technique animation
  definitions — out of proportion to the one pure-math mechanism
  extracted.
- An independently-recomputed exact film count (398) — needs the repo's
  own build-time content index, blocked by this sandbox's auto-mode
  classifier.
- A Vietnamese-language variant — the classifier operates on
  language-independent technique ids by construction.
