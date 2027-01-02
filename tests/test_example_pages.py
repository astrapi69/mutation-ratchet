"""The example pages under docs/examples: what a reader sees of the HTML page before a run of their own.

Each is the page the script writes for files of the fixtures, under the names a project gives
them: the report of PIT after a test class was deleted, the folder of mutmut after a helper was
renamed, and two states of a baseline file with new tested code between them. A test writes each
page again and holds the committed one against it, byte by byte, so that an example never shows a
page the script no longer writes. After a change of the page, write them again:

    python3 tests/test_example_pages.py --write

The folder docs is what GitHub Pages serves of the repository, under its name
(https://astrapi69.github.io/mutation-ratchet/): its start page leads to every example.
"""
import os
import shutil
import sys
import tempfile
import unittest
from html.parser import HTMLParser

from support import SCRIPTS, fixture, run_script

SCRIPT = "mutation-ratchet.py"
DOCS = os.path.join(SCRIPTS, "docs")
EXAMPLES = os.path.join(DOCS, "examples")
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


class Addresses(HTMLParser):
    """Every address a page leads to or loads from."""

    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        self.found += [value for name, value in attrs if name in ("href", "src")]


class StartPageTest(unittest.TestCase):
    """docs/index.html, the page at the address of the site."""

    def setUp(self):
        with open(os.path.join(DOCS, "index.html"), encoding="utf-8") as handle:
            addresses = Addresses()
            addresses.feed(handle.read())
        self.addresses = addresses.found

    def test_the_start_page_leads_to_every_example(self):
        self.assertEqual(sorted("examples/" + name for name, _, _, _ in PAGES),
                         sorted(address for address in self.addresses if address.startswith("examples/")))

    def test_an_address_inside_the_site_is_relative_and_leads_to_a_file(self):
        # the site lies under /mutation-ratchet/, so an address from the root of the host would leave it
        inside = [address for address in self.addresses if "://" not in address]
        self.assertNotEqual([], inside)
        for address in inside:
            with self.subTest(address=address):
                self.assertFalse(address.startswith("/"), address)
                self.assertTrue(os.path.isfile(os.path.join(DOCS, *address.split("/"))), address)

    def test_an_address_outside_the_site_is_one_of_https(self):
        for address in self.addresses:
            if "://" in address:
                with self.subTest(address=address):
                    self.assertTrue(address.startswith("https://"), address)

    def test_the_site_is_served_without_jekyll(self):
        # GitHub Pages runs a folder through Jekyll unless this empty file lies at its top
        self.assertEqual(0, os.path.getsize(os.path.join(DOCS, ".nojekyll")))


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
