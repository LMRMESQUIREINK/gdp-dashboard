# Analysis: "Ultimate Selenium Java Test Framework" (Selvaganesan Thangavelu, Medium)

Source: a pasted Medium article, "Ultimate Selenium Java Test Framework:
Seamless API & Web Application Testing Integration," with a linked repo,
`https://github.com/tselva88/Selenium_Java_Test_Framework.git`. No
accompanying instruction beyond the pasted text itself — per this
project's standing convention, the bare paste is the instruction to run
the deep-analysis-and-ship loop.

A genuinely different kind of source for this project: Java/Selenium/
TestNG/RestAssured/Apache-POI test automation, distinct from every prior
Python/TypeScript/JavaScript-focused round. This is also the first round
in this project to actually compile and run a real Maven build rather
than only reading source.

## Measure first

Cloned the real repo fresh (`git clone --depth 1`) rather than trusting
the article's own diagram, and listed every real file via `find`. The
real repo's structure matches the article's claimed project-structure
diagram almost exactly — same directories (`src/main/java/pages/`,
`src/main/java/utils/`, `src/test/java/data/`, `src/test/java/tests/`),
same file names for every class the article lists. Two small real
additions the article's diagram doesn't mention: `src/main/resources/
log4j2.xml` (a logging config) and the root `.gitignore`/`Readme.md` —
an understatement, not an error; both are also absent from the repo's own
`Readme.md`, not just the article's restatement of it.

The real `Readme.md` turns out to be, almost line-for-line, the same
content as the Medium article's own Key Features / Prerequisites /
Project Structure / Config.properties / Maven Dependencies / Setup-and-
Run / Reports sections — the article is a faithful, accurate restatement
of the repo's own README, not an independent description with its own
drift. That makes the real repo itself the primary thing worth verifying
precisely, not the article's paraphrase of it.

## Verified exactly as claimed

- **`config.properties`** — read directly, byte-for-byte matches the
  article's quoted example: `browser=chrome`, `website=https://
  www.automationexercise.com`, `api_host=https://jsonplaceholder.
  typicode.com`, `implicit_wait=3`.
- **Maven dependency coordinates** — `pom.xml` read directly:
  `org.seleniumhq.selenium:selenium-java:4.27.0`,
  `org.testng:testng:7.10.2`, `io.rest-assured:rest-assured:5.5.0`,
  `com.aventstack:extentreports:5.1.2`, `org.apache.poi:poi-ooxml:5.3.0`
  — all exactly as the article names them (the article names the
  artifacts, not the exact versions; both match).
- **"SeleniumManager for seamless browser configuration"** — confirmed
  by reading `SeleniumDriver.java` directly: it contains zero explicit
  driver-management code (no `WebDriverManager`, no manually-set binary
  paths) — `new ChromeDriver()`/`new FirefoxDriver()`/`new EdgeDriver()`
  are called directly, relying entirely on Selenium 4.6+'s bundled
  SeleniumManager feature to resolve drivers transparently. The claim is
  accurate, not marketing gloss.
- **Screenshot-on-failure, attached to the report** — confirmed in
  `BaseSetup.java`'s `@AfterMethod tearDown(ITestResult result)`: on
  `ITestResult.FAILURE`, it calls `CaptureScreen.takeScreenshot(driver,
  result.getName())` and attaches the result via
  `test.addScreenCaptureFromPath(...)` — exactly as the article
  describes, not merely asserted.
- **Excel-driven data-provider testing** — confirmed in `ReadData.java`/
  `ExcelUtils.java`: real TestNG `@DataProvider` methods (`loginData`,
  `productsData`, `GETAPIData`, `POSTAPIData`) read named sheets
  ("Login," "Products," "GET_API," "POST_API") from the real, committed
  `InputData.xlsx` via Apache POI, excluding the header row.
- **Page Object Model** — `HomePage.java`/`LoginPage.java`/
  `ProductsPage.java` are a clean, idiomatic implementation
  (`@FindBy` + `PageFactory.initElements`), not a loose approximation.
- **Report paths** — `BaseSetup.java`'s `@BeforeSuite` call,
  `ExtentReport.createInstance("target/Reports/ExtentReport.html")`,
  confirms the Extent report path exactly as claimed; the Surefire/
  `/test-output` paths follow directly from the real
  `maven-surefire-plugin` config in `pom.xml` and TestNG's own default
  output directory, both standard and unmodified.

## Actually compiled it — a first for this project

Maven (3.9.11) and JDK 21 are both present in this sandbox. Rather than
only reading `pom.xml` and assuming `mvn clean install` would work, ran
`mvn compile test-compile` against an isolated local repo
(`-Dmaven.repo.local=...`) for real: **BUILD SUCCESS**, 10 main source
files and 4 test source files compiled cleanly. This is the first time
this project has compiled a Java source against Maven for real rather
than reading source and inferring.

Actually driving the browser tests against the real targets was not
possible: `curl` against both `https://www.automationexercise.com` and
`https://jsonplaceholder.typicode.com` returned exit code `000` (DNS/
connection failure) from this sandbox — both are unreachable, extending
this project's long-documented list of egress-restricted domains
(EODHD, FMP, Hugging Face, arXiv, agentskills.io, and many others). A
real, locally-installed `google-chrome` binary is present, confirming
SeleniumManager would have a real browser to drive if the target site
were reachable — the blocker is network egress, not a missing browser.

## Two real findings from actually running real tools against the real code

