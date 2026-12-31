"""Black-box tests of mutation-ratchet.py on the folder mutmut works in: check and update against a
baseline file.

mutmut writes no report. What a run leaves is its folder: for every source file a copy that holds
each function once as it is and once for each mutant, and beside it a result file (.meta) with the
exit code of the test run of each mutant. The tests of FoldersOfMutmutTest read such folders as
mutmut 3.10.0 wrote them (support.py says where they come from); the tests of MutmutTest build one
in the same layout.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from support import SCRIPTS, environment, fixture, run_script

SCRIPT = "mutation-ratchet.py"
REWRITE = "mutation-ratchet.py update <mutants folder> %s"
HEADER = [
    "# The detected mutants of the last accepted mutmut run, one per line:",
    "# module | function | the lines the mutant changes => what it makes of them",
    "# mutation-ratchet (https://github.com/astrapi69/mutation-ratchet) fails when the detected mutants of a run",
    "# are not these lines. Do not edit by hand. Rewrite with:",
    "# mutation-ratchet.py update <mutants folder> <this file>",
]
NO_TESTS = "report: %d of the mutants that are not detected have no test (mutmut: no tests)"
INTERRUPTED = ("report: %d of the mutants that are not detected were interrupted "
               "(mutmut: check was interrupted by user)")
# What the reader says of a result file that names a mutant its source file does not hold
FROM_AN_EMPTY_FOLDER = "; if mutmut went on in the folder of an earlier run, start it from an empty folder"
NOT_FINISHED = ("the report %s is not finished: %d of 3 mutants are not checked; run mutmut again, from an empty "
                "folder if it leaves them unchecked\n")
PASSED ="ratchet: the detected mutants of the report are the lines of mutation-baseline.txt"
INTENDED = "ratchet: if this is the intended state, rewrite the file and commit it: "

# The head of a file as mutmut 3.10.0 writes it; nothing of it is run here
HEAD = """import sys
from mutmut.mutation.trampoline import wrap_in_trampoline as _mutmut_mutated, MutantDict


from mutmut.mutation.trampoline import get_class_attribute as _mutmut_get_class_attribute
"""
LIMIT = """def NAME(number):
    if number < 10:
        return number
    return 10
"""
BOUNDARY = LIMIT.replace("number < 10", "number <= 10")
ELEVEN = LIMIT.replace("number < 10", "number < 11")
RETURN = LIMIT.replace("return 10", "return 11")
BOUNDARY_LINE = "tools.sample | limit | if number < 10: => if number <= 10:"
ELEVEN_LINE = "tools.sample | limit | if number < 10: => if number < 11:"
RETURN_LINE = "tools.sample | limit | return 10 => return 11"
# The line of a mutant that is its function unchanged
UNCHANGED_LINE = "tools.sample | limit | =>"
TWICE ="""def NAME(number):
    if number < 10:
        return 10
    if number > 99:
        return 10
    return number
