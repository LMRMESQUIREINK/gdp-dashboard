"""
Standalone, dependency-free checks for two of the real, mechanically-checkable
gaps named in "An Architect's Guide to Multi-Engine Lakehouses: What's Solved
and What Isn't" (Snowflake, Jason Hughes / Jim Lebonitte, dated 2026-08-28):

1. Column-statistics coverage: Iceberg's real
   write.metadata.metrics.max-inferred-column-defaults table property defaults
   to 100 (confirmed directly against Apache Iceberg's own configuration.md,
   not just the book's own claim). Columns beyond that position in a table's
   schema get no min/max bounds, no null counts, no value counts in manifest
   metadata unless the property is explicitly raised -- a silent, no-error
   query-performance gap the book names as "concrete and frequently
   overlooked."

2. IRC (Iceberg REST Catalog) bidirectional compliance: "inbound" (an engine
   connects TO your catalog) and "outbound" (your catalog federates OUT to a
   remote catalog) are independent capabilities. The book's own named
   real-world examples -- Databricks Unity Catalog (inbound only), AWS Glue
   (both), AWS S3 Tables (inbound documented, outbound undocumented) -- show a
   vendor can satisfy one direction while a blanket "supports Iceberg REST

3. Spec-version feature coverage: the book's own warning that "not every
   vendor that claims v2 support... actually supports every feature in v2"
   and "v3 is likewise not all-or-nothing across the ecosystem" -- claiming a
   spec version implicitly claims every named feature within it, but engines
   routinely implement the baseline and skip specific features. Reuses the
   exact per-item claimed-vs-authoritative-status shape this project's own
   `/builds/self-pitch-fact-check/check_completeness_claims()` already
   established, rather than inventing a parallel mechanism. Also
   operationalizes the book's one named strict rule: writing row lineage is
   the one non-negotiable requirement for a legitimate v3 write-support
   claim ("there is one strict requirement for being able to claim writing
   support for v3 tables, and that is writing row lineage").
   Catalog APIs" marketing claim implies both.

Neither check tries to parse real Iceberg metadata.json/Avro manifest files --
that's a materially larger scope (Avro binary parsing, a full metadata-file
walker) than either of these two specific, named gaps calls for. Both take
plain, already-extracted facts as input: a list of column names in schema
order, a properties dict, or a small capability dict per engine/catalog --
matching this project's established "the caller supplies what it already
knows, the module never guesses" discipline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# Confirmed directly against Apache Iceberg's own docs/docs/configuration.md
# (apache/iceberg, "Table behavior properties" table): default value is 100.
DEFAULT_MAX_INFERRED_COLUMN_DEFAULTS = 100

COLUMN_STATS_PROPERTY_KEY = "write.metadata.metrics.max-inferred-column-defaults"


# ---------------------------------------------------------------------------
# 1. Column-statistics coverage
# ---------------------------------------------------------------------------


@dataclass
class ColumnStatsGapReport:
    total_columns: int
    effective_limit: int
    limit_explicitly_set: bool
    columns_without_stats: list[str] = field(default_factory=list)
    at_risk_filter_columns: list[str] = field(default_factory=list)

    @property
    def any_columns_without_stats(self) -> bool:
        return bool(self.columns_without_stats)

    @property
    def filter_columns_at_risk(self) -> bool:
        """
        True only when a column the caller actually filters on would silently
        lose min/max/null/value-count statistics -- the book's own specific,
        actionable framing ("for tables with more than 100 columns where you
        filter beyond position 100..."), not merely "table has >100 columns."
        """
        return bool(self.at_risk_filter_columns)


def check_column_stats_coverage(
    column_names_in_order: list[str],
    table_properties: dict,
    filter_columns: Optional[list[str]] = None,
) -> ColumnStatsGapReport:
    """
    column_names_in_order: the table's schema columns, in field-id / declaration
        order -- the same order Iceberg assigns inferred metrics against.
    table_properties: the table's real Iceberg properties dict.
    filter_columns: columns the caller states it actually filters queries on.
        Optional -- when omitted, only the raw column-count gap is reported.

    Scope limit, stated honestly rather than silently ignored: this does not
    model the per-column override `write.metadata.metrics.column.<name>`
    (which the Iceberg spec documents as taking effect regardless of this
    limit). A caller who has set a per-column override for a specific at-risk
    column should treat this report's columns_without_stats entry for that
    column as a false positive, not a confirmed gap.
    """
    explicitly_set = COLUMN_STATS_PROPERTY_KEY in table_properties
    effective_limit = int(
        table_properties.get(COLUMN_STATS_PROPERTY_KEY, DEFAULT_MAX_INFERRED_COLUMN_DEFAULTS)
    )
    total = len(column_names_in_order)
    columns_without_stats = (
        list(column_names_in_order[effective_limit:]) if total > effective_limit else []
    )
    filter_columns = filter_columns or []
    at_risk_filter_columns = [c for c in filter_columns if c in columns_without_stats]
    return ColumnStatsGapReport(
        total_columns=total,
        effective_limit=effective_limit,
        limit_explicitly_set=explicitly_set,
        columns_without_stats=columns_without_stats,
        at_risk_filter_columns=at_risk_filter_columns,
    )


# ---------------------------------------------------------------------------
# 2. IRC bidirectional compliance
# ---------------------------------------------------------------------------


class IrcComplianceVerdict(Enum):
    FULL_BIDIRECTIONAL = "full_bidirectional"
    INBOUND_ONLY = "inbound_only"
    OUTBOUND_ONLY = "outbound_only"
    NEITHER = "neither"
    INBOUND_CONFIRMED_OUTBOUND_UNDOCUMENTED = "inbound_confirmed_outbound_undocumented"
    OUTBOUND_CONFIRMED_INBOUND_UNDOCUMENTED = "outbound_confirmed_inbound_undocumented"
    BOTH_UNDOCUMENTED = "both_undocumented"


_VERDICT_GAP_DESCRIPTIONS = {
    IrcComplianceVerdict.FULL_BIDIRECTIONAL: (
        "No directional gap: confirmed to support both inbound (external engines "
        "connect to this catalog) and outbound (this catalog federates to a remote "
        "IRC-compliant catalog)."
    ),
    IrcComplianceVerdict.INBOUND_ONLY: (
        "Inbound only: external engines can read/write through this catalog, but "
        "this platform confirmed cannot act as a client to federate to a remote "
        "catalog. A primary catalog relying on this platform for outbound "
        "federation will discover the gap at query time, not at architecture time."
    ),
    IrcComplianceVerdict.OUTBOUND_ONLY: (
        "Outbound only: this platform can federate to remote catalogs, but "
        "confirmed cannot act as a server for external engines to connect to it "
        "directly."
    ),
    IrcComplianceVerdict.NEITHER: (
        "Neither direction confirmed: not a conformant IRC participant on the "
        "facts given."
    ),
    IrcComplianceVerdict.INBOUND_CONFIRMED_OUTBOUND_UNDOCUMENTED: (
        "Inbound confirmed; outbound is undocumented, not confirmed unsupported. "
        "Treat as a gap to verify directly, not as a confirmed failure -- a "
        "blanket 'supports Iceberg REST Catalog APIs' claim does not resolve "
        "this either way."
    ),
    IrcComplianceVerdict.OUTBOUND_CONFIRMED_INBOUND_UNDOCUMENTED: (
        "Outbound confirmed; inbound is undocumented, not confirmed unsupported."
    ),
    IrcComplianceVerdict.BOTH_UNDOCUMENTED: (
        "Neither direction is documented. A marketing claim of 'IRC compliant' "
        "resolves nothing here; test both directions directly before relying on "
        "this platform's federation behavior."
    ),
}


@dataclass
class IrcComplianceReport:
    verdict: IrcComplianceVerdict
    inbound: Optional[bool]
    outbound: Optional[bool]
    vended_credentials_produced: Optional[bool]
    vended_credentials_consumed: Optional[bool]
    gap_description: str
    credential_vending_gap: Optional[str] = None


def check_irc_bidirectional_compliance(
    inbound: Optional[bool],
    outbound: Optional[bool],
    vended_credentials_produced: Optional[bool] = None,
    vended_credentials_consumed: Optional[bool] = None,
) -> IrcComplianceReport:
    """
    inbound / outbound: True (confirmed supported), False (confirmed NOT
        supported), or None (undocumented -- neither confirmed nor refuted).
        Keeping these three states distinct matters: the book is explicit that
        AWS S3 Tables has documented inbound support with outbound simply
        undocumented, which is a different fact than a confirmed absence.

    vended_credentials_produced / vended_credentials_consumed: whether the
        catalog issues short-lived scoped storage tokens to engines (produced)
        and/or accepts them when acting as a client to another catalog
        (consumed). Optional -- the book treats this as a separate axis from
        directional IRC compliance itself ("The IRC spec does not require
        generation or consumption of vended credentials").
    """
    if inbound is True and outbound is True:
        verdict = IrcComplianceVerdict.FULL_BIDIRECTIONAL
    elif inbound is True and outbound is False:
        verdict = IrcComplianceVerdict.INBOUND_ONLY
    elif inbound is False and outbound is True:
        verdict = IrcComplianceVerdict.OUTBOUND_ONLY
    elif inbound is False and outbound is False:
        verdict = IrcComplianceVerdict.NEITHER
    elif inbound is True and outbound is None:
        verdict = IrcComplianceVerdict.INBOUND_CONFIRMED_OUTBOUND_UNDOCUMENTED
    elif inbound is None and outbound is True:
        verdict = IrcComplianceVerdict.OUTBOUND_CONFIRMED_INBOUND_UNDOCUMENTED
    else:
        # Covers (None, None), (False, None), (None, False) -- none of these
        # confirm a direction, so none earns a more specific verdict than
        # "both undocumented" without overclaiming a refutation that was
        # never actually stated.
        verdict = IrcComplianceVerdict.BOTH_UNDOCUMENTED

    credential_gap = None
    if vended_credentials_produced is not None and vended_credentials_consumed is not None:
        if not (vended_credentials_produced and vended_credentials_consumed):
            missing = []
            if not vended_credentials_produced:
                missing.append("producing")
            if not vended_credentials_consumed:
                missing.append("consuming")
            credential_gap = (
                f"Does not support {' and '.join(missing)} vended credentials. "
                "Not supporting both can lead to problems managing long-lived "
                "credentials, independent of directional IRC compliance."
            )

    return IrcComplianceReport(
        verdict=verdict,
        inbound=inbound,
        outbound=outbound,
        vended_credentials_produced=vended_credentials_produced,
        vended_credentials_consumed=vended_credentials_consumed,
        gap_description=_VERDICT_GAP_DESCRIPTIONS[verdict],
        credential_vending_gap=credential_gap,
    )


# ---------------------------------------------------------------------------
# 3. Spec-version feature coverage
# ---------------------------------------------------------------------------

# The specific named features the book calls out per spec version: 4
# conceptual v2 gaps and 6 conceptual v3 additions, the book's own worked
# examples. Equality deletes (v2) and deletion vectors (v3) are each split
# into separate read/write keys here, since the book itself distinguishes
# read support from write support for both ("some engines still don't
# support writing them, and some don't support reading them") -- so the
# real key counts below are 5 and 7, not a bare 4 and 6. The real Iceberg
# spec defines other features too; these are only the ones this project can
# cite directly against the book's own text.
KNOWN_SPEC_FEATURES = {
    "v2": (
        "equality_deletes_write",
        "equality_deletes_read",
        "nan_value_counts",
        "fixed_l_type",
        "uuid_type",
    ),
    "v3": (
        "variant_type",
        "deletion_vectors_read",
        "deletion_vectors_write",
        "row_lineage",
        "nanosecond_timestamps",
        "geography_type",
        "geometry_type",
    ),
}

# The book's one named strict rule: of all the v3 features, row lineage is
# the single non-negotiable requirement for a legitimate v3 WRITE-support
# claim -- not merely a feature among several that might be missing.
V3_STRICT_WRITE_REQUIREMENT = "row_lineage"


class SpecFeatureVerdict(str, Enum):
    MATCHES_CLAIM = "matches_claim"
    OVERSTATED = "overstated"
    NOT_DOCUMENTED = "not_documented"


@dataclass(frozen=True)
class SpecFeatureCheckResult:
    feature: str
    verdict: SpecFeatureVerdict
    implemented: Optional[bool]
    explanation: str


@dataclass(frozen=True)
class SpecFeatureCoverageReport:
    claimed_version: str
    results: list
    strict_write_requirement_met: Optional[bool]

    @property
    def full_coverage(self) -> bool:
        return all(r.verdict == SpecFeatureVerdict.MATCHES_CLAIM for r in self.results)

    @property
    def overstated_features(self) -> list:
        return [r.feature for r in self.results if r.verdict == SpecFeatureVerdict.OVERSTATED]

    @property
    def not_documented_features(self) -> list:
        return [r.feature for r in self.results if r.verdict == SpecFeatureVerdict.NOT_DOCUMENTED]


def check_spec_feature_coverage(
    claimed_version: str,
    implemented_features: dict,
    check_write_path: bool = False,
) -> SpecFeatureCoverageReport:
    """
    Operationalizes the book's own warning: "Not every vendor that claims v2
    support, for instance, actually supports every feature in v2... and v3
    is likewise not all-or-nothing across the ecosystem." Claiming a spec
    version implicitly claims every named feature within it -- this reuses
    the exact claimed-item-vs-authoritative-status shape already established
    by /builds/self-pitch-fact-check/check_completeness_claims(), rather than
    inventing a parallel mechanism.

    claimed_version: "v2" or "v3" -- the version level a vendor/engine
        claims to support.
    implemented_features: dict mapping a feature name (from
        KNOWN_SPEC_FEATURES[claimed_version]) to True (confirmed
        implemented), False (confirmed NOT implemented), or simply absent
        (the engine's own documentation never addresses this specific
        feature either way -- distinct from a confirmed gap, matching this
        module's existing three-state discipline for IRC compliance).
    check_write_path: when True and claimed_version == "v3", also apply the
        book's one named strict rule -- a v3 write-support claim is invalid
        unless row lineage is confirmed implemented, regardless of whether
        every other v3 feature checks out. Left off by default since not
        every v3 claim is a write-support claim (the book's own distinction
        between "supports v3" generally and the specific row-lineage write
        requirement).
    """
    if claimed_version not in KNOWN_SPEC_FEATURES:
        raise ValueError(
            f"claimed_version must be one of {sorted(KNOWN_SPEC_FEATURES)}, got {claimed_version!r}"
        )

    results = []
    for feature in KNOWN_SPEC_FEATURES[claimed_version]:
        implemented = implemented_features.get(feature)
        if implemented is None:
            results.append(
                SpecFeatureCheckResult(
                    feature=feature,
                    verdict=SpecFeatureVerdict.NOT_DOCUMENTED,
                    implemented=None,
                    explanation=(
                        f"'{feature}' is a real {claimed_version} spec feature, but this "
                        "engine's own documentation never addresses it either way. "
                        "Claiming compliance on a feature matrix is not the same as "
                        "passing the full spec."
                    ),
                )
            )
        elif implemented:
            results.append(
                SpecFeatureCheckResult(
                    feature=feature,
                    verdict=SpecFeatureVerdict.MATCHES_CLAIM,
                    implemented=True,
                    explanation=f"'{feature}' is confirmed implemented, matching the {claimed_version} claim.",
                )
            )
        else:
            results.append(
                SpecFeatureCheckResult(
                    feature=feature,
                    verdict=SpecFeatureVerdict.OVERSTATED,
                    implemented=False,
                    explanation=(
                        f"Claims {claimed_version} support, but '{feature}' is "
                        "confirmed NOT implemented -- a real gap between the "
                        f"claim and what's actually supported."
                    ),
                )
            )

    strict_met: Optional[bool] = None
    if check_write_path and claimed_version == "v3":
        strict_met = implemented_features.get(V3_STRICT_WRITE_REQUIREMENT) is True

    return SpecFeatureCoverageReport(
        claimed_version=claimed_version,
        results=results,
        strict_write_requirement_met=strict_met,
    )
