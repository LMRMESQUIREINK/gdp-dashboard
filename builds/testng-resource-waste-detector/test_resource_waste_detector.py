import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))

from resource_waste_detector import (
    analyze_subclass,
    analyze_tree,
    find_lifecycle_provisioned_fields,
    parse_java_source,
    strip_comments,
)

FIXTURES = Path(__file__).parent / "fixtures"


def _load(*parts: str) -> str:
    return (FIXTURES.joinpath(*parts)).read_text(encoding="utf-8")


class TestStripComments(unittest.TestCase):
    def test_strips_line_and_block_comments_keeps_line_count(self):
        src = "int a = 1; // a comment\n/* block\ncomment */\nint b = 2;\n"
        cleaned = strip_comments(src)
        self.assertNotIn("comment", cleaned)
        self.assertEqual(src.count("\n"), cleaned.count("\n"))
        self.assertIn("int b = 2;", cleaned)


class TestParseJavaSource(unittest.TestCase):
    def test_parses_base_setup_fields_and_lifecycle_methods(self):
        src = _load("utils", "BaseSetup.java")
        classes = parse_java_source(src, source_path="fixtures/utils/BaseSetup.java")
        self.assertEqual(len(classes), 1)
        base = classes[0]
        self.assertEqual(base.name, "BaseSetup")
        self.assertIsNone(base.extends)
        self.assertIn("driver", base.fields)
        self.assertIn("extent", base.fields)
        self.assertIn("test", base.fields)

        method_names = {m.name for m in base.methods}
        self.assertIn("setupDriver", method_names)
        self.assertIn("quitDriver", method_names)
        self.assertIn("tearDown", method_names)
        self.assertIn("setupExtentReports", method_names)
        self.assertIn("closeExtentReports", method_names)

        setup_driver = next(m for m in base.methods if m.name == "setupDriver")
        self.assertIn("BeforeTest", setup_driver.annotations)

    def test_parses_subclass_extends_and_methods(self):
        src = _load("tests", "LoginTest.java")
        classes = parse_java_source(src, source_path="fixtures/tests/LoginTest.java")
        self.assertEqual(len(classes), 1)
        login_test = classes[0]
        self.assertEqual(login_test.name, "LoginTest")
        self.assertEqual(login_test.extends, "BaseSetup")
        method_names = {m.name for m in login_test.methods}
        self.assertIn("verifySite", method_names)
        self.assertIn("verifyUserLogin", method_names)
        self.assertIn("userLogout", method_names)


class TestFindLifecycleProvisionedFields(unittest.TestCase):
    def test_finds_driver_provisioned_in_before_test(self):
        src = _load("utils", "BaseSetup.java")
        base = parse_java_source(src)[0]
        provisioned = find_lifecycle_provisioned_fields(base)
        provisioned_names = {p.field_name for p in provisioned}
        # driver is assigned inside @BeforeTest setupDriver(); extent is
        # assigned inside @BeforeSuite setupExtentReports().
        self.assertIn("driver", provisioned_names)
        self.assertIn("extent", provisioned_names)
        # 'test' is only ever assigned by subclasses in their own
        # @BeforeClass methods, never inside BaseSetup itself, so it must
        # NOT be reported as provisioned by the base class.
        self.assertNotIn("test", provisioned_names)

        driver_entry = next(p for p in provisioned if p.field_name == "driver")
        self.assertEqual(driver_entry.annotation, "BeforeTest")
        self.assertEqual(driver_entry.method_name, "setupDriver")
        # A real bug found and fixed while verifying this build: an early
        # draft computed the reported line number by adding two line counts
        # anchored to different reference frames, reporting line 29 instead
        # of the real line 28 (`public void setupDriver() {`, confirmed by
        # `cat -n` against the actual cloned repo). Locked in here so a
        # regression can't silently reappear.
        self.assertEqual(driver_entry.line, 28)


class TestAnalyzeSubclassRealFixtures(unittest.TestCase):
    """The core discrimination test: the real, unmodified APITest.java from
    tselva88/Selenium_Java_Test_Framework never references `driver` anywhere
    in its own source, while the real LoginTest.java and ProductsTest.java
    both do -- confirmed directly in this round by `grep -n driver` against
    the actual cloned repo before any code was written."""

    def setUp(self):
        self.base = parse_java_source(_load("utils", "BaseSetup.java"))[0]

    def test_api_test_flags_driver_as_provisioned_but_unused(self):
        api_test = parse_java_source(_load("tests", "APITest.java"))[0]
        findings = analyze_subclass(api_test, self.base)
        flagged_fields = {f.field_name for f in findings}
        self.assertIn(
            "driver",
            flagged_fields,
            "APITest.java genuinely never references `driver` anywhere in "
            "its own methods (confirmed via grep against the real repo), so "
            "the detector must flag it as provisioned-but-unused.",
        )

    def test_login_test_does_not_flag_driver(self):
        login_test = parse_java_source(_load("tests", "LoginTest.java"))[0]
        findings = analyze_subclass(login_test, self.base)
        flagged_fields = {f.field_name for f in findings}
        self.assertNotIn(
            "driver",
            flagged_fields,
            "LoginTest.java references `driver` extensively (homePage = new "
            "HomePage(driver), driver.getTitle(), etc.) -- a true negative "
            "the detector must not flag.",
        )

    def test_products_test_does_not_flag_driver(self):
        products_test = parse_java_source(_load("tests", "ProductsTest.java"))[0]
        findings = analyze_subclass(products_test, self.base)
        flagged_fields = {f.field_name for f in findings}
        self.assertNotIn("driver", flagged_fields)

    def test_api_test_also_never_uses_extent_field_name_directly(self):
        # APITest does use `test` (assigned from extent.createTest(...) in
        # its own setupTest()), but it never references the base class's
        # OWN `extent` field token directly inside its own method bodies --
        # it goes through `extent.createTest` only inside its own
        # @BeforeClass, which itself reads `extent`. So `extent` must NOT
        # be flagged as unused for APITest, since it genuinely is read.
        api_test = parse_java_source(_load("tests", "APITest.java"))[0]
        findings = analyze_subclass(api_test, self.base)
        flagged_fields = {f.field_name for f in findings}
        self.assertNotIn(
            "extent",
            flagged_fields,
            "APITest.setupTest() calls extent.createTest(...), a genuine "
            "reference to the base class's `extent` field -- must not be "
            "flagged.",
        )

    def test_mismatched_extends_raises(self):
        login_test = parse_java_source(_load("tests", "LoginTest.java"))[0]
        login_test.extends = "SomethingElse"
        with self.assertRaises(ValueError):
            analyze_subclass(login_test, self.base)


