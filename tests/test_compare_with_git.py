"""Black-box tests of compare with one file (#90, Part 2): the older state of a baseline file comes
from the repository of git the file lies in, at a revision, and the newer state is the file on the
disk.

Every test makes a repository of its own in a temporary folder. git gets nothing of the machine:
no configuration of the user or of the system, a name and a date of its own for a commit, and no
repository above the temporary folder. The script runs with that environment too, so its calls of
git are the ones a test makes.
"""
import html
import os
import shlex
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from support import SCRIPTS, environment, fixture
from test_html_page import (ALPHA, BETA, ELEMENTS, GAMMA, LIMIT, USAGE, USAGE_OF_THE_PAGE, InADirectory, files_below,
                            line, pages_below, read)

SCRIPT = "mutation-ratchet.py"
NAME = "mutation-baseline.txt"
# What the usage says of the call with one file
USAGE_OF_GIT = "       mutation-ratchet.py compare <baseline file> --html=<file> [--revision=<revision>]\n"
# The head of the section of the README on this call, and the two calls it shows for a shell
README_SECTION = "#### The older state from git"
CALL_AGAINST_THE_LAST_COMMIT = "python3 mutation-ratchet.py compare mutation-baseline.txt --html=baseline-diff.html"
CALL_AGAINST_THE_COMMIT_BEFORE_THE_LAST_REWRITE = (
    CALL_AGAINST_THE_LAST_COMMIT + " --revision=\"$(git rev-list -1 HEAD -- mutation-baseline.txt)~1\"")


class InARepository(InADirectory):
    """A repository of git in the directory of the test, with the baseline file as its file
    mutation-baseline.txt, and the page outside the repository."""

    def setUp(self):
        super().setUp()
        home = self.path("home")
        os.makedirs(os.path.join(home, "templates"))
        for name in ("gitconfig", "gitconfig-of-the-system"):
            Path(home, name).write_bytes(b"")
        self.environment = {key: value for key, value in environment().items() if not key.startswith("GIT_")}
        self.environment.update({
            "HOME": home, "USERPROFILE": home, "XDG_CONFIG_HOME": os.path.join(home, "xdg"),
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.path.join(home, "gitconfig"),
            "GIT_CONFIG_SYSTEM": os.path.join(home, "gitconfig-of-the-system"),
            "GIT_ATTR_NOSYSTEM": "1", "GIT_TEMPLATE_DIR": os.path.join(home, "templates"),
            "GIT_CEILING_DIRECTORIES": os.path.dirname(os.path.realpath(self.directory.name)),
            "GIT_AUTHOR_NAME": "A Test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "A Test", "GIT_COMMITTER_EMAIL": "test@example.invalid",
            "GIT_AUTHOR_DATE": "2026-12-31T12:00:00+00:00", "GIT_COMMITTER_DATE": "2026-12-31T12:00:00+00:00"})
        self.repository = self.path("repository")
        os.mkdir(self.repository)
        self.git("init", "--quiet")
        self.file = os.path.join(self.repository, NAME)

    def git(self, *args, cwd=None, given=None):
        """What git prints for a call in the repository; a call that fails fails the test. given is
        what git reads on its standard input."""
        return self.git_bytes(*args, cwd=cwd, given=given).decode("utf-8").strip()

    def git_bytes(self, *args, cwd=None, given=None):
        done = subprocess.run(["git", *args], cwd=cwd or self.repository, env=self.environment, capture_output=True,
                              input=given)
        self.assertEqual(0, done.returncode, "git %s: %r%r" % (" ".join(args), done.stdout, done.stderr))
        return done.stdout

    def commit_in_place_of_the_file(self, mode, content):
        """Commits something that is no plain file under the name of the baseline file: mode is what
        git keeps of its kind, content what it holds there. Nothing of it needs to be on the disk."""
        held = content if mode == "160000" else self.git("hash-object", "-w", "--stdin", given=content.encode("utf-8"))
        self.git("update-index", "--add", "--cacheinfo", "%s,%s,%s" % (mode, held, NAME))
        self.git("commit", "--quiet", "-m", "no plain file at the place of the file")

    def put(self, *lines, name=NAME, newline="\n"):
        """The file of the repository with these lines, as it stands on the disk."""
        path = os.path.join(self.repository, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline=newline) as handle:
            handle.write("".join(each + "\n" for each in lines))
        return path

    def commit(self, *lines, name=NAME, message="a state of the file"):
        """Writes the file with these lines and commits it; returns the id of the commit."""
        self.put(*lines, name=name)
        self.git("add", "--", name)
        self.git("commit", "--quiet", "-m", message)
        return self.git("rev-parse", "HEAD")

    def compare(self, *args, cwd=None, env=None):
        return subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, SCRIPT), "compare", *args],
                              capture_output=True, text=True, cwd=cwd, env=env or self.environment)

    def assert_cannot_read(self, done, path, revision, reason):
        """That a call ended with 2 and one line that says what is missing, and wrote no page."""
        self.assertEqual((2, ""), (done.returncode, done.stdout), done.stderr)
        said = "cannot read the baseline file %s at the revision %s: %s" % (path, revision, reason)
        self.assertTrue(done.stderr.startswith(said), done.stderr)
        self.assertEqual(1, done.stderr.count("\n"), done.stderr)
        self.assertNotIn("Traceback", done.stderr)
        self.assertNotIn("usage:", done.stderr)
        self.assertEqual([], pages_below(self.directory.name))

    def outside_of_git(self):
        """Every file of the directory of the test that is not inside a folder .git."""
        return sorted(path for path in files_below(self.directory.name) if ".git" not in Path(path).parts)


