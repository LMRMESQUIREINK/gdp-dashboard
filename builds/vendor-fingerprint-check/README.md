# Vendor Infrastructure Fingerprint Check

A small, dependency-free Python tool that answers one question about a
piece of software: **does its own source code's hardcoded infrastructure
(domains, bundle identifiers, HTTP header names, local app-support
paths) actually point at the vendor the project claims to be about, or
does it point somewhere else?**

Built from analyzing `robzilla1738/grokbot-notch` — see
`/notes/grokbot-notch-analysis.md` for the full write-up. That repo is
entirely branded around "Grok Bot" / xAI, but its real `server.mjs`
reads Cursor's (Anysphere's) actual local SQLite state file, decrypts
Cursor's real Chromium Safe-Storage Keychain secret, and proxies to
`https://api2.cursor.sh` using Cursor's real API headers. Reading that
code felt, at first, like catching a disguised or broken rebrand. It
turned out not to be: Cursor was acquired by SpaceX and renamed "Grok
Build," and "Grok Bot" is a real, separate xAI product built jointly
with, and running on, Cursor's acquired infrastructure — a real,
undisclosed architectural fact, not a bug or a deception.

This tool generalizes the mechanical half of that investigation: find
the structural fingerprints, resolve them against a known-vendor
registry, and report a concentration of cross-vendor matches as
**something a human should check the docs for** — never as an
accusation. The same four independent categories that lined up for
grokbot-notch (domain, bundle ID, header prefix, local path) are what
made that finding credible rather than coincidental; a single matching
string is weak evidence on its own.

## Why this is a different mechanism than what's already in `/builds/`

Checked first, per this project's own rule: `content-provenance-check`
detects verbatim/near-verbatim **text or code reuse** between two
corpora (n-gram fingerprinting of shared prose/source). It has no
notion of a *vendor identity* at all, and nothing here is about reused
text — grokbot-notch's own code is original, just wired to someone
else's real backend. `fingerprinted-ledger-prereg` is about SHA-256-
sealing a data/hypothesis ledger, an unrelated concern. Neither
resolves a domain/bundle-id/header-prefix/path to a named vendor.

## How it works

1. **`extract_fingerprints.extract_fingerprints(text, source_label)`**
   — pulls four kinds of structural literal out of source text:
   - `domain` — a `host.tld`-shaped string (optionally after `://`)
   - `bundle_id` — a reverse-DNS-shaped token (`com.foo.bar`, 3+ segments)
   - `header_prefix` — a quoted, hyphenated token used as a header name
   - `local_path` — a `.../Application Support/<Name>` path literal

   Deliberately **not** keyword-matching: a prose sentence that merely
   *names* a competitor ("Unlike Cursor, we...") produces zero
   fingerprints. Only literals shaped like something that has to match
   a real external system to function are counted.

2. **`vendor_registry.Registry`/`VendorRecord`** — a small,
   caller-extensible map from a vendor's confirmed identifiers to its
   name. Seeded only with entries this project directly confirmed
   while reading real source (never guessed from a name alone) — right
   now, just Anysphere/Cursor. Add your own confirmed entries rather
   than expecting this one list to cover every vendor; that's
   deliberate, the same "caller supplies what it already knows"
   discipline this project's other checkers follow.

3. **`check_vendor_consistency.check_vendor_consistency(claimed_vendor,
   fingerprints, registry)`** — groups the resolved fingerprints by
   vendor, excludes anything that resolves to the claimed vendor
   itself or to nothing known, and reports one `MismatchFinding` per
   other vendor found, with `severity` (`weak`/`moderate`/`strong`)
   scaled by how many *independent fingerprint kinds* agree.

```python
from vendor_registry import default_registry
from extract_fingerprints import extract_fingerprints
from check_vendor_consistency import check_vendor_consistency

text = open("server.mjs").read()
fps = extract_fingerprints(text, "server.mjs")
findings = check_vendor_consistency("xAI", fps, default_registry())
for f in findings:
    print(f.severity, f.resolved_vendor, f.matched_categories, f.note)
```

## A real bug found and fixed while testing, not manufactured

The first draft of the bundle-id regex required the identifier to sit
inside quotes (`'com.foo.bar'`), matching the Info.plist/JS-string-
literal shape. The real motion-lab.js provenance comment this build
was built from carries its bundle id bare, delimited only by
parentheses: `// Extracted from Grok Bot (com.anysphere.sand) Motion
Lab 3D Character Engine`. That's exactly the kind of real case a
synthetic fixture wouldn't have surfaced — caught because the test
fixture was the actual file's actual text, and the first real run
disagreed with it. Fixed by widening the regex to a plain word-boundary
match instead of requiring quotes.

## Tests

`tests/test_vendor_fingerprint_check.py`, 24/24 passing. Built against
real fixtures where a real source exists, not synthetic stand-ins:

- `GROKBOT_NOTCH_SERVER_EXCERPT` / `GROKBOT_NOTCH_MOTION_LAB_EXCERPT` —
  verbatim excerpts from the real `robzilla1738/grokbot-notch` repo
  (MIT). Reproduces this round's actual finding as a permanent
  regression test: claimed vendor `"xAI"`, real fingerprints resolve to
  `"Anysphere (Cursor)"` with `severity == "strong"` across all four
  fingerprint kinds (domain, bundle_id, header_prefix, local_path).
- `AI_USAGEBAR_GROKBOT_FETCH_EXCERPT` — a verbatim excerpt from a
  completely separate, independently-written real repo
  (`akitaonrails/ai-usagebar`, MIT) that hits the identical real
  backend for its own, unrelated reason. Proves the mechanism
  generalizes beyond the one source it was built from, reaching the
  same vendor from a second, independent category subset
  (domain + header_prefix; this excerpt carries no bundle-id or
  local-path literal).
- `HONEST_TOOL_EXCERPT` — an invented, honestly-self-consistent tool
  (every fingerprint resolves to its own claimed vendor) — the negative
  control, must report zero findings.
- `PROSE_MENTION_ONLY_EXCERPT` — a code comment that names a competitor
  in prose with no structural fingerprint backing it — must also
  report zero findings, proving the extractor doesn't keyword-match
  free text.

## Deliberately not built

- **Auto-populating the vendor registry** from a live lookup (e.g.
  WHOIS, a bundle-id database) — every entry here was added only after
  a human directly confirmed it against real source, matching this
  project's standing discipline; auto-populating would reintroduce the
  exact "guessed from the name alone" risk this tool exists to avoid.
- **A verdict of "deception" or "fraud."** The tool's own `note` text
  states explicitly that a finding may be a real, undisclosed
  architectural dependency — exactly what this round's own
  investigation turned out to be. Severity and category count are
  reported; judgment stays with whoever reads the finding.
- **Resolving whether grokbot-notch's own `GrokBotService` RPC calls
  are real** — `api2.cursor.sh` is blocked from this sandbox
  (`connect_rejected`, confirmed via a direct `curl`, the same
  restriction class as dozens of other blocked domains documented in
  this project), so that specific question stays open in the note
  rather than answered here.
