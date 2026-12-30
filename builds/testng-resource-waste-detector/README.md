# TestNG/JUnit Resource-Waste Detector

A standalone, dependency-free Python static analyzer for a specific
TestNG/JUnit anti-pattern found while auditing a real Java test-automation
framework: **a shared base test class provisions an expensive resource
(a browser, a connection, a client) inside a lifecycle-annotated method
(`@BeforeTest`, `@BeforeSuite`, `@BeforeClass`, `@BeforeMethod`, or the
JUnit equivalents `@Before`/`@BeforeEach`/`@BeforeAll`), assigning it to a
field the base class itself declares — but a subclass that extends that
base class never actually reads or writes the field anywhere in its own
method bodies.**

Source of the finding: `tselva88/Selenium_Java_Test_Framework`, the repo
behind Selvaganesan Thangavelu's Medium article "Ultimate Selenium Java
Test Framework: Seamless API & Web Application Testing Integration." Full
write-up: `/notes/selenium-java-test-framework-analysis.md`.

## Why an ordinary unused-field linter misses this

`BaseSetup.java`'s `protected WebDriver driver;` field is both written
(`@BeforeTest setupDriver()` assigns it) and read (`@AfterMethod
tearDown()`'s screenshot call, `@AfterTest quitDriver()`'s null check) —
entirely inside `BaseSetup` itself. An ordinary "unused field" check, run
per-class, correctly sees `driver` as used and says nothing. The real
waste only shows up one level away: `APITest extends BaseSetup`, and
`APITest`'s own methods — `setupTest()`, `testGETRequest()`,
`testPOSTRequest()` — never reference `driver` anywhere, confirmed
directly with `grep -n "driver" APITest.java` against the real cloned
repo (zero hits), in contrast to `LoginTest.java`/`ProductsTest.java`
(five and four hits respectively). Because `testng.xml` runs each test
class under its own `<test>` block, and TestNG's `@BeforeTest`/
`@AfterTest` are scoped per `<test>` block, this means **every real run of
`APITest` launches a full Chrome (or Firefox/Edge) instance via
`SeleniumDriver.createDriver()`, navigates it to the configured website,
and quits it — for a class that only ever makes REST calls.**

## Scope and honesty about its limits

This is **not** a full Java parser. It uses brace-balance scanning plus
regexes to recover class/field/method structure well enough for real
TestNG/JUnit base-class + subclass layouts. Known, deliberate limits,
stated plainly rather than hidden:

- A field used only through reflection, or only inside a helper method the
  subclass calls without the field's literal name appearing as a token in
  the subclass's own source, will not be detected as "used" — a false
  positive for waste. This tool does lexical/token scanning, not dataflow
  analysis.
- Local variables that happen to shadow a declared field name inside a
  lifecycle method are not specially distinguished from a real field
  assignment — an edge case, not engineered around, since it did not occur
  in the real fixture this was built from.
- It handles one `extends` hop (subclass → base class). A multi-level
  inheritance chain (subclass → middle class → base class) is not walked
  further; `analyze_tree` only resolves classes it can find by name in the
  scanned directory.

## Files

- `resource_waste_detector.py` — the core module: `parse_java_source`,
  `find_lifecycle_provisioned_fields`, `analyze_subclass`, `analyze_tree`,
  plus a small CLI (`python3 resource_waste_detector.py <source_root>`).
- `test_resource_waste_detector.py` — 16 tests.
- `fixtures/` — the real, unmodified `BaseSetup.java`, `APITest.java`,
  `LoginTest.java`, and `ProductsTest.java` copied verbatim from a fresh
  clone of `tselva88/Selenium_Java_Test_Framework` (commit cloned
  2026-12-07), used as the primary discrimination fixtures rather than
  synthetic stand-ins — the true positive (`APITest`) and both true
  negatives (`LoginTest`, `ProductsTest`) are the real, as-shipped files.

## Proof

16/16 tests pass on the real run, including:

- The real discrimination result: `analyze_tree("fixtures")` flags exactly
  `(APITest, driver)` and nothing else — `LoginTest`/`ProductsTest` are
  correctly left unflagged.
- A direct check that `APITest` is **not** flagged for the `extent` field
  (which it genuinely does read, via `extent.createTest(...)` in its own
  `setupTest()`) — proving the tool isn't just flagging every base-class
  field reflexively.
- A planted comment-only-mention fixture, proving a field name appearing
  only inside a `//` comment in the subclass is still correctly flagged as
  unused (comments are stripped before the usage scan, so they can't mask
  a real finding).
- A planted genuine-usage fixture, proving a field referenced in an
  ordinary (non-lifecycle) test method correctly suppresses the finding.
- A planted JUnit-style (`@BeforeEach`) base class, proving the detector
  isn't TestNG-specific despite being built from a TestNG source.
- Two real CLI subprocess calls (the real finding's exact text, and a
  clean `usage:` message with exit code 2 on a missing argument).

**One real bug found and fixed while verifying this build, not assumed
correct from the design**: the first draft's line-number calculation
added two line counts anchored to different reference frames (one count
relative to the class body, one relative to the whole file), reporting
`line 29` for `setupDriver()` when the real file (confirmed via
`cat -n fixtures/utils/BaseSetup.java`) has it at line 28. Fixed by
re-anchoring the method's brace index to the already-comment-stripped
full source before converting to a line number, with a regression test
(`assertEqual(driver_entry.line, 28)`) locking in the correction.

## What this round separately confirmed, and deliberately did not rebuild

Running Maven's own real `dependency:analyze` goal against the cloned
repo (`mvn dependency:analyze`) found a second, genuinely interesting
issue: `commons-io:commons-io:jar:2.16.1:compile` is a real "used
undeclared dependency" — `CaptureScreen.java` imports
`org.apache.commons.io.FileUtils`, and `pom.xml`'s own explicit
`commons-io` dependency block is commented out, yet the project still
compiles because `org.apache.poi:poi-ooxml:5.3.0` happens to pull in a
compatible `commons-io` version transitively. This is a real, latent
fragility (if POI's own dependency graph ever drops or changes that
transitive version, `CaptureScreen.java` would silently stop compiling
with no obvious cause) — but Maven's own `maven-dependency-plugin:analyze`
goal already detects exactly this class of problem via real bytecode
analysis, more precisely than a regex-based reimplementation could.
Rebuilding a weaker Python version of a mature, official, already-correct
tool would be duplication for its own sake — the right answer here was to
run the real tool directly (done, and reported in the analysis notes),
not to clone its mechanism.

## Usage

```bash
python3 resource_waste_detector.py /path/to/src/test/java
```

Or from Python:

```python
from resource_waste_detector import analyze_tree, format_findings

findings = analyze_tree("src/test/java")
print(format_findings(findings))
```
