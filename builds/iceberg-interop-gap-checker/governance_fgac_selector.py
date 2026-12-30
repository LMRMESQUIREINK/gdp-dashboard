"""
A real, standalone implementation of the two governance-chapter mechanisms
named in "An Architect's Guide to Multi-Engine Lakehouses: What's Solved
and What Isn't" (Snowflake, Jason Hughes / Jim Lebonitte, dated
2026-08-28) -- see /notes/multi-engine-lakehouse-analysis.md's third
("2-3 weeks, advanced") suggested next move:

1. **Credential-vending discipline (object-level access).** The book's
   own headline claim is quoted directly: "Object-level access control is
   largely addressed. The catalog-vended, temporary scoped credential
   pattern -- where the catalog holds long-lived storage credentials and
   issues short-lived tokens to engines when access is allowed -- works
   well and is broadly supported." Its own Chapter 1 pressure-test
   question operationalizes the risk precisely: "does it do so exclusively
   through catalog-vended, short-lived scoped credentials, or do any
   engines require long-lived credentials that bypass the catalog
   entirely? And does that hold in both directions: when the catalog is
   the source of truth for a table and when it's the consumer for a
   table?" -- the SAME bidirectional, three-state shape (confirmed-good /
   confirmed-bad / undocumented) this build's own
   `check_irc_bidirectional_compliance()` already established for a
   different axis (IRC inbound/outbound). This is a genuinely distinct
   check, not a duplicate: that existing function's
   `vended_credentials_produced`/`vended_credentials_consumed` fields ask
   whether a CATALOG supports the vending PROTOCOL at all during IRC
   federation; this one asks whether an ENGINE's real-world access pattern
   actually stays exclusive to vended credentials, in each of the two
   roles the book names (source-of-truth vs. consumer), never whether the
   mechanism exists on paper.

2. **FGAC (fine-grained access control) approach selection.** Row- and
   column-level security is "a different story" from object-level access
   -- "not fully standardized across platforms," per the book -- and it
   names, in a real table (Figure 3/5, Chapter 4), five practical
   approaches with their own Description/Pros/Cons/Best-for columns:
   Reject, Scan Plan API, Redirection, Organization-orchestrated
   materialization, and FGAC policy replication -- plus a sixth, "trusted
   engines," which the book states explicitly "is the long-term
   direction, not something that works today." Every rule below quotes
   that table's own "Best for" column verbatim as its evidence string,
   not an inference from the surrounding prose.

Deliberately built here rather than as a bolt-on to
/builds/security-trimmed-index/'s ACL-filtered-query mechanism or
/builds/policy-control-plane/policy/egress_gateway.py's network-
destination allow-list, even though the suggested next-move named either
as a candidate home: both of those are real, but they each gate a
DIFFERENT axis -- which rows a query may see, or which network
destination a call may reach -- never which GOVERNANCE ARCHITECTURE an
organization should adopt for row/column policies. Forcing this into
either would be a strained fit. This module continues the same book, the
same build, and reuses this build's own existing three-state
(True/False/None-undocumented) discipline more naturally than either
suggested build's own domain does.

Scope, stated plainly: this is a DECISION TABLE over caller-supplied
facts -- it never inspects a real catalog, SDK version, or policy engine
itself. Matches this build's established "the caller supplies what it
already knows, the module never guesses" discipline (see
iceberg_interop_gap_checker.py's own module docstring).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Optional

# ---------------------------------------------------------------------------
# 1. Credential-vending discipline (object-level access)
# ---------------------------------------------------------------------------

# Quoted directly from the book's governance chapter (Chapter 1, "The
# highest stakes"): the headline claim this whole mechanism is testing.
CREDENTIAL_VENDING_HEADLINE_CLAIM = (
    "Object-level access control is largely addressed. The catalog-vended, "
    "temporary scoped credential pattern -- where the catalog holds "
    "long-lived storage credentials and issues short-lived tokens to "
    "engines when access is allowed -- works well and is broadly "
    "supported. Most engines and platforms support this, but "
    "unfortunately, not all."
)


class CredentialVendingDirectionVerdict(str, Enum):
    CONFIRMED_EXCLUSIVE = "confirmed_exclusive"
    CONFIRMED_BYPASS = "confirmed_bypass"
    UNDOCUMENTED = "undocumented"


_DIRECTION_EVIDENCE = {
    CredentialVendingDirectionVerdict.CONFIRMED_EXCLUSIVE: (
        "Confirmed exclusive use of catalog-vended, short-lived scoped "
        "credentials in this role -- no bypass risk documented here."
    ),
    CredentialVendingDirectionVerdict.CONFIRMED_BYPASS: (
        "Confirmed to require long-lived credentials that bypass the "
        "catalog entirely in this role -- the exact risk the book's own "
        "pressure-test question names: 'any engines require long-lived "
        "credentials that bypass the catalog entirely.'"
    ),
    CredentialVendingDirectionVerdict.UNDOCUMENTED: (
        "Undocumented in this role -- not confirmed exclusive, not "
        "confirmed bypassing. Treat as a gap to verify directly, not as a "
        "confirmed failure, matching this build's existing three-state "
        "discipline for IRC bidirectional compliance."
    ),
}


def _classify_direction(exclusive: Optional[bool]) -> CredentialVendingDirectionVerdict:
    if exclusive is True:
        return CredentialVendingDirectionVerdict.CONFIRMED_EXCLUSIVE
    if exclusive is False:
        return CredentialVendingDirectionVerdict.CONFIRMED_BYPASS
    return CredentialVendingDirectionVerdict.UNDOCUMENTED


@dataclass(frozen=True)
class CredentialVendingDisciplineReport:
    """as_source_of_truth / as_consumer: each True (confirmed exclusive
    use of catalog-vended short-lived credentials in that role), False
    (confirmed to require a long-lived bypass credential in that role), or
    None (undocumented -- the book's Q1 asks for this check in BOTH
    directions precisely because one role passing says nothing about the
    other: 'when the catalog is the source of truth for a table AND when
    it's the consumer for a table')."""

    source_of_truth_verdict: CredentialVendingDirectionVerdict
    consumer_verdict: CredentialVendingDirectionVerdict
    source_of_truth_evidence: str
    consumer_evidence: str

    @property
    def fully_compliant(self) -> bool:
        """True only when BOTH roles are confirmed exclusive. A single
        confirmed bypass in either role, or an undocumented role, means
        this is not (yet) proven compliant -- never inferred optimistically
        from the other role's result."""
        return (
            self.source_of_truth_verdict == CredentialVendingDirectionVerdict.CONFIRMED_EXCLUSIVE
            and self.consumer_verdict == CredentialVendingDirectionVerdict.CONFIRMED_EXCLUSIVE
        )

    @property
    def any_confirmed_bypass(self) -> bool:
        return CredentialVendingDirectionVerdict.CONFIRMED_BYPASS in (
            self.source_of_truth_verdict,
            self.consumer_verdict,
        )


