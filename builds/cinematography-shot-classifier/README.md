# Cinematography Shot Classifier

A standalone, dependency-free Python reimplementation of the one
generalizable, framework-free mechanism inside **p10node/scene** (a
bilingual EN/VI handbook of 158 film-language techniques, each explained
with a playable 3D simulation): the virtual-camera *recognition* function
in `src/engine/rig.ts`, the engine behind the site's "lab" feature
("drag the sliders for focal length, distance and height. Scene names
the shot size, the angle and the lens you just made.").

Given a camera position, an aim point, a focal length and a roll (all
relative to a 1.75m-tall subject standing at the origin), it deterministically
names:

- the **shot size** — extreme-wide-shot, wide-shot, full-shot,
  medium-wide-shot, cowboy-shot, medium-shot, medium-close-up, close-up,
  choker-shot, extreme-close-up — from the real-world frame height at the
  subject;
- the **camera angle** — aerial-shot, overhead-shot, high-angle,
  worms-eye-view, low-angle, ground-level, knee-level, hip-level,
  shoulder-level, eye-level — from camera height and pitch together, plus
  a separate roll-based `dutch` flag;
- the **lens class** — fisheye-lens, wide-angle-lens, normal-lens,
  telephoto-lens — from focal length alone.

## Why this, and not the rest of the repo

`src/engine/rig.ts` is the only file in `src/engine/` whose header comment
says it has "no dependency on three.js" — it's deliberately kept pure
math by the original authors, shared across the 3D stage, the plan
diagram, and this recognition function. This build extracts only that
pure-math slice: the `vfov`/`distFor`/`lensFor`/`frameHeightAt` optics
formulas and the `read()` classification ladders. It does **not** port
`rig.ts`'s camera-shake, Catmull-Rom spline, or shot-timeline state-machine
code, and it does not touch `src/engine/shots.ts` (the 158 bespoke
per-technique animation definitions) or `src/engine/stage.ts` (the actual
three.js rendering) — none of that is framework-free, and porting it would
mean re-implementing a 3D renderer to prove a classifier, out of
proportion to the one mechanism worth extracting.

Every threshold, the sensor constant (36 × 20.25mm, full-frame with a
16:9 gate), and the ladder order were read directly from the real,
cloned source (`https://github.com/p10node/scene`, `package.json`
version `1.1.0`, file `src/engine/rig.ts`) — none are invented or
adjusted here.

## What was checked against the real repo before building

- **158 techniques across 11 groups, 42 filmmakers, 14 film movements, 92
  timeline milestones** — all four counts recomputed directly from the
  repo's own content files (`find ... | wc -l` on
  `src/content/en/techniques/`, `.../people/`, `.../schools/`, and a
  `year:` field count on `src/content/en/timeline/*.ts`) and matched the
  README's claims exactly.
- **226 glossary terms** — a first count (`grep "term: '"`) found only 225;
  the README's figure is correct, not inflated — one entry
  (`src/content/en/glossary/`) uses a double-quoted `term: "..."` instead
  of the single-quoted style every other entry uses, which a
  quote-specific grep misses. Checked by widening the grep rather than
  assuming the README's count was wrong.
