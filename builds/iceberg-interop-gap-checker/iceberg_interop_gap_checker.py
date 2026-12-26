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