**1. An undeclared, transitively-arriving dependency (confirmed via
Maven's own `dependency:analyze` goal, not guessed from reading
`pom.xml`).** `CaptureScreen.java` imports `org.apache.commons.io.
FileUtils`, but `pom.xml`'s own `commons-io` dependency block is
commented out. The project still compiles — `mvn dependency:tree`
confirms `commons-io:commons-io:jar:2.16.1:compile` is present, pulled in
transitively by `org.apache.poi:poi-ooxml:5.3.0`, a completely unrelated
Excel-reading library. Running `mvn dependency:analyze` (Maven's own
official tool, not a reimplementation) confirms this precisely: it lists
`commons-io:commons-io:jar:2.16.1:compile` under "Used undeclared
dependencies found." This is a real, latent fragility — if POI's own
dependency graph ever drops or changes that transitive version,
`CaptureScreen.java`'s screenshot-capture mechanism would silently stop
compiling, for a reason that would look completely unrelated to anyone
reading the error.

(The same `dependency:analyze` run also flags `selenium-java` itself as
an "unused declared dependency" and `rest-assured:json-path` as
"non-test scoped" — both are known false-positive classes for this
exact tool: `selenium-java` is a pom-only umbrella artifact with no
classes of its own, and json-path's test-scope flag is a property of
how `rest-assured` composes its own transitive graph, not a mistake
specific to this repo. Stated precisely rather than inflated into a
second real finding.)

**2. The pure-API test class pays for a browser it never uses (confirmed
by reading code and grepping, not inferred).** `APITest extends
BaseSetup`, and `BaseSetup`'s `@BeforeTest`/`@AfterTest` lifecycle methods
(TestNG `<test>`-block-scoped, and `testng.xml` gives `APITest` its own
`<test>` block) unconditionally launch a full browser via
`SeleniumDriver.createDriver()`, navigate it to the configured website,
and quit it — for a class whose own methods (`setupTest()`,
`testGETRequest()`, `testPOSTRequest()`) make only REST calls through
`APIUtils`/`RestAssured`. Confirmed directly: `grep -n "driver"
APITest.java` returns zero hits, while the same grep against
`LoginTest.java`/`ProductsTest.java` returns five and four hits
respectively. An ordinary "unused field" linter would not catch this —
`BaseSetup`'s own `driver` field genuinely is both written and read,
entirely inside `BaseSetup` itself; the waste only shows up one level
away, in a specific subclass that inherits the cost without ever using
the resource.

## Build decision

Checked `/builds/` first: this project has zero Java/Selenium/TestNG
builds — every prior build is Python, TypeScript/JavaScript, or plain
HTML/CSS/JS, so this is a genuinely new domain rather than a duplicate-
avoidance concern.

Finding #1 (the undeclared dependency) is already solved, more precisely
than a reimplementation could manage, by Maven's own official
`maven-dependency-plugin:analyze` goal — run directly against the real
repo this round rather than guessed at. Building a weaker Python
reimplementation of real bytecode-based dependency analysis would be
duplication for its own sake; the correct response was to run the real
tool and report what it said, not to clone its mechanism.

Finding #2 is genuinely novel and not covered by any ordinary static-
analysis tool: an inherited, lifecycle-provisioned resource that looks
"used" to any per-class unused-field check, because it's both written
and read inside the base class itself — the waste is only visible one
level away, in a subclass that never touches it. **Built**:
`/builds/testng-resource-waste-detector/` — a standalone, dependency-free
Python static analyzer generalizing exactly this check: given a base
class that assigns a declared field inside a lifecycle-annotated method
(`@BeforeTest`/`@BeforeSuite`/`@BeforeClass`/`@BeforeMethod`, or the
JUnit equivalents `@Before`/`@BeforeEach`/`@BeforeAll`), flag any
subclass of it whose own methods never reference that field. Tested
against the real, unmodified `BaseSetup.java`/`APITest.java`/
`LoginTest.java`/`ProductsTest.java` copied verbatim from the cloned
repo — `analyze_tree("fixtures")` flags exactly `(APITest, driver)` and
nothing else, with `LoginTest`/`ProductsTest` correctly left unflagged,
and `APITest` separately confirmed NOT flagged for the base class's
`extent` field, which it genuinely does read. Plus four synthetic
discrimination fixtures: a field mentioned only inside a comment (still
correctly flagged as unused, proving comments don't mask a finding), a
field genuinely referenced in an ordinary test method (correctly
suppressing the finding), a base class with no lifecycle annotations at
all (correctly producing zero findings), and a JUnit-style `@BeforeEach`
base class (proving the detector isn't TestNG-specific despite being
built from a TestNG source). 16/16 tests pass on the real run.

**One real bug found and fixed while verifying this build, not assumed
correct from the design**: the first draft's reported line number for
the provisioning method was computed by adding two line counts anchored
to different reference frames — it printed "line 29" for
`setupDriver()`, when the real file (confirmed via `cat -n` against the
actual cloned repo) has it at line 28. Fixed by re-anchoring the
method's brace index to the fully comment-stripped source before
converting to a line number, with a regression test locking in the
correction (`assertEqual(driver_entry.line, 28)`), matching this
project's standing discipline that evidence anchored to a line must be
checked against the real file, not assumed.

## Deliberately not built

- A reimplementation of Maven's `dependency:analyze` (already solved,
  more precisely, by the real tool — see above).
- Actually driving `LoginTest`/`ProductsTest`/`APITest` against the real
  `automationexercise.com`/`jsonplaceholder.typicode.com` targets — both
  are unreachable from this sandbox, the same standing egress
  restriction as every other build here needing a live external target.
- A general-purpose Java static-analysis engine — the detector built
  this round is explicitly scoped to the one mechanism this source's
  real code demonstrated, with its real limits (no dataflow analysis, no
  reflection awareness, one `extends` hop) stated plainly in its own
  README rather than oversold.