def states(revision, older, newer):
    """What a page says first: the two states of the file, each named older or newer."""
    return ("The baseline file mutation-baseline.txt: its older state at the revision %s (%d detected mutants) against "
            "its newer state, the file as it is now (%d detected mutants)." % (revision, older, newer))


class OlderStateFromGitTest(InARepository):
    """What the page of one file shows, and which state is the older one."""

    def test_a_rewrite_that_is_not_committed_is_shown_against_the_last_commit(self):
        self.commit(line(ALPHA, "kept"), line(ALPHA, "taken out"), line(BETA, "taken out"))
        self.put(line(ALPHA, "kept"), line(ALPHA, "put in"))

        done = self.compare(self.file, "--html=" + self.page)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertEqual("older: mutation-baseline.txt at HEAD: 3 detected mutants\n"
                         "newer: mutation-baseline.txt: 2 detected mutants\n"
                         "compare: 2 no longer in the file, 1 new in the file\n"
                         "compare: wrote the page %s\n" % self.page, done.stdout)
        page = self.read_page()
        self.assertEqual(["Mutation ratchet: compare"], page.texts("h1"))
        self.assertEqual([states("HEAD", 3, 2), "2 no longer in the file, 1 new in the file.", LIMIT], page.texts("p"))
        self.assertEqual([(ALPHA, [("new in the file", line(ALPHA, "put in")),
                                   ("no longer in the file", line(ALPHA, "taken out"))]),
                          (BETA, [("no longer in the file", line(BETA, "taken out"))])], page.groups)

    def test_a_committed_file_without_a_change_is_no_difference(self):
        self.commit(line(ALPHA, "kept"), line(BETA, "kept"))

        done = self.compare(self.file, "--html=" + self.page)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertIn("compare: 0 no longer in the file, 0 new in the file\n", done.stdout)
        page = self.read_page()
        self.assertEqual([states("HEAD", 2, 2), "No difference: the file holds the lines it held at the revision HEAD.",
                          LIMIT], page.texts("p"))
        self.assertEqual([], page.groups)

    def test_the_revision_is_a_commit_before_the_last_one_a_branch_or_a_tag(self):
        first = self.commit(line(ALPHA, "of the first"))
        self.git("tag", "-a", "-m", "the accepted state", "accepted")
        self.git("tag", "light")
        second = self.commit(line(ALPHA, "of the first"), line(ALPHA, "of the second"))
        self.git("branch", "before-the-last")
        self.commit(line(ALPHA, "of the first"), line(ALPHA, "of the second"), line(ALPHA, "of the third"))
        new_since = {first: ["of the second", "of the third"], second: ["of the third"]}
        for revision, commit in ((first, first), (first[:10], first), ("HEAD~2", first), ("accepted", first),
                                 ("light", first), ("refs/tags/accepted", first), (second, second),
                                 ("HEAD~1", second), ("HEAD^", second), ("before-the-last", second),
                                 ("refs/heads/before-the-last", second)):
            with self.subTest(revision=revision):
                done = self.compare(self.file, "--html=" + self.page, "--revision=" + revision)

                self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
                self.assertIn("older: mutation-baseline.txt at %s: %d detected mutants\n"
                              % (revision, 3 - len(new_since[commit])), done.stdout)
                page = self.read_page()
                self.assertEqual(states(revision, 3 - len(new_since[commit]), 3), page.texts("p")[0])
                self.assertEqual([(ALPHA, [("new in the file", line(ALPHA, each)) for each in new_since[commit]])],
                                 page.groups)
                os.remove(self.page)

    def test_the_revision_is_a_commit_git_finds_by_its_message(self):
        """Whatever git reads as one commit is a revision: nothing is put behind the word before git
        reads it, which would be a part of the text git looks for."""
        self.commit(line(ALPHA, "of the first"), message="the first state")
        self.commit(line(ALPHA, "of the first"), line(ALPHA, "of the second"), message="the second state")
        for revision in (":/first", ":/^the first", "HEAD^{/first}"):
            with self.subTest(revision=revision):
                done = self.compare(self.file, "--html=" + self.page, "--revision=" + revision)

                self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
                self.assertIn("older: mutation-baseline.txt at %s: 1 detected mutants\n" % revision, done.stdout)
                self.assertEqual([(ALPHA, [("new in the file", line(ALPHA, "of the second"))])],
                                 self.read_page().groups)
                os.remove(self.page)

    def test_a_branch_whose_name_starts_with_a_hyphen_is_found_as_a_revision(self):
        """git reads such a word as an option unless it is told that the options have ended."""
        first = self.commit(line(ALPHA, "of the first"))
        self.commit(line(ALPHA, "of the first"), line(ALPHA, "of the second"))
        self.git("update-ref", "refs/heads/-tricky", first)

        done = self.compare(self.file, "--html=" + self.page, "--revision=-tricky")

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertIn("older: mutation-baseline.txt at -tricky: 1 detected mutants\n", done.stdout)
        self.assertEqual([(ALPHA, [("new in the file", line(ALPHA, "of the second"))])], self.read_page().groups)

    def test_the_variables_git_gives_a_hook_do_not_name_another_file(self):
        """git starts a hook with GIT_DIR set, and a git that gets GIT_DIR takes the directory it is
        called from for the top of the work tree. The file of the call lies in a folder of the
        repository, and the top has a baseline file of the same name."""
        self.commit(line(ALPHA, "of the file at the top"))
        self.commit(line(BETA, "kept"), line(BETA, "taken out"), name="module/" + NAME)
        file = self.put(line(BETA, "kept"), name="module/" + NAME)
        for git_dir in (os.path.join(self.repository, ".git"), ".git"):
            with self.subTest(git_dir=git_dir):
                hook = dict(self.environment, GIT_DIR=git_dir, GIT_PREFIX="",
                            GIT_INDEX_FILE=os.path.join(self.repository, ".git", "index"))

                done = self.compare(file, "--html=" + self.page, cwd=self.repository, env=hook)

                self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
                self.assertIn("older: mutation-baseline.txt at HEAD: 2 detected mutants\n", done.stdout)
                self.assertEqual([(BETA, [("no longer in the file", line(BETA, "taken out"))])],
                                 self.read_page().groups)
                os.remove(self.page)

    def test_a_program_named_git_in_the_current_directory_is_not_the_git_that_is_called(self):
        """Windows looks for a program that is named without a path in the current directory before
        it looks in PATH, so a file git.exe of a project would be run in place of git. Here the file
        is a program of Windows that knows none of the arguments; elsewhere a script that fails."""
        self.commit(line(ALPHA, "kept"), line(ALPHA, "taken out"))
        self.put(line(ALPHA, "kept"))
        project = self.path("project")
        os.mkdir(project)
        if os.name == "nt":
            shutil.copyfile(os.path.join(os.environ["SystemRoot"], "System32", "whoami.exe"),
                            os.path.join(project, "git.exe"))
        else:
            with open(os.path.join(project, "git"), "w", encoding="utf-8") as handle:
                handle.write("#!/bin/sh\nexit 1\n")
            os.chmod(os.path.join(project, "git"), 0o755)

        done = self.compare(self.file, "--html=" + self.page, cwd=project)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertIn("compare: 1 no longer in the file, 0 new in the file\n", done.stdout)

    def test_the_revision_stands_at_any_place_behind_the_mode(self):
        self.commit(line(ALPHA, "of the first"))
        self.commit(line(ALPHA, "of the second"))
        page, revision = "--html=" + self.page, "--revision=HEAD~1"
        for args in ((self.file, page, revision), (self.file, revision, page), (revision, page, self.file),
                     (page, self.file, revision)):
            with self.subTest(args=args):
                done = self.compare(*args)

                self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
                self.assertIn("compare: 1 no longer in the file, 1 new in the file\n", done.stdout)
                os.remove(self.page)

    def test_the_call_gives_the_same_page_from_every_directory(self):
        """The file is looked up in the repository it lies in, not in the one the caller stands in."""
        self.commit(line(ALPHA, "kept"), line(ALPHA, "taken out"), name="config/" + NAME)
        file = self.put(line(ALPHA, "kept"), line(ALPHA, "put in"), name="config/" + NAME)
        os.mkdir(os.path.join(self.repository, "src"))
        pages = []
        for given, cwd in ((file, None),
                           (os.path.join("config", NAME), self.repository),
                           (NAME, os.path.join(self.repository, "config")),
                           (os.path.join(".", NAME), os.path.join(self.repository, "config")),
                           (os.path.join("..", "config", NAME), os.path.join(self.repository, "src")),
                           (os.path.join("repository", "config", NAME), self.directory.name),
                           (file, self.directory.name),
                           (file, self.path("home"))):
            with self.subTest(given=given, cwd=cwd):
                done = self.compare(given, "--html=" + self.page, cwd=cwd)

                self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
                self.assertEqual("older: mutation-baseline.txt at HEAD: 2 detected mutants\n"
                                 "newer: mutation-baseline.txt: 2 detected mutants\n"
                                 "compare: 1 no longer in the file, 1 new in the file\n"
                                 "compare: wrote the page %s\n" % self.page, done.stdout)
                pages.append(read(self.page))
                os.remove(self.page)
        self.assertEqual(8, len(pages))
        self.assertEqual(1, len(set(pages)))

    def test_the_file_is_read_at_the_revision_as_the_file_on_the_disk_is_read(self):
        """Without the empty lines and the comments, counted, in any order; a letter outside ASCII is
        read as UTF-8."""
        twice, letter = line(ALPHA, "twice"), line(BETA, "größer als \u2265")
        self.commit("# the accepted state", "", twice, letter, twice, "  ", "# " + line(GAMMA, "a comment"))
        self.put(letter, "# written anew", twice, twice)

        same = self.compare(self.file, "--html=" + self.page)
        self.put(letter, twice)
        once = self.compare(self.file, "--html=" + self.page)

        self.assertEqual((0, ""), (same.returncode, same.stderr), same.stdout)
        self.assertIn("older: mutation-baseline.txt at HEAD: 3 detected mutants\n"
                      "newer: mutation-baseline.txt: 3 detected mutants\n"
                      "compare: 0 no longer in the file, 0 new in the file\n", same.stdout)
        self.assertEqual((0, ""), (once.returncode, once.stderr), once.stdout)
        self.assertIn("compare: 1 no longer in the file, 0 new in the file\n", once.stdout)
        self.assertEqual([(ALPHA, [("no longer in the file", twice)])], self.read_page().groups)

    def test_a_file_committed_with_line_feeds_and_on_the_disk_with_carriage_returns_is_no_difference(self):
        lines = (line(ALPHA, "kept"), line(BETA, "kept"))
        self.commit(*lines)
        self.put(*lines, newline="\r\n")
        with open(self.file, "rb") as handle:
            self.assertEqual(2, handle.read().count(b"\r\n"))
        committed = self.git_bytes("cat-file", "blob", "HEAD:" + NAME)
        self.assertEqual((2, 0), (committed.count(b"\n"), committed.count(b"\r")))

        done = self.compare(self.file, "--html=" + self.page)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertIn("compare: 0 no longer in the file, 0 new in the file\n", done.stdout)
        self.assertEqual([], self.read_page().groups)

    def test_the_revision_is_on_the_page_as_the_caller_gave_it_and_encoded(self):
        """A revision can hold the signs of markup: the commit whose message holds a text."""
        self.commit(line(ALPHA, "of the first"), message="the <b>first</b> & only state")
        self.commit(line(ALPHA, "of the second"), message="the second state")
        revision = "HEAD^{/<b>first</b> &}"

        done = self.compare(self.file, "--html=" + self.page, "--revision=" + revision)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        text = read(self.page)
        page = self.read_page()
        self.assertEqual(set(), set(page.tags) - ELEMENTS)
        self.assertEqual(states(revision, 1, 1), page.texts("p")[0])
        self.assertIn(html.escape(revision), text)
        self.assertNotIn(revision, text)

    def test_the_merge_base_shows_what_the_topic_branch_changed_and_nothing_of_the_target_branch(self):
        """What a workflow for pull requests asks for: the target branch and the topic branch both
        changed the file since they parted."""
        self.commit(line(ALPHA, "kept"), line(ALPHA, "taken out by the topic"), message="where they part")
        self.git("branch", "target")
        self.git("checkout", "--quiet", "-b", "topic")
        self.commit(line(ALPHA, "kept"), line(BETA, "put in by the topic"), message="the topic")
        self.git("checkout", "--quiet", "target")
        self.commit(line(ALPHA, "kept"), line(ALPHA, "taken out by the topic"), line(GAMMA, "put in by the target"),
                    message="the target went on")
        self.git("checkout", "--quiet", "topic")
        merge_base = self.git("merge-base", "target", "HEAD")

        done = self.compare(self.file, "--html=" + self.page, "--revision=" + merge_base)
        against_the_target = self.compare(self.file, "--html=" + self.path("target.html"), "--revision=target")

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertIn("compare: 1 no longer in the file, 1 new in the file\n", done.stdout)
        self.assertEqual([(ALPHA, [("no longer in the file", line(ALPHA, "taken out by the topic"))]),
                          (BETA, [("new in the file", line(BETA, "put in by the topic"))])],
                         self.read_page().groups)
        self.assertNotIn("put in by the target", read(self.page))
        # against the head of the target branch the page would blame the topic for what the target added
        self.assertEqual(0, against_the_target.returncode, against_the_target.stderr)
        self.assertIn("put in by the target", read(self.path("target.html")))

    def test_the_page_is_not_written_over_the_file(self):
        self.commit(line(ALPHA, "kept"))
        before = read(self.file)

        done = self.compare(self.file, "--html=" + self.file)

        self.assertEqual((2, ""), (done.returncode, done.stdout), done.stderr)
        self.assertEqual("will not write the HTML page over the baseline file %s\n" % self.file, done.stderr)
        self.assertEqual(before, read(self.file))

    def test_the_call_writes_no_job_summary(self):
        self.commit(line(ALPHA, "kept"))
        self.put(line(ALPHA, "put in"))
        env = dict(self.environment, GITHUB_STEP_SUMMARY=self.summary)

        done = self.compare(self.file, "--html=" + self.page, env=env)

        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        self.assertFalse(os.path.exists(self.summary))


