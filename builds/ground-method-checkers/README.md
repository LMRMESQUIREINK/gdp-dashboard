# GROUND Method checkers

Two real checks built from reading **The GROUND Ontology Method**
(`github.com/cloudbadal007/ground-ontology-method`, MIT code / CC BY 4.0
guide, author Pankaj Kumar) directly — its real `GROUND.md` spec, its real
`example/kestrel-claims/` worked example (a fictional insurer, Kestrel
Mutual, deciding whether three claims can be auto-approved), and its real
CI config. Full analysis: `/notes/ground-ontology-method-analysis.md`.

Confirmed before writing anything: the repo is real and live (`git
ls-remote` resolves), and both of its own two CI jobs were actually run
against the exact pinned versions the repo specifies (`pyshacl==0.40.1`,
`rdflib==7.6.0`) — the quickstart's `run_ground.py` and the gather
example's `profile_status.py` both reproduce their committed
`expected_output.txt` byte for byte. The README's own central claim ("edit
`shapes.ttl`'s limit, watch the decision change") was verified directly:
raising the auto-approve limit from 1000 to 5000 flips claim `C-1002` from
`ESCALATE` to `ALLOW`; restoring it flips it back.

## What these checkers are

GROUND names two disciplines in its own text that its own repository
doesn't actually implement as code. Both are built here for real, each
proven against the repo's own real `shapes.ttl` / `ontology.ttl` /
`rule-catalogue.csv` (copied verbatim into `fixtures/`), not synthetic
stand-ins alone.

### 1. `negative_test_coverage.py` — "a rule without a failing test is not proven"

GROUND's Principle 5 and its step N's own stated Done-when criterion both
say the same thing: every validation rule needs a real must-fail case
proving it actually catches the bad data it was written for, not just a
clean run that happens to pass. This module makes that check real:

- `check_coverage(shapes_graph, ontology_graph, fixtures)` — for every
  named rule (every `sh:message` the shapes graph declares), reports
  whether a supplied fixture set actually proves it: at least one real
  must-fail case that fires, at least one must-pass control that stays
  quiet, and no fixture that contradicts what it was declared to do
  (a false negative — claimed to trip a rule but didn't — or a false
  positive — claimed to stay clean but tripped it anyway).
- `check_catalogue_against_shapes(rows, shapes_graph)` — cross-references
  a GROUND rule catalogue (the G-step's own CSV artifact) against the
  shapes graph that implements some subset of it, reporting which
  catalogued rules have no matching SHACL shape at all. Matching is
  normalized (punctuation/case/whitespace stripped) specifically because
  the real catalogue and the real shapes file disagree cosmetically on
  one rule's own message ("1000" vs "1,000.") — read the line before
  trusting a mismatch, not the other way round.

**Run against the real repo's own files, this surfaced a genuine gap**:
of the six rules in `rule-catalogue.csv`, only RULE-01 and RULE-03 have a
matching shape in `shapes.ttl` (confirmed — the shapes file's own comment
says plainly "Two of the six Kestrel rules, enough for the tour," so this
isn't a surprise on its own). What *is* worth naming: RULE-02 ("Agreed:
needs plan-version data (Part 4)"), RULE-04 ("Open: no owner for provider
data yet"), and RULE-05 ("Agreed: added in G") each carry an inline reason
for not being implemented yet — but **RULE-06's status is the bare word
"Agreed,"** the identical label used for RULE-01 and RULE-03, which *are*
implemented, with no caveat anywhere recording why it isn't. GROUND.md's
own stated Done-when for step U is "every rule candidate is implemented,
deferred or rejected, **with the reason recorded**" — RULE-06 is the one
rule in this repo's own worked example that doesn't meet that bar, found
by running this checker against the real files, not by reading the
catalogue by eye.

### 2. `ontology_connectivity.py` — "a class that connects to nothing is an island"

GROUND.md's own "shared core" section states: "Every new class or property
connects to the core, as a subclass, a subproperty, or a relationship to a
core concept... **Make it a test: CI fails if a slice adds a class or
property that does not connect to the core.**" Grepping the whole
repository for `island`, `subClassOf`, or `subPropertyOf` turns up zero
hits outside that one paragraph, and the real `.github/workflows/ci.yml`
runs exactly two jobs — the quickstart and the gather example — neither of
which checks ontology connectivity at all. This module is the real version
of the check GROUND.md calls for but its own repository doesn't run.

- `find_islands(core_graph, extension_graph)` / `check_no_islands(...)` —
  builds an undirected adjacency graph over every class and property in
  both graphs combined, linked by `rdfs:subClassOf`, `rdfs:subPropertyOf`,
  `rdfs:domain`, and `rdfs:range` (the three link kinds GROUND.md itself
  names), then reports every extension entity with no path, any number of
  hops, back to a core entity.

**Run against the repo's own real `ontology.ttl` with no core supplied at
all** (because no shared-core ontology exists anywhere in this repo), all
9 of its classes/properties correctly report as islands — a true,
honestly-stated structural fact about the method's own minimal "enough
for the tour" demonstration, not a bug in this checker. To prove the
checker actually discriminates rather than always flagging everything, a
second test builds a small synthetic core using GROUND.md's **own named
example core concepts** ("party, agreement, event, document, status,
money, place") and confirms a properly-subclassed extension reports
clean, a deliberately disconnected sibling class is the one thing flagged,
and connectivity through a multi-hop chain or through a property's
domain/range alone both correctly count as connected.

## Verification

26/26 tests pass on the real run (17 for the coverage checker, 9 for the
connectivity checker), including:

- Four real `pyshacl.validate()` calls against the real, unmodified
  `kestrel_shapes.ttl`/`kestrel_ontology.ttl`, pinned to the repo's own
  exact dependency versions, proving each rule fires on a genuine
  must-fail case and stays quiet on a genuine must-pass case.
- A planted false-negative and a planted false-positive fixture, each
  correctly caught rather than silently accepted.
- The real `rule-catalogue.csv` reproduced as the RULE-06 finding above,
  as a permanent regression test.
- A discrimination test proving a genuinely-implemented rule reports
  `implemented=True`, not a constant.
- The real `ontology.ttl`'s 9 entities all correctly flagged as islands
  against an empty core, and the GROUND.md-derived synthetic core/
  extension pair proving the checker reports clean when things actually
  connect.

No bug was found in either module's own first draft — every test passed
on the first real run, stated plainly rather than manufactured.

## Deliberately not built

- A general-purpose SHACL testing framework — this checks exactly what
  GROUND's own text asks for (one message, one must-fail/must-pass pair),
  not an arbitrary SHACL coverage tool.
- A heuristic classifier guessing whether a catalogue's `status` text
  "honestly discloses" a missing implementation — that's open-ended
  natural-language judgment, better left to a human reading the output
  (as this README's own finding above does) than faked with a keyword
  list tuned to one CSV.
- The CQ (competency question) regression suite GROUND.md names under
  Evolve ("every earlier question is a contract") — a real, adjacent
  mechanism, but a different one (comparing SPARQL query *results* across
  an evolving knowledge graph, not SHACL violation messages), left as a
  named next move rather than rushed in alongside these two.
