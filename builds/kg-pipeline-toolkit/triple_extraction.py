"""
Parses an LLM's raw text response into SPO (subject-predicate-object)
triples, reimplementing the real three-tier parse strategy from
code.ipynb's extraction cell (cell 34): try a direct JSON array first, then
a JSON object whose first list-valued field is the real payload (some
models wrap the array in `{"triples": [...]}` despite instructions), then a
regex-extracted `[...]` substring for responses that add stray prose or
markdown fences around an otherwise-valid array. A response that fails all
three stays a failed chunk, never a crash.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, List, Optional


REQUIRED_KEYS = ("subject", "predicate", "object")


@dataclass(frozen=True)
class RawTriple:
    subject: str
    predicate: str
    object: str
    chunk: Optional[int] = None


def _is_valid_triple_obj(obj: Any) -> bool:
    return (
        isinstance(obj, dict)
        and all(k in obj and isinstance(obj[k], str) for k in REQUIRED_KEYS)
    )


def _extract_list(data: Any) -> List[Any]:
    """If `data` is already a list, use it. If it's a dict, take the first
    field whose value is a list (the dict-wrapped-array fallback)."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for v in data.values():
            if isinstance(v, list):
                return v
    return []


def parse_triples_from_llm_response(
    raw_text: str, chunk_number: Optional[int] = None
) -> List[RawTriple]:
    """Three-tier parse: direct JSON, dict-wrapped JSON, regex-extracted
    array. Returns only structurally valid triples (all three keys present
    as strings) -- anything else is silently dropped, matching the real
    notebook's own validation step, not raised as an error."""
    raw_text = raw_text.strip()

    data: Any = None
    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError:
        match = re.search(r"(\[.*\])", raw_text, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(1))
            except json.JSONDecodeError:
                data = None

    items = _extract_list(data) if data is not None else []

    return [
        RawTriple(
            subject=item["subject"],
            predicate=item["predicate"],
            object=item["object"],
            chunk=chunk_number,
        )
        for item in items
        if _is_valid_triple_obj(item)
    ]
