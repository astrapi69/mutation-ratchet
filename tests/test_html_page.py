"""Black-box tests of the HTML page (#90): the page check writes when it is called with --html, the
baseline file against the run, and the page the mode compare writes for two baseline files.

A test reads a page as a browser does, with html.parser of the standard library: the elements the
page holds, their attributes and their text, with every character reference read as its character.
"""
import html
import json
import os
import shutil
import stat
import tempfile
import unittest
from html.parser import HTMLParser
from xml.sax.saxutils import escape

from support import fixture, run_script

SCRIPT = "mutation-ratchet.py"
USAGE = ("usage: mutation-ratchet.py check|update <mutations.xml> <baseline file>\n"
         "       mutation-ratchet.py check|update <mutants folder> <baseline file>\n")
# What the usage says of the page, behind the lines it had before
USAGE_OF_THE_PAGE = ("       [--html[=<file>]]  ",
                     "       mutation-ratchet.py compare <older baseline file> <newer baseline file> --html=<file>\n")
# The elements a page is made of, the ones among all elements that never have an end tag, and the
# ones that load something
ELEMENTS = frozenset(("html", "head", "meta", "title", "style", "body", "h1", "h2", "p", "code",
                      "table", "thead", "tbody", "tr", "th", "td",
                      "dl", "div", "dt", "dd", "svg", "rect", "details", "summary", "span", "footer"))
VOID = frozenset(("area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track",
                  "wbr"))
LOADING = frozenset(("script", "link", "img", "iframe", "object", "embed"))
REWRITE = ("If this is the intended state, rewrite the file and commit it: "
           "mutation-ratchet.py update <mutations.xml> %s.")
REWRITE_OF_MUTMUT = REWRITE.replace("<mutations.xml>", "<mutants folder>")
LIMIT = ("A baseline file holds detected mutants only: two versions of it show that a mutant is no longer in the "
         "file, and not whether it is no longer detected or gone from the report.")
LAMBDA_HINT = ("2 new and detected differ from a line of the file only in a lambda's number; javac renumbers "
               "lambdas when one is inserted or removed before others, or when javac moves from 23 to 24; see "
               "which lambdas were renamed before you rewrite the file.")

# The lines of the fixtures of PIT
PRICE = "io.github.astrapi69.mutantenjagd.PriceCalculator"
MATH_LINE = PRICE + " | total | MathMutator | Replaced integer multiplication with division"
RETURN_LINE = (PRICE + " | total | PrimitiveReturnsMutator | replaced int return with 0 for "
               "io/github/astrapi69/mutantenjagd/PriceCalculator::total")
NEW_LINES = [
    PRICE + " | totalWithShipping | MathMutator | Replaced integer addition with subtraction",
    PRICE + " | totalWithShipping | MathMutator | Replaced integer multiplication with division",
    PRICE + " | totalWithShipping | PrimitiveReturnsMutator | replaced int return with 0 for "
            "io/github/astrapi69/mutantenjagd/PriceCalculator::totalWithShipping",
]
TWICE = "org.example.Twice"
TWICE_LINE = TWICE + " | limit | NegateConditionalsMutator | negated conditional"
# The lines of the sample project of mutmut, as fixtures/mutmut/as-it-is.baseline.txt holds them
SHOP = "shop.price_calculator"
DEFAULT_DISCOUNT_LINE = (SHOP + " | PriceCalculator.__init__ | def __init__(self, discount=0.1): => "
                         "def __init__(self, discount=1.1):")
ROUNDED_LINES = [SHOP + " | _rounded | return round(amount, 2) => return round(%s)" % arguments
                 for arguments in ("2", "None, 2", "amount, ", "amount, 3", "amount, None")]
CALL_OF_ROUNDED_LINE = SHOP + " | PriceCalculator.total | return _rounded(amount) => return _rounded(None)"
CALL_OF_TO_CENTS_LINE = SHOP + " | PriceCalculator.total | return _to_cents(amount) => return _to_cents(None)"
NO_TESTS = "%d of the mutants that are not detected have no test (mutmut: no tests)."

# The classes of a report a test writes, and values that would be markup if the page took them as they are
ALPHA, BETA, GAMMA = "org.example.Alpha", "org.example.Beta", "org.example.Gamma"
GENERIC = "org.example.Generic<T>&Co"
QUOTES = "He said \"no\" & <left> 'alone'"
ELEMENT = "<script>alert(1)</script>"
CLOSING = "</code></td></tr></tbody></table><h2>moved</h2>"