class CannotDoItsWorkTest(InARepository):
    """Each of these ends the call with 2, writes no page and says what is missing."""

    def test_git_that_is_not_installed(self):
        self.commit(line(ALPHA, "kept"))
        empty = self.path("no-programs")
        os.mkdir(empty)

        done = self.compare(self.file, "--html=" + self.page, env=dict(self.environment, PATH=empty))

        self.assert_cannot_read(done, self.file, "HEAD", "git cannot be run: ")

    def test_a_file_that_lies_in_no_repository(self):
        done = self.compare(self.baseline, "--html=" + self.page)

        self.assert_cannot_read(done, self.baseline, "HEAD", "git reads no repository around the file (git: ")

    def test_a_revision_git_does_not_know(self):
        """A name git does not know and a commit before the first, with the words of git."""
        self.commit(line(ALPHA, "kept"))
        for revision in ("no-such-branch", "HEAD~1", "refs/heads/", "a b"):
            with self.subTest(revision=revision):
                done = self.compare(self.file, "--html=" + self.page, "--revision=" + revision)

                self.assert_cannot_read(done, self.file, revision, "git knows no commit of that name (git: ")
                self.assertNotIn("fetch-depth", done.stderr)

    def test_a_revision_that_names_something_and_no_commit(self):
        """An id of no object, a file and a folder of a commit: git knows each of these words."""
        first = self.commit(line(ALPHA, "kept"))
        for revision in ("0" * len(first), "HEAD:" + NAME, "HEAD^{tree}"):
            with self.subTest(revision=revision):
                done = self.compare(self.file, "--html=" + self.page, "--revision=" + revision)

                self.assert_cannot_read(done, self.file, revision, "git knows no commit of that name\n")

    def test_a_repository_without_a_commit(self):
        self.put(line(ALPHA, "not committed"))

        done = self.compare(self.file, "--html=" + self.page)

        self.assert_cannot_read(done, self.file, "HEAD", "git knows no commit of that name (git: ")

    def test_a_revision_a_shallow_repository_does_not_hold_names_fetch_depth(self):
        """A checkout in GitHub Actions holds one commit unless the workflow says otherwise. git makes
        no shallow clone from a path, so the clone is made from an address."""
        self.commit(line(ALPHA, "of the first"))
        self.commit(line(ALPHA, "of the second"))
        shallow = self.path("shallow")
        self.git("clone", "--quiet", "--depth", "1", Path(self.repository).as_uri(), shallow, cwd=self.directory.name)
        self.assertEqual("true", self.git("rev-parse", "--is-shallow-repository", cwd=shallow))
        file = os.path.join(shallow, NAME)

        held = self.compare(file, "--html=" + self.page)
        self.assertEqual((0, ""), (held.returncode, held.stderr), held.stdout)
        os.remove(self.page)
        done = self.compare(file, "--html=" + self.page, "--revision=HEAD~1")

        self.assert_cannot_read(done, file, "HEAD~1", "git knows no commit of that name (git: ")
        self.assertIn("; the repository is shallow", done.stderr)
        self.assertIn("fetch-depth", done.stderr)

    def test_a_revision_that_does_not_name_one_commit(self):
        """The ranges of git and a commit that is shut out: with two points, with ^ in front, and the
        short forms for a commit with or without its parents."""
        self.commit(line(ALPHA, "of the first"))
        self.commit(line(ALPHA, "of the second"))
        for revision in ("HEAD~1..HEAD", "HEAD~1...HEAD", "^HEAD", "^HEAD~1", "..HEAD", "HEAD..", "HEAD^!", "HEAD^@",
                         "HEAD^-"):
            with self.subTest(revision=revision):
                done = self.compare(self.file, "--html=" + self.page, "--revision=" + revision)

                self.assert_cannot_read(done, self.file, revision, "the revision does not name one commit\n")

    def test_a_revision_that_does_not_hold_the_file(self):
        """It is not read as an empty older state: a wrong path would give a page of new lines only."""
        self.commit("something else", name="another-file.txt")
        self.commit(line(ALPHA, "kept"))
        not_committed = self.put(line(ALPHA, "kept"), name="not-committed.txt")
        for file, revision in ((self.file, "HEAD~1"), (not_committed, "HEAD")):
            with self.subTest(file=file):
                done = self.compare(file, "--html=" + self.page, "--revision=" + revision)

                self.assert_cannot_read(done, file, revision, "the revision does not hold the file\n")

    def test_a_revision_that_holds_a_folder_at_the_place_of_the_file(self):
        self.commit(line(ALPHA, "in a folder"), name=NAME + "/inside.txt")
        self.git("rm", "--quiet", "-r", "--", NAME)
        self.commit(line(ALPHA, "kept"))

        done = self.compare(self.file, "--html=" + self.page, "--revision=HEAD~1")

        self.assert_cannot_read(done, self.file, "HEAD~1", "the revision holds a folder at the place of the file\n")

    def test_a_revision_that_holds_a_link_at_the_place_of_the_file(self):
        """What git holds of a link is the path it points to, and that is no line of a mutant: read
        as the file, it would give a page on which every line is new."""
        self.commit(line(ALPHA, "kept"), name="the-file-it-points-to.txt")
        self.commit_in_place_of_the_file("120000", "the-file-it-points-to.txt")
        self.put(line(ALPHA, "kept"))

        done = self.compare(self.file, "--html=" + self.page)

        self.assert_cannot_read(done, self.file, "HEAD", "the revision holds a link at the place of the file\n")

    def test_a_revision_that_holds_a_repository_of_its_own_at_the_place_of_the_file(self):
        """A submodule: git keeps the id of a commit of another repository there."""
        first = self.commit(line(ALPHA, "kept"), name="another-file.txt")
        self.commit_in_place_of_the_file("160000", first)
        self.put(line(ALPHA, "kept"))

        done = self.compare(self.file, "--html=" + self.page)

        self.assert_cannot_read(done, self.file, "HEAD", "the revision holds a submodule at the place of the file\n")

    def test_a_file_that_is_no_utf_8_at_the_revision(self):
        with open(self.file, "wb") as handle:
            handle.write(b"org.example.Alpha | limit | \xff\xfe\n")
        self.git("add", "--", NAME)
        self.git("commit", "--quiet", "-m", "no text")
        self.put(line(ALPHA, "kept"))

        done = self.compare(self.file, "--html=" + self.page)

        self.assert_cannot_read(done, self.file, "HEAD", "")
        self.assertIn("utf-8", done.stderr)

    def test_a_file_that_is_not_on_the_disk(self):
        """The newer state is the file on the disk: it is read first, and as compare reads a file."""
        self.commit(line(ALPHA, "kept"))
        os.remove(self.file)

        done = self.compare(self.file, "--html=" + self.page)

        self.assertEqual((2, ""), (done.returncode, done.stdout), done.stderr)
        self.assertTrue(done.stderr.startswith("cannot read the baseline file %s: " % self.file), done.stderr)
        self.assertEqual([], pages_below(self.directory.name))

    def test_a_revision_that_starts_with_a_hyphen_is_no_option_of_git(self):
        """git writes what it shows to the file --output names, when it reads the word as an option.
        No file is new anywhere in the directory of the test, whatever name git would have made of
        the word; that such a word is read as a revision is the test of the branch -tricky."""
        self.commit(line(ALPHA, "kept"))
        before = self.outside_of_git()
        for option in ("--output=%s", "-o%s", "--git-dir=%s", "--exec-path=%s"):
            revision = option % self.path("written-by-git")
            with self.subTest(revision=revision):
                done = self.compare(self.file, "--html=" + self.page, "--revision=" + revision)

                self.assert_cannot_read(done, self.file, revision, "git knows no commit of that name (git: ")
                self.assertEqual(before, self.outside_of_git())