def check_credential_vending_discipline(
    exclusive_as_source_of_truth: Optional[bool],
    exclusive_as_consumer: Optional[bool],
) -> CredentialVendingDisciplineReport:
    """Operationalizes the book's own Chapter 1 pressure-test question
    (quoted in the module docstring) as a real bidirectional check, with
    the same three states (confirmed-good / confirmed-bad / undocumented)
    this build's check_irc_bidirectional_compliance() already uses for a
    different axis.
    """
    source_verdict = _classify_direction(exclusive_as_source_of_truth)
    consumer_verdict = _classify_direction(exclusive_as_consumer)
    return CredentialVendingDisciplineReport(
        source_of_truth_verdict=source_verdict,
        consumer_verdict=consumer_verdict,
        source_of_truth_evidence=_DIRECTION_EVIDENCE[source_verdict],
        consumer_evidence=_DIRECTION_EVIDENCE[consumer_verdict],
    )


# ---------------------------------------------------------------------------
# 2. FGAC approach selection
# ---------------------------------------------------------------------------


@dataclass
class FgacRequirements:
    """Plain, caller-supplied facts about one FGAC-protected data set /
    workload -- never inferred, never fetched from a real catalog. Field
    names map directly to the book's own Figure 3/5 table columns.

    single_engine_acceptable: the organization is willing to restrict ALL
        access to policy-protected tables to one engine (the book's own
        "Reject" row AND its separate "Pragmatic guidance" paragraph both
        land on this as the simplest answer when true -- treated here as a
        short-circuiting gate, not one candidate among several, since
        choosing it means the other four approaches' whole reason for
        existing -- letting MULTIPLE engines share the policy-protected
        data -- no longer applies).
    data_size: "small" or "large", matching the table's own "small data
        set" / "large data sets" language.
    write_frequency: "low" or "high", matching "low write frequency" /
        "frequent changes."
    untrusted_engine_count: how many distinct, untrusted engines need
        access to the SAME policy-protected table.
    scan_plan_api_support_confirmed: True (confirmed on Iceberg SDK
        v1.11.0+), False (confirmed below that version), or None
        (undocumented / not verified -- the book's own pragmatic guidance:
        "verify both sides of that claim before you build a dependency on
        it").
    needs_enforcement_now: cannot wait for broader Scan Plan API adoption.
    latency_budget_allows_redirection: can absorb Redirection's added
        latency and infrastructure chokepoint.
    has_existing_policy_tooling_investment: already has Immuta/Collibra-
        class tooling that can push policy definitions to multiple
        platforms.
    needs_audit_grade_certainty: needs certainty about exactly what data
        each engine can access, strong enough to justify Organization-
        orchestrated materialization's operational cost.
    """

    single_engine_acceptable: bool = False
    data_size: str = "small"  # "small" | "large"
    write_frequency: str = "low"  # "low" | "high"
    untrusted_engine_count: int = 1
    scan_plan_api_support_confirmed: Optional[bool] = None
    needs_enforcement_now: bool = False
    latency_budget_allows_redirection: bool = False
    has_existing_policy_tooling_investment: bool = False
    needs_audit_grade_certainty: bool = False


