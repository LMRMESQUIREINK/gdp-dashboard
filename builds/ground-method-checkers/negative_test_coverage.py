"""
negative_test_coverage.py -- verifies SHACL validation rules actually have
real must-fail/must-pass test coverage, operationalizing the GROUND
Ontology Method's own central, repeated discipline:

  Principle 5: "Test what must fail. A rule without a failing test is not
  proven."
  Step N's stated Done-when: "every rule has at least one must-fail case."
  Step U's stated Done-when: "Every rule candidate is implemented,
  deferred or rejected, with the reason recorded."

Built from reading github.com/cloudbadal007/ground-ontology-method
directly (its real shapes.ttl, ontology.ttl and rule-catalogue.csv, all
cloned fresh, pinned to the project's own exact pyshacl==0.40.1 /
rdflib==7.6.0 versions, and run for real against the real quickstart --
not guessed from the README's prose).

Running this against the repo's own real files surfaces a concrete gap
the method's own prose doesn't: two of the six catalogued rules (RULE-05,
RULE-06) are marked "Agreed" in rule-catalogue.csv with no matching SHACL
shape anywhere in shapes.ttl, and one of the two (RULE-06) carries no
inline reason at all for that -- the exact state step U's Done-when
criterion says should never happen un-recorded.

Nothing here claims to be a general-purpose SHACL testing framework. It
checks exactly what the method's own text asks for: per declared rule,
is there a real fixture that proves the rule fires on the bad data it
was written for, and a real fixture that proves it stays quiet on clean
data.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

from pyshacl import validate
from rdflib import Graph
from rdflib.namespace import SH


# ---------------------------------------------------------------------
# Fixtures and coverage over the SHACL shapes graph
# ---------------------------------------------------------------------


@dataclass(frozen=True)
class Fixture:
    """One test case: a small data graph, the focus node under test, and
    whether this fixture is meant to trip a specific named rule (a
    must-fail case) or to stay clean of it (a must-pass control)."""

    id: str
    data_graph: Graph
    focus_node: object
    expects_message: str | None  # the exact sh:message text this fixture targets
    should_fire: bool  # True = must-fail case, False = must-pass control


@dataclass
class RuleCoverage:
    message: str
    severity: str  # "Violation" or "Warning", as declared in the shapes graph
    must_fail_fixtures: list[str] = field(default_factory=list)
    must_pass_fixtures: list[str] = field(default_factory=list)
    false_negatives: list[str] = field(default_factory=list)  # claimed should_fire=True but didn't fire
    false_positives: list[str] = field(default_factory=list)  # claimed should_fire=False but did fire

    @property
    def proven(self) -> bool:
        """Principle 5, made literal: this rule has at least one real
        must-fail case that actually fires, and no fixture contradicted
        what it was declared to do."""
        return bool(self.must_fail_fixtures) and not self.false_negatives and not self.false_positives


def extract_named_rules(shapes_graph: Graph) -> list[tuple[str, str]]:
    """Every (message, severity) pair the shapes graph itself declares.

    A rule with no sh:message is out of scope for this checker -- there
    would be nothing to confirm a fixture tripped. Severity is read as
    the URI's local name (e.g. "Violation", "Warning"); a shape with no
    declared severity defaults to SHACL's own default, "Violation"."""
    rules: dict[str, str] = {}
    for message_node in shapes_graph.objects(None, SH.message):
        message = str(message_node)
        shape_nodes = set(shapes_graph.subjects(SH.message, message_node))
        severity = "Violation"
        for shape_node in shape_nodes:
            sev = shapes_graph.value(shape_node, SH.severity)
            if sev is not None:
                severity = str(sev).rsplit("#", 1)[-1]
        rules[message] = severity
    return sorted(rules.items())


def run_fixture(fixture: Fixture, shapes_graph: Graph, ontology_graph: Graph) -> set[str]:
    """Validate (ontology + fixture data) against the shapes graph and
    return the set of sh:resultMessage strings triggered for this
    fixture's focus node -- the same extraction run_ground.py itself
    uses in the real repo, reused here rather than reimplemented
    differently."""
    data = Graph()
    for triple in fixture.data_graph:
        data.add(triple)
    _, report, _ = validate(data, shacl_graph=shapes_graph, ont_graph=ontology_graph)
    messages: set[str] = set()
    for result in report.subjects(SH.focusNode, fixture.focus_node):
        msg = report.value(result, SH.resultMessage)
        if msg is not None:
            messages.add(str(msg))
    return messages


def check_coverage(
    shapes_graph: Graph, ontology_graph: Graph, fixtures: list[Fixture]
) -> list[RuleCoverage]:
    """For every named rule in shapes_graph, report whether the supplied
    fixtures actually prove it -- per Principle 5, a rule counts as
    proven only once a real must-fail fixture is shown to trip it."""
    by_message = {msg: RuleCoverage(message=msg, severity=sev) for msg, sev in extract_named_rules(shapes_graph)}

    for fixture in fixtures:
        if fixture.expects_message is None:
            continue
        rc = by_message.get(fixture.expects_message)
        if rc is None:
            raise ValueError(
                f"fixture {fixture.id!r} names a rule message not declared in "
                f"the shapes graph: {fixture.expects_message!r}"
            )
        fired_messages = run_fixture(fixture, shapes_graph, ontology_graph)
        actually_fired = fixture.expects_message in fired_messages
        if fixture.should_fire:
            (rc.must_fail_fixtures if actually_fired else rc.false_negatives).append(fixture.id)
        else:
            (rc.false_positives if actually_fired else rc.must_pass_fixtures).append(fixture.id)

    return sorted(by_message.values(), key=lambda rc: rc.message)


# ---------------------------------------------------------------------
# Cross-referencing a rule catalogue (G's own artifact) against the
# shapes graph that actually implements some subset of it (U's artifact)
# ---------------------------------------------------------------------


_NORMALIZE_RE = re.compile(r"[^a-z0-9]")


def _normalize(text: str) -> str:
    """Strip punctuation/case/whitespace so a cosmetic difference (a
    comma in "1,000" vs "1000", trailing punctuation) never manufactures
    a false "not implemented" finding -- read the line, never the
    match."""
    return _NORMALIZE_RE.sub("", text.lower())


@dataclass(frozen=True)
class CatalogueRule:
    rule_id: str
    message: str
    status: str


@dataclass
class CatalogueCoverageResult:
    rule_id: str
    status: str
    implemented: bool  # a normalized-matching sh:message exists in the shapes graph


def load_catalogue_csv(path: str | Path) -> list[CatalogueRule]:
    """Read a GROUND rule-catalogue.csv (the 'id', 'message', 'status'
    columns G's own template defines)."""
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rows.append(CatalogueRule(rule_id=row["id"], message=row["message"], status=row["status"]))
    return rows


def check_catalogue_against_shapes(
    rows: list[CatalogueRule], shapes_graph: Graph
) -> list[CatalogueCoverageResult]:
    """For every catalogued rule, report whether a SHACL shape actually
    implements it -- the structural fact step U's own Done-when
    criterion requires to be recorded for every rule, one way or the
    other."""
    shape_messages_norm = {_normalize(str(m)) for m in shapes_graph.objects(None, SH.message)}
    return [
        CatalogueCoverageResult(
            rule_id=row.rule_id,
            status=row.status,
            implemented=_normalize(row.message) in shape_messages_norm,
        )
        for row in rows
    ]