"""
TWICE_FIRST = TWICE.replace("return 10", "return 11", 1)
TWICE_SECOND = "return 11".join(TWICE.rsplit("return 10", 1))
TWICE_LINE = "tools.twice | limit | return 10 => return 11"

# The lines of the sample project, as fixtures/mutmut/as-it-is.baseline.txt holds them
SHOP = "shop.price_calculator | "
DEFAULT_DISCOUNT_LINE = (SHOP + "PriceCalculator.__init__ | def __init__(self, discount=0.1): => "
                         "def __init__(self, discount=1.1):")
ROUNDED_LINES = [SHOP + "_rounded | return round(amount, 2) => return round(%s)" % arguments
                 for arguments in ("2", "None, 2", "amount, ", "amount, 3", "amount, None")]
CALL_OF_ROUNDED_LINE = SHOP + "PriceCalculator.total | return _rounded(amount) => return _rounded(None)"
CALL_OF_TO_CENTS_LINE = SHOP + "PriceCalculator.total | return _to_cents(amount) => return _to_cents(None)"
TO_CENTS_LINES = [line.replace("_rounded", "_to_cents") for line in ROUNDED_LINES]


def variants(mangled, functions):
    """What mutmut writes for one function: the original and one function for each mutant, each
    under its name."""
    names = ["orig"] + [str(number) for number in range(1, len(functions))]
    return "\n\n".join(text.replace("NAME", "%s__mutmut_%s" % (mangled, name))
                       for text, name in zip(functions, names)) + "\n\n"


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def read_bytes(path):
    with open(path, "rb") as handle:
        return handle.read()


def mutant_lines(path):
    return [line for line in read_bytes(path).decode("utf-8").split("\n") if line and not line.startswith("#")]


def folder_of_mutmut(name):
    return fixture(os.path.join("mutmut", name, "mutants"))


class InADirectory(unittest.TestCase):
    """A directory of its own for each test, with the place of a folder of mutmut and of a baseline
    file in it."""

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.folder = self.path("mutants")
        self.file = self.path("mutation-baseline.txt")
        self.written = self.path("written.txt")

    def path(self, *parts):
        return os.path.join(self.directory.name, *parts)

    def write_meta(self, source, codes, **more):
        with open(source + ".meta", "w", encoding="utf-8") as handle:
            json.dump({"exit_code_by_key": codes, "durations_by_key": {}, **more}, handle)

    def write_source(self, source, text):
        os.makedirs(os.path.dirname(source), exist_ok=True)
        with open(source, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)

    def report(self, files, folder=None):
        """A folder as mutmut leaves it. files: for each path of a source file a list of functions,
        each as (the name mutmut gives it, [the original, a function for each mutant], [the exit
        code of each mutant])."""
        folder = folder or self.folder
        for path, functions in files.items():
            source = os.path.join(folder, *path.split("/"))
            module = path[:-len(".py")].replace("/", ".")
            text, codes = HEAD, {}
            for mangled, texts, exit_codes in functions:
                text += variants(mangled, texts)
                for number, code in enumerate(exit_codes, 1):
                    codes["%s.%s__mutmut_%d" % (module, mangled, number)] = code
            self.write_source(source, text)
            self.write_meta(source, codes)
        return folder

    def sample(self, *codes):
        """The report of one function with three mutants; without codes the first two are killed
        and the third survives."""
        return self.report({"tools/sample.py": [("x_limit", [LIMIT, BOUNDARY, ELEVEN, RETURN], codes or (1, 1, 0))]})

    def twice(self, first, second):
        return self.report({"tools/twice.py": [("x_limit", [TWICE, TWICE_FIRST, TWICE_SECOND], (first, second))]})

    def baseline(self, *lines):
        with open(self.file, "wb") as handle:
            handle.write("".join(line + "\n" for line in lines).encode("utf-8"))
        return self.file

    def check(self, folder, file=None, *more, summary=None):
        return run_script(SCRIPT, "check", folder, file or self.file, *more, summary=summary)

    def update(self, folder, file=None, *more, summary=None):
        return run_script(SCRIPT, "update", folder, file or self.written, *more, summary=summary)

    def lines_of(self, files):
        """The lines update writes for a report."""
        done = self.update(self.report(files))
        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        return mutant_lines(self.written)

    def assert_unreadable(self, reason):
        """That check and update both end with 2, name the report and the reason and write nothing."""
        file = self.baseline(BOUNDARY_LINE)
        for command in (self.check, self.update):
            done = command(self.folder, file)
            self.assertEqual((2, ""), (done.returncode, done.stdout), done.stderr)
            self.assertEqual("cannot read the report %s: %s\n" % (self.folder, reason), done.stderr)
        self.assertEqual([BOUNDARY_LINE], mutant_lines(file))


class FoldersOfMutmutTest(InADirectory):
    """The folders mutmut 3.10.0 wrote for the sample project, against the file made by hand for
    the project as it is."""

    def setUp(self):
        super().setUp()
        shutil.copy(fixture(os.path.join("mutmut", "as-it-is.baseline.txt")), self.file)

    def test_check_passes_on_the_folder_of_the_project_as_it_is(self):
        done = self.check(folder_of_mutmut("as-it-is"))

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertEqual("report: 18 of 18 mutants detected (100%)\n"
                         "mutation-baseline.txt: 18 detected mutants\n" + PASSED + "\n", done.stdout)

    def test_update_writes_the_file_that_was_made_by_hand(self):
        done = self.update(folder_of_mutmut("as-it-is"))

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertEqual("report: 18 of 18 mutants detected (100%)\n"
                         "written.txt: written with 18 detected mutants\n", done.stdout)
        self.assertEqual(read(self.file), read(self.written))

    def test_a_folder_mutmut_wrote_on_windows_holds_the_same_lines(self):
        folder = folder_of_mutmut("as-it-is-on-windows")

        done = self.check(folder)

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertIn("report: 18 of 18 mutants detected (100%)\n", done.stdout)
        # the copies there end their lines as Windows does, on whatever platform the test runs
        self.assertIn(b"return age >= 18\r\n", read_bytes(os.path.join(folder, "shop", "age_check.py")))
        self.assertNotIn(b"\r", read_bytes(os.path.join(folder_of_mutmut("as-it-is"), "shop", "age_check.py")))

    def test_a_weakened_test_shows_as_a_mutant_that_is_no_longer_detected(self):
        """The one test that reached the default discount no longer says what the total is."""
        done = self.check(folder_of_mutmut("test-weakened"))

        self.assertEqual(1, done.returncode)
        self.assertEqual("report: 17 of 18 mutants detected (94%)\n"
                         "mutation-baseline.txt: 18 detected mutants\n"
                         "no longer detected: " + DEFAULT_DISCOUNT_LINE + "\n"
                         "ratchet: 1 no longer detected, 0 gone from the report, 0 new and detected\n"
                         + INTENDED + REWRITE % self.file + "\n", done.stdout)
        self.assertEqual(1, self.check(folder_of_mutmut("test-weakened"), self.file, "lenient").returncode)

    def test_a_deleted_test_file_does_not_show_in_the_folder_mutmut_went_on_in(self):
        """mutmut 3.10.0 keeps its copy of a test file that was deleted in the project, mutants/tests
        in its folder, and the tests in it go on killing their mutants: the folder says that nothing
        is lost. Only a run that starts from an empty folder shows the loss."""
        done = self.check(folder_of_mutmut("test-file-deleted"))

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertIn("report: 18 of 18 mutants detected (100%)\n", done.stdout)

    def test_a_run_from_an_empty_folder_shows_the_deleted_test_file(self):
        """Without the copy mutmut kept, the mutants the tests of that file killed have no test."""
        folder = folder_of_mutmut("test-file-deleted-from-an-empty-folder")

        done = self.check(folder)

        self.assertEqual(1, done.returncode)
        self.assertEqual("report: 16 of 18 mutants detected (89%)\n" + NO_TESTS % 2 + "\n"
                         "mutation-baseline.txt: 18 detected mutants\n"
                         "no longer detected: shop.age_check | is_adult | return age >= 18 => return age > 18\n"
                         "no longer detected: shop.age_check | is_adult | return age >= 18 => return age >= 19\n"
                         "ratchet: 2 no longer detected, 0 gone from the report, 0 new and detected\n"
                         + INTENDED + REWRITE % self.file + "\n", done.stdout)
        self.assertEqual(1, self.check(folder, self.file, "lenient").returncode)

    def test_new_tested_code_shows_as_new_and_detected_mutants(self):
        done = self.check(folder_of_mutmut("new-tested-code"))

        self.assertEqual(1, done.returncode)
        self.assertIn("report: 25 of 25 mutants detected (100%)\n", done.stdout)
        self.assertEqual(7, done.stdout.count("new and detected, not in the file: " + SHOP
                                               + "PriceCalculator.total_with_shipping | "))
        self.assertIn("ratchet: 0 no longer detected, 0 gone from the report, 7 new and detected\n", done.stdout)
        self.assertEqual(0, self.check(folder_of_mutmut("new-tested-code"), self.file, "lenient").returncode)

    def test_update_after_new_tested_code_writes_the_file_that_was_made_by_hand_for_it(self):
        done = self.update(folder_of_mutmut("new-tested-code"))

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertEqual(read(fixture(os.path.join("mutmut", "new-tested-code.baseline.txt"))), read(self.written))

    def test_a_renamed_function_has_no_test_for_mutmut_in_the_folder_it_went_on_in(self):
        """A helper was renamed and no test file changed. The lines that name it are gone, the call
        of it is new, and mutmut 3.10.0 looked for no test of the function under its new name."""
        done = self.check(folder_of_mutmut("function-renamed"))

        self.assertEqual(1, done.returncode)
        self.assertEqual(
            "report: 13 of 18 mutants detected (72%)\n" + NO_TESTS % 5 + "\n"
            "mutation-baseline.txt: 18 detected mutants\n"
            + "".join("gone from the report: " + line + "\n" for line in [CALL_OF_ROUNDED_LINE] + ROUNDED_LINES)
            + "new and detected, not in the file: " + CALL_OF_TO_CENTS_LINE + "\n"
            "ratchet: 0 no longer detected, 6 gone from the report, 1 new and detected\n"
            + INTENDED + REWRITE % self.file + "\n", done.stdout)

    def test_a_lenient_check_passes_such_a_run_and_still_says_how_many_mutants_have_no_test(self):
        done = self.check(folder_of_mutmut("function-renamed"), self.file, "lenient")

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertIn(NO_TESTS % 5 + "\n", done.stdout)

    def test_update_after_such_a_run_leaves_the_renamed_function_out_and_says_how_many_mutants_have_no_test(self):
        done = self.update(folder_of_mutmut("function-renamed"))

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertEqual("report: 13 of 18 mutants detected (72%)\n" + NO_TESTS % 5 + "\n"
                         "written.txt: written with 13 detected mutants\n", done.stdout)
        self.assertEqual([], [line for line in mutant_lines(self.written) if "| _to_cents |" in line])
        self.assertIn(CALL_OF_TO_CENTS_LINE, mutant_lines(self.written))

    def test_a_run_from_an_empty_folder_finds_the_tests_of_the_renamed_function(self):
        done = self.check(folder_of_mutmut("function-renamed-from-an-empty-folder"))

        self.assertEqual(1, done.returncode)
        self.assertIn("report: 18 of 18 mutants detected (100%)\n", done.stdout)
        self.assertNotIn("no test", done.stdout)
        for line in [CALL_OF_TO_CENTS_LINE] + TO_CENTS_LINES:
            self.assertIn("new and detected, not in the file: " + line + "\n", done.stdout)
        self.assertIn("ratchet: 0 no longer detected, 6 gone from the report, 6 new and detected\n", done.stdout)

    def test_a_new_line_in_front_of_the_others_leaves_the_lines_of_the_mutants_behind_it(self):
        """mutmut 3.10.0 numbers the mutants of a function in the order of its code: with a line in
        front of the others, the nine mutants of total are the numbers 3 to 11. Their lines are the
        lines of the file, and only the two mutants of the new line are new."""
        folder = folder_of_mutmut("new-line-in-front")
        with open(os.path.join(folder, "shop", "price_calculator.py.meta"), encoding="utf-8") as handle:
            self.assertIn("shop.price_calculator.x\u01c1PriceCalculator\u01c1total__mutmut_11",
                          json.load(handle)["exit_code_by_key"])

        done = self.check(folder)

        self.assertEqual(1, done.returncode)
        new = "new and detected, not in the file: " + SHOP + "PriceCalculator.total | quantity = abs(quantity) => "
        self.assertEqual("report: 20 of 20 mutants detected (100%)\n"
                         "mutation-baseline.txt: 18 detected mutants\n"
                         + new + "quantity = None\n"
                         + new + "quantity = abs(None)\n"
                         "ratchet: 0 no longer detected, 0 gone from the report, 2 new and detected\n"
                         + INTENDED + REWRITE % self.file + "\n", done.stdout)
        self.assertEqual(0, self.check(folder, self.file, "lenient").returncode)

    def test_a_comment_at_the_end_of_a_changed_line_is_no_part_of_the_line(self):
        """Only a comment was added, at the end of a line that two mutants change. No code changed,
        so the lines are those of the file."""
        folder = folder_of_mutmut("comment-added")
        self.assertIn(b"        if quantity > 10:  # from ten pieces on\n",
                      read_bytes(os.path.join(folder, "shop", "price_calculator.py")))

        done = self.check(folder)

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertEqual("report: 18 of 18 mutants detected (100%)\n"
                         "mutation-baseline.txt: 18 detected mutants\n" + PASSED + "\n", done.stdout)

    def test_a_deleted_source_file_stays_in_the_folder_mutmut_went_on_in(self):
        """mutmut 3.10.0 takes nothing out of its folder: a source file and its tests were deleted in
        the project, and its copy and its result file are still there. mutmut itself counted 16
        mutants in that run; the folder says 18, all detected. Only a run that starts from an empty
        folder is free of what an earlier run left."""
        folder = folder_of_mutmut("source-file-deleted")
        self.assertTrue(os.path.exists(os.path.join(folder, "shop", "age_check.py.meta")))

        done = self.check(folder)

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertIn("report: 18 of 18 mutants detected (100%)\n", done.stdout)

    def test_a_source_file_that_is_no_longer_mutated_leaves_a_result_file_without_its_functions(self):
        """The file was taken out of the mutation (do_not_mutate) after a run. mutmut 3.10.0 then
        writes the plain source file over its copy and leaves the result file of the earlier run
        beside it. The reader says which mutant it misses and what frees the folder of it."""
        folder = folder_of_mutmut("file-excluded-later")
        source = os.path.join(folder, "shop", "age_check.py")
        self.assertNotIn(b"mutmut", read_bytes(source))
        before = read_bytes(self.file)

        for command in (self.check, self.update):
            with self.subTest(command=command.__name__):
                done = command(folder, self.file)

                self.assertEqual((2, ""), (done.returncode, done.stdout))
                self.assertEqual("cannot read the report %s: %s holds no function for the mutant "
                                 "shop.age_check.x_is_adult__mutmut_1%s\n" % (folder, source, FROM_AN_EMPTY_FOLDER),
                                 done.stderr)
        self.assertEqual(before, read_bytes(self.file))

    def test_update_writes_the_file_that_was_made_by_hand_for_the_shapes_of_code_the_sample_lacks(self):
        """A function in the __init__.py of the package, a function with more than nine mutants, the
        same line twice in one function with only one of the two detected, two mutants of one
        function that are the same code, a call over several lines with a comment in it, two classes
        with a method of the same name, a static method and a class method."""
        done = self.update(folder_of_mutmut("more-shapes"))

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual("report: 71 of 75 mutants detected (95%)\n"
                         "written.txt: written with 71 detected mutants\n", done.stdout)
        self.assertEqual(read(fixture(os.path.join("mutmut", "more-shapes.baseline.txt"))), read(self.written))

    def test_a_mutant_mutmut_wrote_without_a_change_is_a_mutant_of_the_report_that_is_not_detected(self):
        """mutmut 3.10.0 adds one to a number, and a float as large as 6.02214076e+23 is the same
        number after that: the second mutant of molecules is the function as it is, and it survived.
        The copy holds the line three times, in the function, in its original and in that mutant."""
        folder = folder_of_mutmut("more-shapes")
        self.assertEqual(3, read_bytes(os.path.join(folder, "shop", "parcel.py"))
                         .count(b"    return moles * 6.02214076e+23\n"))
        shutil.copy(fixture(os.path.join("mutmut", "more-shapes.baseline.txt")), self.file)

        done = self.check(folder)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual("report: 71 of 75 mutants detected (95%)\n"
                         "mutation-baseline.txt: 71 detected mutants\n" + PASSED + "\n", done.stdout)
        self.assertNotIn("shop.parcel | molecules | =>", mutant_lines(self.file))

    def test_a_function_whose_name_python_reads_in_another_form_is_found_in_the_folder_of_mutmut(self):
        """The function is named with the letter U+00B5, which Python reads as U+03BC (the form NFKC
        of a name). mutmut 3.10.0 keeps the name as the source file writes it and finds no test for
        the function; the reader finds the function."""
        folder = folder_of_mutmut("name-in-another-form")
        with open(os.path.join(folder, "shop", "units.py.meta"), encoding="utf-8") as handle:
            self.assertEqual({"shop.units.x_\u00b5g__mutmut_1": 33, "shop.units.x_\u00b5g__mutmut_2": 33},
                             json.load(handle)["exit_code_by_key"])

        done = self.check(folder)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual("report: 18 of 20 mutants detected (90%)\n" + NO_TESTS % 2 + "\n"
                         "mutation-baseline.txt: 18 detected mutants\n" + PASSED + "\n", done.stdout)

    def test_a_mutant_that_interrupts_its_test_run_is_not_detected_and_counted_in_a_line_of_its_own(self):
        """A mutant of this folder makes its test raise KeyboardInterrupt. mutmut 3.10.0 gave it the
        exit code 2 (check was interrupted by user), and a second run in the same folder left the 2
        where it was. The run is finished all the same: the other mutants are compared."""
        folder = folder_of_mutmut("mutant-interrupts")
        with open(os.path.join(folder, "shop", "console.py.meta"), encoding="utf-8") as handle:
            self.assertEqual([2, 0, 0], list(json.load(handle)["exit_code_by_key"].values()))

        done = self.check(folder)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual("report: 18 of 21 mutants detected (86%)\n" + INTERRUPTED % 1 + "\n"
                         "mutation-baseline.txt: 18 detected mutants\n" + PASSED + "\n", done.stdout)


class MutmutTest(InADirectory):

    # check: the accepted state

    def test_check_passes_when_the_detected_mutants_are_the_lines_of_the_file(self):
        done = self.check(self.sample(), self.baseline(ELEVEN_LINE, BOUNDARY_LINE))

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual(["report: 2 of 3 mutants detected (67%)", "mutation-baseline.txt: 2 detected mutants",
                          PASSED], done.stdout.splitlines())

    def test_check_ignores_comment_lines_empty_lines_and_blanks_around_a_line_of_the_file(self):
        with open(self.file, "wb") as handle:
            handle.write(("# a comment\n\n  " + BOUNDARY_LINE + "  \n   \n#" + RETURN_LINE + "\n"
                          + ELEVEN_LINE + "\r\n").encode("utf-8"))

        done = self.check(self.sample())

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertIn("mutation-baseline.txt: 2 detected mutants", done.stdout.splitlines())

    def test_check_does_not_mind_the_number_mutmut_gives_a_mutant(self):
        """mutmut numbers the mutants of a function as it meets them, so one more mutant in front
        renumbers the rest. The lines hold what a mutant changes and not its number."""
        file = self.baseline(BOUNDARY_LINE, ELEVEN_LINE)
        self.assertEqual(0, self.check(self.sample(), file).returncode)
        not_ten = LIMIT.replace("number < 10", "number > 10")
        renumbered = self.report({"tools/sample.py": [
            ("x_limit", [LIMIT, not_ten, BOUNDARY, ELEVEN, RETURN], (0, 1, 1, 0))]}, self.path("later"))

        done = self.check(renumbered, file)

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertEqual("report: 2 of 4 mutants detected (50%)", done.stdout.splitlines()[0])

    def test_check_does_not_mind_where_in_its_function_a_changed_line_stands_or_how_far_it_is_indented(self):
        moved = """def NAME(number):
    name = "limit"
    for _ in (1,):
        if number < 10:
            return number
    return 10
