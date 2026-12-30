"""
Real-run test suite for metadata_reader.py.

Run directly: python3 test_metadata_reader.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from iceberg_interop_gap_checker import COLUMN_STATS_PROPERTY_KEY
from metadata_reader import (
    MetadataParseError,
    check_column_stats_coverage_from_metadata,
    check_column_stats_coverage_from_metadata_file,
    read_table_metadata,
    read_table_metadata_file,
)

_passed = 0
_failed = 0


def check(name: str, condition: bool) -> None:
    global _passed, _failed
    if condition:
        _passed += 1
    else:
        _failed += 1
        print(f"FAILED: {name}")


def _field(field_id, name, required=True, type_="string"):
    return {"id": field_id, "name": name, "required": required, "type": type_}


def _schema(schema_id, field_names):
    return {
        "type": "struct",
        "schema-id": schema_id,
        "fields": [_field(i + 1, n) for i, n in enumerate(field_names)],
    }


def _metadata(schema_id, field_names, properties=None, format_version=2):
    return {
        "format-version": format_version,
        "table-uuid": "fb072c92-a02b-11e9-ae9c-1bb7bc9eca94",
        "location": "s3://bucket/path/to/table",
        "last-updated-ms": 1515100955770,
        "current-schema-id": schema_id,
        "schemas": [_schema(schema_id, field_names)],
        "properties": properties or {},
    }


# ---------------------------------------------------------------------------
# A real small table, read correctly
# ---------------------------------------------------------------------------

_small_metadata = _metadata(0, ["id", "name", "email", "created_at"])
_snapshot = read_table_metadata(_small_metadata)

check(
    "small table: column names extracted in real schema declaration order",
    _snapshot.column_names_in_order == ["id", "name", "email", "created_at"],
)
check("small table: schema_id matches current-schema-id", _snapshot.schema_id == 0)
check("small table: format_version read correctly", _snapshot.format_version == 2)
check("small table: empty properties dict read correctly", _snapshot.table_properties == {})

# ---------------------------------------------------------------------------
# A wide table (150 columns) reproducing the checker's own existing behavior,
# now fed from a real metadata.json shape instead of a hand-built list
# ---------------------------------------------------------------------------

_wide_field_names = [f"col_{i}" for i in range(150)]
_wide_metadata = _metadata(0, _wide_field_names)
_report = check_column_stats_coverage_from_metadata(_wide_metadata)

check(
    "150-column metadata.json: exactly 50 columns past the default 100 limit flagged",
    len(_report.columns_without_stats) == 50,
)
check(
    "150-column metadata.json: the flagged columns are exactly col_100..col_149",
    _report.columns_without_stats == [f"col_{i}" for i in range(100, 150)],
)
check(
    "150-column metadata.json: effective_limit read as the real default (100)",
    _report.effective_limit == 100,
)
check(
    "150-column metadata.json: limit_explicitly_set is False (no property override)",
    _report.limit_explicitly_set is False,
)

# A named filter column beyond position 100 is correctly flagged as at risk --
# the book's own specific, actionable framing, now proven from a real file shape.
_report_with_filter = check_column_stats_coverage_from_metadata(
    _wide_metadata, filter_columns=["col_42", "col_120"]
)
check(
    "150-column metadata.json: a filter column beyond the limit is flagged at risk",
    _report_with_filter.at_risk_filter_columns == ["col_120"],
)
check(
    "150-column metadata.json: a filter column within the limit is NOT flagged",
    "col_42" not in _report_with_filter.at_risk_filter_columns,
)

# ---------------------------------------------------------------------------
# The real property key, read from inside a real metadata.json's own
# "properties" dict -- not caller-constructed, read exactly where Iceberg
# itself would put it
# ---------------------------------------------------------------------------

_wide_metadata_with_override = _metadata(
    0, _wide_field_names, properties={COLUMN_STATS_PROPERTY_KEY: "200"}
)
_report_override = check_column_stats_coverage_from_metadata(_wide_metadata_with_override)
check(
    "150-column metadata.json with a real property override: no columns flagged",
    _report_override.columns_without_stats == [],
)
check(
    "150-column metadata.json with a real property override: effective_limit is 200",
    _report_override.effective_limit == 200,
)
check(
    "150-column metadata.json with a real property override: limit_explicitly_set is True",
    _report_override.limit_explicitly_set is True,
)

# ---------------------------------------------------------------------------
# Real file round trip -- not just the dict-parsing path
# ---------------------------------------------------------------------------

with tempfile.TemporaryDirectory() as tmpdir:
    metadata_path = os.path.join(tmpdir, "v1.metadata.json")
    with open(metadata_path, "w", encoding="utf-8") as fh:
        json.dump(_wide_metadata, fh)

    _file_snapshot = read_table_metadata_file(metadata_path)
    check(
        "real file round trip: column list matches the dict-parsing path exactly",
        _file_snapshot.column_names_in_order == _wide_field_names,
    )

    _file_report = check_column_stats_coverage_from_metadata_file(metadata_path)
    check(
        "real file round trip: check_column_stats_coverage_from_metadata_file "
        "matches the dict-based call exactly",
        _file_report.columns_without_stats == _report.columns_without_stats,
    )

    malformed_path = os.path.join(tmpdir, "broken.metadata.json")
    with open(malformed_path, "w", encoding="utf-8") as fh:
        fh.write("{not valid json")
    try:
        read_table_metadata_file(malformed_path)
        check("a non-JSON file raises MetadataParseError", False)
    except MetadataParseError:
        check("a non-JSON file raises MetadataParseError", True)

# ---------------------------------------------------------------------------
# Real rejection cases -- never silently treated as an empty-schema table
# ---------------------------------------------------------------------------

_v1_legacy_metadata = {
    "format-version": 1,
    "schema": {"type": "struct", "fields": [_field(1, "id")]},
    "properties": {},
}
try:
    read_table_metadata(_v1_legacy_metadata)
    check("a legacy v1 singular-'schema' file is rejected, not guessed at", False)
except MetadataParseError:
    check("a legacy v1 singular-'schema' file is rejected, not guessed at", True)

_mismatched_schema_id_metadata = _metadata(0, ["id"])
_mismatched_schema_id_metadata["current-schema-id"] = 7
try:
    read_table_metadata(_mismatched_schema_id_metadata)
    check(
        "a current-schema-id with no matching entry in schemas raises",
        False,
    )
except MetadataParseError:
    check(
        "a current-schema-id with no matching entry in schemas raises",
        True,
    )

_no_fields_metadata = {
    "format-version": 2,
    "current-schema-id": 0,
    "schemas": [{"type": "struct", "schema-id": 0}],
    "properties": {},
}
try:
    read_table_metadata(_no_fields_metadata)
    check("a schema object with no 'fields' array raises", False)
except MetadataParseError:
    check("a schema object with no 'fields' array raises", True)

# ---------------------------------------------------------------------------
# Stated scope limit: a nested struct column surfaces only its top-level
# name, never flattened into its nested leaf fields -- proven, not just
# claimed, and confirmed not to crash on a real nested-type shape
# ---------------------------------------------------------------------------

_nested_metadata = {
    "format-version": 2,
    "current-schema-id": 0,
    "schemas": [
        {
            "type": "struct",
            "schema-id": 0,
            "fields": [
                _field(1, "id"),
                {
                    "id": 2,
                    "name": "address",
                    "required": False,
                    "type": {
                        "type": "struct",
                        "fields": [
                            _field(3, "street"),
                            _field(4, "city"),
                        ],
                    },
                },
                _field(5, "created_at"),
            ],
        }
    ],
    "properties": {},
}
_nested_snapshot = read_table_metadata(_nested_metadata)
check(
    "a nested struct column surfaces only its top-level name",
    _nested_snapshot.column_names_in_order == ["id", "address", "created_at"],
)
check(
    "a nested struct column's own leaf fields ('street', 'city') never leak into the list",
    "street" not in _nested_snapshot.column_names_in_order
    and "city" not in _nested_snapshot.column_names_in_order,
)


# ---------------------------------------------------------------------------
# Real CLI subprocess round trip: gap_cli.py stats-from-metadata
# ---------------------------------------------------------------------------

_cli = Path(__file__).resolve().parent / "gap_cli.py"


def _run_cli(args):
    return subprocess.run(
        [sys.executable, str(_cli), *args],
        capture_output=True,
        text=True,
    )


with tempfile.TemporaryDirectory() as tmpdir:
    at_risk_path = os.path.join(tmpdir, "at_risk.metadata.json")
    with open(at_risk_path, "w", encoding="utf-8") as fh:
        json.dump(_wide_metadata, fh)

    _cli_result = _run_cli(
        ["stats-from-metadata", "--metadata-file", at_risk_path, "--filter-columns", "col_120"]
    )
    check(
        "real CLI subprocess (stats-from-metadata) exits 1 when a named filter column is at risk",
        _cli_result.returncode == 1,
    )
    check(
        "real CLI subprocess (stats-from-metadata) reports col_120 at risk",
        "col_120" in _cli_result.stdout and "at_risk_filter_columns: col_120" in _cli_result.stdout,
    )

    _cli_result_clean = _run_cli(
        ["stats-from-metadata", "--metadata-file", at_risk_path, "--filter-columns", "col_5"]
    )
    check(
        "real CLI subprocess (stats-from-metadata) exits 0 when no named filter column is at risk",
        _cli_result_clean.returncode == 0,
    )

    _cli_result_no_filter = _run_cli(["stats-from-metadata", "--metadata-file", at_risk_path])
    check(
        "real CLI subprocess (stats-from-metadata) with no --filter-columns reports 50 columns without stats",
        "columns_without_stats (50)" in _cli_result_no_filter.stdout,
    )

    _bad_path = os.path.join(tmpdir, "does-not-exist.metadata.json")
    _cli_result_bad_path = _run_cli(["stats-from-metadata", "--metadata-file", _bad_path])
    check(
        "real CLI subprocess (stats-from-metadata) against a missing file exits 2 with a plain error, no traceback",
        _cli_result_bad_path.returncode == 2 and "Traceback" not in _cli_result_bad_path.stderr,
    )


print(f"\n{_passed} passed, {_failed} failed")
if _failed:
    raise SystemExit(1)
