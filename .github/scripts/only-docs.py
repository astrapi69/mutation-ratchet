"""Whether a change touches documentation only: the question the workflow CI asks before its jobs.

    python3 -I .github/scripts/only-docs.py <older commit> <newer commit>

prints one line, made for GITHUB_OUTPUT: only-docs=true when at least one file differs between the
two commits and every file that differs is documentation, and only-docs=false in every other case,
among them a commit git does not know, a call without two commits and a git that cannot be run. It
always ends with 0 and says on standard error what it found. So where it is wrong, it says false,
and with false every job of the workflow runs.

Documentation is a file that no job reads but the tests of the script on Linux and the formatting
check of the Gradle build, which the workflow runs for such a change: a Markdown file at the top
of the repository (README.md, CHANGELOG.md, RELEASING.md), and everything under docs/ apart from
the example pages under docs/examples/, which a test holds byte for byte on Linux and on Windows.
Every commit between the two counts, and a renamed file counts under both its names.
"""
import os
import subprocess
import sys


def documentation(path):
    if "/" not in path:
        return path.endswith(".md")
    return path.startswith("docs/") and not path.startswith("docs/examples/")


def changed(older, newer):
    """The paths that differ between the two commits, or None where git does not say."""
    for revision in (older, newer):
        # git would read such a word as an option, and an empty one names no commit
        if not revision or revision.startswith("-"):
            print("only-docs: %r names no commit" % revision, file=sys.stderr)
            return None
    try:
        done = subprocess.run(["git", "diff", "--name-only", "--no-renames", "-z", older, newer, "--"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError as error:
        print("only-docs: git cannot be run: %s" % error, file=sys.stderr)
        return None
    if done.returncode != 0:
        said = done.stderr.decode("utf-8", "replace").strip()
        print("only-docs: git does not say what differs between %r and %r (git: %s)" % (older, newer, said),
              file=sys.stderr)
        return None
    return [os.fsdecode(path) for path in done.stdout.split(b"\0") if path]


def only_docs(args):
    if len(args) != 2:
        print("only-docs: called without two commits", file=sys.stderr)
        return False
    paths = changed(*args)
    if paths is None:
        return False
    if not paths:
        print("only-docs: no file differs", file=sys.stderr)
        return False
    names = ", ".join(repr(path) for path in paths)
    for path in paths:
        if not documentation(path):
            print("only-docs: %r is no documentation; what differs: %s" % (path, names), file=sys.stderr)
            return False
    print("only-docs: all that differs is documentation: %s" % names, file=sys.stderr)
    return True


if __name__ == "__main__":
    print("only-docs=" + ("true" if only_docs(sys.argv[1:]) else "false"))