"""
        folder = self.report({"tools/sample.py": [
            ("x_limit", [moved, moved.replace("number < 10", "number <= 10"), moved.replace("number < 10", "number < 11")],
             (1, 1))]})

        done = self.check(folder, self.baseline(BOUNDARY_LINE, ELEVEN_LINE))

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)

    def test_check_reads_a_folder_whose_files_end_their_lines_as_windows_does(self):
        folder = self.sample()
        source = os.path.join(folder, "tools", "sample.py")
        with open(source, "wb") as handle:
            handle.write((HEAD + variants("x_limit", [LIMIT, BOUNDARY, ELEVEN, RETURN])).replace("\n", "\r\n")
                         .encode("utf-8"))

        done = self.check(folder, self.baseline(BOUNDARY_LINE, ELEVEN_LINE))

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)

    def test_check_reads_a_folder_whose_files_end_their_lines_with_a_carriage_return_alone(self):
        """Python knows three ends of a line, and the carriage return alone is one of them."""
        folder = self.sample()
        with open(os.path.join(folder, "tools", "sample.py"), "wb") as handle:
            handle.write((HEAD + variants("x_limit", [LIMIT, BOUNDARY, ELEVEN, RETURN])).replace("\n", "\r")
                         .encode("utf-8"))

        done = self.check(folder, self.baseline(BOUNDARY_LINE, ELEVEN_LINE))

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)

    def test_check_reads_a_source_file_that_starts_with_a_byte_order_mark(self):
        folder = self.sample()
        commented = LIMIT.replace("return 10", "return 10  # at most")
        with open(os.path.join(folder, "tools", "sample.py"), "wb") as handle:
            handle.write(b"\xef\xbb\xbf" + (HEAD + variants("x_limit", [commented, BOUNDARY, ELEVEN, RETURN]))
                         .encode("utf-8"))

        done = self.check(folder, self.baseline(BOUNDARY_LINE, ELEVEN_LINE))

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)

    # check: what differs

    def test_check_names_a_mutant_that_is_no_longer_detected_and_exits_with_1(self):
        file = self.baseline(BOUNDARY_LINE, ELEVEN_LINE)

        done = self.check(self.sample(1, 0, 0), file)

        self.assertEqual((1, ""), (done.returncode, done.stderr))
        self.assertEqual([
            "report: 1 of 3 mutants detected (33%)",
            "mutation-baseline.txt: 2 detected mutants",
            "no longer detected: " + ELEVEN_LINE,
            "ratchet: 1 no longer detected, 0 gone from the report, 0 new and detected",
            INTENDED + REWRITE % file,
        ], done.stdout.splitlines())

    def test_check_fails_on_a_new_detected_mutant_that_the_file_does_not_hold_yet(self):
        done = self.check(self.sample(1, 1, 1), self.baseline(BOUNDARY_LINE, ELEVEN_LINE))

        self.assertEqual(1, done.returncode)
        self.assertEqual(["new and detected, not in the file: " + RETURN_LINE,
                          "ratchet: 0 no longer detected, 0 gone from the report, 1 new and detected"],
                         done.stdout.splitlines()[2:4])

    def test_check_tells_a_mutant_that_left_the_report_from_one_that_is_no_longer_detected(self):
        gone = "tools.sample | limit | return number => return None"

        done = self.check(self.sample(0, 1, 0), self.baseline(BOUNDARY_LINE, ELEVEN_LINE, gone))

        self.assertEqual(1, done.returncode)
        self.assertEqual(["no longer detected: " + BOUNDARY_LINE, "gone from the report: " + gone,
                          "ratchet: 1 no longer detected, 1 gone from the report, 0 new and detected"],
                         done.stdout.splitlines()[2:5])

    def test_check_prints_what_is_lost_before_what_is_gone_and_that_before_what_is_new_each_sorted(self):
        file = self.baseline(ELEVEN_LINE, BOUNDARY_LINE, "tools.sample | limit | b => c",
                             "tools.sample | limit | a => b")
        more = self.report({
            "tools/sample.py": [("x_limit", [LIMIT, BOUNDARY, ELEVEN, RETURN], (0, 0, 1))],
            "tools/first.py": [("x_limit", [LIMIT, RETURN], (1,))]})

        done = self.check(more, file)

        self.assertEqual(1, done.returncode)
        self.assertEqual([
            "no longer detected: " + ELEVEN_LINE,
            "no longer detected: " + BOUNDARY_LINE,
            "gone from the report: tools.sample | limit | a => b",
            "gone from the report: tools.sample | limit | b => c",
            "new and detected, not in the file: tools.first | limit | return 10 => return 11",
            "new and detected, not in the file: " + RETURN_LINE,
            "ratchet: 2 no longer detected, 2 gone from the report, 2 new and detected",
            INTENDED + REWRITE % file,
        ], done.stdout.splitlines()[2:])

    def test_check_says_nothing_of_lambdas_about_code_that_holds_the_name_of_one(self):
        """The line on renumbered lambdas is for the names javac gives. A line of mutmut holds code,
        where such a name can only be a text."""
        named = 'def NAME():\n    return "lambda$run$0"\n'
        folder = self.report({"tools/sample.py": [("x_name", [named, named.replace("run$0", "run$1")], (1,))]})
        file = self.baseline('tools.sample | name | return "lambda$run$0" => return "lambda$run$2"')

        done = self.check(folder, file)

        self.assertEqual(1, done.returncode)
        self.assertIn("ratchet: 0 no longer detected, 1 gone from the report, 1 new and detected\n", done.stdout)
        self.assertNotIn("lambda's number", done.stdout)

    def test_check_never_writes_the_file(self):
        file = self.baseline("# kept as it is", RETURN_LINE)
        before = read_bytes(file)

        self.assertEqual(1, self.check(self.sample(), file).returncode)
        self.assertEqual(1, self.check(self.sample(), file, "lenient").returncode)

        self.assertEqual(before, read_bytes(file))
        self.assertEqual(["mutants", "mutation-baseline.txt"], sorted(os.listdir(self.directory.name)))

    # check: lenient

    def test_lenient_check_succeeds_when_mutants_are_only_gone_from_the_report(self):
        gone = "tools.sample | limit | return number => return None"
        file = self.baseline(BOUNDARY_LINE, ELEVEN_LINE, gone)

        done = self.check(self.sample(), file, "lenient")

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertEqual([
            "gone from the report: " + gone,
            "ratchet: lenient: 0 no longer detected, 1 gone from the report, 0 new and detected; "
            "only no longer detected fails the check",
            INTENDED + REWRITE % file,
        ], done.stdout.splitlines()[2:])
        self.assertEqual(1, self.check(self.sample(), file).returncode)
        self.assertEqual(1, self.check(self.sample(), file, "strict").returncode)

    def test_lenient_check_succeeds_when_mutants_are_only_new_and_detected(self):
        done = self.check(self.sample(), self.baseline(BOUNDARY_LINE), "lenient")

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertIn("new and detected, not in the file: " + ELEVEN_LINE, done.stdout.splitlines())

    def test_lenient_check_fails_on_a_mutant_that_is_no_longer_detected(self):
        done = self.check(self.sample(0, 1, 1), self.baseline(BOUNDARY_LINE, ELEVEN_LINE), "lenient")

        self.assertEqual(1, done.returncode)
        self.assertEqual([
            "no longer detected: " + BOUNDARY_LINE,
            "new and detected, not in the file: " + RETURN_LINE,
            "ratchet: lenient: 1 no longer detected, 0 gone from the report, 1 new and detected; "
            "only no longer detected fails the check",
        ], done.stdout.splitlines()[2:5])

    # check: a mutant that occurs twice

    def test_the_same_change_at_two_places_of_a_function_is_one_line_twice(self):
        self.assertNotEqual(TWICE_FIRST, TWICE_SECOND)

        done = self.check(self.twice(1, 1), self.baseline(TWICE_LINE, TWICE_LINE))

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertEqual(["report: 2 of 2 mutants detected (100%)", "mutation-baseline.txt: 2 detected mutants"],
                         done.stdout.splitlines()[:2])

    def test_check_counts_a_mutant_that_occurs_twice_twice(self):
        done = self.check(self.twice(1, 0), self.baseline(TWICE_LINE, TWICE_LINE))

        self.assertEqual(1, done.returncode)
        self.assertEqual(["no longer detected: " + TWICE_LINE,
                          "ratchet: 1 no longer detected, 0 gone from the report, 0 new and detected"],
                         done.stdout.splitlines()[2:4])

    def test_a_line_that_stands_once_in_the_file_and_is_detected_twice_is_new_once(self):
        done = self.check(self.twice(1, 1), self.baseline(TWICE_LINE))

        self.assertEqual(1, done.returncode)
        self.assertEqual(["new and detected, not in the file: " + TWICE_LINE,
                          "ratchet: 0 no longer detected, 0 gone from the report, 1 new and detected"],
                         done.stdout.splitlines()[2:4])

    def test_a_line_of_the_file_that_is_detected_is_held_though_a_second_mutant_with_it_is_not(self):
        done = self.check(self.twice(1, 0), self.baseline(TWICE_LINE))

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertEqual(["report: 1 of 2 mutants detected (50%)", "mutation-baseline.txt: 1 detected mutants",
                          PASSED], done.stdout.splitlines())

    def test_a_line_that_stands_three_times_in_the_file_is_lost_once_and_gone_once(self):
        """Two mutants with this line are in the report and one of them is detected: of the three
        lines of the file one is held, one is no longer detected, and for the third the report has
        no mutant at all."""
        done = self.check(self.twice(0, 1), self.baseline(TWICE_LINE, TWICE_LINE, TWICE_LINE))

        self.assertEqual(1, done.returncode)
        self.assertEqual(["no longer detected: " + TWICE_LINE, "gone from the report: " + TWICE_LINE,
                          "ratchet: 1 no longer detected, 1 gone from the report, 0 new and detected"],
                         done.stdout.splitlines()[2:5])

    def test_a_loss_is_hidden_when_the_other_mutant_with_the_same_line_is_newly_detected_in_the_same_run(self):
        """The limit of a line that holds no place: two mutants that change the same line of one
        function in the same way are counted, not told apart. When one of them is no longer detected
        and the other one is detected for the first time in the same run, the count is what it was,
        and check passes. A place in the line would show that swap, and would make new mutants of
        both whenever a third such line is put in front of them."""
        self.assertEqual(0, self.update(self.twice(1, 0)).returncode)
        self.assertEqual([TWICE_LINE], mutant_lines(self.written))

        done = self.check(self.twice(0, 1), self.written)

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertEqual("report: 1 of 2 mutants detected (50%)", done.stdout.splitlines()[0])

    # the line of a mutant

    def test_the_line_of_a_mutant_is_its_module_its_function_and_the_lines_it_changes(self):
        self.assertEqual("tools.sample | limit | if number < 10: => if number <= 10:", BOUNDARY_LINE)
        self.assertEqual(
            [ELEVEN_LINE, BOUNDARY_LINE, RETURN_LINE],
            self.lines_of({"tools/sample.py": [("x_limit", [LIMIT, BOUNDARY, ELEVEN, RETURN], (1, 1, 1))]}))

    def test_the_module_of_a_mutant_is_the_one_mutmut_names_whatever_the_depth_of_its_file(self):
        self.assertEqual(["package.inner.deep | limit | return 10 => return 11"],
                         self.lines_of({"package/inner/deep.py": [("x_limit", [LIMIT, RETURN], (1,))]}))

    def test_a_function_whose_name_starts_with_an_underscore_keeps_it(self):
        self.assertEqual(["tools.sample | _limit | return 10 => return 11"],
                         self.lines_of({"tools/sample.py": [("x__limit", [LIMIT, RETURN], (1,))]}))

    def test_a_method_is_named_with_its_class(self):
        method = """    def NAME(self, number):
        return number + 1