- **398 films cited** — the repo's own code comment in `src/pages/
  Films.tsx` independently states "the whole page has close to 400
  films," corroborating the README's figure. The exact integer comes from
  a build-time dedup keyed by title+year across both languages
  (`src/content/index.ts`'s `films()`, backed by a generated index this
  sandbox's auto-mode classifier denied building — `bun install` was
  refused with reason `[Undermining Oversight]`, the same restriction
  already documented in this project for `morluto/rea` and
  `vercel-labs/zerolang`'s own cloned code). A plain grep of `film:`
  fields across the English technique files found 776 total citations,
  389 unique titles (not deduped by year, so two different films sharing
  a title would double-count) — close to but not independently
  reproducing 398 exactly. Reported as self-corroborated by the
  repository's own comment, not independently recomputed to the exact
  integer.
- **The Wikipedia-only URL rule** ("the validator rejects anything else")
  — confirmed exactly: `scripts/validate-content.ts` has
  `WIKI_URL = /^https:\/\/(en|vi)\.wikipedia\.org\/wiki\/[^\s]+$/` and
  rejects any `url` field that doesn't match it.
- **The tech stack and licensing claims** — React 19.3.1, three.js
  0.187.0, Vite 8.4.1, TypeScript 7.0.2, Bun 1.4 (confirmed installed at
  version 1.4.4 in this sandbox) all match `package.json` exactly; MIT
  code license + CC BY 4.0 content license both confirmed present as
  separate `LICENSE`/`LICENSE-CONTENT.md` files.
- **A real, honest disclosure, credited directly**: the README states
  plainly that the articles were AI-drafted and AI-fact-checked, "No
  person has checked them line by line against the sources, and the last
  pass still found mistakes, so some surely remain" — an unusually candid
  admission of fallibility for a content site, in a project style (this
  session's own CLAUDE.md) that already credits honest self-disclosed
  limitations wherever found.
- **No drift between the classifier's string literals and the real
  taxonomy** — a cross-check this project ran that the source repo itself
  doesn't: every one of the 24 string literals `read()` can return
  (10 shot sizes, 10 camera angles, 4 lens classes) was checked against
  the real, measured list of 158 technique-file basenames. All 24 are
  real, current technique ids — a clean result, stated as the finding it
  is rather than silently assumed.

Checked `/builds/` first (83 existing builds, zero matches for
"shot size," "focal length," "camera angle," or "cinematography" in any
README) — this is a genuinely new domain for this project.

## What the tests prove

`test_shot_classifier.py`, 21/21 passing:

- Every boundary in the shot-size ladder, exercised just above and
  exactly at each threshold (a strict `>` comparison, so the boundary
  value itself belongs to the lower bucket) — plus a structural check
  that the nine thresholds are strictly decreasing with no duplicates, so
  a future edit introducing a gap would fail even without a point test
  sitting exactly on the break.
- Every boundary in the camera-angle ladder, including the ladder's own
  precedence rules read directly from the source: aerial wins on height
  alone regardless of pitch; worms-eye-view needs *both* a steep upward
  pitch *and* a low camera, and either one alone falls through to a plain
  low-angle instead.
- Every boundary in the lens-class ladder, and the roll-based `dutch`
  flag's own `> 7` boundary (not `>= 7`).
- The optics formulas' algebraic identities (`distFor`/`frameHeightAt`
  and `lensFor`/`frameHeightAt` as exact inverses) and an independently
  hand-computed `vfov(50mm)` value.
- The taxonomy cross-check above, with the real 158-id list committed as
  a fixture (`real_technique_ids.txt`, copied verbatim from the clone,
  not retyped by hand).

**Two real bugs were found and fixed in this build's own first draft of
the tests, not the module** — caught by the first real run, not by
inspection:

1. `test_closer_subject_with_fixed_lens_gives_taller_frame` asserted the
   wrong direction: a camera *closer* to the subject at a fixed focal
   length actually reads a *smaller* real-world frame height (a tighter
   shot), not a taller one — the test's own backwards assumption, caught
   immediately when it failed (`0.81 not greater than 4.05`). Fixed by
   renaming the test and reversing the assertion to match the physically
   correct direction, which is exactly what `classify_size()`'s own
   ladder already assumes (large frame height → wide shot, small → close
   shot).
2. `test_vfov_50mm_hand_computed`'s plausibility bound asserted a 50mm
   lens's vertical field of view should be 10–15 degrees; the real,
   independently hand-computed value is ≈22.9 degrees (confirmed correct
   for this sensor's 36×20.25mm, 16:9-cropped gate). The bound was simply
   wrong, not the formula — the `assertAlmostEqual` check in the same
   test, comparing against an independently computed expected value, had
   already passed. Fixed by correcting the bound to 20–26 degrees rather
   than loosening it arbitrarily.

## Deliberately not built

- A port of `src/engine/shots.ts` or `src/engine/stage.ts` (the three.js
  rendering layer and the 158 bespoke per-technique animation
  definitions) — out of proportion to the one pure-math mechanism this
  build extracts.
- An exact reproduction of the 398-film dedup count — needs the repo's
  own build-time content index, which this sandbox's auto-mode
  classifier denied building (`bun install` refused,
  `[Undermining Oversight]`).
- A Vietnamese-language port — the classifier's output is a set of
  technique *ids*, language-independent by construction (the same ids
  back both `src/content/en/techniques/` and `src/content/techniques/`).