def read(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def read_bytes(path):
    with open(path, "rb") as handle:
        return handle.read()


def mutant_lines(path):
    """The lines of a baseline file without the empty ones and the comments, with the line ends of
    any platform read as one."""
    with open(path, encoding="utf-8") as handle:
        lines = [line.strip() for line in handle]
    return [line for line in lines if line and not line.startswith("#")]


def files_below(folder):
    """Every file below a folder, with its bytes."""
    return {os.path.join(directory, name): read_bytes(os.path.join(directory, name))
            for directory, _, names in os.walk(folder) for name in names}


def pages_below(folder):
    return sorted(path for path in files_below(folder) if path.endswith(".html"))


def folder_of_mutmut(name):
    return fixture(os.path.join("mutmut", name, "mutants"))


def line(mutated_class, description):
    """The line of a mutant that mutation() puts into a report."""
    return "%s | limit | NegateConditionalsMutator | %s" % (mutated_class, description)


def mutation(mutated_class, description, detected=True):
    """A mutant of a report of PIT, with its values encoded for XML."""
    return ("<mutation detected='%s' status='%s'><mutatedClass>%s</mutatedClass>"
            "<mutatedMethod>limit</mutatedMethod><mutator>a.b.NegateConditionalsMutator</mutator>"
            "<description>%s</description></mutation>\n"
            % ((("true", "KILLED") if detected else ("false", "SURVIVED"))
               + (escape(mutated_class), escape(description))))


class Page(HTMLParser):
    """A page as html.parser reads it.

    tags: the name of every element, in the order they start. elements: (name, attributes, text) of
    every element, in the order they end; the text of an element is that of the elements inside it
    too. groups: for every h2 its text and the rows of the table behind it, each row as the texts of
    its cells.
    """

    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.tags, self.elements, self.groups = [], [], []
        self.opened, self.cells = [], []
        self.feed(text)
        self.close()
        if self.opened:
            raise AssertionError("the page ends with %s open" % self.opened[-1][0])

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag in VOID:
            self.elements.append((tag, dict(attrs), ""))
        else:
            self.opened.append((tag, dict(attrs), []))

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.opened or self.opened[-1][0] != tag:
            raise AssertionError("the page closes %s where %s is open" % (tag, [name for name, _, _ in self.opened]))
        name, attributes, parts = self.opened.pop()
        text = "".join(parts)
        self.elements.append((name, attributes, text))
        if name == "h2":
            self.groups.append((text, []))
        elif name == "td":
            self.cells.append(text)
        elif name == "tr" and self.cells:
            if not self.groups:
                raise AssertionError("the page holds a row before its first h2: %s" % self.cells)
            self.groups[-1][1].append(tuple(self.cells))
            self.cells = []

    def handle_data(self, data):
        for _, _, parts in self.opened:
            parts.append(data)

    def texts(self, tag):
        return [text for name, _, text in self.elements if name == tag]

    def attributes(self):
        return [(name, key, value) for name, attributes, _ in self.elements for key, value in attributes.items()]

    def classed(self, tag, word):
        """The texts of the elements of a tag whose class holds the word."""
        return [text for name, attributes, text in self.elements
                if name == tag and word in (attributes.get("class") or "").split()]

    def figures(self):
        """The figures under the title: what is counted, the count, and the class of its kind, None
        where it has none."""
        found, counted, count = [], None, None
        for name, attributes, text in self.elements:
            if name == "dt":
                counted = text
            elif name == "dd":
                count = text
            elif name == "div" and "figure" in (attributes.get("class") or "").split():
                found.append((counted, count, (attributes["class"].split() + [None])[1]))
        return found

    def bar(self):
        """The bar under the figures: what it says to a reader who does not see it, and its parts as
        (the class of the kind, where it starts, how wide it is), of the 1000 the bar is wide."""
        said = [attributes.get("aria-label") for name, attributes, _ in self.elements if name == "svg"]
        parts = [(attributes["class"], int(attributes["x"]), int(attributes["width"]))
                 for name, attributes, _ in self.elements if name == "rect"]
        return said, parts


class InADirectory(unittest.TestCase):
    """A directory of its own for each test, with a baseline file of the 15 mutants of the project as
    it is, and the place of a page and of a job summary."""

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.baseline = self.copy("all-detected.baseline.txt", "mutation-baseline.txt")
        self.page = self.path("page.html")
        self.summary = self.path("step-summary.md")

    def path(self, *parts):
        return os.path.join(self.directory.name, *parts)

    def copy(self, name, *target):
        path = self.path(*target)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        shutil.copyfile(fixture(name), path)
        return path

    def write(self, name, text, newline="\n"):
        path = self.path(name)
        with open(path, "w", encoding="utf-8", newline=newline) as handle:
            handle.write(text)
        return path

    def file_of(self, name, *lines, newline="\n"):
        """A baseline file of these lines."""
        return self.write(name, "".join(each + "\n" for each in lines), newline)

    def report(self, *mutations):
        return self.write("mutations.xml", "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<mutations>\n"
                          + "".join(mutations) + "</mutations>\n")

    def mutants(self, name):
        """A copy of a folder mutmut wrote, as the folder mutants of a project."""
        return shutil.copytree(folder_of_mutmut(name), self.path("project", "mutants"))

    def check(self, report, *more, baseline=None, summary=None, cwd=None):
        return run_script(SCRIPT, "check", report, baseline or self.baseline, *more, summary=summary, cwd=cwd)

    def compare(self, *args, summary=None, cwd=None):
        return run_script(SCRIPT, "compare", *args, summary=summary, cwd=cwd)

    def read_page(self, path=None):
        return Page(read(path or self.page))

    def three_kinds(self):
        """A report and a baseline file with every kind of change, in three classes: the file is
        self.baseline, the report is returned. Alpha has a new mutant whose line sorts before that
        of its mutant that is no longer detected."""
        self.file_of("mutation-baseline.txt", line(GAMMA, "gone one"), line(BETA, "lost"), line(BETA, "kept"),
                     line(ALPHA, "lost one"))
        return self.report(mutation(ALPHA, "lost one", detected=False), mutation(ALPHA, "a new one"),
                           mutation(BETA, "kept"), mutation(BETA, "lost", detected=False))

    def assert_wrong_call(self, done):
        """That a call ended with 2 and the usage, which names the page, and printed nothing else."""
        self.assertEqual((2, ""), (done.returncode, done.stdout), done.stderr)
        self.assertTrue(done.stderr.startswith(USAGE), done.stderr)
        for said in USAGE_OF_THE_PAGE:
            self.assertIn(said, done.stderr)


class PageOfACheckTest(InADirectory):
    """What the page of a check holds."""

    def test_a_check_with_a_difference_writes_the_counts_and_every_changed_line(self):
        plain = self.check(fixture("test-class-deleted.xml"))

        done = self.check(fixture("test-class-deleted.xml"), "--html=" + self.page)

        self.assertEqual((1, plain.stdout, plain.stderr), (done.returncode, done.stdout, done.stderr))
        page = self.read_page()
        self.assertEqual(["Mutation ratchet: check, strict"], page.texts("h1"))
        self.assertEqual(["The baseline file mutation-baseline.txt against the report test-class-deleted.xml.",
                          "13 of 15 mutants detected (87%).",
                          "mutation-baseline.txt: 15 detected mutants.",
                          "2 no longer detected, 0 gone from the report, 0 new and detected.",
                          REWRITE % self.baseline], page.texts("p"))
        self.assertEqual([(PRICE, [("no longer detected", MATH_LINE), ("no longer detected", RETURN_LINE)])],
                         page.groups)

    def test_the_changed_lines_stand_under_their_class_each_with_its_kind_of_change(self):
        report = self.three_kinds()
        plain = self.check(report)

        done = self.check(report, "--html=" + self.page)

        self.assertEqual((1, plain.stdout, plain.stderr), (done.returncode, done.stdout, done.stderr))
        page = self.read_page()
        self.assertEqual(["The baseline file mutation-baseline.txt against the report mutations.xml.",
                          "2 of 4 mutants detected (50%).",
                          "mutation-baseline.txt: 4 detected mutants.",
                          "2 no longer detected, 1 gone from the report, 1 new and detected.",
                          REWRITE % self.baseline], page.texts("p"))
        # the classes sorted, and the lines of a class sorted, whatever their kind
        self.assertEqual([(ALPHA, [("new and detected", line(ALPHA, "a new one")),
                                   ("no longer detected", line(ALPHA, "lost one"))]),
                          (BETA, [("no longer detected", line(BETA, "lost"))]),
                          (GAMMA, [("gone from the report", line(GAMMA, "gone one"))])], page.groups)

    def test_a_lenient_check_marks_the_two_kinds_that_do_not_fail_it(self):
        report = self.three_kinds()
        plain = self.check(report, "lenient")

        done = self.check(report, "lenient", "--html=" + self.page)

        self.assertEqual((1, plain.stdout, plain.stderr), (done.returncode, done.stdout, done.stderr))
        page = self.read_page()
        self.assertEqual(["Mutation ratchet: check, lenient"], page.texts("h1"))
        self.assertIn("2 no longer detected, 1 gone from the report, 1 new and detected; "
                      "only no longer detected fails the check.", page.texts("p"))
        self.assertEqual([(ALPHA, [("new and detected (information)", line(ALPHA, "a new one")),
                                   ("no longer detected", line(ALPHA, "lost one"))]),
                          (BETA, [("no longer detected", line(BETA, "lost"))]),
                          (GAMMA, [("gone from the report (information)", line(GAMMA, "gone one"))])], page.groups)

    def test_a_lenient_check_that_passes_with_a_difference_writes_the_page_of_it(self):
        plain = self.check(fixture("new-tested-code.xml"), "lenient")

        done = self.check(fixture("new-tested-code.xml"), "lenient", "--html=" + self.page)

        self.assertEqual((0, plain.stdout, plain.stderr), (done.returncode, done.stdout, done.stderr))
        page = self.read_page()
        self.assertEqual(["The baseline file mutation-baseline.txt against the report new-tested-code.xml.",
                          "18 of 18 mutants detected (100%).",
                          "mutation-baseline.txt: 15 detected mutants.",
                          "0 no longer detected, 0 gone from the report, 3 new and detected; "
                          "only no longer detected fails the check.",
                          REWRITE % self.baseline], page.texts("p"))
        self.assertEqual([(PRICE, [("new and detected (information)", each) for each in NEW_LINES])], page.groups)

    def test_a_check_without_a_difference_writes_no_counts_and_no_list(self):
        plain = self.check(fixture("all-detected.xml"))

        done = self.check(fixture("all-detected.xml"), "--html=" + self.page)

        self.assertEqual((0, plain.stdout, plain.stderr), (done.returncode, done.stdout, done.stderr))
        page = self.read_page()
        self.assertEqual(["Mutation ratchet: check, strict"], page.texts("h1"))
        self.assertEqual(["The baseline file mutation-baseline.txt against the report all-detected.xml.",
                          "15 of 15 mutants detected (100%).",
                          "mutation-baseline.txt: 15 detected mutants.",
                          "No difference: the detected mutants of the report are the lines of "
                          "mutation-baseline.txt."], page.texts("p"))
        self.assertEqual([], page.groups)
        self.assertEqual([], [tag for tag in page.tags if tag in ("h2", "table", "tr", "td")])

    def test_one_line_stands_under_two_kinds_in_the_order_of_the_log(self):
        """The line three times in the file, twice in the report and detected once: one of the two
        that are missed is still in the report, the other one is not."""
        self.file_of("mutation-baseline.txt", TWICE_LINE, TWICE_LINE, TWICE_LINE)
        report = self.report(mutation(TWICE, "negated conditional"),
                             mutation(TWICE, "negated conditional", detected=False))

        done = self.check(report, "--html=" + self.page)

        self.assertEqual(1, done.returncode, done.stdout + done.stderr)
        self.assertIn("no longer detected: " + TWICE_LINE + "\ngone from the report: " + TWICE_LINE + "\n",
                      done.stdout)
        page = self.read_page()
        self.assertIn("1 no longer detected, 1 gone from the report, 0 new and detected.", page.texts("p"))
        self.assertEqual([(TWICE, [("no longer detected", TWICE_LINE), ("gone from the report", TWICE_LINE)])],
                         page.groups)

    def test_a_line_the_file_holds_more_often_than_the_report_is_shown_once_for_each_time(self):
        self.file_of("mutation-baseline.txt", TWICE_LINE, TWICE_LINE, TWICE_LINE, TWICE_LINE)

        done = self.check(fixture("duplicate.xml"), "--html=" + self.page)

        self.assertEqual(1, done.returncode, done.stdout + done.stderr)
        self.assertEqual([(TWICE, [("gone from the report", TWICE_LINE), ("gone from the report", TWICE_LINE)])],
                         self.read_page().groups)

    def test_every_changed_line_is_on_the_page_where_the_job_summary_holds_the_first_200(self):
        """A file has no limit as the job summary has one: 250 lines that are gone are 250 rows."""
        gone = [line(ALPHA, "gone %03d" % number) for number in range(250)]
        self.file_of("mutation-baseline.txt", line(ALPHA, "kept"), *gone)
        report = self.report(mutation(ALPHA, "kept"))

        done = self.check(report, "--html=" + self.page, summary=self.summary)

        self.assertEqual(1, done.returncode, done.stdout + done.stderr)
        self.assertIn("\nand 50 more, see the step log.\n", read(self.summary))
        page = self.read_page()
        self.assertIn("0 no longer detected, 250 gone from the report, 0 new and detected.", page.texts("p"))
        self.assertEqual([(ALPHA, [("gone from the report", each) for each in gone])], page.groups)

    def test_the_sentence_on_lambdas_stands_behind_the_counts(self):
        done = self.check(fixture("lambda-renamed.xml"), "--html=" + self.page,
                          baseline=fixture("lambda-renamed.baseline.txt"))

        self.assertEqual(1, done.returncode, done.stdout + done.stderr)
        paragraphs = self.read_page().texts("p")
        counts = paragraphs.index("0 no longer detected, 2 gone from the report, 3 new and detected.")
        self.assertEqual(LAMBDA_HINT, paragraphs[counts + 1])

    def test_a_folder_of_mutmut_has_its_changed_lines_under_their_module(self):
        baseline = self.copy(os.path.join("mutmut", "as-it-is.baseline.txt"), "mutation-baseline.txt")
        plain = self.check(folder_of_mutmut("test-weakened"))

        done = self.check(folder_of_mutmut("test-weakened"), "--html=" + self.page)

        self.assertEqual((1, plain.stdout, plain.stderr), (done.returncode, done.stdout, done.stderr))
        page = self.read_page()
        self.assertEqual(["The baseline file mutation-baseline.txt against the report mutants.",
                          "17 of 18 mutants detected (94%).",
                          "mutation-baseline.txt: 18 detected mutants.",
                          "1 no longer detected, 0 gone from the report, 0 new and detected.",
                          REWRITE_OF_MUTMUT % baseline], page.texts("p"))
        self.assertEqual([(SHOP, [("no longer detected", DEFAULT_DISCOUNT_LINE)])], page.groups)

    def test_the_notes_of_a_report_of_mutmut_stand_behind_the_sentence_of_the_report(self):
        """A helper of the sample project was renamed: the lines that name it are gone, the call of it
        is new, and five mutants have no test."""
        self.copy(os.path.join("mutmut", "as-it-is.baseline.txt"), "mutation-baseline.txt")

        done = self.check(folder_of_mutmut("function-renamed"), "--html=" + self.page)

        self.assertEqual(1, done.returncode, done.stdout + done.stderr)
        page = self.read_page()
        self.assertEqual(["The baseline file mutation-baseline.txt against the report mutants.",
                          "13 of 18 mutants detected (72%).",
                          NO_TESTS % 5,
                          "mutation-baseline.txt: 18 detected mutants.",
                          "0 no longer detected, 6 gone from the report, 1 new and detected."], page.texts("p")[:5])
        self.assertEqual([(SHOP, [("gone from the report", CALL_OF_ROUNDED_LINE),
                                  ("new and detected", CALL_OF_TO_CENTS_LINE)]
                           + [("gone from the report", each) for each in ROUNDED_LINES])], page.groups)

    def test_a_check_without_a_difference_has_the_notes_too(self):
        self.copy(os.path.join("mutmut", "as-it-is.baseline.txt"), "mutation-baseline.txt")

        done = self.check(folder_of_mutmut("name-in-another-form"), "--html=" + self.page)

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertEqual(["The baseline file mutation-baseline.txt against the report mutants.",
                          "18 of 20 mutants detected (90%).",
                          NO_TESTS % 2,
                          "mutation-baseline.txt: 18 detected mutants.",
                          "No difference: the detected mutants of the report are the lines of "
                          "mutation-baseline.txt."], self.read_page().texts("p"))

    def test_the_job_summary_of_a_check_is_the_same_with_and_without_the_page(self):
        for report, strictness in (("all-detected.xml", "strict"), ("test-class-deleted.xml", "strict"),
                                   ("new-tested-code.xml", "lenient")):
            with self.subTest(report=report):
                without, with_the_page = self.path("without.md"), self.path("with-the-page.md")
                plain = self.check(fixture(report), strictness, summary=without)

                done = self.check(fixture(report), strictness, "--html=" + self.page, summary=with_the_page)

                self.assertEqual((plain.returncode, plain.stdout, plain.stderr),
                                 (done.returncode, done.stdout, done.stderr))
                self.assertTrue(read(without).startswith("### Mutation ratchet: check, " + strictness + "\n"))
                self.assertEqual(read(without), read(with_the_page))
                self.assertEqual(["Mutation ratchet: check, " + strictness], self.read_page().texts("h1"))
                for path in (without, with_the_page, self.page):
                    os.remove(path)


class AtAGlanceTest(InADirectory):
    """What a reader sees before the sentences and the lines: the figures, the bar of the shares, and
    every class as a part that folds, with its counts. The sentences, the groups and the cells stay
    as the tests above read them."""

    UNCHANGED = "%d unchanged, %d no longer detected, %d gone from the report, %d new and detected"

    def test_the_figures_of_a_check_stand_between_the_title_and_the_sentences(self):
        done = self.check(fixture("test-class-deleted.xml"), "--html=" + self.page)

        self.assertEqual(1, done.returncode, done.stdout + done.stderr)
        page = self.read_page()
        self.assertEqual([("mutants detected in the report", "13 of 15", None),
                          ("detected mutants in the baseline file", "15", None),
                          ("no longer detected", "2", "lost"),
                          ("gone from the report", "0", "gone"),
                          ("new and detected", "0", "new")], page.figures())
        self.assertEqual(1, page.tags.count("dl"))
        self.assertLess(page.tags.index("h1"), page.tags.index("dl"))
        self.assertLess(page.tags.index("dl"), page.tags.index("p"))

    def test_the_figures_of_a_lenient_check_are_marked_as_its_rows_are(self):
        done = self.check(self.three_kinds(), "lenient", "--html=" + self.page)

        self.assertEqual(1, done.returncode, done.stdout + done.stderr)
        self.assertEqual([("mutants detected in the report", "2 of 4", None),
                          ("detected mutants in the baseline file", "4", None),
                          ("no longer detected", "2", "lost"),
                          ("gone from the report (information)", "1", "gone"),
                          ("new and detected (information)", "1", "new")], self.read_page().figures())

    def test_a_check_without_a_difference_has_its_figures_and_a_bar_of_one_part(self):
        done = self.check(fixture("all-detected.xml"), "--html=" + self.page)

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        page = self.read_page()
        self.assertEqual([("mutants detected in the report", "15 of 15", None),
                          ("detected mutants in the baseline file", "15", None),
                          ("no longer detected", "0", "lost"),
                          ("gone from the report", "0", "gone"),
                          ("new and detected", "0", "new")], page.figures())
        self.assertEqual(([self.UNCHANGED % (15, 0, 0, 0)], [("kept", 0, 1000)]), page.bar())
        self.assertEqual([], [tag for tag in page.tags if tag in ("details", "summary")])

    def test_the_bar_shows_the_shares_of_what_stayed_and_of_every_kind_of_change(self):
        """Four lines in the file, of which one stays, two are no longer detected and one is gone,
        and one new line: five parts of a fifth each, the two of one kind side by side."""
        done = self.check(self.three_kinds(), "--html=" + self.page)

        self.assertEqual(1, done.returncode, done.stdout + done.stderr)
        self.assertEqual(([self.UNCHANGED % (1, 2, 1, 1)],
                          [("kept", 0, 200), ("lost", 200, 400), ("gone", 600, 200), ("new", 800, 200)]),
                         self.read_page().bar())

    def test_a_share_of_nothing_has_no_part_in_the_bar_and_the_parts_fill_it(self):
        done = self.check(fixture("test-class-deleted.xml"), "--html=" + self.page)

        self.assertEqual(1, done.returncode, done.stdout + done.stderr)
        said, parts = self.read_page().bar()
        self.assertEqual([self.UNCHANGED % (13, 2, 0, 0)], said)
        self.assertEqual([("kept", 0, 866), ("lost", 866, 134)], parts)

    def test_the_bar_is_a_picture_with_words_for_a_reader_who_does_not_see_it(self):
        self.check(fixture("test-class-deleted.xml"), "--html=" + self.page)

        page = self.read_page()
        pictures = [attributes for name, attributes, _ in page.elements if name == "svg"]
        self.assertEqual(1, len(pictures))
        self.assertEqual("img", pictures[0].get("role"))
        self.assertEqual(self.UNCHANGED % (13, 2, 0, 0), pictures[0].get("aria-label"))
        self.assertLess(page.tags.index("dl"), page.tags.index("svg"))
        self.assertLess(page.tags.index("svg"), page.tags.index("p"))

    def test_a_file_without_lines_against_a_report_gives_a_bar_of_the_new_ones(self):
        baseline = self.file_of("empty-baseline.txt")

        done = self.check(fixture("all-detected.xml"), "--html=" + self.page, baseline=baseline)

        self.assertEqual(1, done.returncode, done.stdout + done.stderr)
        self.assertEqual(([self.UNCHANGED % (0, 0, 0, 15)], [("new", 0, 1000)]), self.read_page().bar())

    def test_every_class_folds_and_is_open_with_the_counts_of_its_kinds(self):
        done = self.check(self.three_kinds(), "--html=" + self.page)

        self.assertEqual(1, done.returncode, done.stdout + done.stderr)
        page = self.read_page()
        folds = [attributes for name, attributes, _ in page.elements if name == "details"]
        self.assertEqual(3, len(folds))
        for attributes in folds:
            self.assertIn("open", attributes)
        # the kinds of a class in the order of the log, whatever the order of its lines
        self.assertEqual(["1 no longer detected, 1 new and detected", "1 no longer detected",
                          "1 gone from the report"], page.classed("span", "tally"))
        self.assertEqual([ALPHA + " 1 no longer detected, 1 new and detected", BETA + " 1 no longer detected",
                          GAMMA + " 1 gone from the report"], page.texts("summary"))
        self.assertEqual(3, page.tags.count("h2"))
        self.assertEqual(3, page.tags.count("table"))

    def test_the_counts_of_a_class_are_marked_as_its_rows_in_a_lenient_check(self):
        self.check(self.three_kinds(), "lenient", "--html=" + self.page)

        self.assertEqual(["1 no longer detected, 1 new and detected (information)", "1 no longer detected",
                          "1 gone from the report (information)"], self.read_page().classed("span", "tally"))

    def test_the_counts_of_a_class_count_a_line_once_for_each_time(self):
        self.file_of("mutation-baseline.txt", TWICE_LINE, TWICE_LINE, TWICE_LINE, TWICE_LINE)

        self.check(fixture("duplicate.xml"), "--html=" + self.page)

        self.assertEqual(["2 gone from the report"], self.read_page().classed("span", "tally"))

    def test_the_sign_of_a_row_is_in_the_style_and_its_cells_read_as_before(self):
        self.check(self.three_kinds(), "--html=" + self.page)

        page = self.read_page()
        style = page.texts("style")[0]
        for kind in ("lost", "gone", "new"):
            self.assertIn("tr.%s td:first-child::before { content: " % kind, style)
        self.assertEqual([(ALPHA, [("new and detected", line(ALPHA, "a new one")),
                                   ("no longer detected", line(ALPHA, "lost one"))]),
                          (BETA, [("no longer detected", line(BETA, "lost"))]),
                          (GAMMA, [("gone from the report", line(GAMMA, "gone one"))])], page.groups)

    def test_the_page_has_the_colours_of_a_dark_screen_too(self):
        self.check(fixture("test-class-deleted.xml"), "--html=" + self.page)

        page = self.read_page()
        self.assertIn(("meta", {"name": "color-scheme", "content": "light dark"}, ""), page.elements)
        self.assertIn("@media (prefers-color-scheme: dark) {", page.texts("style")[0])

    def test_the_page_names_the_tool_at_its_end_without_a_link(self):
        older, newer = fixture("all-detected.baseline.txt"), fixture("new-tested-code.baseline.txt")
        for args in (("check", fixture("test-class-deleted.xml"), older), ("check", fixture("all-detected.xml"), older),
                     ("compare", older, newer), ("compare", older, older)):
            with self.subTest(args=args):
                run_script(SCRIPT, *args, "--html=" + self.page)

                page = self.read_page()
                self.assertEqual(["Written by mutation-ratchet, https://github.com/astrapi69/mutation-ratchet"],
                                 page.texts("footer"))
                self.assertEqual("footer", page.tags[-1])
                self.assertNotIn("a", page.tags)
                os.remove(self.page)

    def test_the_figures_of_compare_are_the_two_states_and_what_changed(self):
        older, newer = fixture("all-detected.baseline.txt"), fixture("new-tested-code.baseline.txt")

        done = self.compare(older, newer, "--html=" + self.page)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        page = self.read_page()
        self.assertEqual([("detected mutants in the older state", "15", None),
                          ("detected mutants in the newer state", "18", None),
                          ("no longer in the file", "0", "gone"),
                          ("new in the file", "3", "new")], page.figures())
        self.assertEqual((["15 unchanged, 0 no longer in the file, 3 new in the file"],
                          [("kept", 0, 833), ("new", 833, 167)]), page.bar())
        self.assertEqual(["3 new in the file"], page.classed("span", "tally"))

    def test_compare_the_other_way_round_counts_what_the_newer_state_no_longer_holds(self):
        older, newer = fixture("new-tested-code.baseline.txt"), fixture("all-detected.baseline.txt")

        self.compare(older, newer, "--html=" + self.page)

        page = self.read_page()
        self.assertEqual([("detected mutants in the older state", "18", None),
                          ("detected mutants in the newer state", "15", None),
                          ("no longer in the file", "3", "gone"),
                          ("new in the file", "0", "new")], page.figures())
        self.assertEqual((["15 unchanged, 3 no longer in the file, 0 new in the file"],
                          [("kept", 0, 833), ("gone", 833, 167)]), page.bar())

    def test_two_files_without_lines_give_figures_of_zero_and_no_bar(self):
        older, newer = self.file_of("older.txt"), self.file_of("newer.txt")

        done = self.compare(older, newer, "--html=" + self.page)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        page = self.read_page()
        self.assertEqual([("detected mutants in the older state", "0", None),
                          ("detected mutants in the newer state", "0", None),
                          ("no longer in the file", "0", "gone"),
                          ("new in the file", "0", "new")], page.figures())
        self.assertEqual(([], []), page.bar())
        self.assertNotIn("svg", page.tags)

    def test_the_name_of_a_class_is_encoded_in_the_part_that_folds(self):
        baseline = self.write("baseline.txt", "")
        report = self.report(mutation(GENERIC, ELEMENT))

        self.check(report, "--html=" + self.page, baseline=baseline)

        text = read(self.page)
        page = Page(text)
        self.assertEqual([GENERIC + " 1 new and detected"], page.texts("summary"))
        self.assertNotIn(GENERIC, text)
        self.assertEqual(set(), set(page.tags) - ELEMENTS)


class WhereThePageGoesTest(InADirectory):
    """Which file a check writes the page to, and when it writes none."""

    def test_a_check_without_the_option_writes_no_page(self):
        report = self.copy("test-class-deleted.xml", "target", "pit-reports", "mutations.xml")

        done = self.check(report, cwd=self.directory.name)

        self.assertEqual(1, done.returncode, done.stdout + done.stderr)
        self.assertEqual([], pages_below(self.directory.name))

    def test_the_option_alone_writes_the_page_beside_the_report_of_pit(self):
        report = self.copy("test-class-deleted.xml", "target", "pit-reports", "mutations.xml")
        beside = self.path("target", "pit-reports", "mutation-ratchet.html")
        for given, cwd in ((report, None), ("mutations.xml", os.path.dirname(report)),
                           (os.path.join("target", "pit-reports", "mutations.xml"), self.directory.name)):
            with self.subTest(report=given):
                plain = self.check(given, cwd=cwd)

                done = self.check(given, "--html", cwd=cwd)

                self.assertEqual((1, plain.stdout, plain.stderr), (done.returncode, done.stdout, done.stderr))
                self.assertEqual([beside], pages_below(self.directory.name))
                self.assertEqual([(PRICE, [("no longer detected", MATH_LINE), ("no longer detected", RETURN_LINE)])],
                                 self.read_page(beside).groups)
                os.remove(beside)

    def test_the_option_alone_writes_the_page_beside_the_folder_of_mutmut_and_not_inside_it(self):
        baseline = self.copy(os.path.join("mutmut", "as-it-is.baseline.txt"), "mutation-baseline.txt")
        folder = self.mutants("test-weakened")
        project = os.path.dirname(folder)
        beside = os.path.join(project, "mutation-ratchet.html")
        for given, cwd in ((folder, None), ("mutants", project), ("mutants/", project), (".", folder),
                           (os.path.join("project", "mutants"), self.directory.name)):
            with self.subTest(report=given):
                done = self.check(given, "--html", baseline=baseline, cwd=cwd)

                self.assertEqual((1, ""), (done.returncode, done.stderr), done.stdout)
                self.assertEqual([beside], pages_below(self.directory.name))
                self.assertEqual([(SHOP, [("no longer detected", DEFAULT_DISCOUNT_LINE)])],
                                 self.read_page(beside).groups)
                os.remove(beside)

    def test_a_file_of_the_page_counts_from_the_directory_of_the_call(self):
        os.mkdir(self.path("reports"))

        done = self.check(fixture("test-class-deleted.xml"), "--html=" + os.path.join("reports", "ratchet.html"),
                          cwd=self.directory.name)

        self.assertEqual((1, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual([self.path("reports", "ratchet.html")], pages_below(self.directory.name))

    def test_an_option_stands_at_any_place_behind_the_mode(self):
        report, option = fixture("test-class-deleted.xml"), "--html=" + self.page
        for args in ((option, report, self.baseline), (report, option, self.baseline),
                     (report, self.baseline, option, "lenient"), (report, self.baseline, "lenient", option)):
            with self.subTest(args=args):
                done = run_script(SCRIPT, "check", *args)

                self.assertEqual((1, ""), (done.returncode, done.stderr), done.stdout)
                self.assertEqual(1, len(self.read_page().groups))
                os.remove(self.page)

    def test_the_word_behind_an_option_is_the_strictness_and_never_the_file_of_the_page(self):
        """Three new mutants and none that is no longer detected: the check passes only when it is
        lenient, so its result shows that the word behind the option was read as the strictness."""
        report = self.copy("new-tested-code.xml", "reports", "mutations.xml")
        beside = self.path("reports", "mutation-ratchet.html")
        for option, page in (("--html", beside), ("--html=" + self.page, self.page)):
            with self.subTest(option=option):
                plain = self.check(report, "lenient", cwd=self.directory.name)

                done = self.check(report, option, "lenient", cwd=self.directory.name)

                self.assertEqual((0, plain.stdout, plain.stderr), (done.returncode, done.stdout, done.stderr))
                self.assertEqual([page], pages_below(self.directory.name))
                self.assertEqual(["Mutation ratchet: check, lenient"], self.read_page(page).texts("h1"))
                self.assertFalse(os.path.exists(self.path("lenient")))
                os.remove(page)

    def test_a_page_that_is_there_is_written_anew(self):
        self.write("page.html", "the page of an earlier call\n" * 2000)

        done = self.check(fixture("all-detected.xml"), "--html=" + self.page)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        text = read(self.page)
        self.assertTrue(text.startswith("<!DOCTYPE html>\n"), text[:80])
        self.assertTrue(text.endswith("</html>\n"), text[-80:])
        self.assertNotIn("an earlier call", text)

    def test_a_page_in_a_folder_that_is_missing_is_not_written_and_the_check_stays_as_it_is(self):
        """The script makes no folder. The check says so in one line and is the check it was."""
        page = self.path("missing", "page.html")
        for report, exit_code in (("all-detected.xml", 0), ("test-class-deleted.xml", 1)):
            with self.subTest(report=report):
                without, with_the_page = self.path("without.md"), self.path("with-the-page.md")
                plain = self.check(fixture(report), summary=without)

                done = self.check(fixture(report), "--html=" + page, summary=with_the_page)

                self.assertEqual((exit_code, plain.stdout), (done.returncode, done.stdout), done.stderr)
                self.assertEqual("", plain.stderr)
                self.assertTrue(done.stderr.startswith("cannot write the HTML page %s: " % page), done.stderr)
                self.assertEqual(1, done.stderr.count("\n"), done.stderr)
                self.assertNotIn("Traceback", done.stderr)
                self.assertEqual(read(without), read(with_the_page))
                self.assertFalse(os.path.exists(self.path("missing")))
                os.remove(without)
                os.remove(with_the_page)

    @unittest.skipIf(os.name != "nt" and os.geteuid() == 0, "needs a file its user cannot write")
    def test_a_page_that_cannot_be_written_over_stays_as_it_is(self):
        page = self.write("page.html", "the page of an earlier call\n")
        os.chmod(page, stat.S_IREAD)
        self.addCleanup(os.chmod, page, stat.S_IREAD | stat.S_IWRITE)
        plain = self.check(fixture("test-class-deleted.xml"))

        done = self.check(fixture("test-class-deleted.xml"), "--html=" + page)

        self.assertEqual((1, plain.stdout), (done.returncode, done.stdout), done.stderr)
        self.assertTrue(done.stderr.startswith("cannot write the HTML page %s: " % page), done.stderr)
        self.assertEqual("the page of an earlier call\n", read(page))

    def test_a_check_that_ends_with_2_writes_no_page(self):
        missing = self.path("no-such-file")
        for args in ((missing, self.baseline), (fixture("all-detected.xml"), missing),
                     (fixture("broken.xml"), self.baseline), (fixture("empty.xml"), self.baseline)):
            with self.subTest(args=args):
                plain = run_script(SCRIPT, "check", *args)

                done = run_script(SCRIPT, "check", *args, "--html=" + self.page)

                self.assertEqual((2, plain.stdout, plain.stderr), (done.returncode, done.stdout, done.stderr))
                self.assertFalse(os.path.exists(self.page))

    def test_a_run_of_mutmut_that_is_not_finished_writes_no_page(self):
        """A mutant without an exit code is one mutmut has not checked yet: the check ends with 2."""
        baseline = self.copy(os.path.join("mutmut", "as-it-is.baseline.txt"), "mutation-baseline.txt")
        folder = self.mutants("as-it-is")
        meta = os.path.join(folder, "shop", "age_check.py.meta")
        with open(meta, encoding="utf-8") as handle:
            results = json.load(handle)
        results["exit_code_by_key"][sorted(results["exit_code_by_key"])[0]] = None
        with open(meta, "w", encoding="utf-8") as handle:
            json.dump(results, handle)
        plain = self.check(folder, baseline=baseline)

        done = self.check(folder, "--html=" + self.page, baseline=baseline)

        self.assertEqual((2, "", plain.stderr), (done.returncode, done.stdout, done.stderr))
        self.assertIn("is not finished: 1 of 18 mutants are not checked", done.stderr)
        self.assertFalse(os.path.exists(self.page))

    def test_a_check_that_ends_with_2_leaves_the_page_of_an_earlier_call_as_it_is(self):
        self.write("page.html", "the page of an earlier call\n")

        done = self.check(self.path("no-such-report.xml"), "--html=" + self.page)

        self.assertEqual(2, done.returncode, done.stdout + done.stderr)
        self.assertEqual("the page of an earlier call\n", read(self.page))

    def test_the_option_alone_and_a_report_that_is_missing_write_no_page(self):
        done = self.check(self.path("no-such-report.xml"), "--html")

        self.assertEqual((2, ""), (done.returncode, done.stdout), done.stderr)
        self.assertTrue(done.stderr.startswith("cannot read the report "), done.stderr)
        self.assertEqual([], pages_below(self.directory.name))

    # the page never takes the place of a file of the run

    def assert_refused(self, done, named, before):
        """That a call ended with 2 and a message of its own that names a file, and changed no file."""
        self.assertEqual((2, ""), (done.returncode, done.stdout), done.stderr)
        self.assertIn("will not write the HTML page", done.stderr)
        self.assertIn(named, done.stderr)
        self.assertNotIn("usage:", done.stderr)
        self.assertEqual(1, done.stderr.count("\n"), done.stderr)
        self.assertEqual(before, files_below(self.directory.name))

    def test_a_page_that_is_the_baseline_file_or_the_report_is_refused(self):
        report = self.copy("test-class-deleted.xml", "mutations.xml")
        before = files_below(self.directory.name)
        for page, named in ((self.baseline, self.baseline), (report, report),
                            (self.path(".", "mutation-baseline.txt"), self.baseline),
                            (self.path("missing", "..", "mutations.xml"), report)):
            with self.subTest(page=page):
                self.assert_refused(self.check(report, "--html=" + page), named, before)

    def test_a_page_that_is_the_baseline_file_under_another_name_is_refused(self):
        """A second name of the file: what is written under it is written into the baseline file."""
        report = self.copy("test-class-deleted.xml", "mutations.xml")
        os.link(self.baseline, self.path("second-name.html"))
        before = files_below(self.directory.name)

        done = self.check(report, "--html=" + self.path("second-name.html"))

        self.assert_refused(done, self.baseline, before)

    @unittest.skipIf(os.name == "nt", "a link to a file needs a right of its own on Windows")
    def test_a_page_that_is_a_link_to_the_report_is_refused(self):
        report = self.copy("test-class-deleted.xml", "mutations.xml")
        os.symlink(report, self.path("link.html"))
        before = files_below(self.directory.name)

        done = self.check(report, "--html=" + self.path("link.html"))

        self.assert_refused(done, report, before)

    def test_a_page_with_the_name_of_the_call_without_a_file_is_refused_when_it_is_the_baseline_file(self):
        """The option alone names mutation-ratchet.html beside the report; a baseline file of that
        name at that place is not written over."""
        report = self.copy("test-class-deleted.xml", "mutations.xml")
        baseline = self.copy("all-detected.baseline.txt", "mutation-ratchet.html")
        before = files_below(self.directory.name)

        done = self.check(report, "--html", baseline=baseline)

        self.assert_refused(done, baseline, before)

    def test_a_page_inside_the_folder_of_mutmut_is_refused(self):
        baseline = self.copy(os.path.join("mutmut", "as-it-is.baseline.txt"), "mutation-baseline.txt")
        folder = self.mutants("test-weakened")
        before = files_below(self.directory.name)
        for page in (os.path.join(folder, "page.html"), os.path.join(folder, "shop", "page.html"),
                     os.path.join(folder, "no-such-folder", "page.html"),
                     self.path("project", ".", "mutants", "page.html"), folder):
            with self.subTest(page=page):
                done = self.check(folder, "--html=" + page, baseline=baseline)

                self.assert_refused(done, folder, before)

    def test_a_page_beside_the_folder_of_mutmut_is_written(self):
        baseline = self.copy(os.path.join("mutmut", "as-it-is.baseline.txt"), "mutation-baseline.txt")
        folder = self.mutants("test-weakened")
        page = self.path("project", "mutants.html")

        done = self.check(folder, "--html=" + page, baseline=baseline)

        self.assertEqual((1, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual([page], pages_below(self.directory.name))


class PageAsADocumentTest(InADirectory):
    """The page as a file: a document that stands alone, with every value encoded, the same bytes
    for the same call."""

    def pages(self):
        """The text of six pages: of a check with a difference, of one without, of a lenient one with
        every kind of change, of one on a folder of mutmut, and of compare with a difference and
        without."""
        older, newer = fixture("all-detected.baseline.txt"), fixture("new-tested-code.baseline.txt")
        of_mutmut = fixture(os.path.join("mutmut", "as-it-is.baseline.txt"))
        calls = [("check", fixture("test-class-deleted.xml"), older), ("check", fixture("all-detected.xml"), older),
                 ("check", self.three_kinds(), self.baseline, "lenient"),
                 ("check", folder_of_mutmut("function-renamed"), of_mutmut),
                 ("compare", older, newer), ("compare", older, older)]
        texts = []
        for args in calls:
            done = run_script(SCRIPT, *args, "--html=" + self.page)
            self.assertIn(done.returncode, (0, 1), done.stdout + done.stderr)
            texts.append(read(self.page))
            os.remove(self.page)
        return texts

    def test_the_page_is_a_whole_document_that_declares_utf_8(self):
        for text in self.pages():
            page = Page(text)
            with self.subTest(page=page.texts("h1")):
                self.assertTrue(text.startswith("<!DOCTYPE html>\n<html lang=\"en\">\n"), text[:80])
                self.assertTrue(text.endswith("</body>\n</html>\n"), text[-80:])
                self.assertIn(("meta", {"charset": "utf-8"}, ""), page.elements)
                self.assertEqual(page.texts("h1"), page.texts("title"))
                self.assertEqual(1, len(page.texts("h1")))

    def test_the_page_stands_alone(self):
        """Nothing in it loads anything or runs: it opens from an artifact or from a mail."""
        for text in self.pages():
            page = Page(text)
            with self.subTest(page=page.texts("h1")):
                self.assertEqual(set(), set(page.tags) - ELEMENTS)
                self.assertEqual(set(), set(page.tags) & LOADING)
                self.assertEqual(1, len(page.texts("style")))
                for rule in ("@import", "url(", "expression(", "javascript:"):
                    self.assertNotIn(rule, text.lower())
                self.assertEqual([], [(name, key) for name, key, _ in page.attributes()
                                      if key.startswith("on") or key in ("href", "src", "style")])

    def test_every_value_is_encoded(self):
        """A description of PIT is any text and a line of mutmut holds code of the project: none of it
        becomes an element of the page, and each line reads as it stands in the file."""
        name = "Tom & Jerry's baseline.txt"
        baseline = self.write(name, "")
        report = self.report(mutation(GENERIC, QUOTES), mutation(GENERIC, ELEMENT), mutation(TWICE, CLOSING))

        done = self.check(report, "--html=" + self.page, baseline=baseline)

        self.assertEqual(1, done.returncode, done.stdout + done.stderr)
        text = read(self.page)
        page = Page(text)
        self.assertEqual(set(), set(page.tags) - ELEMENTS)
        self.assertEqual([(GENERIC, [("new and detected", line(GENERIC, ELEMENT)),
                                     ("new and detected", line(GENERIC, QUOTES))]),
                          (TWICE, [("new and detected", line(TWICE, CLOSING))])], page.groups)
        self.assertEqual(2, page.tags.count("h2"))
        self.assertEqual(2, page.tags.count("table"))
        for value in (line(GENERIC, ELEMENT), line(GENERIC, QUOTES), line(TWICE, CLOSING), GENERIC, name, baseline):
            with self.subTest(value=value):
                self.assertIn(html.escape(value), text)
                self.assertNotIn(value, text)
        self.assertIn("&quot;no&quot; &amp; &lt;left&gt; &#x27;alone&#x27;", text)
        self.assertEqual("The baseline file %s against the report mutations.xml." % name, page.texts("p")[0])
        self.assertEqual(REWRITE % baseline, page.texts("p")[-1])

    @unittest.skipIf(os.name == "nt", "Windows takes no < and no > in the name of a file")
    def test_the_name_of_a_file_is_encoded_where_it_would_be_an_element(self):
        baseline = self.copy("all-detected.baseline.txt", "<i>baseline.txt")
        report = self.copy("test-class-deleted.xml", "<img src=x onerror=alert(1)>.xml")

        done = self.check(report, "--html=" + self.page, baseline=baseline)

        self.assertEqual(1, done.returncode, done.stdout + done.stderr)
        text = read(self.page)
        page = Page(text)
        self.assertEqual(set(), set(page.tags) - ELEMENTS)
        self.assertEqual([], [key for _, key, _ in page.attributes() if key.startswith("on")])
        self.assertEqual("The baseline file <i>baseline.txt against the report <img src=x onerror=alert(1)>.xml.",
                         page.texts("p")[0])
        self.assertNotIn("<i>", text)
        self.assertNotIn("<img", text)

    def test_the_lines_of_compare_are_encoded_too(self):
        older = self.file_of("older.txt", line(GENERIC, ELEMENT))
        newer = self.file_of("newer.txt", line(GENERIC, QUOTES), line(TWICE, CLOSING))

        done = self.compare(older, newer, "--html=" + self.page)

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        page = self.read_page()
        self.assertEqual(set(), set(page.tags) - ELEMENTS)
        self.assertEqual([(GENERIC, [("no longer in the file", line(GENERIC, ELEMENT)),
                                     ("new in the file", line(GENERIC, QUOTES))]),
                          (TWICE, [("new in the file", line(TWICE, CLOSING))])], page.groups)

    def test_the_same_call_writes_the_same_bytes(self):
        report = self.three_kinds()
        calls = (("check", report, self.baseline, "--html=" + self.page),
                 ("check", fixture("all-detected.xml"), fixture("all-detected.baseline.txt"), "--html=" + self.page),
                 ("compare", fixture("all-detected.baseline.txt"), fixture("new-tested-code.baseline.txt"),
                  "--html=" + self.page))
        for args in calls:
            with self.subTest(args=args):
                run_script(SCRIPT, *args)
                first = read_bytes(self.page)
                os.remove(self.page)

                run_script(SCRIPT, *args)

                self.assertEqual(first, read_bytes(self.page))
                self.assertTrue(first.startswith(b"<!DOCTYPE html>\n"), first[:80])

    def test_the_page_ends_its_lines_with_a_line_feed_on_every_platform(self):
        """Also where a file it reads ends them as Windows does."""
        older = self.file_of("older.txt", MATH_LINE, RETURN_LINE, newline="\r\n")
        self.assertIn(b"\r\n", read_bytes(older))
        newer = self.file_of("newer.txt", MATH_LINE)
        for args in (("check", fixture("test-class-deleted.xml"), self.baseline, "--html=" + self.page),
                     ("check", fixture("all-detected.xml"), self.baseline, "--html=" + self.page),
                     ("compare", older, newer, "--html=" + self.page)):
            with self.subTest(args=args):
                run_script(SCRIPT, *args)

                data = read_bytes(self.page)
                self.assertNotIn(b"\r", data)
                self.assertTrue(data.endswith(b"</html>\n"), data[-80:])
                self.assertGreater(data.count(b"\n"), 10)
                os.remove(self.page)

    def test_a_letter_outside_ascii_is_on_the_page_as_utf_8(self):
        lines = ["astral | h | x is \U0001d518", "m\u00f6dule | f | x is \u03bb", "\u5b57.module | g | a is b"]
        older = self.file_of("older.txt")
        newer = self.file_of("n\u00e4chste.txt", *lines)

        done = self.compare(older, newer, "--html=" + self.page)

        self.assertEqual(0, done.returncode, done.stderr)
        data = read_bytes(self.page)
        for each in lines + ["n\u00e4chste.txt"]:
            self.assertIn(each.encode("utf-8"), data)
        self.assertEqual([("astral", [("new in the file", lines[0])]), ("m\u00f6dule", [("new in the file", lines[1])]),
                          ("\u5b57.module", [("new in the file", lines[2])])], Page(data.decode("utf-8")).groups)


class CallsTest(InADirectory):
    """The calls with an option, and the ones that are wrong."""

    def test_a_wrong_call_with_an_option_exits_with_2_and_prints_the_usage(self):
        report, target, other = fixture("all-detected.xml"), self.path("written.txt"), self.path("other.html")
        older, newer = fixture("all-detected.baseline.txt"), fixture("new-tested-code.baseline.txt")
        page = "--html=" + self.page
        for args in (("check", report, self.baseline, "--html="),
                     ("check", report, self.baseline, "--html", "--html"),
                     ("check", report, self.baseline, "--html", page),
                     ("check", report, self.baseline, page, page),
                     ("check", report, self.baseline, page, "--html=" + other),
                     ("check", report, self.baseline, "--page=" + self.page),
                     ("check", report, self.baseline, "--htm"),
                     ("check", report, self.baseline, "--html-report=" + self.page),
                     ("check", report, self.baseline, "--"),
                     ("check", report, self.baseline, "--", page),
                     ("check", report, self.baseline, "--html", self.page),
                     ("check", report, self.baseline, "lenient", "strict", page),
                     ("check", report, page),
                     ("check", page),
                     ("update", report, target, "--html"),
                     ("update", report, target, page),
                     ("update", report, target, "lenient", page),
                     ("compare", older, newer),
                     ("compare", older, newer, "--html"),
                     ("compare", older, newer, "--html="),
                     ("compare", older, newer, page, page),
                     ("compare", older, newer, page, "--revision=HEAD"),
                     ("compare", older, newer, older, page),
                     ("compare", page),
                     ("compare",),
                     ("--html", "check", report, self.baseline),
                     (page, "check", report, self.baseline),
                     ("report", older, newer, page)):
            with self.subTest(args=args):
                done = run_script(SCRIPT, *args)

                self.assert_wrong_call(done)
                self.assertEqual([], pages_below(self.directory.name))
                self.assertFalse(os.path.exists(target))

    def test_compare_with_one_file_is_no_wrong_call(self):
        """The older state of one file comes from git (test_compare_with_git.py, which sets git up
        for its tests). This test does not: git as the machine has it, or none, cannot give the
        file of the directory of the test at a commit. Whatever the reason is there, the call says
        that it cannot read the file at the revision, and not the usage."""
        done = self.compare(self.baseline, "--html=" + self.page)

        self.assertEqual((2, ""), (done.returncode, done.stdout), done.stderr)
        self.assertTrue(done.stderr.startswith("cannot read the baseline file %s at the revision HEAD: "
                                               % self.baseline), done.stderr)
        self.assertNotIn("usage:", done.stderr)
        self.assertEqual(1, done.stderr.count("\n"), done.stderr)
        self.assertFalse(os.path.exists(self.page))

    def test_the_usage_names_the_page_behind_the_lines_it_had(self):
        done = run_script(SCRIPT)

        self.assert_wrong_call(done)
        lines = done.stderr.split("\n")
        self.assertEqual("       are reported as information, not as a failure", lines[5])
        self.assertTrue(lines[6].startswith(USAGE_OF_THE_PAGE[0]), lines[6])
        self.assertIn(USAGE_OF_THE_PAGE[1].rstrip("\n"), lines[7:])

    def test_a_file_whose_name_starts_with_one_hyphen_is_read_as_before(self):
        self.copy("all-detected.xml", "-mutations.xml")
        self.copy("all-detected.baseline.txt", "-baseline.txt")

        done = run_script(SCRIPT, "check", "-mutations.xml", "-baseline.txt", "--html=-page.html",
                          cwd=self.directory.name)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual("report: 15 of 15 mutants detected (100%)\n"
                         "-baseline.txt: 15 detected mutants\n"
                         "ratchet: the detected mutants of the report are the lines of -baseline.txt\n", done.stdout)
        self.assertEqual([self.path("-page.html")], pages_below(self.directory.name))

    def test_a_file_whose_name_starts_with_two_hyphens_is_given_with_a_path_in_front(self):
        self.copy("all-detected.xml", "--mutations.xml")
        self.copy("all-detected.baseline.txt", "--baseline.txt")

        as_options = run_script(SCRIPT, "check", "--mutations.xml", "--baseline.txt", cwd=self.directory.name)
        done = run_script(SCRIPT, "check", "./--mutations.xml", "./--baseline.txt", "--html=--page.html",
                          cwd=self.directory.name)

        self.assert_wrong_call(as_options)
        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertIn("--baseline.txt: 15 detected mutants\n", done.stdout)
        self.assertEqual([self.path("--page.html")], pages_below(self.directory.name))

    def test_update_takes_no_page_and_writes_as_before(self):
        target = self.path("written.txt")

        done = run_script(SCRIPT, "update", fixture("all-detected.xml"), target)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual(mutant_lines(fixture("all-detected.baseline.txt")), mutant_lines(target))
        self.assertEqual([], pages_below(self.directory.name))


class CompareTest(InADirectory):
    """The mode compare: the page of two baseline files."""

    def setUp(self):
        super().setUp()
        self.older = fixture("all-detected.baseline.txt")
        self.newer = fixture("new-tested-code.baseline.txt")

    def test_two_files_with_a_difference_give_the_counts_and_the_lines(self):
        done = self.compare(self.older, self.newer, "--html=" + self.page)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual("older: all-detected.baseline.txt: 15 detected mutants\n"
                         "newer: new-tested-code.baseline.txt: 18 detected mutants\n"
                         "compare: 0 no longer in the file, 3 new in the file\n"
                         "compare: wrote the page %s\n" % self.page, done.stdout)
        page = self.read_page()
        self.assertEqual(["Mutation ratchet: compare"], page.texts("h1"))
        self.assertEqual(["The older baseline file all-detected.baseline.txt (15 detected mutants) against the "
                          "newer baseline file new-tested-code.baseline.txt (18 detected mutants).",
                          "0 no longer in the file, 3 new in the file.",
                          LIMIT], page.texts("p"))
        self.assertEqual([(PRICE, [("new in the file", each) for each in NEW_LINES])], page.groups)

    def test_the_lines_the_newer_file_no_longer_holds_are_named_so(self):
        done = self.compare(self.newer, self.older, "--html=" + self.page)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertIn("compare: 3 no longer in the file, 0 new in the file\n", done.stdout)
        page = self.read_page()
        self.assertEqual("3 no longer in the file, 0 new in the file.", page.texts("p")[1])
        self.assertEqual([(PRICE, [("no longer in the file", each) for each in NEW_LINES])], page.groups)

    def test_both_kinds_stand_under_their_class_with_the_lines_sorted(self):
        older = self.file_of("older.txt", line(GAMMA, "kept"), line(BETA, "taken out"), line(ALPHA, "taken out"))
        newer = self.file_of("newer.txt", line(ALPHA, "put in"), line(GAMMA, "kept"), line(ALPHA, "a new one"))

        done = self.compare(older, newer, "--html=" + self.page)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertIn("compare: 2 no longer in the file, 2 new in the file\n", done.stdout)
        self.assertEqual([(ALPHA, [("new in the file", line(ALPHA, "a new one")),
                                   ("new in the file", line(ALPHA, "put in")),
                                   ("no longer in the file", line(ALPHA, "taken out"))]),
                          (BETA, [("no longer in the file", line(BETA, "taken out"))])], self.read_page().groups)

    def test_the_same_lines_in_another_order_and_with_other_comments_are_no_difference(self):
        lines = mutant_lines(self.older)
        newer = self.write("newer.txt", "# a note of the team\n\n" + "".join(
            "# a line of its own\n" + each + "\n\n" for each in reversed(lines)))

        done = self.compare(self.older, newer, "--html=" + self.page)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual("older: all-detected.baseline.txt: 15 detected mutants\n"
                         "newer: newer.txt: 15 detected mutants\n"
                         "compare: 0 no longer in the file, 0 new in the file\n"
                         "compare: wrote the page %s\n" % self.page, done.stdout)
        page = self.read_page()
        self.assertEqual(["The older baseline file all-detected.baseline.txt (15 detected mutants) against the "
                          "newer baseline file newer.txt (15 detected mutants).",
                          "No difference: the two files hold the same lines.",
                          LIMIT], page.texts("p"))
        self.assertEqual([], page.groups)
        self.assertEqual([], [tag for tag in page.tags if tag in ("h2", "table", "tr", "td")])

    def test_a_line_that_stands_twice_counts_twice(self):
        once = self.file_of("once.txt", TWICE_LINE)
        for older, newer, counts, change in (
                (fixture("duplicate.baseline.txt"), once, "1 no longer in the file, 0 new in the file",
                 "no longer in the file"),
                (once, fixture("duplicate.baseline.txt"), "0 no longer in the file, 1 new in the file",
                 "new in the file")):
            with self.subTest(change=change):
                done = self.compare(older, newer, "--html=" + self.page)

                self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
                self.assertIn("compare: " + counts + "\n", done.stdout)
                self.assertEqual([(TWICE, [(change, TWICE_LINE)])], self.read_page().groups)

    def test_a_line_one_file_holds_more_often_is_shown_once_for_each_time(self):
        older = self.file_of("older.txt", TWICE_LINE, TWICE_LINE, TWICE_LINE)
        newer = self.file_of("newer.txt", TWICE_LINE)

        done = self.compare(older, newer, "--html=" + self.page)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual([(TWICE, [("no longer in the file", TWICE_LINE)] * 2)], self.read_page().groups)

    def test_a_file_that_cannot_be_read_ends_the_call_with_2(self):
        missing = self.path("no-such-file.txt")
        not_utf_8 = self.path("not-utf-8.txt")
        with open(not_utf_8, "wb") as handle:
            handle.write(b"org.example.Twice | limit | \xff\n")
        for older, newer, named in ((missing, self.newer, missing), (self.older, missing, missing),
                                    (not_utf_8, self.newer, not_utf_8), (self.older, self.directory.name,
                                                                         self.directory.name)):
            with self.subTest(older=older, newer=newer):
                done = self.compare(older, newer, "--html=" + self.page)

                self.assertEqual((2, ""), (done.returncode, done.stdout), done.stderr)
                self.assertTrue(done.stderr.startswith("cannot read the baseline file %s: " % named), done.stderr)
                # the call of update is what makes the file of a check, and compare has no use for it
                self.assertNotIn("update", done.stderr)
                self.assertEqual(1, done.stderr.count("\n"), done.stderr)
                self.assertFalse(os.path.exists(self.page))

    def test_a_page_that_cannot_be_written_ends_the_call_with_2(self):
        page = self.path("missing", "page.html")

        done = self.compare(self.older, self.newer, "--html=" + page)

        self.assertEqual(2, done.returncode, done.stdout + done.stderr)
        self.assertTrue(done.stderr.startswith("cannot write the HTML page %s: " % page), done.stderr)
        self.assertEqual(1, done.stderr.count("\n"), done.stderr)
        self.assertNotIn("wrote the page", done.stdout)
        self.assertFalse(os.path.exists(self.path("missing")))

    def test_a_page_that_is_one_of_the_two_files_is_refused(self):
        older = self.copy("all-detected.baseline.txt", "older.txt")
        newer = self.copy("new-tested-code.baseline.txt", "newer.txt")
        before = files_below(self.directory.name)
        for page, named in ((older, older), (newer, newer), (self.path(".", "newer.txt"), newer)):
            with self.subTest(page=page):
                done = self.compare(older, newer, "--html=" + page)

                self.assertEqual((2, ""), (done.returncode, done.stdout), done.stderr)
                self.assertIn("will not write the HTML page", done.stderr)
                self.assertIn(named, done.stderr)
                self.assertNotIn("usage:", done.stderr)
                self.assertEqual(before, files_below(self.directory.name))

    def test_the_option_stands_at_any_place_behind_the_mode(self):
        for args in (("--html=" + self.page, self.older, self.newer), (self.older, "--html=" + self.page, self.newer)):
            with self.subTest(args=args):
                done = self.compare(*args)

                self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
                self.assertEqual(1, len(self.read_page().groups))
                os.remove(self.page)

    def test_compare_writes_no_job_summary(self):
        done = self.compare(self.older, self.newer, "--html=" + self.page, summary=self.summary)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertTrue(os.path.exists(self.page))
        self.assertFalse(os.path.exists(self.summary))

    def test_compare_takes_two_files_of_one_name(self):
        """As two checkouts have them: the log and the page say which is the older one."""
        older = self.copy("all-detected.baseline.txt", "before", "mutation-baseline.txt")
        newer = self.copy("new-tested-code.baseline.txt", "after", "mutation-baseline.txt")

        done = self.compare(older, newer, "--html=" + self.page)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertTrue(done.stdout.startswith("older: mutation-baseline.txt: 15 detected mutants\n"
                                               "newer: mutation-baseline.txt: 18 detected mutants\n"), done.stdout)
        self.assertEqual("The older baseline file mutation-baseline.txt (15 detected mutants) against the newer "
                         "baseline file mutation-baseline.txt (18 detected mutants).", self.read_page().texts("p")[0])


if __name__ == "__main__":
    unittest.main()
