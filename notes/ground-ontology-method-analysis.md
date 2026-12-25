# Deep analysis: The GROUND Ontology Method

Source: a bare zip upload, `ground-ontology-method-main.zip`, no
accompanying instruction — same bare-upload-is-the-instruction convention
as every other round in this project. The zip is a real, live GitHub
repository: `github.com/cloudbadal007/ground-ontology-method`, confirmed
via `git ls-remote` before touching anything, MIT-licensed code / CC BY
4.0-licensed guide, author Pankaj Kumar (`@cloudbadal007`). Its own
`CITATION.cff` dates it `2026-12-14` — released the day before this round.

**GROUND** is a six-step method (Gather, Represent, Onboard, Uphold,
Negative-tests, Defend) for taking an enterprise ontology all the way from
a business question to an AI agent that checks facts in a knowledge graph
before acting, logging an Allow/Escalate/Block decision bound to the exact
rules version that produced it. The repo's own framing is precise about
its own scope relative to established methods: "Existing methods end when
the ontology is published. GROUND ends when the agent acts."

## What was actually run, not just read

Unlike most sources this project analyzes, this one ships two real,
CI-verified, runnable examples with committed `expected_output.txt`
files. Both were installed at the repo's own exact pinned dependency
versions (`pyshacl==0.40.1`, `rdflib==7.6.0`) and run for real:

- `example/kestrel-claims/quickstart/run_ground.py` — loads a fictional
  insurer's legacy SQLite claims database into an RDF knowledge graph,
  runs a competency-question SPARQL query, and validates three claims
  against two SHACL shapes (a policy-in-force check, a $1,000
  auto-approve ceiling). Output matched `expected_output.txt` byte for
  byte on the first run.
- `example/kestrel-claims/1-gather/profile_status.py` — the G-step's own
  worked investigation into what a legacy status code ('A') actually
  means, split before/after a system upgrade date. Output also matched
  exactly.

The README's own central, specific claim — "open `shapes.ttl`, change the
auto-approve limit from `1000` to something else, and run it again —
watch `C-1002`'s decision change" — was verified directly rather than
taken on trust: raising the limit to 5000 flips `C-1002` from `ESCALATE`
to `ALLOW`; restoring it flips it back exactly.

## Credited

- The method's own precise framing of what it adds over established
  ontology methods (Ontology Development 101, METHONTOLOGY, NeOn,
  eXtreme Design/SAMOD, LOT) is specific and checkable against each
  named method's own real scope, not a vague "we're different" claim.
