"""Black-box tests of tests/fixtures/mutmut/compare.py: the folders a run of scenarios.sh made, held
against the folders of mutmut the repository keeps.

The workflow "mutmut fixtures" runs scenarios.sh for a version of mutmut and then this comparison.
Of a state the comparison holds what the ratchet reads: the copy of every source file, byte for
byte, and the exit code of every mutant. What mutmut measures anew in every run, the durations in
a result file, is not compared.

A test makes the folder of such a run from the folders of the repository themselves and then
changes in it what the test is about.
"""
import json
import os
import shutil
import tempfile
import unittest

from support import fixture, run_script

COMPARE = os.path.join("tests", "fixtures", "mutmut", "compare.py")
KEPT = fixture("mutmut")
TABLE = "status-by-exit-code.json"
# The state as it is, from the run on Windows: scenarios.sh makes no state of this name
FROM_WINDOWS = "as-it-is-on-windows"
AGE_CHECK = os.path.join("as-it-is", "mutants", "shop", "age_check.py")
FIRST_MUTANT = "shop.age_check.x_is_adult__mutmut_1"
SAME = "compare: the table of exit codes and %d states are the same as in the repository"
DIFFERENT = "compare: not the same as in the repository: %s"


def states():
    """The states the repository keeps a folder of mutmut of."""
    return sorted(name for name in os.listdir(KEPT) if os.path.isdir(os.path.join(KEPT, name, "mutants")))


def read_bytes(path):
    with open(path, "rb") as handle:
        return handle.read()


def write_bytes(path, data):
    with open(path, "wb") as handle:
        handle.write(data)