"""
        source = os.path.join(self.folder, "tools", "sample.py")
        self.write_source(source, HEAD + "class Counter:\n"
                          + variants("x\u01c1Counter\u01c1step", [method, method.replace("+ 1", "- 1")]))
        self.write_meta(source, {"tools.sample.x\u01c1Counter\u01c1step__mutmut_1": 1})

        self.assertEqual(0, self.update(self.folder).returncode)

        self.assertEqual(["tools.sample | Counter.step | return number + 1 => return number - 1"],
                         mutant_lines(self.written))

    def test_a_change_in_the_head_of_a_function_is_seen_and_shown_under_the_name_of_the_function(self):
        head = """def NAME(number, most=10):
    return min(number, most)
"""
        self.assertEqual(
            ["tools.sample | limit | def limit(number, most=10): => def limit(number, most=11):"],
            self.lines_of({"tools/sample.py": [("x_limit", [head, head.replace("most=10", "most=11")], (1,))]}))

    def test_a_function_that_calls_itself_keeps_its_own_name_in_its_body(self):
        again = """def NAME(number):
    return x_limit__mutmut_orig(number - 1) if number > 10 else number
"""
        self.assertEqual(
            ["tools.sample | limit | return x_limit__mutmut_orig(number - 1) if number > 10 else number => "
             "return x_limit__mutmut_orig(number + 1) if number > 10 else number"],
            self.lines_of({"tools/sample.py": [("x_limit", [again, again.replace("- 1", "+ 1")], (1,))]}))

    def test_a_change_over_several_lines_is_one_line_from_the_first_to_the_last_line_that_differs(self):
        call = """def NAME(one, two, three, four):
    kept = 1
    return total(one,
                 two,
                 three,   four)
"""
        changed = call.replace("total(one,", "total(None,").replace("three,   four)", "three,   None)")
        self.assertEqual(
            ["tools.sample | limit | return total(one, two, three, four) => return total(None, two, three, None)"],
            self.lines_of({"tools/sample.py": [("x_limit", [call, changed], (1,))]}))

    def test_a_mutant_that_adds_or_takes_away_lines_is_shown_with_the_lines_that_are_left(self):
        longer = LIMIT.replace("        return number\n", "        number += 1\n        return number\n")
        self.assertEqual(
            ["tools.sample | limit | => number += 1", "tools.sample | other | number += 1 =>"],
            self.lines_of({"tools/sample.py": [("x_limit", [LIMIT, longer], (1,)), ("x_other", [longer, LIMIT], (1,))]}))

    def test_a_mutant_that_adds_or_takes_away_the_last_line_is_shown_with_that_line(self):
        """Also when that line is the line before it once more: the lines behind a change are
        counted up to the lines before it and not into them."""
        again, other = LIMIT + "    return 10\n", LIMIT + "    return 12\n"
        self.assertEqual(
            ["tools.sample | limit | => return 10", "tools.sample | limit | => return 12",
             "tools.sample | other | return 10 =>"],
            self.lines_of({"tools/sample.py": [("x_limit", [LIMIT, again, other], (1, 1)),
                                               ("x_other", [again, LIMIT], (1,))]}))

    def test_a_change_with_bars_and_letters_beyond_ascii_is_written_and_read_as_it_is(self):
        bars = """def NAME(first, second):
    return first | second, "Stra\u00dfe | \u00dcber"