class FgacApproach(str, Enum):
    REJECT = "reject"
    SCAN_PLAN_API = "scan_plan_api"
    REDIRECTION = "redirection"
    ORGANIZATION_ORCHESTRATED_MATERIALIZATION = "organization_orchestrated_materialization"
    FGAC_POLICY_REPLICATION = "fgac_policy_replication"
    TRUSTED_ENGINES = "trusted_engines"  # never a real candidate -- see TRUSTED_ENGINES_NOT_YET_VIABLE


@dataclass(frozen=True)
class ApproachCandidate:
    approach: FgacApproach
    pros: str
    cons: str
    best_for: str  # quoted verbatim from the book's own "Best for" column


# Every string below is quoted verbatim from the book's own Figure 3/5
# "Multi-Engine FGAC Approaches" table (Chapter 4), not paraphrased.
_APPROACH_TEXT = {
    FgacApproach.REJECT: ApproachCandidate(
        approach=FgacApproach.REJECT,
        pros="Zero policy drift risk. Simplest to audit.",
        cons=(
            "Kills legitimate multi-engine use cases. Not a blanket solution "
            "for most organizations needing multi-engine interoperability at "
            "scale -- it's a placeholder."
        ),
        best_for=(
            "Highly sensitive data sets (PII, regulated data); situations in "
            "which you want to define FGAC rules in a single engine and no "
            "other engine should ever touch the data under any circumstances."
        ),
    ),
    FgacApproach.SCAN_PLAN_API: ApproachCandidate(
        approach=FgacApproach.SCAN_PLAN_API,
        pros=(
            "Policy stays in one place. The untrusted engine never sees the "
            "unfiltered rows or unmasked columns."
        ),
        cons=(
            "Support is narrow today -- requires Iceberg SDK v1.11.0 or "
            "later. Runtime materialization cost on every query, though "
            "this can be mitigated via materialization reuse and async "
            "precomputation. Neither is universally implemented yet."
        ),
        best_for=(
            "Smaller data sets, low write frequency, Spark-based workloads "
            "where you can verify SDK version."
        ),
    ),
    FgacApproach.REDIRECTION: ApproachCandidate(
        approach=FgacApproach.REDIRECTION,
        pros="Works today without waiting for Scan Plan API support. Policy stays natively enforced.",
        cons=(
            "Adds latency. Adds infrastructure complexity. The routing "
            "mechanism becomes a chokepoint and a potential failure domain."
        ),
        best_for=(
            "Medium-complexity FGAC, where you need policy enforcement now "
            "and can absorb the latency trade-off."
        ),
    ),
    FgacApproach.ORGANIZATION_ORCHESTRATED_MATERIALIZATION: ApproachCandidate(
        approach=FgacApproach.ORGANIZATION_ORCHESTRATED_MATERIALIZATION,
        pros="Full control. Works with any engine. No SDK version dependency.",
        cons=(
            "Operationally expensive. You're now maintaining pipelines and "
            "keeping physical copies in sync. Staleness is a risk if "
            "refresh cadence slips, as well as data consistency issues if "
            "your source table and downstream materializations of it don't "
            "happen in a single transaction."
        ),
        best_for=(
            "Large data sets with complex FGAC, multiple untrusted engines "
            "with different requirements, or environments where you need "
            "audit-grade certainty about what data each engine can access."
        ),
    ),
    FgacApproach.FGAC_POLICY_REPLICATION: ApproachCandidate(
        approach=FgacApproach.FGAC_POLICY_REPLICATION,
        pros="Each engine enforces natively. No redirection or materialization overhead.",
        cons=(
            "Policy drift is a real and ongoing risk. You're betting that "
            "your replication tooling and your processes keep everything in "
            "sync. A policy update in one place that doesn't propagate "
            "cleanly creates a compliance gap that's hard to detect until "
            "an audit."
        ),
        best_for=(
            "Organizations with an existing investment in Immuta or "
            "Collibra, where the tooling is already doing this work. Hard "
            "to justify building from scratch, unless your organization has "
            "a large appetite and ability for building and maintaining "
            "custom tooling."
        ),
    ),
}