class CompareTheFixturesTest(unittest.TestCase):
    """A directory of its own for each test, with the folder of a run in it."""

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.made = os.path.join(self.directory.name, "fixtures")

    def path(self, *parts):
        return os.path.join(self.made, *parts)

    def make(self):
        """The folder of a run on Linux that made what the repository keeps."""
        os.makedirs(self.made)
        shutil.copy(os.path.join(KEPT, TABLE), self.path(TABLE))
        for state in states():
            if state != FROM_WINDOWS:
                shutil.copytree(os.path.join(KEPT, state), self.path(state))

    def make_on_windows(self):
        """The folder of a run on Windows: every file with the line ends of that platform, and
        the state as it is as the repository keeps it from Windows."""
        self.make()
        shutil.rmtree(self.path("as-it-is"))
        shutil.copytree(os.path.join(KEPT, FROM_WINDOWS), self.path("as-it-is"))
        for directory, _, names in os.walk(self.made):
            for name in names:
                file = os.path.join(directory, name)
                write_bytes(file, read_bytes(file).replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))

    def change_meta(self, path, change):
        with open(path, encoding="utf-8") as handle:
            meta = json.load(handle)
        change(meta)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(meta, handle, indent=4)

    def compare(self, *options):
        return run_script(COMPARE, *options, self.made, KEPT)

    def assert_same(self, done, count):
        self.assertEqual("", done.stderr)
        self.assertEqual(SAME % count, done.stdout.splitlines()[-1], done.stdout)
        self.assertEqual(0, done.returncode, done.stdout)

    def assert_different(self, done, *names):
        self.assertEqual("", done.stderr)
        self.assertEqual(DIFFERENT % ", ".join(names), done.stdout.splitlines()[-1], done.stdout)
        self.assertEqual(1, done.returncode, done.stdout)

    def test_the_folders_of_the_repository_are_the_same_as_themselves(self):
        self.make()

        done = self.compare()

        self.assert_same(done, len(states()) - 1)
        lines = done.stdout.splitlines()
        self.assertIn(TABLE + ": the same", lines)
        self.assertIn("as-it-is: the same (2 source files, 18 mutants)", lines)
        self.assertIn("more-shapes: the same (4 source files, 75 mutants)", lines)
        self.assertIn(FROM_WINDOWS + ": written on Windows, not compared here", lines)

    def test_another_exit_code_is_a_difference_that_names_the_mutant(self):
        self.make()
        self.change_meta(self.path(AGE_CHECK + ".meta"),
                         lambda meta: meta["exit_code_by_key"].update({FIRST_MUTANT: 0}))

        done = self.compare()

        self.assert_different(done, "as-it-is")
        lines = done.stdout.splitlines()
        self.assertIn("as-it-is: different", lines)
        self.assertIn("  shop/age_check.py.meta: %s: exit code 0, in the repository exit code 1" % FIRST_MUTANT, lines)
        self.assertIn("test-weakened: the same (2 source files, 18 mutants)", lines)

    def test_a_mutant_without_a_result_on_one_side_is_a_difference(self):
        self.make()
        self.change_meta(self.path(AGE_CHECK + ".meta"), lambda meta: meta["exit_code_by_key"].pop(FIRST_MUTANT))
        self.change_meta(self.path(AGE_CHECK + ".meta"),
                         lambda meta: meta["exit_code_by_key"].update({"shop.age_check.x_is_adult__mutmut_3": None}))

        done = self.compare()

        self.assert_different(done, "as-it-is")
        lines = done.stdout.splitlines()
        self.assertIn("  shop/age_check.py.meta: %s: no result, in the repository exit code 1" % FIRST_MUTANT, lines)
        self.assertIn("  shop/age_check.py.meta: shop.age_check.x_is_adult__mutmut_3: exit code none, "
                      "in the repository no result", lines)

    def test_the_durations_of_a_run_are_not_compared(self):
        self.make()

        def other_durations(meta):
            for key in meta["durations_by_key"]:
                meta["durations_by_key"][key] = 12.5
            meta["estimated_durations_by_key"] = {}
        self.change_meta(self.path(AGE_CHECK + ".meta"), other_durations)

        done = self.compare()

        self.assert_same(done, len(states()) - 1)

    def test_another_copy_is_a_difference_that_shows_the_lines(self):
        self.make()
        copy = read_bytes(self.path(AGE_CHECK))
        self.assertIn(b"    return age > 18\n", copy)
        write_bytes(self.path(AGE_CHECK), copy.replace(b"    return age > 18\n", b"    return age < 18\n"))

        done = self.compare()

        self.assert_different(done, "as-it-is")
        lines = done.stdout.splitlines()
        self.assertIn("  shop/age_check.py: another copy", lines)
        self.assertIn("  -    return age > 18", lines)
        self.assertIn("  +    return age < 18", lines)

    def test_a_file_only_one_side_has_is_a_difference(self):
        self.make()
        shutil.move(self.path(AGE_CHECK), self.path("as-it-is", "mutants", "shop", "adults.py"))

        done = self.compare()

        self.assert_different(done, "as-it-is")
        lines = done.stdout.splitlines()
        self.assertIn("  shop/age_check.py: not made", lines)
        self.assertIn("  shop/adults.py: not in the repository", lines)

    def test_a_state_that_was_not_made_is_a_difference(self):
        self.make()
        shutil.rmtree(self.path("more-shapes"))

        done = self.compare()

        self.assert_different(done, "more-shapes")
        self.assertIn("more-shapes: not made", done.stdout.splitlines())

    def test_a_state_the_repository_does_not_keep_is_named_and_is_no_difference(self):
        self.make()
        shutil.copytree(self.path("function-renamed"), self.path("function-renamed-second-run"))

        done = self.compare()

        self.assert_same(done, len(states()) - 1)
        self.assertIn("function-renamed-second-run: made, not kept in the repository", done.stdout.splitlines())

    def test_another_table_of_exit_codes_is_a_difference(self):
        self.make()
        with open(self.path(TABLE), encoding="utf-8") as handle:
            table = json.load(handle)
        table["by_exit_code"]["5"] = "survived"
        table["by_exit_code"]["38"] = "killed"
        table["any_other_code"] = "killed"
        with open(self.path(TABLE), "w", encoding="utf-8", newline="\n") as handle:
            json.dump(table, handle)

        done = self.compare()

        self.assert_different(done, TABLE)
        lines = done.stdout.splitlines()
        self.assertIn(TABLE + ": different", lines)
        self.assertIn("  exit code 5: survived, in the repository no tests", lines)
        self.assertIn("  exit code 38: killed, in the repository not in the table", lines)
        self.assertIn("  any other code: killed, in the repository suspicious", lines)

    def test_a_run_on_windows_is_the_same_with_its_line_ends(self):
        self.make_on_windows()

        done = self.compare("--windows")

        self.assert_same(done, len(states()))
        lines = done.stdout.splitlines()
        self.assertIn(FROM_WINDOWS + ": the same (2 source files, 18 mutants)", lines)
        self.assertIn("as-it-is: the same (2 source files, 18 mutants)", lines)

    def test_the_line_ends_of_windows_are_a_difference_for_a_run_on_linux(self):
        self.make_on_windows()

        done = self.compare()

        self.assertEqual(1, done.returncode, done.stdout)
        self.assertIn("  shop/age_check.py: another copy, only the line ends differ", done.stdout.splitlines())

    def test_on_windows_the_state_as_it_is_is_held_byte_for_byte_against_the_folder_from_windows(self):
        self.make_on_windows()
        copy = read_bytes(self.path(AGE_CHECK))
        self.assertIn(b"\r\n", copy)
        write_bytes(self.path(AGE_CHECK), copy.replace(b"\r\n", b"\n"))

        done = self.compare("--windows")

        self.assert_different(done, FROM_WINDOWS)
        lines = done.stdout.splitlines()
        self.assertIn(FROM_WINDOWS + ": different", lines)
        self.assertIn("  shop/age_check.py: another copy, only the line ends differ", lines)
        self.assertIn("as-it-is: the same (2 source files, 18 mutants)", lines)

    def test_a_folder_that_is_missing_ends_with_2(self):
        done = self.compare()

        self.assertEqual(2, done.returncode, done.stdout)
        self.assertEqual("", done.stdout)
        self.assertTrue(done.stderr.startswith("cannot read the folder of the run %s: " % self.made), done.stderr)

    def test_a_result_file_that_is_no_json_ends_with_2(self):
        self.make()
        write_bytes(self.path(AGE_CHECK + ".meta"), b"{")

        done = self.compare()

        self.assertEqual(2, done.returncode, done.stdout)
        self.assertTrue(done.stderr.startswith("cannot read %s: " % self.path(AGE_CHECK + ".meta")), done.stderr)

    def test_a_call_without_both_folders_ends_with_2_and_says_how_to_call(self):
        done = run_script(COMPARE, KEPT)

        self.assertEqual(2, done.returncode, done.stdout)
        self.assertTrue(done.stderr.startswith("usage: compare.py [--windows] <folder of the run> "
                                               "<folder of the repository>"), done.stderr)


if __name__ == "__main__":
    unittest.main()