class TestAnalyzeTreeRealFixtures(unittest.TestCase):
    def test_tree_scan_finds_exactly_the_api_test_driver_waste(self):
        findings = analyze_tree(str(FIXTURES))
        waste_pairs = {(f.subclass_name, f.field_name) for f in findings}
        self.assertIn(("APITest", "driver"), waste_pairs)
        self.assertNotIn(("LoginTest", "driver"), waste_pairs)
        self.assertNotIn(("ProductsTest", "driver"), waste_pairs)


class TestCommentFalsePositiveAvoidance(unittest.TestCase):
    """A field name mentioned only inside a comment in a subclass must not
    be treated as a real usage -- that would hide a genuine finding."""

    def test_field_mentioned_only_in_comment_is_still_flagged_as_unused(self):
        base_src = """
        public class Base {
            protected Object conn;

            @BeforeTest
            public void setup() {
                conn = makeConnection();
            }
        }
        """
        sub_src = """
        public class Sub extends Base {
            // conn is set up by the base class but we don't use it here
            @Test
            public void doesSomethingUnrelated() {
                int x = 1 + 1;
            }
        }
        """
        base = parse_java_source(base_src)[0]
        sub = parse_java_source(sub_src)[0]
        findings = analyze_subclass(sub, base)
        flagged = {f.field_name for f in findings}
        self.assertIn(
            "conn",
            flagged,
            "The only mention of `conn` in Sub is inside a comment; "
            "stripping comments first must stop that from masquerading as "
            "a real usage.",
        )


class TestGenuineUsageSuppressesFinding(unittest.TestCase):
    def test_field_referenced_in_a_regular_test_method_is_not_flagged(self):
        base_src = """
        public class Base {
            protected Object conn;

            @BeforeTest
            public void setup() {
                conn = makeConnection();
            }
        }
        """
        sub_src = """
        public class Sub extends Base {
            @Test
            public void usesConnection() {
                conn.query("select 1");
            }
        }
        """
        base = parse_java_source(base_src)[0]
        sub = parse_java_source(sub_src)[0]
        findings = analyze_subclass(sub, base)
        flagged = {f.field_name for f in findings}
        self.assertNotIn("conn", flagged)


class TestNoLifecycleProvisioningMeansNoFindings(unittest.TestCase):
    def test_base_class_with_no_lifecycle_annotations_produces_no_findings(self):
        base_src = """
        public class Base {
            protected Object conn;

            public void setup() {
                conn = makeConnection();
            }
        }
        """
        sub_src = """
        public class Sub extends Base {
            @Test
            public void doesNothingRelated() {
                int x = 1;
            }
        }
        """
        base = parse_java_source(base_src)[0]
        sub = parse_java_source(sub_src)[0]
        findings = analyze_subclass(sub, base)
        self.assertEqual(findings, [])


class TestJUnitStyleAnnotations(unittest.TestCase):
    def test_junit_before_each_is_recognized_by_default(self):
        base_src = """
        public class Base {
            protected Object client;

            @BeforeEach
            public void setup() {
                client = buildClient();
            }
        }
        """
        sub_unused_src = """
        public class SubUnused extends Base {
            @Test
            public void testUnrelated() {
                assertTrue(true);
            }
        }
        """
        sub_used_src = """
        public class SubUsed extends Base {
            @Test
            public void testUsesClient() {
                client.send();
            }
        }
        """
        base = parse_java_source(base_src)[0]
        sub_unused = parse_java_source(sub_unused_src)[0]
        sub_used = parse_java_source(sub_used_src)[0]

        unused_findings = analyze_subclass(sub_unused, base)
        used_findings = analyze_subclass(sub_used, base)

        self.assertIn("client", {f.field_name for f in unused_findings})
        self.assertNotIn("client", {f.field_name for f in used_findings})


class TestCLI(unittest.TestCase):
    def test_cli_reports_the_real_api_test_finding(self):
        script = Path(__file__).parent / "resource_waste_detector.py"
        result = subprocess.run(
            [sys.executable, str(script), str(FIXTURES)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("APITest", result.stdout)
        self.assertIn("driver", result.stdout)
        self.assertIn("never", result.stdout)

    def test_cli_usage_message_on_missing_arg(self):
        script = Path(__file__).parent / "resource_waste_detector.py"
        result = subprocess.run(
            [sys.executable, str(script)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("usage:", result.stdout)


if __name__ == "__main__":
    unittest.main()