# The book's own sixth, explicitly-not-viable-today approach ("For trusted
# engines: This is the long-term direction, not something that works
# today."). Exposed separately, deliberately never returned by
# select_fgac_approaches() as a real candidate, regardless of input facts
# -- matching this project's standing discipline of never recommending
# something the source itself says doesn't work yet.
TRUSTED_ENGINES_NOT_YET_VIABLE = ApproachCandidate(
    approach=FgacApproach.TRUSTED_ENGINES,
    pros=(
        "No materialization, no redirection. This would work for simple "
        "policies as a starting point."
    ),
    cons=(
        "Variance in SQL dialects, function behavior and the nuances of "
        "execution nonuniformity across engines mean the same policy can "
        "produce different results depending on where it runs. There's "
        "also a security requirement: the engine instance needs to "
        "restrict user access to the underlying nodes, or data "
        "exfiltration via memory or spill-file access is possible -- "
        "you're trusting a specific deployed instance with specific access "
        "controls in place, not trusting an engine generically."
    ),
    best_for=(
        "Nothing today -- 'This is the long-term direction, not something "
        "that works today.' Discussions are underway in the Iceberg and "
        "Apache Polaris communities; broad production adoption may still be "
        "a year out or further."
    ),
)


@dataclass(frozen=True)
class Rule:
    """One FGAC-selection decision rule, the same shape as this project's
    existing /builds/orchestration-decision-engine/decision_engine.py
    Rule: condition is a real predicate over the FULL requirements dataclass
    (never a flat field-comparison string), so it can express the book's
    own compound best-for conditions (e.g. 'small data set AND low write
    frequency AND verified SDK') exactly.

    Deliberately NOT first-match-wins, unlike DecisionEngine: the book's
    own text states explicitly that several approaches can be
    simultaneously valid depending on the situation ('Where one approach
    may make more sense for a given situation, a different approach could
    make more sense for a different situation') -- select_fgac_approaches()
    below returns every rule that matches, not just the first, since
    forcing a single answer would misrepresent what the book itself says.
    """

    approach: FgacApproach
    condition: Callable[[FgacRequirements], bool]