class WrongCallsTest(InARepository):
    """The calls with --revision that are wrong: the usage, and 2."""

    def assert_wrong_call(self, done):
        super().assert_wrong_call(done)
        self.assertIn(USAGE_OF_GIT, done.stderr)

    def run_script(self, *args):
        return subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, SCRIPT), *args], capture_output=True,
                              text=True, env=self.environment)

    def test_a_wrong_call_with_a_revision_exits_with_2_and_prints_the_usage(self):
        self.commit(line(ALPHA, "kept"))
        other = self.put(line(ALPHA, "kept"), name="other.txt")
        report, target = fixture("all-detected.xml"), self.path("written.txt")
        page = "--html=" + self.page
        for args in (("compare", self.file, page, "--revision"),
                     ("compare", self.file, page, "--revision", "HEAD"),
                     ("compare", self.file, page, "--revision="),
                     ("compare", self.file, page, "--revision=HEAD", "--revision=HEAD"),
                     ("compare", self.file, page, "--revision=HEAD", "--revision=HEAD~1"),
                     ("compare", self.file, page, "--rev=HEAD"),
                     ("compare", self.file, other, page, "--revision=HEAD"),
                     ("compare", self.file, "--revision=HEAD"),
                     ("compare", self.file, "--html", "--revision=HEAD"),
                     ("compare", page, "--revision=HEAD"),
                     ("check", report, self.baseline, "--revision=HEAD"),
                     ("check", report, self.baseline, page, "--revision=HEAD"),
                     ("update", report, target, "--revision=HEAD")):
            with self.subTest(args=args):
                done = self.run_script(*args)

                self.assert_wrong_call(done)
                self.assertEqual([], pages_below(self.directory.name))
                self.assertFalse(os.path.exists(target))

    def test_the_usage_names_the_call_with_one_file_behind_the_call_with_two(self):
        done = self.run_script()

        self.assertEqual(2, done.returncode)
        self.assertTrue(done.stderr.startswith(USAGE), done.stderr)
        lines = done.stderr.split("\n")
        self.assertLess(lines.index(USAGE_OF_THE_PAGE[1].rstrip("\n")), lines.index(USAGE_OF_GIT.rstrip("\n")))


