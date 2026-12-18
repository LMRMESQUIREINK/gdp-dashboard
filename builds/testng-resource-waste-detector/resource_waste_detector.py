"""
A standalone, dependency-free static analyzer for a specific TestNG/JUnit
anti-pattern found while auditing a real Java test-automation framework
(tselva88/Selenium_Java_Test_Framework): a shared base test class provisions
an expensive resource (a browser, a connection, a client) inside a
lifecycle-annotated method (@BeforeTest, @BeforeSuite, @BeforeClass,
@BeforeMethod, or their JUnit equivalents @Before/@BeforeEach/@BeforeAll),
assigning it to a field the base class declares -- but a subclass that
extends that base class never actually reads or writes that field in its
own method bodies. The base-class field itself looks "used" to an ordinary
unused-field linter (it's both written and read inside the base class), so
nothing flags that one specific subclass is paying the resource's setup/
teardown cost for nothing.

This is NOT a full Java parser. It uses brace-balance scanning and regexes
to recover class/field/method structure well enough for real TestNG/JUnit
base-class + subclass layouts. It can be fooled by unusual formatting,
reflection-based field access, or a field used only inside a helper method
the subclass calls without mentioning the field's name as a literal token --
those are stated as real, deliberate scope limits, not silently assumed
away. It is a demonstrative tool proving one specific finding, not a
general-purpose Java static-analysis engine.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field as dataclass_field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

DEFAULT_LIFECYCLE_ANNOTATIONS = (
    "BeforeTest",
    "BeforeSuite",
    "BeforeClass",
    "BeforeMethod",
    "Before",
    "BeforeEach",
    "BeforeAll",
)

_ANNOTATION_RE = re.compile(r"@(\w+)")
_METHOD_SIG_RE = re.compile(
    r"(?:public|protected|private|static|final|\s)+[\w<>\[\],\s]+?\s+(\w+)\s*\([^)]*\)\s*(?:throws\s+[\w,\s.]+)?\s*\{"
)
_CLASS_SIG_RE = re.compile(
    r"\bclass\s+(\w+)\s*(?:extends\s+(\w+))?(?:\s+implements\s+[\w,\s.<>]+)?\s*\{"
)
_FIELD_DECL_RE = re.compile(
    r"^\s*(?:private|protected|public|static|final|\s)*"
    r"[\w][\w<>\[\],.]*\s+(\w+)\s*;\s*$"
)
_LINE_COMMENT_RE = re.compile(r"//[^\n]*")
_BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)


def strip_comments(source: str) -> str:
    """Best-effort removal of // and /* */ comments, preserving line counts
    by replacing comment text with spaces rather than deleting the lines."""
    def _blank_block(m: "re.Match[str]") -> str:
        return re.sub(r"[^\n]", " ", m.group(0))

    source = _BLOCK_COMMENT_RE.sub(_blank_block, source)
    source = _LINE_COMMENT_RE.sub(lambda m: " " * len(m.group(0)), source)
    return source


def _find_matching_brace(source: str, open_brace_index: int) -> int:
    """Given the index of an opening '{', return the index of its matching
    closing '}' using simple depth counting. Returns -1 if unbalanced."""
    depth = 0
    for i in range(open_brace_index, len(source)):
        if source[i] == "{":
            depth += 1
        elif source[i] == "}":
            depth -= 1
            if depth == 0:
                return i
    return -1


@dataclass
class JavaMethod:
    name: str
    annotations: List[str]
    body: str
    start_line: int


@dataclass
class JavaClass:
    name: str
    extends: Optional[str]
    fields: List[str] = dataclass_field(default_factory=list)
    methods: List[JavaMethod] = dataclass_field(default_factory=list)
    source_path: Optional[str] = None


def _line_number_at(source: str, index: int) -> int:
    return source.count("\n", 0, index) + 1


def parse_java_source(source: str, source_path: Optional[str] = None) -> List[JavaClass]:
    """Parse a .java file's text into a list of JavaClass records (usually
    one per file, but handles a file with multiple top-level/nested classes
    reasonably as long as braces are balanced)."""
    clean = strip_comments(source)
    classes: List[JavaClass] = []

    for class_match in _CLASS_SIG_RE.finditer(clean):
        class_name = class_match.group(1)
        extends = class_match.group(2)
        brace_open = class_match.end() - 1
        brace_close = _find_matching_brace(clean, brace_open)
        if brace_close == -1:
            continue
        body = clean[brace_open + 1 : brace_close]

        jclass = JavaClass(name=class_name, extends=extends, source_path=source_path)

        # Field declarations: scan line-by-line over the class body, but
        # skip over any method bodies we encounter (by brace-matching) so a
        # local variable declaration inside a method is never mistaken for
        # a field.
        pos = 0
        remaining = body
        # First pass: find method signatures/bodies so we can carve them out
        method_spans: List[Tuple[int, int]] = []
        for m in _METHOD_SIG_RE.finditer(remaining):
            open_idx = m.end() - 1
            close_idx = _find_matching_brace(remaining, open_idx)
            if close_idx == -1:
                continue
            annotations = _annotations_before(remaining, m.start())
            method_body = remaining[open_idx + 1 : close_idx]
            # `open_idx` is an index into `remaining` (== body), which is
            # itself a slice of `clean` starting right after the class's
            # own opening brace. Re-anchor to `clean` before converting to
            # a line number, rather than naively adding two line counts
            # from different reference frames (an earlier draft did this
            # and was off by one -- caught by checking the reported line
            # against the real fixture file, not assumed correct).
            absolute_index = brace_open + 1 + open_idx
            line_no = _line_number_at(clean, absolute_index)
            jclass.methods.append(
                JavaMethod(name=m.group(1), annotations=annotations, body=method_body, start_line=line_no)
            )
            method_spans.append((m.start(), close_idx + 1))

        # Build a version of the body with method spans blanked out, so field
        # regex only sees non-method text.
        body_chars = list(remaining)
        for start, end in method_spans:
            for i in range(start, min(end, len(body_chars))):
                if body_chars[i] != "\n":
                    body_chars[i] = " "
        fields_only_text = "".join(body_chars)

        for line in fields_only_text.splitlines():
            m = _FIELD_DECL_RE.match(line)
            if m:
                jclass.fields.append(m.group(1))

        classes.append(jclass)

    return classes


def _annotations_before(text: str, index: int) -> List[str]:
    """Collect @Annotation tokens immediately preceding a method signature
    (walking backward over blank lines and other annotation lines)."""
    preceding = text[:index]
    lines = preceding.splitlines()
    found: List[str] = []
    for line in reversed(lines):
        stripped = line.strip()
        if not stripped:
            continue
        matches = _ANNOTATION_RE.findall(stripped)
        if matches:
            found.extend(matches)
            continue
        break
    return found


@dataclass
class ProvisionedField:
    field_name: str
    annotation: str
    method_name: str
    line: int


def find_lifecycle_provisioned_fields(
    jclass: JavaClass, lifecycle_annotations: Tuple[str, ...] = DEFAULT_LIFECYCLE_ANNOTATIONS
) -> List[ProvisionedField]:
    """Fields declared by jclass that are assigned (written to) inside one
    of its own lifecycle-annotated methods."""
    declared = set(jclass.fields)
    results: List[ProvisionedField] = []
    seen = set()
    for method in jclass.methods:
        matching_annotations = [a for a in method.annotations if a in lifecycle_annotations]
        if not matching_annotations:
            continue
        for field_name in declared:
            if _is_assigned(method.body, field_name):
                key = (field_name, method.name)
                if key in seen:
                    continue
                seen.add(key)
                results.append(
                    ProvisionedField(
                        field_name=field_name,
                        annotation=matching_annotations[0],
                        method_name=method.name,
                        line=method.start_line,
                    )
                )
    return results


_WORD_BOUNDARY_FMT = r"\b{}\b"


def _is_assigned(body: str, field_name: str) -> bool:
    """True if `body` contains a bare assignment to field_name (not a
    comparison, not a declaration with a type keyword on the same token
    before it -- this is a best-effort heuristic, not a full parser)."""
    pattern = re.compile(_WORD_BOUNDARY_FMT.format(re.escape(field_name)) + r"\s*=(?!=)")
    return bool(pattern.search(body))


def _is_referenced(body: str, field_name: str) -> bool:
    pattern = re.compile(_WORD_BOUNDARY_FMT.format(re.escape(field_name)))
    return bool(pattern.search(body))


@dataclass
class WasteFinding:
    subclass_name: str
    base_class_name: str
    field_name: str
    provisioning_annotation: str
    provisioning_method: str
    provisioning_line: int
    subclass_source_path: Optional[str]


def analyze_subclass(
    subclass: JavaClass,
    base_class: JavaClass,
    lifecycle_annotations: Tuple[str, ...] = DEFAULT_LIFECYCLE_ANNOTATIONS,
) -> List[WasteFinding]:
    """Compare a subclass against the base class it extends, reporting any
    field the base class provisions via a lifecycle method but the subclass
    never references in any of its own method bodies."""
    if subclass.extends != base_class.name:
        raise ValueError(
            f"{subclass.name} does not extend {base_class.name} (extends={subclass.extends!r})"
        )

    provisioned = find_lifecycle_provisioned_fields(base_class, lifecycle_annotations)
    if not provisioned:
        return []

    findings: List[WasteFinding] = []
    for p in provisioned:
        used_anywhere = any(_is_referenced(m.body, p.field_name) for m in subclass.methods)
        if not used_anywhere:
            findings.append(
                WasteFinding(
                    subclass_name=subclass.name,
                    base_class_name=base_class.name,
                    field_name=p.field_name,
                    provisioning_annotation=p.annotation,
                    provisioning_method=p.method_name,
                    provisioning_line=p.line,
                    subclass_source_path=subclass.source_path,
                )
            )
    return findings


def analyze_tree(
    root_dir: str, lifecycle_annotations: Tuple[str, ...] = DEFAULT_LIFECYCLE_ANNOTATIONS
) -> List[WasteFinding]:
    """Walk a directory of .java files, resolve extends relationships across
    files by class name, and report every (subclass, provisioned-but-unused
    field) pair found."""
    classes_by_name: Dict[str, JavaClass] = {}
    for path in sorted(Path(root_dir).rglob("*.java")):
        text = path.read_text(encoding="utf-8", errors="replace")
        for jclass in parse_java_source(text, source_path=str(path)):
            classes_by_name[jclass.name] = jclass

    findings: List[WasteFinding] = []
    for jclass in classes_by_name.values():
        if jclass.extends and jclass.extends in classes_by_name:
            base = classes_by_name[jclass.extends]
            findings.extend(analyze_subclass(jclass, base, lifecycle_annotations))
    return findings


def format_findings(findings: List[WasteFinding]) -> str:
    if not findings:
        return "No provisioned-but-unused lifecycle resources found."
    lines = []
    for f in findings:
        loc = f" ({f.subclass_source_path})" if f.subclass_source_path else ""
        lines.append(
            f"{f.subclass_name}{loc} extends {f.base_class_name}: field '{f.field_name}' is "
            f"provisioned by {f.base_class_name}.{f.provisioning_method}() "
            f"(@{f.provisioning_annotation}, line {f.provisioning_line}) but is never "
            f"referenced anywhere in {f.subclass_name}'s own methods."
        )
    return "\n".join(lines)


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("usage: python3 resource_waste_detector.py <source_root>")
        raise SystemExit(2)
    results = analyze_tree(sys.argv[1])
    print(format_findings(results))
