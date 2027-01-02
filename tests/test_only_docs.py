"""Black-box tests of .github/scripts/only-docs.py: the question the workflow CI asks before its
jobs, whether a change touches documentation only.

The answer decides which jobs run, so the tests hold the one direction in which it may be wrong:
every case in which the script cannot tell answers false, and with false every job runs. Every test
makes a repository of its own in a temporary folder, as the tests of compare with git do.
"""
import os
import subprocess
import sys
import unittest

from support import SCRIPTS
from test_compare_with_git import InARepository

SCRIPT = os.path.join(SCRIPTS, ".github", "scripts", "only-docs.py")
TRUE = "only-docs=true\n"
FALSE = "only-docs=false\n"
# A commit no repository holds: what a push that creates a branch names as the commit before it
NO_COMMIT = "0" * 40


class OnlyDocsTest(InARepository):

    def setUp(self):
        super().setUp()
        self.number = 0
        self.start = self.change("mutation-ratchet.py", "README.md", "action.yml", "docs/index.html",
                                 "docs/examples/page.html", "tests/fixtures/notes.md")

    def change(self, *names):
        """Commits these files with a content they did not have; returns the id of the commit."""
        self.number += 1
        for name in names:
            self.put("state %d" % self.number, name=name)
            self.git("add", "--", name)
        self.git("commit", "--quiet", "-m", "change %d" % self.number)
        return self.git("rev-parse", "HEAD")

    def delete(self, name):
        self.git("rm", "--quiet", "--", name)
        self.git("commit", "--quiet", "-m", "delete " + name)
        return self.git("rev-parse", "HEAD")

    def rename(self, old, new):
        self.git("mv", "--", old, new)
        self.git("commit", "--quiet", "-m", "rename %s to %s" % (old, new))
        return self.git("rev-parse", "HEAD")

    def only_docs(self, *args, cwd=None, env=None):
        done = subprocess.run([sys.executable, "-I", SCRIPT, *args], capture_output=True, text=True,
                              cwd=cwd or self.repository, env=env or self.environment)
        self.assertEqual(0, done.returncode, done.stderr)
        self.assertNotIn("Traceback", done.stderr)
        return done

    def assert_answer(self, answer, *args, **kwargs):
        done = self.only_docs(*args, **kwargs)
        self.assertEqual(answer, done.stdout, done.stderr)
        return done

    def test_a_change_of_documentation_alone_is_documentation_only(self):
        for names in (("README.md",),
                      ("CHANGELOG.md", "RELEASING.md"),
                      ("docs/index.html",),
                      ("docs/.nojekyll",),
                      ("docs/images/picture.png",),
                      ("README.md", "docs/index.html", "docs/images/picture.png"),
                      ("An overview, with blanks.md",)):
            with self.subTest(names=names):
                older = self.git("rev-parse", "HEAD")

                self.assert_answer(TRUE, older, self.change(*names))

    def test_a_deleted_file_of_documentation_is_documentation_only(self):
        self.assert_answer(TRUE, self.start, self.delete("README.md"))

    def test_a_file_of_another_kind_needs_every_job(self):
        for names in (("mutation-ratchet.py",),
                      ("README.md", "mutation-ratchet.py"),
                      ("action.yml",),
                      (".github/workflows/ci.yml",),
                      (".gitignore",),
                      ("LICENSE",),
                      ("README.md.txt",),
                      ("docs-of-the-build/notes.md",),
                      ("mutation-ratchet-core/README.md",),
                      ("tests/fixtures/notes.md",)):
            with self.subTest(names=names):
                older = self.git("rev-parse", "HEAD")

                done = self.assert_answer(FALSE, older, self.change(*names))

                self.assertIn(repr([name for name in names if name != "README.md"][0]), done.stderr)

    def test_an_example_page_needs_every_job(self):
        # a test holds the example pages byte for byte, on Linux and on Windows
        for names in (("docs/examples/page.html",), ("README.md", "docs/examples/deeper/picture.png")):
            with self.subTest(names=names):
                older = self.git("rev-parse", "HEAD")

                self.assert_answer(FALSE, older, self.change(*names))

    def test_a_renamed_file_counts_under_both_its_names(self):
        self.assert_answer(FALSE, self.start, self.rename("README.md", "README.txt"))
        older = self.git("rev-parse", "HEAD")
        self.assert_answer(FALSE, older, self.rename("mutation-ratchet.py", "NOTES.md"))
        older = self.git("rev-parse", "HEAD")
        self.assert_answer(TRUE, older, self.rename("NOTES.md", "docs/notes.md"))

    def test_every_commit_between_the_two_counts_not_the_last_alone(self):
        self.change("mutation-ratchet.py")
        newer = self.change("README.md")

        self.assert_answer(FALSE, self.start, newer)
        self.assert_answer(TRUE, newer + "~1", newer)

    def test_no_difference_needs_every_job(self):
        self.assert_answer(FALSE, self.start, self.start)

    def test_a_commit_git_does_not_know_needs_every_job(self):
        newer = self.change("README.md")

        for older in (NO_COMMIT, "no-such-revision", ""):
            with self.subTest(older=older):
                self.assert_answer(FALSE, older, newer)
                self.assert_answer(FALSE, newer, older)

    def test_a_word_that_git_would_read_as_an_option_needs_every_job(self):
        newer = self.change("README.md")

        self.assert_answer(FALSE, "--no-index", newer)
        self.assert_answer(FALSE, self.start, "--output=" + self.path("written-by-git"))
        self.assertFalse(os.path.exists(self.path("written-by-git")))

    def test_a_call_without_two_commits_needs_every_job(self):
        newer = self.change("README.md")

        for args in ((), (newer,), (self.start, newer, newer)):
            with self.subTest(args=args):
                self.assert_answer(FALSE, *args)

    def test_outside_of_a_repository_every_job_is_needed(self):
        newer = self.change("README.md")

        self.assert_answer(FALSE, self.start, newer, cwd=self.directory.name)

    def test_without_git_every_job_is_needed(self):
        newer = self.change("README.md")
        empty = self.path("no-git-here")
        os.mkdir(empty)

        done = self.assert_answer(FALSE, self.start, newer, env=dict(self.environment, PATH=empty))

        self.assertIn("git", done.stderr)


if __name__ == "__main__":
    unittest.main()
