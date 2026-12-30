# Attribution

`check.py` and `compare.py` in this directory are both copied
**byte-for-byte unmodified** from:

- Repository: `boringmarketer/open-marketing-brain`
- Files: `brain/check.py`, `brain/compare.py`
- Commit: `79f077c85e9edd015dc369d4ef2b43baaa9a0b8a` (confirmed, at the time
  this was cloned, to be both `HEAD` and `refs/heads/main` of the real,
  live GitHub repository via `git ls-remote`)
- License: MIT, copyright (c) 2026 Boring Marketing (see the real repo's
  own `LICENSE` file)
- sha256 of `check.py`: `5894c7c672c09e0447b581b1059136d5a94dcfc450dcf278ba5e6f562472fc63`
- sha256 of `compare.py`: `6d6c30166698b9ac59fc6f4a67f749fd253f38d1b46e2e9d11a2cee5341b1976`

Nothing in either file has been edited, reformatted, or re-derived — the
whole point of this build is to call the real `check()`/`compare()`
functions exactly as the real project ships them, so the Monte Carlo
results in this directory are about the real judge, not a
reimplementation of it.

Full analysis of the source project: `/notes/open-marketing-brain-analysis.md`.