"""
        folder = self.report({"tools/sample.py": [("x_join", [bars, bars.replace("\u00dcber", "\u00fcber")], (1,))]})
        line = ("tools.sample | join | return first | second, \"Stra\u00dfe | \u00dcber\" => "
                "return first | second, \"Stra\u00dfe | \u00fcber\"")

        self.assertEqual(0, self.update(folder).returncode)

        self.assertTrue(read_bytes(self.written).endswith(("# tools.sample\n" + line + "\n").encode("utf-8")))
        self.assertEqual(0, self.check(folder, self.written).returncode)

    def test_a_letter_the_console_cannot_show_does_not_stop_check(self):
        """Standard output takes the encoding of the platform, which on Windows is a code page that
        lacks most letters. A line of mutmut holds code, with whatever letters its texts have: check
        prints such a letter as its number and goes on."""
        arrow = 'def NAME():\n    return "a \u2192 b"\n'
        folder = self.report({"tools/sample.py": [("x_arrow", [arrow, arrow.replace("b", "c")], (1,))]})

        done = self.check(folder, self.baseline(BOUNDARY_LINE))

        self.assertEqual((1, ""), (done.returncode, done.stderr), done.stdout)
        self.assertIn("ratchet: 0 no longer detected, 1 gone from the report, 1 new and detected\n", done.stdout)
        shown = [line for line in done.stdout.splitlines() if line.startswith("new and detected")]
        self.assertIn(shown, (['new and detected, not in the file: tools.sample | arrow | return "a \u2192 b" => '
                               'return "a \u2192 c"'],
                              ['new and detected, not in the file: tools.sample | arrow | return "a \\u2192 b" => '
                               'return "a \\u2192 c"']))

    def test_the_lines_of_a_function_are_counted_as_python_counts_them(self):
        """A form feed inside a text is no end of a line for Python, though str.splitlines takes it
        for one."""
        page = """def NAME(number):
    text = "one\x0ctwo"
    return number + 1
"""
        self.assertEqual(
            ["tools.sample | first | return number + 1 => return number - 1",
             "tools.sample | second | return 10 => return 11"],
            self.lines_of({"tools/sample.py": [("x_first", [page, page.replace("+ 1", "- 1")], (1,)),
                                               ("x_second", [LIMIT, RETURN], (1,))]}))

    def test_an_async_function_has_mutants_too(self):
        wait = """async def NAME(number):
    return await later(number + 1)
"""
        self.assertEqual(
            ["tools.sample | wait | return await later(number + 1) => return await later(number - 1)"],
            self.lines_of({"tools/sample.py": [("x_wait", [wait, wait.replace("+ 1", "- 1")], (1,))]}))

    def test_a_comment_is_no_part_of_the_line_of_a_mutant(self):
        """A comment is no code. One that is added or edited at the end of a line would otherwise
        make new mutants of all that change the line."""
        commented = LIMIT.replace("number < 10:", "number < 10:  # below the limit")
        self.assertEqual(
            [BOUNDARY_LINE],
            self.lines_of({"tools/sample.py": [
                ("x_limit", [commented, commented.replace("number < 10", "number <= 10")], (1,))]}))

    def test_a_comment_between_the_lines_of_a_change_is_no_part_of_it_either(self):
        call = """def NAME(one, two):
    return total(one,
                 # the second one
                 two)
