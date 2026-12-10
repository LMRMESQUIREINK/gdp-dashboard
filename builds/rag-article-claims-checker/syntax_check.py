"""
Checks whether a pasted "illustrative" or "simplified" code snippet from an
article is actually valid Python, rather than trusting that a rewritten
condensation of real source code stayed correct. Built from a real finding:
a pasted Fareed Khan article's own Knowledge Graph section condenses the
real repo's `build_knowledge_graph()` loop into two one-liners, and both
one-liners are real, reproducible `SyntaxError`s -- not present in the real,
committed notebook this article is nominally illustrating.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class SyntaxCheckResult:
    valid: bool
    error_message: Optional[str] = None
    error_line: Optional[int] = None


def check_snippet_syntax(code: str) -> SyntaxCheckResult:
    """Parses `code` with the real Python grammar (`ast.parse`) rather than
    eyeballing it. A snippet that is a statement fragment, not a full
    module, still parses fine as long as it's syntactically valid Python --
    this only ever reports a genuine SyntaxError, never a "looks odd"
    stylistic complaint."""
    try:
        ast.parse(code)
        return SyntaxCheckResult(valid=True)
    except SyntaxError as e:
        return SyntaxCheckResult(
            valid=False,
            error_message=str(e),
            error_line=e.lineno,
        )
