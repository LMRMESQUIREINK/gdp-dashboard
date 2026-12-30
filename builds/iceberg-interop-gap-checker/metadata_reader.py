"""
A pure-JSON, dependency-free reader for real Apache Iceberg table
metadata.json files, closing the "within a week" next-move named in
iceberg_interop_gap_checker.py's own README/notes: feed a real file's
schema/properties/current-schema-id fields straight into
check_column_stats_coverage() instead of requiring the caller to hand-build
the column list and properties dict.

Field shapes confirmed directly against Apache Iceberg's own
format/spec.md (apache/iceberg, Appendix C "JSON serialization"), not
guessed from memory:

- Top-level table metadata: "schemas" (a JSON list of schema objects, the
  full history of every schema version the table has used), "current-
  schema-id" (a JSON int naming which entry in "schemas" is active),
  "properties" (a flat JSON object of string -> string table properties).
- A schema object is serialized as a struct: {"type": "struct",
  "schema-id": N, "fields": [{"id": N, "name": "...", "required": bool,
  "type": ..., "doc": ...}, ...]}.

One confirmed scope note: write.metadata.metrics.max-inferred-column-
defaults (the property iceberg_interop_gap_checker.py's own column-stats
check is built around) does NOT appear anywhere in format/spec.md --
grepped the full file directly, zero hits. It's a real table-write
property documented in Apache Iceberg's separate configuration.md, not
part of the binary table-metadata format itself; it lives in metadata.json
the same way any other table property does, inside the flat "properties"
dict -- exactly how this reader surfaces it, no special-casing needed.

Only the table-metadata JSON file itself is read here -- manifest lists
and manifest files are Avro (binary), out of scope for this reader and for
the checker it feeds, per the original build's own stated cut.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Optional

from iceberg_interop_gap_checker import ColumnStatsGapReport, check_column_stats_coverage


class MetadataParseError(ValueError):
    """
    Raised when a supplied metadata.json doesn't carry the fields this
    reader depends on. A malformed or legacy-v1 file is never silently
    treated as an empty-schema table -- that would misreport "no columns,
    no gap" for a file this reader simply couldn't read.
    """


@dataclass
class TableMetadataSnapshot:
    """
    The specific slice of a real Iceberg table metadata.json this reader
    extracts -- just enough to call check_column_stats_coverage() directly.
    """

    column_names_in_order: list[str]
    table_properties: dict
    schema_id: Optional[int] = None
    format_version: Optional[int] = None


def _find_current_schema(metadata: dict) -> dict:
    schemas = metadata.get("schemas")
    current_schema_id = metadata.get("current-schema-id")

    if schemas is None or current_schema_id is None:
        raise MetadataParseError(
            "metadata.json is missing 'schemas' and/or 'current-schema-id' -- "
            "this reader only supports the real v2/v3/v4 schema-list shape "
            "confirmed against Apache Iceberg's own format/spec.md, not the "
            "deprecated singular v1 'schema' field."
        )

    for schema in schemas:
        if schema.get("schema-id") == current_schema_id:
            return schema

    raise MetadataParseError(
        f"current-schema-id {current_schema_id!r} doesn't match any entry in "
        "'schemas' -- a malformed or hand-edited metadata.json, not a real one."
    )


def read_table_metadata(metadata: dict) -> TableMetadataSnapshot:
    """
    Extract the real schema/properties facts check_column_stats_coverage()
    needs, directly from a parsed Iceberg table metadata.json dict.

    Only the table's TOP-LEVEL struct fields are listed, in their real
    declaration order from the schema's own "fields" array -- a deliberate
    scope limit, not an oversight: real Iceberg column-metrics indexing
    operates on leaf field IDs, which for a schema with nested struct/list/
    map columns would need a full recursive leaf-flattening walk. That's a
    materially bigger reconstruction than this reader's one job (bridge a
    real file into the existing checker's already-proven flat column-list
    contract), so a table with nested columns gets its top-level column
    names only -- stated here rather than silently guessed at.
    """
    current_schema = _find_current_schema(metadata)
    fields = current_schema.get("fields")
    if fields is None:
        raise MetadataParseError(
            "the current schema object has no 'fields' array -- not a real "
            "Iceberg schema struct."
        )

    column_names_in_order = [f["name"] for f in fields]
    table_properties = metadata.get("properties", {})

    return TableMetadataSnapshot(
        column_names_in_order=column_names_in_order,
        table_properties=table_properties,
        schema_id=current_schema.get("schema-id"),
        format_version=metadata.get("format-version"),
    )


def read_table_metadata_file(path: str) -> TableMetadataSnapshot:
    """
    Read and parse a real metadata.json file from disk.

    A missing or unreadable file raises MetadataParseError, not a raw
    FileNotFoundError/OSError -- callers (including gap_cli.py) catch this
    one typed error for every way reading a real file can fail, rather
    than needing to know which underlying exception a bad path or bad
    permissions would otherwise raise.
    """
    try:
        with open(path, "r", encoding="utf-8") as fh:
            try:
                metadata = json.load(fh)
            except json.JSONDecodeError as exc:
                raise MetadataParseError(f"{path} is not valid JSON: {exc}") from exc
    except OSError as exc:
        raise MetadataParseError(f"could not read {path}: {exc}") from exc
    return read_table_metadata(metadata)


def check_column_stats_coverage_from_metadata(
    metadata: dict,
    filter_columns: Optional[list[str]] = None,
) -> ColumnStatsGapReport:
    """
    The one-call bridge: parse a real metadata.json dict and feed it
    straight into check_column_stats_coverage(), closing the gap between
    "caller supplies the column list" and "reads a real file."
    """
    snapshot = read_table_metadata(metadata)
    return check_column_stats_coverage(
        snapshot.column_names_in_order,
        snapshot.table_properties,
        filter_columns=filter_columns,
    )


def check_column_stats_coverage_from_metadata_file(
    path: str,
    filter_columns: Optional[list[str]] = None,
) -> ColumnStatsGapReport:
    """Same bridge, reading directly from a metadata.json file on disk."""
    snapshot = read_table_metadata_file(path)
    return check_column_stats_coverage(
        snapshot.column_names_in_order,
        snapshot.table_properties,
        filter_columns=filter_columns,
    )
