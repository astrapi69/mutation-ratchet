"""The example pages under docs/examples: what a reader sees of the HTML page before a run of their own.

Each is the page the script writes for files of the fixtures, under the names a project gives
them: the report of PIT after a test class was deleted, the folder of mutmut after a helper was
renamed, and two states of a baseline file with new tested code between them. A test writes each
page again and holds the committed one against it, byte by byte, so that an example never shows a
page the script no longer writes. After a change of the page, write them again:

    python3 tests/test_example_pages.py --write
"""
import os
import shutil
import sys
import tempfile
import unittest

from support import SCRIPTS, fixture, run_script

SCRIPT = "mutation-ratchet.py"
EXAMPLES = os.path.join(SCRIPTS, "docs", "examples")
BASELINE = "mutation-baseline.txt"
BEFORE = "mutation-baseline-before.txt"
# Of each page: its name, the exit code of the call that writes it, the fixtures the call reads with
# the names they get, and the call. The names stand on the page, so they are those of a project.
PAGES = (
    ("check-pit-test-class-deleted.html", 1,
     (("test-class-deleted.xml", "mutations.xml"), ("all-detected.baseline.txt", BASELINE)),
     ("check", "mutations.xml", BASELINE)),
    ("check-mutmut-function-renamed.html", 1,
     ((os.path.join("mutmut", "function-renamed", "mutants"), "mutants"),
      (os.path.join("mutmut", "as-it-is.baseline.txt"), BASELINE)),
     ("check", "mutants", BASELINE)),
    ("compare-new-tested-code.html", 0,
     (("all-detected.baseline.txt", BEFORE), ("new-tested-code.baseline.txt", BASELINE)),
     ("compare", BEFORE, BASELINE)),
)


def written(exit_code, copies, call):
    """The bytes of the page the script writes for an example: in a directory of its own, with
    every file named without a folder, so that the page names no path of the machine it is written
    on."""
    with tempfile.TemporaryDirectory() as directory:
        for source, target in copies:
            copy = shutil.copytree if os.path.isdir(fixture(source)) else shutil.copyfile
            copy(fixture(source), os.path.join(directory, target))
        done = run_script(SCRIPT, *call, "--html=page.html", cwd=directory)
        if done.returncode != exit_code:
            raise AssertionError("%s ended with %d, not with %d:\n%s%s"
                                 % (" ".join(call), done.returncode, exit_code, done.stdout, done.stderr))
        with open(os.path.join(directory, "page.html"), "rb") as handle:
            return handle.read()


class ExamplePagesTest(unittest.TestCase):

    def test_every_example_is_the_page_the_script_writes(self):
        for name, exit_code, copies, call in PAGES:
            with self.subTest(page=name):
                with open(os.path.join(EXAMPLES, name), "rb") as handle:
                    committed = handle.read()

                self.assertEqual(written(exit_code, copies, call), committed,
                                 "docs/examples/%s is not the page the script writes; write the examples again "
                                 "with: python3 tests/test_example_pages.py --write" % name)

    def test_the_folder_holds_no_page_that_is_not_an_example(self):
        self.assertEqual(sorted(name for name, _, _, _ in PAGES),
                         sorted(name for name in os.listdir(EXAMPLES) if name.endswith(".html")))


def write_examples():
    os.makedirs(EXAMPLES, exist_ok=True)
    for name, exit_code, copies, call in PAGES:
        with open(os.path.join(EXAMPLES, name), "wb") as handle:
            handle.write(written(exit_code, copies, call))
        print("wrote docs/examples/" + name)


if __name__ == "__main__":
    if sys.argv[1:] == ["--write"]:
        write_examples()
    else:
        unittest.main()