@unittest.skipIf(os.name == "nt", "the README shows the two calls for a shell of POSIX")
class CallsOfTheReadmeTest(InARepository):
    """The two calls the README shows are run as they stand there: by a shell, in the repository,
    with the script beside the baseline file."""

    def setUp(self):
        super().setUp()
        with open(os.path.join(SCRIPTS, "README.md"), encoding="utf-8") as handle:
            readme = handle.read()
        self.assertEqual(1, readme.count("\n" + README_SECTION + "\n"))
        self.section = readme.split("\n" + README_SECTION + "\n", 1)[1].split("\n## ", 1)[0]
        self.calls = self.section.split("```sh\n", 1)[1].split("```", 1)[0].splitlines()
        shutil.copyfile(os.path.join(SCRIPTS, SCRIPT), os.path.join(self.repository, SCRIPT))
        # python3 of the calls is the Python that runs these tests
        programs = self.path("programs")
        os.mkdir(programs)
        with open(os.path.join(programs, "python3"), "w", encoding="utf-8") as handle:
            handle.write("#!/bin/sh\nexec %s \"$@\"\n" % shlex.quote(sys.executable))
        os.chmod(os.path.join(programs, "python3"), 0o755)
        self.shell = dict(self.environment, PATH=programs + os.pathsep + self.environment["PATH"])
        self.commit(line(ALPHA, "kept"), line(ALPHA, "taken out by the last rewrite"), message="the first state")
        self.commit(line(ALPHA, "kept"), line(ALPHA, "put in by the last rewrite"), message="the last rewrite")
        self.commit("something else", name="another-file.txt", message="a commit that leaves the file as it is")
        self.written = os.path.join(self.repository, "baseline-diff.html")

    def call(self, text):
        done = subprocess.run(["sh", "-c", text], cwd=self.repository, env=self.shell, capture_output=True, text=True)
        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stdout)
        return done.stdout

    def test_the_readme_shows_the_two_calls(self):
        self.assertEqual([CALL_AGAINST_THE_LAST_COMMIT, CALL_AGAINST_THE_COMMIT_BEFORE_THE_LAST_REWRITE], self.calls)

    def test_the_first_call_shows_a_rewrite_that_is_not_committed_yet(self):
        self.put(line(ALPHA, "kept"), line(ALPHA, "put in by the last rewrite"), line(BETA, "not committed yet"))

        printed = self.call(self.calls[0])

        self.assertIn("older: mutation-baseline.txt at HEAD: 2 detected mutants\n", printed)
        self.assertIn("compare: 0 no longer in the file, 1 new in the file\n", printed)
        self.assertEqual([(BETA, [("new in the file", line(BETA, "not committed yet"))])],
                         self.read_page(self.written).groups)

    def test_the_second_call_shows_what_the_last_rewrite_changed(self):
        """The last commit left the file as it is, so the page against it would show nothing."""
        printed = self.call(self.calls[1])

        self.assertIn("compare: 1 no longer in the file, 1 new in the file\n", printed)
        self.assertEqual([(ALPHA, [("new in the file", line(ALPHA, "put in by the last rewrite")),
                                   ("no longer in the file", line(ALPHA, "taken out by the last rewrite"))])],
                         self.read_page(self.written).groups)
        self.assertIn("compare: 0 no longer in the file, 0 new in the file\n", self.call(self.calls[0]))

    def workflows(self):
        """The two workflows of the section: the steps that use the action, then the step that calls
        the script."""
        workflows = [part.split("```", 1)[0] for part in self.section.split("```yaml\n")[1:]]
        self.assertEqual(2, len(workflows))
        return workflows

    def test_the_readme_shows_the_lines_of_a_workflow_with_the_merge_base(self):
        """No test runs these lines: what git does for them is the test of the merge base above. The
        merge base is a line of its own, so that a git that cannot give it ends the step there."""
        with_the_action, with_the_script = self.workflows()
        merge_base = "    base=\"$(git merge-base \"origin/${GITHUB_BASE_REF}\" HEAD)\"\n"
        for name, workflow, said in (
                ("the action", with_the_action, "    ref: ${{ github.event.pull_request.head.sha }}\n"),
                ("the action", with_the_action, "    fetch-depth: 0\n"),
                ("the action", with_the_action, merge_base),
                ("the script", with_the_script, merge_base),
                ("the script", with_the_script, " --revision=\"${base}\"\n")):
            with self.subTest(workflow=name, said=said):
                self.assertIn(said, workflow)

    def test_the_readme_shows_the_steps_that_give_the_merge_base_to_the_mode_compare_of_the_action(self):
        """No test runs these steps here: the job action of the CI calls the mode compare with a
        revision. The step before the action writes the merge base as its output, and the action reads
        that output as its input revision."""
        with_the_action = self.workflows()[0]
        for said in ("  id: base\n", "    echo \"sha=${base}\" >> \"${GITHUB_OUTPUT}\"\n",
                     "  uses: astrapi69/mutation-ratchet@", "    mode: compare\n",
                     "    baseline: mutation-baseline.txt\n", "    revision: ${{ steps.base.outputs.sha }}\n",
                     "    artifact-name: baseline-diff\n"):
            with self.subTest(said=said):
                self.assertIn(said, with_the_action)
        self.assertLess(with_the_action.index("    base=\"$(git merge-base"),
                        with_the_action.index("    echo \"sha=${base}\""))
        self.assertNotIn("report:", with_the_action)


if __name__ == "__main__":
    unittest.main()