- The `rules_version` mechanism (`run_ground.py`'s `rules_version()`)
  canonicalizes the SHACL shapes graph via `rdflib.compare.
  to_canonical_graph()` before hashing it — the correct technique for a
  stable fingerprint of an RDF graph, which has no canonical
  serialization order on its own; hashing the raw file bytes would be
  fragile to comment/whitespace/triple-reordering changes that don't
  change the rules' actual meaning. A real, non-trivial, correctly-
  applied technique.
- The worked example's own honest self-disclosure: `shapes.ttl`'s
  comment states plainly "Two of the six Kestrel rules, enough for the
  tour" — the quickstart never claims to implement more than it does.
- The `legacy.sql` comment ("Column names are kept as cryptic as the real
  thing usually is") and the G-step's actual three-interviews-disagree
  sequence diagram are a credible, specific illustration of the method's
  stated "from a legacy system" entry path, not an abstract placeholder.

## The two real findings, each verified by running real code against the repo's own real files

### 1. A rule catalogued as "Agreed" with no recorded reason for being unimplemented

GROUND.md states step U's own Done-when criterion plainly: "Every rule
candidate is implemented, deferred or rejected, **with the reason
recorded**." The repo's real `rule-catalogue.csv` (the G-step's own
artifact) lists six rules; only two (RULE-01, RULE-03) have a matching
SHACL shape in the real `shapes.ttl` — expected, per the shapes file's
own disclosure above. But checking the other four's `status` field
directly: RULE-02 ("Agreed: needs plan-version data (Part 4)"), RULE-04
("Open: no owner for provider data yet"), and RULE-05 ("Agreed: added in
G") each carry an inline note explaining the gap. **RULE-06's status is
the bare word "Agreed"** — the identical label used for the two rules
that actually are implemented — with nothing recording why it has no
shape at all. This is the one rule in the method's own single worked
example that doesn't meet its own stated Done-when bar, found by building
a real coverage checker and running it against the real CSV and the real
TTL file, not by reading the catalogue by eye.

A real, specific care taken while building this check: the catalogue's
own message text for RULE-03 reads "...limit of 1000." (no comma) while
the real `shapes.ttl`'s `sh:message` reads "...limit of 1,000." (with a
comma) — a byte-level mismatch that a naive exact-string comparison would
have misreported as "RULE-03 not implemented either," a false positive.
Caught and fixed by normalizing punctuation/whitespace/case before
comparing, confirmed directly against both real strings before trusting
the checker's output.

### 2. The "no islands" CI check GROUND.md calls for isn't run anywhere in its own repo

GROUND.md's "shared core" section states: "Every new class or property
connects to the core, as a subclass, a subproperty, or a relationship to
a core concept... A class that connects to nothing is an island... **Make
it a test: CI fails if a slice adds a class or property that does not
connect to the core.**" Grepping the whole repository for `island`,
`subClassOf`, or `subPropertyOf` returns zero hits outside that one
paragraph, and the real `.github/workflows/ci.yml` — read directly, not
assumed — runs exactly two jobs (the quickstart, the gather example),
neither of which checks ontology connectivity at all. Separately: the
real worked-example ontology (`ontology.ttl`) declares three classes
(Member, Policy, Claim) and six properties with zero `rdfs:subClassOf` or
reference to any shared core ontology anywhere — confirmed by running a
real connectivity checker against it with an empty core graph, since none
exists in this repo, and finding all nine entities correctly flagged.

Stated plainly, not as an accusation: the worked example is explicitly a
one-minute, two-of-six-rules "tour," and GROUND.md's own shared-core
section was added in version 0.2 per its changelog — a real, honest gap
between what the method's spec recommends and what its own single
demonstration (and its own CI) currently shows, not a contradiction
undermining the method's substance.

## Built

Checked `/builds/` first across both findings: `mini-rdfs-owl-reasoner`
does RDFS/OWL-lite *inference* (subclass closure, domain/range inference,
disjoint-class/functional-property violation detection) but implements no
SHACL validation and no ontology-connectivity check anywhere; `okf-
navigator` does concept-level dependency-impact analysis over a different
kind of knowledge-file bundle, not RDF classes; `ontology-observability-
gate` is a `ruthless-gate` verdict page from an unrelated earlier source,
not a reusable checker. Neither of this round's two mechanisms exists
anywhere in this project yet.

**Built**: `/builds/ground-method-checkers/` —

- `negative_test_coverage.py`: `check_coverage()` (per-rule must-fail/
  must-pass proof, with explicit false-negative/false-positive detection
  when a fixture's claimed outcome doesn't match what pySHACL actually
  reports) and `check_catalogue_against_shapes()` (the G-catalogue-vs-
  U-shapes cross-reference that surfaced finding #1).
- `ontology_connectivity.py`: `find_islands()`/`check_no_islands()` (the
  undirected-graph reachability check that surfaced finding #2), proven
  against both the real repo's own files and a synthetic case built from
  GROUND.md's own named example core concepts ("party, agreement, event,
  document, status, money, place") to prove the checker actually
  discriminates rather than always flagging everything.

Both modules were verified against the real, unmodified
`kestrel_shapes.ttl`/`kestrel_ontology.ttl`/`kestrel_rule_catalogue.csv`
(copied into `fixtures/`, MIT/CC-BY-licensed, attributed), not synthetic
stand-ins alone, running real `pyshacl.validate()` calls at the repo's
own pinned dependency versions. 26/26 tests pass on the real run. No bug
was found in either module's own first draft — every test passed on the
first real run, stated plainly rather than manufactured.

Deliberately not built: a general-purpose SHACL testing framework (this
checks exactly the two things GROUND's own text asks for, nothing
broader); a heuristic "does this status text honestly disclose a gap"
classifier (left as a human judgment call, same discipline as every
other open-ended-language finding in this project); and the CQ
regression suite GROUND.md names under Evolve ("every earlier question
is a contract") — a real, adjacent, but structurally different
mechanism (comparing SPARQL query results across an evolving graph, not
SHACL messages), left as a named next move.