_FGAC_RULES: list[Rule] = [
    Rule(
        FgacApproach.SCAN_PLAN_API,
        lambda r: (
            r.scan_plan_api_support_confirmed is True
            and r.data_size == "small"
            and r.write_frequency == "low"
        ),
    ),
    Rule(
        FgacApproach.REDIRECTION,
        lambda r: r.needs_enforcement_now and r.latency_budget_allows_redirection,
    ),
    Rule(
        FgacApproach.ORGANIZATION_ORCHESTRATED_MATERIALIZATION,
        lambda r: (
            (r.data_size == "large" and r.untrusted_engine_count >= 2)
            or r.needs_audit_grade_certainty
        ),
    ),
    Rule(
        FgacApproach.FGAC_POLICY_REPLICATION,
        lambda r: r.has_existing_policy_tooling_investment,
    ),
]


@dataclass(frozen=True)
class FgacSelectionReport:
    reject_short_circuited: bool
    candidates: list  # list[ApproachCandidate]
    not_yet_viable: ApproachCandidate = TRUSTED_ENGINES_NOT_YET_VIABLE

    @property
    def no_candidate_matched(self) -> bool:
        """True when single_engine_acceptable is False and none of the
        other four approaches' Best-for conditions are met -- an honest,
        real outcome the book's own chapter leaves open ('There's
        considerably more ground to cover here than this chapter allows'),
        never forced into a fabricated recommendation."""
        return not self.reject_short_circuited and not self.candidates


def select_fgac_approaches(req: FgacRequirements) -> FgacSelectionReport:
    """Returns every FGAC approach whose Best-for condition the given
    requirements satisfy. Reject is a short-circuiting gate, not one
    candidate among several: choosing to restrict ALL access to a single
    engine makes sharing the policy-protected table across multiple
    engines -- the whole reason the other four approaches exist -- moot,
    matching the book's own "Pragmatic guidance" paragraph, which
    recommends exactly this as the simplest path for large/complex FGAC
    regardless of sensitivity level, whenever single-engine access is
    acceptable.
    """
    if req.single_engine_acceptable:
        return FgacSelectionReport(reject_short_circuited=True, candidates=[_APPROACH_TEXT[FgacApproach.REJECT]])

    candidates = [_APPROACH_TEXT[rule.approach] for rule in _FGAC_RULES if rule.condition(req)]
    return FgacSelectionReport(reject_short_circuited=False, candidates=candidates)


# ---------------------------------------------------------------------------
# Tying both mechanisms together
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class GovernanceDecision:
    """needs_row_or_column_policy=False means the book's own headline claim
    applies directly: object-level access via catalog-vended credentials is
    the whole mechanism, and FGAC approach selection never runs at all
    (there is nothing for an FGAC approach to decide). When True, FGAC
    approach selection ALSO runs -- the book is explicit that FGAC is a
    layer ON TOP of object-level access, never a replacement for it
    ('Object-level access control is largely addressed... Fine-grained
    access control, on the other hand, is a different story')."""

    credential_vending: CredentialVendingDisciplineReport
    needs_row_or_column_policy: bool
    fgac_selection: Optional[FgacSelectionReport]


def evaluate_governance_mechanism(
    needs_row_or_column_policy: bool,
    exclusive_as_source_of_truth: Optional[bool],
    exclusive_as_consumer: Optional[bool],
    fgac_requirements: Optional[FgacRequirements] = None,
) -> GovernanceDecision:
    """The single entry point tying the credential-vending discipline check
    to FGAC approach selection, matching the book's own layering: object-
    level access (credential vending) is always evaluated; FGAC approach
    selection only runs when row/column policies are actually needed.
    """
    credential_report = check_credential_vending_discipline(
        exclusive_as_source_of_truth, exclusive_as_consumer
    )
    if not needs_row_or_column_policy:
        return GovernanceDecision(
            credential_vending=credential_report,
            needs_row_or_column_policy=False,
            fgac_selection=None,
        )
    req = fgac_requirements or FgacRequirements()
    return GovernanceDecision(
        credential_vending=credential_report,
        needs_row_or_column_policy=True,
        fgac_selection=select_fgac_approaches(req),
    )
