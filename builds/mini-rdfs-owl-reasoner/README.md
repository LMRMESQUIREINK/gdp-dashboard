# mini-rdfs-owl-reasoner

A real, dependency-free Python RDF/RDFS/OWL-lite triple store and
reasoner, built from "Ontology in AI: The Semantic Layer That Turns Data
into Reliable Intelligence" (DhanushKumar, Medium). Full analysis in
`/notes/ontology-in-ai-semantic-layer-analysis.md`.

## What this is, and isn't

This is **not** a general OWL DL reasoner, and doesn't pretend to be. It
implements exactly the inference rules and consistency checks the
article itself works through by hand, and nothing beyond them:

- `rdfs:subClassOf` transitive closure (type inference up a class
  hierarchy, any number of hops).
- `rdfs:domain` / `rdfs:range` inference (adding a type assertion from a
  property's declared domain/range) — including the article's own
  explicitly-stated subtlety: this is an **inference rule, not a
  validation rule**. It does not reject wrong data; it adds a type
  assertion even for data that's probably wrong.
- `owl:disjointWith` inconsistency detection (OWL-level, not RDFS-level —
  this is exactly the distinction the article draws between the two
  languages).
- `owl:FunctionalProperty` violation detection (more than one distinct
  value for a property declared to have at most one).
- `owl:inverseOf` derivation.
- `owl:TransitiveProperty` closure (a general mechanism — `partOf`'s own
  closure is genuinely transitive-property closure, a different code
  path from `rdfs:subClassOf`'s closure even though both produce
  multi-hop inference).
- The open-world assumption as actual, checkable behavior:
  `Graph.has_property()` returns `"TRUE"` or `"UNKNOWN"`, and the
  returned value is a `str` from a fixed two-member set — there is no
  code path that can ever produce `"FALSE"` for an absent property.

No `owl:equivalentClass`, no cardinality restrictions beyond
`FunctionalProperty`, no custom SWRL-style rules, no full description-
logic classification — none of those are worked through with a concrete
example in the source article, so none of them are built here.

## Verified against the article's own worked examples, not invented fixtures

Every test in `test_reasoner.py` is named after, and reproduces exactly,
a specific passage of the source article:

- `PremiumCustomer rdfs:subClassOf Customer` → `customer7` infers
  `Customer` from `PremiumCustomer`.
- The two-hop chain the article states explicitly beyond the one-hop
  example: `ExpressShipment → Shipment → LogisticsEvent`.
- `placedBy`'s domain/range inferring `order142 a Order` and
  `customer7 a Customer` — **and** the article's own "accidentally wrong
  data" example reproduced literally: `product99 placedBy customer7`
  with `placedBy domain Order` infers `product99 a Order`, exactly as
  the article says RDFS will (silently, without flagging it as invalid).
- `Customer owl:disjointWith Product` with `item1` asserted both →
  flagged as a real inconsistency, proven to still fire when one of the
  two conflicting types only exists because it was inferred, not
  asserted directly (the real-world case the article's abstract example
  doesn't spell out, but the mechanism has to handle).
- `hasBirthDate` as `owl:FunctionalProperty`, two distinct birthdates for
  one person → flagged; one birthdate, or the same value stored twice →
  not flagged.
- `hasParent owl:inverseOf hasChild`, `alice hasParent bob` → `bob
  hasChild alice` derived (and proven symmetric: starting from the
  `hasChild` side alone still derives the `hasParent` side).
- `partOf` as `owl:TransitiveProperty`, Chennai → Tamil Nadu → India →
  Chennai partOf India derived — with a control test proving the exact
  same two-hop shape is **not** closed when the property isn't declared
  transitive, so the closure is shown to come from the schema
  declaration, not from shape alone.
- The open-world `hasEmail` example: a missing property reports
  `"UNKNOWN"`, never `"FALSE"`.
- The full "compact example" Turtle block from the article, reproduced
  end to end as one scenario — including confirming the literal `1250.00`
  total never gets sent through range inference as if it were a resource.

20/20 tests pass on the real run. No bug found in this module's own
first draft — stated plainly rather than manufactured.

## A real formatting defect found in the source article, not built from

Measuring the article's own text before reading it for meaning (per this
project's standing discipline) turned up a genuine copy-paste defect:
the exact same three-sentence "Classes... Individuals... axioms..."
paragraph from the "The building blocks" section is duplicated verbatim
inside the "1. RDF" section's "How it works" paragraph, where it breaks
the real sentence in two — the published text literally reads
"...is suspicious.data into atomic units called triples," fusing the
end of the misplaced paragraph directly onto the start of the sentence
it actually interrupted ("RDF breaks down data into atomic units called
triples..."). Confirmed by exact-string grep on the saved source
(`grep -c` returns 2 for the paragraph's own first sentence, occurring
once in its correct place and once spliced into the wrong section) — a
measurable editing artifact, not a technical claim to verify or build
from. Full write-up in the analysis note.

## Run it

```bash
python3 test_reasoner.py
```