"""
        changed = call.replace("total(one,", "total(None,").replace(" two)\n", " None)\n")
        self.assertEqual(
            ["tools.sample | limit | return total(one, two) => return total(None, None)"],
            self.lines_of({"tools/sample.py": [("x_limit", [call, changed], (1,))]}))

    def test_a_hash_inside_a_text_is_no_comment(self):
        text = 'def NAME():\n    return "a # b"  # the hash in the text stays\n'
        self.assertEqual(
            ['tools.sample | limit | return "a # b" => return "a # c"'],
            self.lines_of({"tools/sample.py": [("x_limit", [text, text.replace('# b"', '# c"')], (1,))]}))

    def test_a_comment_behind_letters_beyond_ascii_is_cut_where_it_starts(self):
        text = 'def NAME():\n    return "Stra\u00dfe \U0001d11e b"  # \u00fcber die Stra\u00dfe\n'
        self.assertEqual(
            ['tools.sample | limit | return "Stra\u00dfe \U0001d11e b" => return "Stra\u00dfe \U0001d11e c"'],
            self.lines_of({"tools/sample.py": [("x_limit", [text, text.replace('b"', 'c"')], (1,))]}))

    def test_white_space_inside_a_text_is_one_blank_in_the_line(self):
        """The line is written with one blank wherever blanks stand, so that it is read as it was
        written. What a text holds between its words is not kept."""
        text = 'def NAME():\n    return "a    b"\n'
        self.assertEqual(
            ['tools.sample | limit | return "a b" => return "a c"'],
            self.lines_of({"tools/sample.py": [("x_limit", [text, text.replace('b"', 'c"')], (1,))]}))

    def test_the_name_of_a_function_is_found_in_whichever_line_of_its_head_holds_it(self):
        broken = "def \\\n        NAME(number):\n    return number + 1\n"
        self.assertEqual(
            ["tools.sample | limit | return number + 1 => return number - 1"],
            self.lines_of({"tools/sample.py": [("x_limit", [broken, broken.replace("+ 1", "- 1")], (1,))]}))

    def test_a_function_whose_own_name_holds_the_mark_of_a_mutant_keeps_its_name(self):
        self.assertEqual(
            ["tools.sample | limit__mutmut_1 | return 10 => return 11"],
            self.lines_of({"tools/sample.py": [("x_limit__mutmut_1", [LIMIT, RETURN], (1,))]}))

    def test_a_function_whose_name_python_reads_in_another_form_is_found(self):
        """Python reads a name in the form NFKC: the letter U+00B5 of a keyboard is U+03BC there.
        mutmut 3.10.0 keeps the name as the source file writes it, and so does the line."""
        micro = "def NAME(grams):\n    return grams * 1000\n"
        self.assertEqual(
            ["tools.sample | \u00b5g | return grams * 1000 => return grams / 1000"],
            self.lines_of({"tools/sample.py": [("x_\u00b5g", [micro, micro.replace("*", "/")], (1,))]}))

    def test_a_mutant_that_is_its_function_unchanged_is_a_mutant_without_a_change(self):
        """mutmut 3.10.0 writes such mutants: it adds one to a number, and a float from about 1e16 on
        is the same number after that. No test can kill it, and it is a mutant of the report like
        the others."""
        folder = self.report({"tools/sample.py": [("x_limit", [LIMIT, BOUNDARY, LIMIT], (1, 0))]})

        done = self.update(folder)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual("report: 1 of 2 mutants detected (50%)\n"
                         "written.txt: written with 1 detected mutants\n", done.stdout)
        self.assertEqual([BOUNDARY_LINE], mutant_lines(self.written))
        self.assertEqual(0, self.check(folder, self.written).returncode)

    def test_such_a_mutant_whose_test_run_fails_is_written_and_read_as_a_line_without_a_change(self):
        """Its test run can still fail, by the time limit for example."""
        folder = self.report({"tools/sample.py": [("x_limit", [LIMIT, BOUNDARY, LIMIT], (1, 36))]})

        self.assertEqual(0, self.update(folder).returncode)

        self.assertEqual([UNCHANGED_LINE, BOUNDARY_LINE], mutant_lines(self.written))
        self.assertEqual(0, self.check(folder, self.written).returncode)
        later = self.report({"tools/sample.py": [("x_limit", [LIMIT, BOUNDARY, LIMIT], (1, 0))]}, self.path("later"))
        done = self.check(later, self.written)
        self.assertEqual(1, done.returncode)
        self.assertIn("no longer detected: " + UNCHANGED_LINE, done.stdout.splitlines())

    # which mutants are detected

    def test_every_exit_code_mutmut_knows_is_read_as_mutmut_reads_it(self):
        """The script holds its own copy of the table of mutmut 3.10.0, so that it runs without
        mutmut. The fixture is that table as the run of the fixtures printed it: a killed mutant, a
        timeout, a failed type check and a crash are detected, a run that did not check a mutant is
        not finished, and everything else is not detected. That holds for a mutant whose check was
        interrupted too: mutmut does not check it again in the same folder, so it is a result."""
        with open(fixture(os.path.join("mutmut", "status-by-exit-code.json")), encoding="utf-8") as handle:
            table = json.load(handle)
        detected = {"killed", "timeout", "caught by type check", "segfault"}
        not_detected = {"survived", "no tests", "skipped", "suspicious", "check was interrupted by user"}
        not_checked = {"not checked"}
        self.assertEqual(detected | not_detected | not_checked, set(table["by_exit_code"].values()))
        self.assertEqual("suspicious", table["any_other_code"])
        self.assertEqual(17, len(table["by_exit_code"]))
        file = self.baseline(BOUNDARY_LINE, ELEVEN_LINE)
        for code, status in sorted(table["by_exit_code"].items()):
            with self.subTest(code=code, status=status):
                done = self.check(self.sample(None if code == "none" else int(code), 1, 0), file)

                if status in not_checked:
                    self.assertEqual((2, ""), (done.returncode, done.stdout))
                    self.assertIn("is not finished: 1 of 3 mutants are not checked", done.stderr)
                elif status in detected:
                    self.assertEqual(0, done.returncode, done.stdout + done.stderr)
                    self.assertEqual("report: 2 of 3 mutants detected (67%)", done.stdout.splitlines()[0])
                else:
                    self.assertEqual(1, done.returncode)
                    self.assertEqual("report: 1 of 3 mutants detected (33%)", done.stdout.splitlines()[0])
                    self.assertIn("no longer detected: " + BOUNDARY_LINE, done.stdout.splitlines())
                self.assertEqual(status == "no tests", "have no test" in done.stdout)
                self.assertEqual(status == "check was interrupted by user", "were interrupted" in done.stdout)

    def test_an_exit_code_mutmut_does_not_know_is_not_detected(self):
        for exit_code in (4, 99, -1, 137):
            with self.subTest(exit_code=exit_code):
                done = self.check(self.sample(exit_code, 1, 0), self.baseline(BOUNDARY_LINE, ELEVEN_LINE))

                self.assertEqual(1, done.returncode)
                self.assertIn("no longer detected: " + BOUNDARY_LINE, done.stdout.splitlines())

    def test_a_run_that_did_not_check_every_mutant_exits_with_2_and_writes_nothing(self):
        """A mutant without an exit code is one mutmut has not checked yet. The next run checks it,
        unless its result file is one an earlier run left behind: mutmut no longer looks at that."""
        file = self.baseline(BOUNDARY_LINE)
        before = read_bytes(file)
        for codes, unchecked in (((1, None, 0), 1), ((2, 1, None), 1), ((None, None, None), 3)):
            folder = self.sample(*codes)
            for command in (self.check, self.update):
                with self.subTest(codes=codes, command=command.__name__):
                    done = command(folder, file)

                    self.assertEqual((2, ""), (done.returncode, done.stdout))
                    self.assertEqual(NOT_FINISHED % (folder, unchecked), done.stderr)
                    self.assertEqual(before, read_bytes(file))

    def test_the_mutants_whose_check_was_interrupted_are_counted_in_a_line_of_their_own(self):
        """mutmut 3.10.0 gives the exit code 2 to a mutant whose tests raise KeyboardInterrupt, and it
        does not check a mutant again that has a result. Such a mutant is not detected, and update
        would leave it out without a word."""
        for command in (self.check, self.update):
            with self.subTest(command=command.__name__):
                file = self.baseline(BOUNDARY_LINE)

                done = command(self.sample(1, 2, 2), file)

                self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
                self.assertEqual(["report: 1 of 3 mutants detected (33%)", INTERRUPTED % 2],
                                 done.stdout.splitlines()[:2])
                self.assertEqual([BOUNDARY_LINE], mutant_lines(file))
        both = self.check(self.sample(33, 2, 1), self.baseline(RETURN_LINE))
        self.assertEqual(["report: 1 of 3 mutants detected (33%)", NO_TESTS % 1, INTERRUPTED % 1],
                         both.stdout.splitlines()[:3])

    def test_the_mutants_that_have_no_test_for_mutmut_are_counted_in_a_line_of_their_own(self):
        """mutmut 3.10.0 gives "no tests" to a function that was renamed or added while no test file
        changed, until a run starts from an empty folder. Such a mutant is not detected, and update
        would leave it out without a word."""
        for command in (self.check, self.update):
            with self.subTest(command=command.__name__):
                file = self.baseline(BOUNDARY_LINE)

                done = command(self.sample(1, 33, 5), file)

                self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
                self.assertEqual(["report: 1 of 3 mutants detected (33%)", NO_TESTS % 2], done.stdout.splitlines()[:2])
                self.assertEqual([BOUNDARY_LINE], mutant_lines(file))
                self.assertEqual(NO_TESTS % 1, command(self.sample(33, 1, 1), file).stdout.splitlines()[1])

    def test_a_report_without_such_mutants_has_no_such_line(self):
        for codes in ((1, 1, 1), (1, 0, 0), (0, 34, 35), (36, 4, 99)):
            with self.subTest(codes=codes):
                done = self.update(self.sample(*codes))

                self.assertNotIn("no test", done.stdout)
                self.assertNotIn("interrupted", done.stdout)

    # the count

    def test_the_first_line_counts_the_mutants_of_the_report_and_rounds_the_share(self):
        for codes, counted in (((1, 1, 1), "report: 3 of 3 mutants detected (100%)"),
                               ((0, 0, 0), "report: 0 of 3 mutants detected (0%)"),
                               ((1, 0, 0), "report: 1 of 3 mutants detected (33%)"),
                               ((1, 1, 0), "report: 2 of 3 mutants detected (67%)")):
            with self.subTest(codes=codes):
                self.assertEqual(counted, self.update(self.sample(*codes)).stdout.splitlines()[0])

    def test_the_report_is_every_result_file_below_the_folder(self):
        folder = self.report({
            "tools/sample.py": [("x_limit", [LIMIT, BOUNDARY], (1,)), ("x_other", [LIMIT, RETURN], (0,))],
            "tools/inner/deep.py": [("x_limit", [LIMIT, RETURN], (1,))],
            "top.py": [("x_limit", [LIMIT, ELEVEN], (1,))],
            "tools/empty.py": []})
        self.write_source(os.path.join(folder, "mutmut-stats.json"), "{}")
        self.write_source(os.path.join(folder, "tools", "notes.meta.txt"), "no result file")
        # mutmut names a result file after a source file, and it mutates only files that end with .py
        self.write_source(os.path.join(folder, "tools", "picture.png.meta"), "no result file of mutmut")

        done = self.update(folder)

        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.assertEqual(["report: 3 of 4 mutants detected (75%)", "written.txt: written with 3 detected mutants"],
                         done.stdout.splitlines())

    # update

    def test_update_writes_one_sorted_line_per_detected_mutant_under_the_name_of_its_module(self):
        folder = self.report({
            "tools/sample.py": [("x_limit", [LIMIT, RETURN, ELEVEN, BOUNDARY], (1, 1, 1)),
                                ("x_first", [LIMIT, RETURN], (1,))],
            "tools/before.py": [("x_limit", [LIMIT, RETURN], (1,))]})

        done = self.update(folder, self.file)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual(["report: 5 of 5 mutants detected (100%)",
                          "mutation-baseline.txt: written with 5 detected mutants"], done.stdout.splitlines())
        self.assertEqual("\n".join(HEADER + [
            "# tools.before",
            "tools.before | limit | return 10 => return 11",
            "# tools.sample",
            "tools.sample | first | return 10 => return 11",
            ELEVEN_LINE,
            BOUNDARY_LINE,
            RETURN_LINE,
        ]) + "\n", read_bytes(self.file).decode("utf-8"))

    def test_update_leaves_out_the_mutants_that_are_not_detected(self):
        self.assertEqual(0, self.update(self.sample(0, 1, 0)).returncode)

        self.assertEqual([ELEVEN_LINE], mutant_lines(self.written))

    def test_update_writes_a_mutant_that_is_detected_twice_as_two_lines(self):
        self.assertEqual(0, self.update(self.twice(1, 1)).returncode)

        self.assertEqual([TWICE_LINE, TWICE_LINE], mutant_lines(self.written))

    def test_update_twice_writes_the_same_bytes_and_check_passes_after_it(self):
        folder = self.sample()
        self.assertEqual(0, self.update(folder).returncode)
        first = read_bytes(self.written)

        self.assertEqual(0, self.update(folder).returncode)

        self.assertEqual(first, read_bytes(self.written))
        self.assertEqual(0, self.check(folder, self.written).returncode)

    def test_update_writes_over_a_file_that_is_there_and_ends_every_line_with_a_line_feed(self):
        file = self.baseline("an old line", "another")

        self.assertEqual(0, self.update(self.sample(), file).returncode)

        written = read_bytes(file)
        self.assertNotIn(b"old line", written)
        self.assertNotIn(b"\r", written)
        self.assertTrue(written.endswith(("# tools.sample\n" + ELEVEN_LINE + "\n" + BOUNDARY_LINE + "\n").encode("utf-8")))
        self.assertEqual(len(HEADER) + 3, written.count(b"\n"))

    def test_the_written_file_names_the_check_what_a_line_holds_and_the_call_that_rewrites_it(self):
        self.assertEqual(0, self.update(self.sample()).returncode)

        self.assertEqual(HEADER + ["# tools.sample"],
                         [line for line in read_bytes(self.written).decode("utf-8").split("\n") if line.startswith("#")])

    def test_update_that_cannot_write_the_file_exits_with_2(self):
        file = self.path("missing", "written.txt")

        done = self.update(self.sample(), file)

        self.assertEqual(2, done.returncode)
        self.assertEqual("report: 2 of 3 mutants detected (67%)\n", done.stdout)
        self.assertTrue(done.stderr.startswith("cannot write the baseline file %s: " % file), done.stderr)

    # what cannot be read

    def test_check_without_the_file_exits_with_2_and_says_how_to_make_it(self):
        done = self.check(self.sample())

        self.assertEqual(2, done.returncode)
        self.assertEqual("report: 2 of 3 mutants detected (67%)\n", done.stdout)
        self.assertTrue(done.stderr.startswith("cannot read the baseline file %s: " % self.file), done.stderr)
        self.assertTrue(done.stderr.endswith("\nmake it with: " + REWRITE % self.file + "\n"), done.stderr)
        self.assertFalse(os.path.exists(self.file))

    def test_a_baseline_file_that_is_not_utf_8_exits_with_2(self):
        with open(self.file, "wb") as handle:
            handle.write(b"tools.sample | limit | \xff\xfe => x\n")

        done = self.check(self.sample())

        self.assertEqual(2, done.returncode)
        self.assertTrue(done.stderr.startswith("cannot read the baseline file %s: " % self.file), done.stderr)
        self.assertIn("utf-8", done.stderr)

    def test_a_folder_without_a_result_file_exits_with_2(self):
        os.makedirs(self.folder)
        self.write_source(os.path.join(self.folder, "tools", "sample.py"), HEAD)

        self.assert_unreadable("the folder holds no result file of mutmut (<source file>.meta)")

    def test_a_folder_whose_result_files_hold_no_mutant_exits_with_2(self):
        folder = self.report({"tools/sample.py": []})
        file = self.baseline(BOUNDARY_LINE)
        for command in (self.check, self.update):
            with self.subTest(command=command.__name__):
                done = command(folder, file)

                self.assertEqual((2, ""), (done.returncode, done.stdout))
                self.assertEqual("the report %s holds no mutants: nothing to compare\n" % folder, done.stderr)
        self.assertEqual([BOUNDARY_LINE], mutant_lines(file))

    def test_a_result_file_that_is_no_json_exits_with_2(self):
        meta = os.path.join(self.sample(), "tools", "sample.py.meta")
        self.write_source(meta, "{not json")

        done = self.check(self.folder, self.baseline(BOUNDARY_LINE))

        self.assertEqual((2, ""), (done.returncode, done.stdout))
        self.assertTrue(done.stderr.startswith("cannot read the report %s: %s: " % (self.folder, meta)), done.stderr)

    def test_a_result_file_without_exit_codes_exits_with_2(self):
        meta = os.path.join(self.sample(), "tools", "sample.py.meta")
        for content in ('{"durations_by_key": {}}', '{"exit_code_by_key": [1, 1]}', "[]", '"text"'):
            with self.subTest(content=content):
                self.write_source(meta, content)

                self.assert_unreadable("%s holds no exit codes (exit_code_by_key)" % meta)

    def test_an_exit_code_that_is_neither_a_whole_number_nor_missing_exits_with_2(self):
        for exit_code, shown in (("1", "'1'"), (1.0, "1.0"), (True, "True"), (False, "False"), ([1], "[1]")):
            with self.subTest(exit_code=exit_code):
                meta = os.path.join(self.sample(1, exit_code, 0), "tools", "sample.py.meta")

                self.assert_unreadable("%s holds %s as the exit code of tools.sample.x_limit__mutmut_2" % (meta, shown))

    def test_a_mutant_under_a_name_that_has_not_the_parts_of_one_exits_with_2(self):
        source = os.path.join(self.sample(), "tools", "sample.py")
        for key in ("tools.sample.limit__mutmut_1", "x_limit__mutmut_1", "tools.sample.x_limit__mutmut_",
                    "tools.sample.x_limit", "tools.sample.x_limit__mutmut_orig", "tools.sample.x_limit__mutmut_1 ",
                    "tools.sample.x_limit__mutmut_1a", ".x_limit__mutmut_1", "tools.sample.x___mutmut_1"):
            with self.subTest(key=key):
                self.write_meta(source, {key: 1})

                self.assert_unreadable("%s.meta names the mutant %r, which is no name of the form "
                                       "<module>.x_<function>__mutmut_<number>" % (source, key))

    def test_a_result_file_without_its_source_file_exits_with_2(self):
        folder = self.sample()
        source = os.path.join(folder, "tools", "sample.py")
        os.replace(source, os.path.join(folder, "tools", "moved.py"))

        done = self.check(folder, self.baseline(BOUNDARY_LINE))

        self.assertEqual((2, ""), (done.returncode, done.stdout))
        self.assertTrue(done.stderr.startswith("cannot read the report %s: " % folder), done.stderr)
        self.assertIn("sample.py", done.stderr)

    def test_a_source_file_that_is_no_python_in_utf_8_exits_with_2(self):
        for content in (b"def broken(:\n", b"text = '\xff\xfe'\n"):
            with self.subTest(content=content):
                folder = self.sample()
                source = os.path.join(folder, "tools", "sample.py")
                with open(source, "wb") as handle:
                    handle.write(content)
                file = self.baseline(BOUNDARY_LINE)

                done = self.update(folder, file)

                self.assertEqual((2, ""), (done.returncode, done.stdout))
                self.assertTrue(done.stderr.startswith("cannot read the report %s: %s: " % (folder, source)), done.stderr)
                self.assertEqual([BOUNDARY_LINE], mutant_lines(file))

    def test_a_mutant_without_its_function_in_the_source_file_exits_with_2(self):
        for functions, key in (([("x_limit", [LIMIT, BOUNDARY], ())], "tools.sample.x_limit__mutmut_2"),
                               ([("x_limit", [LIMIT, BOUNDARY], ())], "tools.sample.x_other__mutmut_1"),
                               ([], "tools.sample.x_limit__mutmut_1")):
            with self.subTest(key=key, functions=len(functions)):
                source = os.path.join(self.report({"tools/sample.py": functions}), "tools", "sample.py")
                self.write_meta(source, {key: 1})

                self.assert_unreadable("%s holds no function for the mutant %s%s"
                                       % (source, key, FROM_AN_EMPTY_FOLDER))

    def test_a_mutant_without_the_original_of_its_function_exits_with_2(self):
        source = os.path.join(self.folder, "tools", "sample.py")
        self.write_source(source, HEAD + BOUNDARY.replace("NAME", "x_limit__mutmut_1"))
        self.write_meta(source, {"tools.sample.x_limit__mutmut_1": 1})

        self.assert_unreadable("%s holds no function for the mutant tools.sample.x_limit__mutmut_1%s"
                               % (source, FROM_AN_EMPTY_FOLDER))

    def test_a_name_that_is_no_function_is_not_taken_for_one(self):
        source = os.path.join(self.folder, "tools", "sample.py")
        self.write_source(source, HEAD + LIMIT.replace("NAME", "x_limit__mutmut_orig") + "\nx_limit__mutmut_1 = 1\n\n"
                          "class x_limit__mutmut_2:\n    pass\n")
        for number in (1, 2):
            with self.subTest(number=number):
                self.write_meta(source, {"tools.sample.x_limit__mutmut_%d" % number: 1})

                self.assert_unreadable("%s holds no function for the mutant tools.sample.x_limit__mutmut_%d%s"
                                       % (source, number, FROM_AN_EMPTY_FOLDER))

    def test_a_result_file_nested_deeper_than_python_follows_exits_with_2(self):
        meta = os.path.join(self.sample(), "tools", "sample.py.meta")
        self.write_source(meta, "[" * 100000)

        done = self.check(self.folder, self.baseline(BOUNDARY_LINE))

        self.assertEqual((2, ""), (done.returncode, done.stdout))
        self.assertTrue(done.stderr.startswith("cannot read the report %s: %s: " % (self.folder, meta)), done.stderr)

    def test_what_python_warns_of_in_the_code_of_the_project_is_not_said(self):
        """Python warns of a backslash in a text that it does not know, and it would do so for every
        copy of the function. The reader reads the report and leaves the code to the project."""
        text = 'def NAME():\n    return "a\\d"\n'
        folder = self.report({"tools/sample.py": [("x_digits", [text, text.replace('"a', '"b')], (1,))]})

        done = self.update(folder)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual(['tools.sample | digits | return "a\\d" => return "b\\d"'], mutant_lines(self.written))

    @unittest.skipIf(os.name == "nt" or os.geteuid() == 0, "needs a folder its user cannot read")
    def test_a_folder_below_it_that_cannot_be_read_exits_with_2(self):
        """Its mutants would otherwise be missing from the report without a word, and a lenient
        check would pass."""
        folder = self.report({"tools/sample.py": [("x_limit", [LIMIT, BOUNDARY, ELEVEN, RETURN], (1, 1, 0))],
                              "locked/sample.py": [("x_limit", [LIMIT, RETURN], (1,))]})
        locked = os.path.join(folder, "locked")
        os.chmod(locked, 0)
        self.addCleanup(os.chmod, locked, 0o700)
        file = self.baseline(BOUNDARY_LINE, ELEVEN_LINE)

        for done in (self.check(folder, file), self.check(folder, file, "lenient"), self.update(folder, file)):
            self.assertEqual((2, ""), (done.returncode, done.stdout))
            self.assertTrue(done.stderr.startswith("cannot read the report %s: " % folder), done.stderr)
            self.assertIn("locked", done.stderr)
        self.assertEqual([BOUNDARY_LINE, ELEVEN_LINE], mutant_lines(file))

    def test_update_keeps_the_file_when_a_line_cannot_be_written_as_utf_8(self):
        """A result file can name a module with a letter that no text in UTF-8 holds, as a file name
        that is not UTF-8 leaves one. The accepted state stays as it is."""
        source = os.path.join(self.sample(), "tools", "sample.py")
        self.write_meta(source, {"tools.\udce9.x_limit__mutmut_1": 1})
        file = self.baseline("# kept as it is", RETURN_LINE)
        before = read_bytes(file)

        done = self.update(self.folder, file)

        self.assertEqual(2, done.returncode, done.stdout + done.stderr)
        self.assertEqual("report: 1 of 1 mutants detected (100%)\n", done.stdout)
        self.assertTrue(done.stderr.startswith("cannot write the baseline file %s: " % file), done.stderr)
        self.assertEqual(before, read_bytes(file))

    # the call

    def test_a_wrong_call_names_both_kinds_of_report(self):
        done = run_script(SCRIPT, "check", self.sample())

        self.assertEqual((2, ""), (done.returncode, done.stdout))
        self.assertIn("usage: mutation-ratchet.py check|update <mutations.xml> <baseline file>\n", done.stderr)
        self.assertIn("       mutation-ratchet.py check|update <mutants folder> <baseline file>\n", done.stderr)

    def test_update_takes_the_word_for_the_strictness_and_does_the_same(self):
        self.assertEqual(0, self.update(self.sample(), self.written, "lenient").returncode)

        self.assertEqual([ELEVEN_LINE, BOUNDARY_LINE], mutant_lines(self.written))

    @unittest.skipIf(os.name == "nt", "the shell that starts the script without a standard output is that of POSIX")
    def test_check_without_a_standard_output_still_compares(self):
        """A process can be started with its standard output closed. Python then has none, and what
        check prints goes nowhere; its exit code is still that of the comparison."""
        folder = self.sample()

        def check(*lines):
            return subprocess.run(["sh", "-c", 'exec "$@" >&-', "sh", sys.executable, "-I",
                                   os.path.join(SCRIPTS, SCRIPT), "check", folder, self.baseline(*lines)],
                                  stderr=subprocess.PIPE, text=True, env=environment())

        same, other = check(BOUNDARY_LINE, ELEVEN_LINE), check(BOUNDARY_LINE)

        self.assertEqual((0, ""), (same.returncode, same.stderr))
        self.assertEqual((1, ""), (other.returncode, other.stderr))

    def test_what_the_caller_chose_for_letters_the_console_cannot_show_is_kept(self):
        """Python prints such a letter as its number only where nothing else was asked for: here the
        caller wants a question mark in its place (PYTHONIOENCODING), and gets it."""
        arrow = 'def NAME():\n    return "a \u2192 b"\n'
        folder = self.report({"tools/sample.py": [("x_arrow", [arrow, arrow.replace("b", "c")], (1,))]})
        file = self.baseline(BOUNDARY_LINE)

        done = subprocess.run([sys.executable, os.path.join(SCRIPTS, SCRIPT), "check", folder, file],
                              capture_output=True, text=True, env={**environment(), "PYTHONIOENCODING": "ascii:replace"})

        self.assertEqual((1, ""), (done.returncode, done.stderr), done.stdout)
        self.assertIn('new and detected, not in the file: tools.sample | arrow | return "a ? b" => return "a ? c"',
                      done.stdout.splitlines())

    def test_an_error_the_script_does_not_expect_exits_with_2_and_not_with_the_code_of_a_difference(self):
        """Whatever fails in a way the script has no word for must not look like a difference to the
        step that reads the exit code. Here the module that reads the result files fails in a way of
        its own: a stand-in for it stands in front of the one Python brings."""
        stand_in = self.path("stand-in")
        self.write_source(os.path.join(stand_in, "json.py"), "def loads(data):\n    raise RuntimeError('not expected')\n")

        done = subprocess.run([sys.executable, os.path.join(SCRIPTS, SCRIPT), "check", self.sample(),
                               self.baseline(BOUNDARY_LINE, ELEVEN_LINE)],
                              capture_output=True, text=True, env={**environment(), "PYTHONPATH": stand_in})

        self.assertEqual((2, ""), (done.returncode, done.stdout), done.stderr)
        self.assertIn("RuntimeError: not expected\n", done.stderr)
        self.assertTrue(done.stderr.endswith("mutation-ratchet.py: stopped by an error it does not expect, shown above\n"),
                        done.stderr)


class MutmutJobSummaryTest(InADirectory):
    """What a check and an update of a folder of mutmut append to the job summary (#75): the table
    has the columns of a line of mutmut, and the sentence on mutants without a test stands there
    too."""

    def setUp(self):
        super().setUp()
        self.summary = self.path("step-summary.md")

    def summary_text(self):
        with open(self.summary, encoding="utf-8", newline="") as handle:
            return handle.read()

    def test_a_failed_check_writes_a_table_with_the_columns_of_a_line_of_mutmut(self):
        file = self.baseline(BOUNDARY_LINE, ELEVEN_LINE)

        done = self.check(self.sample(1, 0, 1), file, summary=self.summary)

        self.assertEqual(1, done.returncode)
        self.assertEqual(
            "### Mutation ratchet: check, strict\n\n"
            "2 of 3 mutants detected (67%). 1 no longer detected, 0 gone from the report, 1 new and detected.\n\n"
            "| Change | Module | Function | Mutant |\n"
            "| --- | --- | --- | --- |\n"
            "| no longer detected | `tools.sample` | `limit` | `if number < 10: => if number < 11:` |\n"
            "| new and detected | `tools.sample` | `limit` | `return 10 => return 11` |\n"
            "\nIf this is the intended state, rewrite the file and commit it: `" + REWRITE % file + "`.\n\n",
            self.summary_text())

    def test_a_bar_in_the_code_of_a_mutant_stays_in_its_cell(self):
        bars = "def NAME(first, second):\n    return first | second\n"
        folder = self.report({"tools/sample.py": [("x_join", [bars, bars.replace("|", "&")], (1,))]})

        self.assertEqual(1, self.check(folder, self.baseline(BOUNDARY_LINE), summary=self.summary).returncode)

        self.assertIn("| new and detected | `tools.sample` | `join` | "
                      "`return first \\| second => return first & second` |\n", self.summary_text())
        self.assertIn("| gone from the report | `tools.sample` | `limit` | `if number < 10: => if number <= 10:` |\n",
                      self.summary_text())

    def test_the_sentence_on_mutants_without_a_test_stands_in_the_summary_of_a_check(self):
        self.assertEqual(1, self.check(self.sample(1, 33, 5), self.baseline(BOUNDARY_LINE, ELEVEN_LINE),
                                       summary=self.summary).returncode)

        self.assertTrue(self.summary_text().startswith(
            "### Mutation ratchet: check, strict\n\n"
            "1 of 3 mutants detected (33%). 1 no longer detected, 0 gone from the report, 0 new and detected.\n\n"
            "2 of the mutants that are not detected have no test (mutmut: no tests).\n\n"
            "| Change | Module | Function | Mutant |\n"), self.summary_text())

    def test_it_stands_in_the_summary_of_a_check_without_a_difference_and_of_an_update(self):
        self.assertEqual(0, self.check(self.sample(1, 33, 5), self.baseline(BOUNDARY_LINE),
                                       summary=self.summary).returncode)
        self.assertEqual(0, self.update(self.sample(1, 33, 5), summary=self.summary).returncode)

        self.assertEqual(
            "### Mutation ratchet: check, strict\n\n"
            "1 of 3 mutants detected (33%). No difference: the detected mutants of the report are the lines of "
            "`mutation-baseline.txt`.\n\n"
            "2 of the mutants that are not detected have no test (mutmut: no tests).\n\n"
            "### Mutation ratchet: update\n\n"
            "1 of 3 mutants detected (33%). `written.txt` written with 1 detected mutants.\n\n"
            "2 of the mutants that are not detected have no test (mutmut: no tests).\n\n",
            self.summary_text())

    def test_a_report_whose_mutants_all_have_a_test_has_no_such_sentence(self):
        self.assertEqual(0, self.update(self.sample(), summary=self.summary).returncode)

        self.assertEqual("### Mutation ratchet: update\n\n"
                         "2 of 3 mutants detected (67%). `written.txt` written with 2 detected mutants.\n\n",
                         self.summary_text())

    def test_the_sentence_on_interrupted_mutants_stands_behind_the_one_on_mutants_without_a_test(self):
        self.assertEqual(0, self.update(self.sample(1, 33, 2), summary=self.summary).returncode)

        self.assertEqual("### Mutation ratchet: update\n\n"
                         "1 of 3 mutants detected (33%). `written.txt` written with 1 detected mutants.\n\n"
                         "1 of the mutants that are not detected have no test (mutmut: no tests).\n\n"
                         "1 of the mutants that are not detected were interrupted (mutmut: check was interrupted by "
                         "user).\n\n", self.summary_text())

    def test_a_summary_that_cannot_be_written_as_utf_8_does_not_change_the_exit_code(self):
        """The line of the mutant holds a letter that no text in UTF-8 holds. check says that the
        summary is not written, on standard error, and ends as the comparison does."""
        source = os.path.join(self.sample(), "tools", "sample.py")
        self.write_meta(source, {"tools.\udce9.x_limit__mutmut_1": 1})

        done = run_script(SCRIPT, "check", self.folder, self.baseline(), "lenient", summary=self.summary,
                          errors="backslashreplace")

        self.assertEqual(0, done.returncode, done.stderr)
        self.assertIn("ratchet: lenient: 0 no longer detected, 0 gone from the report, 1 new and detected; "
                      "only no longer detected fails the check", done.stdout.splitlines())
        self.assertTrue(done.stderr.startswith("cannot write the job summary %s: " % self.summary), done.stderr)


if __name__ == "__main__":
    unittest.main()
