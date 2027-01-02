"""A ratchet for mutation testing: the detected mutants of a run against a file in the repository.

Usage: mutation-ratchet.py check <mutations.xml> <baseline file>
       mutation-ratchet.py update <mutations.xml> <baseline file>
       mutation-ratchet.py check <mutants folder> <baseline file>
       mutation-ratchet.py update <mutants folder> <baseline file>
       mutation-ratchet.py check <report> <baseline file> [strict|lenient] --html[=<file>]
       mutation-ratchet.py compare <older baseline file> <newer baseline file> --html=<file>
       mutation-ratchet.py compare <baseline file> --html=<file> [--revision=<revision>]

The report is what the mutation testing tool left of its run. A file is read as the XML report of
PIT (mutations.xml), a folder as the folder mutmut works in (mutants in the project).

The baseline file holds one line per detected mutant of the last accepted run, for PIT:
class | method | mutator | description. The line number is left out, so that code moving up
or down does not look like a new mutant. A mutant that occurs twice is two lines. Lines that
start with # and empty lines are ignored.

check fails with 1 when the detected mutants of the report are not exactly the lines of the
file, and says for every difference what it is: a mutant that is no longer detected, one that
is gone from the report, or a new detected one the file does not hold yet. It demands
equality, not only "nothing lost": otherwise new code would never be protected, and a removed
line in a pull request is what the reviewer sees. check never writes the baseline file. When new
detected lines differ from lines of the file only in the number javac gives a lambda, check says
how many. A letter the console of the platform cannot show is printed as its number, unless the
caller asked Python for something else (PYTHONIOENCODING).

update rewrites the file from the report. That is the deliberate act of accepting a new state.
It writes UTF-8 with a line feed after every line, on every platform.

Both fail with 2 when they cannot do their work: a wrong call, a report or a file that cannot
be read, a report without mutants, an error the script does not expect. 1 is the code of a
difference alone, but for a Python too old to read the script, see below.

The script needs Python 3.8 or newer. On Python 3.5 to 3.7 every call ends with 2 and one line
that says so, before it reads or writes anything. A Python older than 3.5 cannot read the script
and ends every call with a syntax error and 1.

When GITHUB_STEP_SUMMARY names a file, as GitHub Actions does for every step, both append a
short Markdown section to it, the job summary: check its counts and a table of the changed
mutants (at most 200 rows, the log holds the rest), update the number of lines it wrote. A
summary that cannot be written is said on standard error and changes neither the exit code nor
the log. Without the variable nothing is written.

With --html, check also writes an HTML page of what it found (#90): at its top the figures of
the report, of the file and of each kind of change, and a bar of their shares, then the
sentences of the log, and every changed mutant with its kind of change, under the class or the
module its line begins with; such a part folds, and beside its name stand the counts of its
kinds. The page follows the light or the dark colours of the reader's system. It is one file
that stands alone, without a script and without anything it would load, and the same call on
the same files writes the same bytes. --html=<file> names the file;
--html alone writes mutation-ratchet.html beside the report, for a folder of mutmut beside the
folder and never inside it. The word behind --html is never its file. check prints and returns
what it does without the option. A page that cannot be written is said on standard error and
changes neither the exit code nor the log, and a check that ends with 2 writes none. The script
makes no folder, and it never writes the page over the baseline file or the report, nor into
the folder of mutmut: such a call ends with 2.

compare writes the same page for two baseline files: the lines the newer file no longer holds
and its new ones. It reads no report, so it cannot tell a mutant that is no longer detected from
one that is gone from the report. It reads each file as check reads the baseline file, ends with
0 when it wrote the page, with or without a difference, and with 2 when it cannot read a file or
write the page. It writes no job summary.

With one file, compare takes the older state from git: the file as the repository it lies in
holds it at a revision, against the file as it is now. The revision is HEAD unless
--revision=<revision> names another; it names one commit, by whatever git reads as one: an id, a
branch, a tag, a word such as HEAD~1. The page names the revision as the caller gave it. The
script calls git without a shell, from the folder of the file, and reads what git holds as it
reads a file. The repository is the one around the file, also where git started the call from a
hook and named a repository to it (GIT_DIR). git 2.30.0 or later is needed, the version in which
git rev-parse learned --end-of-options. On Windows the script calls the git.exe of a folder of
PATH, never one of the current directory. The call ends with 2 and writes no page when git cannot
be run, when git reads no repository around the file, when git knows no commit of that name,
when the revision does not name one commit, as a range does, and when the commit holds no file
at that place: nothing, a folder, a link or a submodule. Where the repository holds only a part
of its history, as a checkout of GitHub Actions does unless its fetch-depth says otherwise, the
message for a commit git does not know says so.

An option is a word that starts with --, at any place behind the mode. A file whose name starts
with -- is given with a path in front, such as ./--name. --revision always has a value.

mutmut writes no report. What a run leaves is its folder: for every source file a copy that
holds each function once as it is and once for each mutant, and beside it a result file
(<source file>.meta) with the exit code of the test run of each mutant. The line of a mutant is
there: module | function | the lines the mutant changes => what it makes of them. Neither the
number mutmut gives a mutant nor a line number is in it: mutmut numbers the mutants of a function
as it meets them, so a new line of code renumbers every mutant behind it, and code that moves up
or down or is indented anew would look like new mutants. A comment is no part of a line, and one
blank stands wherever white space stands, inside a text of the code too. Two mutants that change
the same line of a function in the same way are one line twice: they are counted and not told
apart. A mutant mutmut wrote without a change has nothing on either side of the arrow.

Detected is a mutant of mutmut that was killed, ran into the time limit, failed the type check
or made the test run crash. Not detected is one that survived, has no test, was skipped, was
interrupted or is suspicious, which is what mutmut calls every exit code it does not know. The
table is that of mutmut 3.10.0. The folder of a run that did not check every mutant ends both
commands with 2.

mutmut goes on in its folder from run to run, and it gives "no tests" to the mutants of a
function that was renamed or added while no test file changed; only a run that starts from an
empty folder finds their tests. update would leave such mutants out without a word, so both
commands say how many mutants have no test whenever there is one, and how many were interrupted:
mutmut does not check a mutant again that has a result. Accept a state only from a run that
started from an empty folder; that is also the run that holds nothing of a source file that was
deleted since.
"""
import sys

# The oldest Python the script runs on. It calls what Python has since 3.7 (sys.stdout.reconfigure,
# capture_output of subprocess.run) and since 3.8 (end_lineno of a node). The version is asked
# here, before the other modules are loaded and before anything else is done, so that Python 3.5
# to 3.7 ends with 2 and says why. Without the question Python 3.6 ended every call with a
# traceback and 1, the code of a difference, and Python 3.7 read no folder of mutmut (run
# 53145146508 of the workflow CI, 2027-01-01, in the images python:3.6 and python:3.7 of Docker
# Hub; in python:3.8 the same run passed every test). The question does not reach a Python older
# than 3.5: such a Python cannot read this file, which has a starred item in a list (in git,
# below) and, for Python 2, print with file=, and ends with a syntax error and 1 before a line of
# the file runs (run 53269916159, 2027-01-02, in the images python:3.4 and python:2.7).
OLDEST_PYTHON = (3, 8)
if sys.version_info < OLDEST_PYTHON:
    print("mutation-ratchet.py: needs Python %d.%d or newer, this is Python %d.%d"
          % (OLDEST_PYTHON + tuple(sys.version_info[:2])), file=sys.stderr)
    sys.exit(2)

import ast
import html
import io
import json
import os
import re
import subprocess
import tokenize
import traceback
import unicodedata
import warnings
import xml.etree.ElementTree as ET
from collections import Counter, namedtuple
from pathlib import Path

USAGE = ("usage: mutation-ratchet.py check|update <mutations.xml> <baseline file>\n"
         "       mutation-ratchet.py check|update <mutants folder> <baseline file>\n"
         "       <mutations.xml> is the XML report of PIT, <mutants folder> the folder mutmut works in\n"
         "       [strict|lenient]  strictness of check (default strict): lenient fails only on\n"
         "       a mutant that is no longer detected; deletions and newly detected mutants\n"
         "       are reported as information, not as a failure\n"
         "       [--html[=<file>]]  check also writes an HTML page of what changed: to <file>, or\n"
         "       without a file to mutation-ratchet.html beside the report\n"
         "       mutation-ratchet.py compare <older baseline file> <newer baseline file> --html=<file>\n"
         "       writes an HTML page of the lines the newer file no longer holds and of its new ones\n"
         "       mutation-ratchet.py compare <baseline file> --html=<file> [--revision=<revision>]\n"
         "       writes that page for one file: the file as its repository of git holds it at the\n"
         "       revision (default HEAD) is the older state, the file as it is now the newer one")
# What depends on the tool that wrote the report: the call a message names for a rewrite, the head of
# a written file, and the columns the job summary shows of a line
Tool = namedtuple("Tool", "rewrite header columns")
PIT = Tool(
    "mutation-ratchet.py update <mutations.xml> %s",
    "# The detected mutants of the last accepted PIT run, one per line:\n"
    "# class | method | mutator | description\n"
    "# mutation-ratchet (https://github.com/astrapi69/mutation-ratchet) fails when the detected mutants of a run\n"
    "# are not these lines. Do not edit by hand. Rewrite with:\n"
    "# mutation-ratchet.py update <mutations.xml> <this file>\n",
    ("Class", "Method", "Mutator", "Description"))
MUTMUT = Tool(
    "mutation-ratchet.py update <mutants folder> %s",
    "# The detected mutants of the last accepted mutmut run, one per line:\n"
    "# module | function | the lines the mutant changes => what it makes of them\n"
    "# mutation-ratchet (https://github.com/astrapi69/mutation-ratchet) fails when the detected mutants of a run\n"
    "# are not these lines. Do not edit by hand. Rewrite with:\n"
    "# mutation-ratchet.py update <mutants folder> <this file>\n",
    ("Module", "Function", "Mutant"))
# The number javac gives a lambda's method: lambda$<method>$<n>, and lambda$<method>$<hash>$<n>
# for a serializable lambda. javac counts it per class (JDK 23 and older) or per enclosing method
# name (JDK 24 and newer), so a lambda inserted before others renames the later ones (#77).
LAMBDA_NUMBER = re.compile(r"(lambda\$[^ |]*?)\$[0-9]+(?![0-9A-Za-z_$])")
LAMBDA_HINT = ("ratchet: %d new and detected differ from a line of the file only in a lambda's number; "
               "javac renumbers lambdas when one is inserted or removed before others, or when javac "
               "moves from 23 to 24; see which lambdas were renamed before you rewrite the file")
# The rows of the table in the job summary; GitHub takes at most 1 MiB of summary per step (#75)
SUMMARY_ROWS = 200
# The name mutmut gives a mutant: <module>.x_<function>__mutmut_<n>, and for a method
# <module>.x<separator><class><separator><method>__mutmut_<n>. The separator is the letter U+01C1.
MUTANT = re.compile("(.+)\\.((?:x_|x\u01c1(.+)\u01c1)(.+))__mutmut_[0-9]+")
# The exit codes of the test run of a mutant, as mutmut 3.10.0 reads them (status_by_exit_code in
# its stats.py): killed (1, 3), timeout (36, 24, -24, 152, 255), caught by type check (37),
# segfault (-11, -9)
DETECTED = frozenset((1, 3, 36, 24, -24, 152, 255, 37, -11, -9))
# No tests (5, 33): not detected, and counted for a sentence of its own
NO_TESTS = frozenset((5, 33))
NO_TESTS_NOTE = "%d of the mutants that are not detected have no test (mutmut: no tests)"
# Check was interrupted by user (2): not detected, and counted for a sentence of its own. It is a
# result and not a mutant the next run checks: mutmut 3.10.0 checks no mutant again that has one.
INTERRUPTED = frozenset((2,))
INTERRUPTED_NOTE = "%d of the mutants that are not detected were interrupted (mutmut: check was interrupted by user)"
# What frees a folder of the result files an earlier run left in it
FROM_AN_EMPTY_FOLDER = "; if mutmut went on in the folder of an earlier run, start it from an empty folder"
# The page check writes beside the report when --html names no file (#90)
PAGE_NAME = "mutation-ratchet.html"
# The style of a page, inside it: the page loads nothing. The kind of a change stands in words in
# its row and a count stands as a number beside its name; the colour of a row, its sign and the bar
# only repeat them (WCAG 2.2, 1.4.1 Use of Color). The colours are named once, for a light screen
# and for a dark one, and the page takes the ones the reader's system asks for.
PAGE_STYLE = (
    ":root { color-scheme: light dark; --page: #ffffff; --text: #1f2328; --soft: #59636e; --edge: #d1d9e0; "
    "--head: #f6f8fa; --kept: #8c959f; --lost: #cf222e; --lost-row: #ffebe9; --gone: #9a6700; "
    "--gone-row: #fff8c5; --new: #1a7f37; --new-row: #dafbe1; }\n"
    "@media (prefers-color-scheme: dark) {\n"
    ":root { --page: #0d1117; --text: #f0f6fc; --soft: #9198a1; --edge: #3d444d; --head: #151b23; "
    "--kept: #656c76; --lost: #f85149; --lost-row: #3c1618; --gone: #d29922; --gone-row: #362a08; "
    "--new: #3fb950; --new-row: #12301b; }\n"
    "}\n"
    "body { background: var(--page); color: var(--text); font-family: system-ui, sans-serif; line-height: 1.5; "
    "margin: 2em auto; max-width: 75em; padding: 0 1em; }\n"
    "h1 { font-size: 1.6em; margin: 0 0 0.8em; }\n"
    "dl.figures { display: flex; flex-wrap: wrap; gap: 0.8em; margin: 0 0 1em; }\n"
    "div.figure { border: 1px solid var(--edge); border-radius: 0.5em; border-top: 0.3em solid var(--kept); "
    "display: flex; flex: 1 1 9em; flex-direction: column; justify-content: space-between; padding: 0.6em 0.9em; }\n"
    "div.figure.lost { border-top-color: var(--lost); }\n"
    "div.figure.gone { border-top-color: var(--gone); }\n"
    "div.figure.new { border-top-color: var(--new); }\n"
    "dt { color: var(--soft); font-size: 0.85em; }\n"
    "dd { font-size: 1.8em; font-weight: 600; margin: 0; }\n"
    "svg.bar { border-radius: 0.3em; display: block; height: 0.8em; margin: 0 0 1.5em; width: 100%; }\n"
    "rect.kept { fill: var(--kept); }\n"
    "rect.lost { fill: var(--lost); }\n"
    "rect.gone { fill: var(--gone); }\n"
    "rect.new { fill: var(--new); }\n"
    "details { border: 1px solid var(--edge); border-radius: 0.5em; margin-top: 1.2em; overflow: hidden; }\n"
    "summary { background: var(--head); cursor: pointer; padding: 0.5em 0.9em; }\n"
    "h2 { display: inline; font-size: 1em; }\n"
    "span.tally { color: var(--soft); font-size: 0.85em; margin-left: 0.8em; }\n"
    "span.lost { color: var(--lost); }\n"
    "span.gone { color: var(--gone); }\n"
    "span.new { color: var(--new); }\n"
    "code { font-family: ui-monospace, monospace; overflow-wrap: anywhere; white-space: pre-wrap; }\n"
    "table { border-collapse: collapse; width: 100%; }\n"
    "th, td { border-top: 1px solid var(--edge); padding: 0.35em 0.9em; text-align: left; vertical-align: top; }\n"
    "th { color: var(--soft); font-size: 0.85em; }\n"
    "th:first-child, td:first-child { border-left: 0.3em solid transparent; }\n"
    "td:first-child { white-space: nowrap; }\n"
    "tr.lost td { background: var(--lost-row); }\n"
    "tr.gone td { background: var(--gone-row); }\n"
    "tr.new td { background: var(--new-row); }\n"
    "tr.lost td:first-child { border-left-color: var(--lost); }\n"
    "tr.gone td:first-child { border-left-color: var(--gone); }\n"
    "tr.new td:first-child { border-left-color: var(--new); }\n"
    "tr.lost td:first-child::before { content: \"\\2212\\00a0\"; }\n"
    "tr.gone td:first-child::before { content: \"\\2212\\00a0\"; }\n"
    "tr.new td:first-child::before { content: \"+\\00a0\"; }\n"
    "footer { color: var(--soft); font-size: 0.85em; margin-top: 2em; }\n")
# How wide the bar of a page is, in its own units: the shares are whole parts of it
BAR = 1000
# The last line of a page: the tool by its name and its address as text. The page holds no link,
# as it holds nothing else a click or a load would follow.
PAGE_FOOT = "<footer>Written by mutation-ratchet, https://github.com/astrapi69/mutation-ratchet</footer>\n"
# The kinds of change a page names, those of a check and those of compare, each with the class of
# its row
KINDS = {"no longer detected": "lost", "gone from the report": "gone", "new and detected": "new",
         "no longer in the file": "gone", "new in the file": "new"}
# What two versions of a baseline file cannot say
COMPARE_LIMIT = ("A baseline file holds detected mutants only: two versions of it show that a mutant is no longer "
                 "in the file, and not whether it is no longer detected or gone from the report")
# The id of an object, as git prints it: 40 digits, 64 in a repository of SHA-256
OBJECT_ID = re.compile("[0-9a-f]{40}(?:[0-9a-f]{24})?")
# What is added to the message for a commit git does not know when the repository holds only a part
# of its history: the checkout of GitHub Actions fetches one commit unless fetch-depth says otherwise
SHALLOW = ("; the repository is shallow, it holds only a part of its history: fetch the commit first, in GitHub "
           "Actions with fetch-depth: 0 for actions/checkout")
# The variables with which git names a repository, its work tree, its index or its objects to the
# commands it starts, a hook among them: what git rev-parse --local-env-vars of git 2.53.0 lists,
# without the two that carry the configuration of the call (GIT_CONFIG_PARAMETERS, GIT_CONFIG_COUNT).
# git clears the same names and keeps the same two when it starts a command in another repository
# (prepare_other_repo_env in run-command.c of git 2.53.0)
PLACES_OF_GIT = frozenset((
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG", "GIT_OBJECT_DIRECTORY", "GIT_DIR", "GIT_WORK_TREE",
    "GIT_IMPLICIT_WORK_TREE", "GIT_GRAFT_FILE", "GIT_INDEX_FILE", "GIT_NO_REPLACE_OBJECTS", "GIT_REPLACE_REF_BASE",
    "GIT_PREFIX", "GIT_SHALLOW_FILE", "GIT_COMMON_DIR"))


def stop(message):
    print(message, file=sys.stderr)
    sys.exit(2)


def span(text):
    """The text as a Markdown code span, which GitHub renders as it is: no mention, emoji, link or
    math. The fence is one backtick longer than the longest run of backticks in the text, with a
    space inside it where the text starts or ends with a backtick. No text is no span."""
    if not text:
        return ""
    fence = "`" * (max((len(run) for run in re.findall("`+", text)), default=0) + 1)
    pad = " " if text[0] == "`" or text[-1] == "`" else ""
    return fence + pad + text + pad + fence


def cell(text):
    """The text as a cell of a table: a code span with every pipe escaped, as GFM tables need it."""
    return span(text.replace("|", "\\|"))


def fields(line, count):
    """The fields of a mutant line, as many as the tool that wrote the report gives a line; a pipe
    in the last one stays in it, and a line with fewer fields gets empty ones."""
    parts = [part.strip() for part in line.split("|", count - 1)]
    return parts + [""] * (count - len(parts))


def paragraphs(notes):
    """The sentences about the report, each as a paragraph of the job summary."""
    return "".join(note + ".\n\n" for note in notes)


def summarise(text):
    """Appends the text to the job summary of the step, when GitHub Actions names its file."""
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    try:
        data = text.encode("utf-8")
        with open(path, "ab") as handle:
            handle.write(data)
    except (OSError, UnicodeError) as error:
        print("cannot write the job summary %s: %s" % (path, error), file=sys.stderr)


def check_summary(tool, strictness, counted, notes, counts, pairs, rows, path):
    """The job summary of a check with a difference: rows are (change, line) in the order of the log."""
    lenient = strictness == "lenient"
    text = "### Mutation ratchet: check, %s\n\n%s. %s%s.\n\n" % (
        strictness, counted, counts, "; only no longer detected fails the check" if lenient else "")
    text += paragraphs(notes)
    if pairs:
        text += (LAMBDA_HINT % pairs)[len("ratchet: "):] + ".\n\n"
    text += "| Change | %s |\n|%s\n" % (" | ".join(tool.columns), " --- |" * (len(tool.columns) + 1))
    for change, line in rows[:SUMMARY_ROWS]:
        if lenient and change != "no longer detected":
            change += " (information)"
        text += "| %s | %s |\n" % (change, " | ".join(cell(field) for field in fields(line, len(tool.columns))))
    if len(rows) > SUMMARY_ROWS:
        text += "\nand %d more, see the step log.\n" % (len(rows) - SUMMARY_ROWS)
    text += "\nIf this is the intended state, rewrite the file and commit it: %s.\n\n" % span(tool.rewrite % path)
    return text


def code(text):
    """A value from outside as an element of a page: a line, the name of a file, a call. It is
    encoded for HTML, so that it is data on the page and never markup: a line of mutmut holds code
    of the project, and a description of PIT any text."""
    return "<code>%s</code>" % html.escape(text)


def paragraph(words, *values):
    """A paragraph of a page: the words, with each value from outside as code where they have %s."""
    parts = html.escape(words).split("%s")
    return "<p>%s%s</p>\n" % ("".join(part + code(value) for part, value in zip(parts, values)), parts[-1])


def figures_of(figures):
    """The figures under the title of a page, as a list of terms: each is (what is counted, the
    count, the class of its kind or no class). No figures are no list."""
    if not figures:
        return ""
    return "<dl class=\"figures\">\n%s</dl>\n" % "".join(
        "<div class=\"%s\"><dt>%s</dt><dd>%s</dd></div>\n"
        % (("figure " + kind).strip(), html.escape(counted), html.escape(count)) for counted, count, kind in figures)


def bar_of(shares):
    """The bar under the figures: the shares side by side, each (what is counted, the count, the
    class of its kind) and as wide as its count is of all counts, in whole parts of BAR. The words
    of the bar name every share with its count, for a reader who does not see it. A share too small
    for a part has none, and counts of nothing are no bar."""
    total = sum(count for _, count, _ in shares)
    if not total:
        return ""
    parts, before = "", 0
    for _, count, kind in shares:
        start, end = BAR * before // total, BAR * (before + count) // total
        before += count
        if end > start:
            parts += "<rect class=\"%s\" x=\"%d\" y=\"0\" width=\"%d\" height=\"12\"/>\n" % (kind, start, end - start)
    return ("<svg class=\"bar\" role=\"img\" aria-label=\"%s\" viewBox=\"0 0 %d 12\" preserveAspectRatio=\"none\">\n"
            "%s</svg>\n" % (html.escape(", ".join("%d %s" % (count, counted) for counted, count, _ in shares)),
                            BAR, parts))


def page(title, said, rows, closing="", figures=(), shares=()):
    """The text of a page: its title, the figures and the bar of the shares, the paragraphs before
    the changed lines, the lines, and the paragraphs behind them.

    rows are (change, mark, line) in the order of the log: the kind of the change in words, what is
    added to these words for this line, and the line. A line stands whole, as the file has it, under
    what it begins with, the class for PIT and the module for mutmut, as update groups the file.
    The groups are sorted and so are the lines of a group, and the kinds of one line keep the order
    of the log. Every row is on the page: a file has no limit as the job summary has one. A group is
    a part that folds and is open; beside its name stand the counts of its kinds, in the order of
    the log.

    The page is one file that stands alone: its style inside it, no script and nothing it would
    load. It holds nothing that changes from run to run, so the same call writes the same text.
    """
    groups = {}
    for row in rows:
        groups.setdefault(row[2].split(" | ", 1)[0], []).append(row)
    lines = ""
    for group in sorted(groups):
        counts = {}
        for change, mark, _ in groups[group]:
            counts[change, mark] = counts.get((change, mark), 0) + 1
        tally = ", ".join("<span class=\"%s\">%d %s</span>" % (KINDS[change], count, html.escape(change + mark))
                          for (change, mark), count in counts.items())
        lines += ("<details open>\n<summary><h2>%s</h2> <span class=\"tally\">%s</span></summary>\n"
                  "<table>\n<thead>\n<tr><th>Change</th><th>Mutant</th></tr>\n</thead>\n<tbody>\n"
                  % (code(group), tally))
        for change, mark, line in sorted(groups[group], key=lambda row: row[2]):
            lines += "<tr class=\"%s\"><td>%s</td><td>%s</td></tr>\n" % (
                KINDS[change], html.escape(change + mark), code(line))
        lines += "</tbody>\n</table>\n</details>\n"
    return ("<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            "<meta name=\"color-scheme\" content=\"light dark\">\n"
            "<title>%s</title>\n<style>\n%s</style>\n</head>\n<body>\n<h1>%s</h1>\n%s%s%s%s%s%s</body>\n</html>\n"
            % (html.escape(title), PAGE_STYLE, html.escape(title), figures_of(figures), bar_of(shares), said, lines,
               closing, PAGE_FOOT))


def write_page(path, text):
    """Writes a page and returns the error that kept it from being written, or None.

    UTF-8 with a line feed after every line, on every platform. The whole text is encoded before
    the file is opened, so a page that is there stays as it is when a letter cannot be written. A
    file that is there is written anew, and no folder is made.
    """
    try:
        data = text.encode("utf-8")
        with open(path, "wb") as handle:
            handle.write(data)
    except (OSError, UnicodeError) as error:
        return error
    return None


def same_file(one, other):
    """Whether two paths name one file: by the file itself where both are there, which a second
    name of a file and a link to it are too, and by the names where one of them is not."""
    try:
        return os.path.samefile(one, other)
    except (OSError, ValueError):
        return os.path.normcase(os.path.realpath(one)) == os.path.normcase(os.path.realpath(other))


def keep(page_file, files, report=None):
    """Ends the call with 2 when the page would be written over a file the call reads, or into the
    report where that is a folder: files are (what the file is, its path). The page never takes the
    place of a file of the run, and what mutmut does with a file it does not know in its folder is
    not measured. Nothing is read or written before."""
    for what, path in files:
        if same_file(page_file, path):
            stop("will not write the HTML page over the %s %s" % (what, path))
    if report is not None and os.path.isdir(report):
        folder = os.path.dirname(os.path.realpath(page_file))
        while True:
            if same_file(folder, report):
                stop("will not write the HTML page %s into the folder of the report %s" % (page_file, report))
            if folder == os.path.dirname(folder):
                break
            folder = os.path.dirname(folder)


def mutant_line(mutation):
    """The line of a mutant of PIT: class | method | mutator without its package | description.

    Without white space at its ends, as load_baseline reads a line: an empty first or last field
    would otherwise leave the space of the separator there, and the written line would not be the
    line that is read.
    """
    def text(tag):
        return " ".join((mutation.findtext(tag) or "").split())
    return " | ".join((text("mutatedClass"), text("mutatedMethod"),
                       text("mutator").rsplit(".", 1)[-1], text("description"))).strip()


def read_pit(path):
    """Two counters of mutant lines of a report of PIT: every mutant, and the detected ones."""
    try:
        mutations = ET.parse(path).getroot().findall("mutation")
    except (OSError, ET.ParseError, LookupError, ValueError) as error:
        stop("cannot read the report %s: %s" % (path, error))
    every, detected = Counter(), Counter()
    for mutation in mutations:
        line = mutant_line(mutation)
        every[line] += 1
        if mutation.get("detected") == "true":
            detected[line] += 1
    return every, detected


def exit_codes(meta):
    """The exit code of each mutant of a result file of mutmut, by the name of the mutant."""
    data = meta.read_bytes()
    try:
        content = json.loads(data)
    except (ValueError, RecursionError) as error:
        raise ValueError("%s: %s" % (meta, error)) from error
    codes = content.get("exit_code_by_key") if isinstance(content, dict) else None
    if not isinstance(codes, dict):
        raise ValueError("%s holds no exit codes (exit_code_by_key)" % meta)
    for key, code in codes.items():
        if not MUTANT.fullmatch(key):
            raise ValueError("%s names the mutant %r, which is no name of the form "
                             "<module>.x_<function>__mutmut_<number>" % (meta, key))
        if code is not None and type(code) is not int:
            raise ValueError("%s holds %r as the exit code of %s" % (meta, code, key))
    return codes


def functions(source):
    """The functions of a source file by their names, each as its lines without their indentation
    and without their comments.

    A name is the one Python reads, which is its form NFKC. The lines are the ones Python counts:
    a carriage return ends a line as a line feed does, with or without one behind it (The Python
    Language Reference, 2.1.2 Physical lines), and a form feed does not.
    """
    data = source.read_bytes()
    try:
        text = re.sub("\r\n?", "\n", data.decode("utf-8-sig"))
        # What Python warns of in the code of the project is not the reader's to say
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(text)
            comments = [token.start for token in tokenize.generate_tokens(io.StringIO(text).readline)
                        if token.type == tokenize.COMMENT]
    except (SyntaxError, ValueError, tokenize.TokenError, RecursionError, MemoryError) as error:
        raise ValueError("%s: %s" % (source, error)) from error
    rows = text.split("\n")
    for row, column in comments:
        rows[row - 1] = rows[row - 1][:column]
    return {node.name: [row.strip() for row in rows[node.lineno - 1:node.end_lineno]]
            for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}


def renamed(lines, name, function):
    """The lines of a function with the name of the function in the place of the name mutmut gave
    this copy of it: in the first line that holds it, which need not be the line of the def."""
    for number, line in enumerate(lines):
        if name in line:
            return lines[:number] + [line.replace(name, function, 1)] + lines[number + 1:]
    return lines


def changed(old, new):
    """The lines of a function from the first to the last one a mutant changes, and what the mutant
    makes of them, each as one line."""
    shorter = min(len(old), len(new))
    start = 0
    while start < shorter and old[start] == new[start]:
        start += 1
    end = 0
    while end < shorter - start and old[-1 - end] == new[-1 - end]:
        end += 1
    return " ".join(old[start:len(old) - end]), " ".join(new[start:len(new) - end])


def mutmut_line(key, found, source):
    """The line of a mutant of mutmut: module | function | the lines it changes => what it makes of
    them.

    With one blank wherever blanks stand and none at its ends, as load_baseline reads a line: a
    mutant that only adds lines or only takes lines away has an empty side, and the written line
    would otherwise not be the line that is read. Both sides are empty for a mutant that is its
    function unchanged: mutmut 3.10.0 writes one where it adds one to a float too large to change
    by that.
    """
    module, mangled, owner, function = MUTANT.fullmatch(key).groups()
    # mutmut keeps a name as the source file writes it, Python reads it in the form NFKC
    copies = [(copy, unicodedata.normalize("NFKC", copy))
              for copy in (mangled + "__mutmut_orig", key[len(module) + 1:])]
    if any(read not in found for _, read in copies):
        raise ValueError("%s holds no function for the mutant %s%s" % (source, key, FROM_AN_EMPTY_FOLDER))
    before, after = changed(*(renamed(found[read], copy, function) for copy, read in copies))
    name = owner + "." + function if owner else function
    return " ".join(("%s | %s | %s => %s" % (module, name, before, after)).split())


def result_files(folder):
    """The result files of mutmut below a folder, in the order of their paths. A folder below it
    that cannot be listed is an error: the mutants of its files would otherwise be missing from the
    report without a word."""
    def refuse(error):
        raise error
    # mutmut 3.10.0 mutates files that end with .py and names a result file after its source file
    return sorted(Path(directory, name) for directory, _, names in os.walk(folder, onerror=refuse)
                  for name in names if name.endswith(".py.meta"))


def read_mutmut(folder):
    """Two counters of mutant lines of the folder mutmut works in, every mutant and the detected
    ones, and three numbers: the mutants the run did not check, those mutmut found no test for and
    those whose check was interrupted."""
    every, detected, unchecked, untested, interrupted = Counter(), Counter(), 0, 0, 0
    try:
        results = result_files(folder)
        if not results:
            raise ValueError("the folder holds no result file of mutmut (<source file>.meta)")
        for meta in results:
            source = meta.with_suffix("")
            known = functions(source)
            for key, code in exit_codes(meta).items():
                line = mutmut_line(key, known, source)
                every[line] += 1
                if code is None:
                    unchecked += 1
                elif code in DETECTED:
                    detected[line] += 1
                elif code in NO_TESTS:
                    untested += 1
                elif code in INTERRUPTED:
                    interrupted += 1
    except (OSError, ValueError) as error:
        stop("cannot read the report %s: %s" % (folder, error))
    return every, detected, unchecked, untested, interrupted


def load_report(path):
    """Returns the tool that wrote the report, two counters of mutant lines, every mutant of the
    report and the detected ones, the words that count them, "<found> of <total> mutants detected
    (<percent>%)", and the sentences on the mutants without a test and on the interrupted ones,
    each only when there is such a mutant."""
    if os.path.isdir(path):
        tool = MUTMUT
        every, detected, unchecked, untested, interrupted = read_mutmut(path)
    else:
        tool, unchecked, untested, interrupted = PIT, 0, 0, 0
        every, detected = read_pit(path)
    if not every:
        stop("the report %s holds no mutants: nothing to compare" % path)
    total, found = sum(every.values()), sum(detected.values())
    if unchecked:
        stop("the report %s is not finished: %d of %d mutants are not checked; run mutmut again, from an empty "
             "folder if it leaves them unchecked" % (path, unchecked, total))
    counted = "%d of %d mutants detected (%d%%)" % (found, total, round(100 * found / total))
    print("report: " + counted)
    notes = [note % count for note, count in ((NO_TESTS_NOTE, untested), (INTERRUPTED_NOTE, interrupted)) if count]
    for note in notes:
        print("report: " + note)
    return tool, every, detected, counted, notes


def counted_lines(handle):
    """The lines of a baseline file that is open as text, counted: without the empty ones and those
    that start with #."""
    lines = [line.strip() for line in handle]
    return Counter(line for line in lines if line and not line.startswith("#"))


def baseline_lines(path):
    """The lines of a baseline file, counted."""
    with open(path, encoding="utf-8") as handle:
        return counted_lines(handle)


def program_of_git():
    """The name under which git is called: git, and on Windows the path of git.exe in the first
    folder of PATH that holds one. For a program that is named without a path, Windows looks in the
    current directory before it looks in PATH, so a file git.exe of the project the caller stands
    in would be run in place of git. A folder of PATH that is no full path is left out, since it
    would be read from the current directory too."""
    if os.name != "nt":
        return "git"
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        candidate = os.path.join(folder.strip("\""), "git.exe")
        if os.path.isabs(candidate) and os.path.isfile(candidate):
            return candidate
    raise FileNotFoundError("no folder of PATH holds git.exe")


def git(folder, *words):
    """Calls git from a folder: its exit code, what it printed, and the first line of what it said.

    git is called with its arguments as they are, without a shell. It reads nothing from the
    caller, and it says what it has to say in English whatever the language of the machine, as the
    script does. It finds the repository from the folder alone: the variables with which git names
    a repository to the commands it starts do not reach it, so that a call from a hook of git reads
    the repository around the file too. Raises OSError when git cannot be run.
    """
    environment = {name: value for name, value in os.environ.items() if name not in PLACES_OF_GIT}
    environment["LC_ALL"] = "C"
    done = subprocess.run([program_of_git(), "-C", folder, *words], stdin=subprocess.DEVNULL, capture_output=True,
                          env=environment)
    said = done.stderr.decode("utf-8", "replace").strip().splitlines()
    return done.returncode, done.stdout, " ".join(said[0].split()) if said else ""


def lines_at(path, revision):
    """The lines of a baseline file as the repository of git it lies in holds it at a revision,
    counted. Every case in which git does not give the file ends the call with 2 and says which.

    git is asked from the folder of the file for the file as ./<name>, so the repository is the
    one the file lies in and not the one the caller stands in. The revision is what the caller
    gave, and git alone reads it, as it is and behind --end-of-options, so that a word that starts
    with a hyphen is a revision and no option of git. Where git reads one revision in it, the
    script goes on with the id git printed: it asks for the commit of that id, which follows a tag
    to its commit, then for what that commit holds at the place of the file, and then for the
    file. Where git does not read one revision, the script asks what git reads instead: ids alone
    are a range or a commit that is shut out, and everything else is a name git does not know.
    A file is what git keeps as one; a folder, a link and a submodule are none, and what git holds
    of a link is the path it points to. The calls are among those git keeps stable for scripts
    (rev-parse, ls-tree, cat-file). What git holds is read as a file on the disk is: UTF-8, by its
    lines.
    """
    def cannot(reason):
        stop("cannot read the baseline file %s at the revision %s: %s" % (path, revision, reason))

    def shallow():
        return SHALLOW if git(folder, "rev-parse", "--is-shallow-repository")[1].strip() == b"true" else ""

    folder, file = os.path.dirname(path) or ".", "./" + os.path.basename(path)
    try:
        status, _, said = git(folder, "rev-parse", "--git-dir")
        if status:
            cannot("git reads no repository around the file (git: %s)" % said)
        status, printed, _ = git(folder, "rev-parse", "--verify", "--quiet", "--end-of-options", revision)
        named = printed.decode("utf-8", "replace").strip()
        if status or not OBJECT_ID.fullmatch(named):
            # git echoes --end-of-options where it is not asked to verify
            status, printed, said = git(folder, "rev-parse", "--end-of-options", revision)
            read = [word for word in printed.decode("utf-8", "replace").split() if word != "--end-of-options"]
            if not status and read and all(OBJECT_ID.fullmatch(word.lstrip("^")) for word in read):
                cannot("the revision does not name one commit")
            cannot("git knows no commit of that name%s%s" % (" (git: %s)" % said if said else "", shallow()))
        status, printed, _ = git(folder, "rev-parse", "--verify", "--quiet", named + "^{commit}")
        commit = printed.decode("utf-8", "replace").strip()
        if status or not OBJECT_ID.fullmatch(commit):
            cannot("git knows no commit of that name" + shallow())
        status, printed, said = git(folder, "ls-tree", "-z", commit, file)
        if status:
            cannot("git does not list what the commit holds (git: %s)" % said)
        # <mode> <kind> <id>, then a tab and the name; nothing where the commit has no such name
        entry = printed.split(b"\0")[0].partition(b"\t")[0].split()
        if len(entry) != 3:
            cannot("the revision does not hold the file")
        mode, kind, held = entry
        no_file = {b"tree": "a folder", b"commit": "a submodule"}.get(kind, "a link" if mode == b"120000" else "")
        if no_file:
            cannot("the revision holds %s at the place of the file" % no_file)
        status, printed, said = git(folder, "cat-file", "blob", held.decode("ascii", "replace"))
        if status:
            cannot("git does not give the file (git: %s)" % said)
    except OSError as error:
        cannot("git cannot be run: %s" % error)
    try:
        return counted_lines(io.TextIOWrapper(io.BytesIO(printed), encoding="utf-8"))
    except UnicodeDecodeError as error:
        cannot(error)


def load_baseline(path, tool):
    try:
        return baseline_lines(path)
    except (OSError, UnicodeDecodeError) as error:
        stop("cannot read the baseline file %s: %s\nmake it with: %s" % (path, error, tool.rewrite % path))


def renumbered(of_the_file, new):
    """How many new lines differ from a line of the file only in the number of a lambda.

    of_the_file are the lines the check misses, gone or no longer detected. The lines are compared
    with every lambda's number taken out; per such line, the smaller of the two counts are pairs.
    Two lines that are the same with their numbers cannot be on both sides, so only lines with a
    lambda pair up.
    """
    def without_numbers(lines):
        return Counter(LAMBDA_NUMBER.sub(r"\1$<n>", line) for line in lines)
    missed = without_numbers(of_the_file)
    return sum(min(count, missed[line]) for line, count in without_numbers(new).items())


def check_page(page_file, strictness, said, glance, rows=(), closing=""):
    """Writes the page of a check when the call asked for one: glance is its figures and the shares
    of its bar. A page that cannot be written is said on standard error and changes nothing else,
    as a job summary that cannot be written."""
    if page_file is None:
        return
    error = write_page(page_file, page("Mutation ratchet: check, %s" % strictness, said, rows, closing, *glance))
    if error:
        print("cannot write the HTML page %s: %s" % (page_file, error), file=sys.stderr)


def check(report, path, strictness="strict", page_file=None):
    tool, every, detected, counted, notes = load_report(report)
    baseline = load_baseline(path, tool)
    name = os.path.basename(path)
    print("%s: %d detected mutants" % (name, sum(baseline.values())))
    # What the page says before its list: the two states by the last part of their names, then what
    # the log says of the report and of the file
    said = (paragraph("The baseline file %s against the report %s.", name, os.path.basename(os.path.normpath(report)))
            + "".join(paragraph(sentence + ".") for sentence in [counted] + notes)
            + paragraph("%%s: %d detected mutants." % sum(baseline.values()), name))
    lost, gone, new = [], [], []
    for line in sorted(set(baseline) | set(detected)):
        missing = baseline[line] - detected[line]
        still_in_the_report = min(max(missing, 0), every[line] - detected[line])
        lost += [line] * still_in_the_report
        gone += [line] * (max(missing, 0) - still_in_the_report)
        new += [line] * max(-missing, 0)
    for label, lines in (("no longer detected", lost), ("gone from the report", gone),
                         ("new and detected, not in the file", new)):
        for line in lines:
            print("%s: %s" % (label, line))
    lenient = strictness == "lenient"
    # What the page shows at a glance. The figures: the report, the file, and the three kinds of a
    # change, the two that do not fail a lenient check marked as their rows are. The bar: the lines
    # of the file that stay as they are, then the three kinds.
    information = " (information)" if lenient else ""
    in_the_file = sum(baseline.values())
    glance = ([("mutants detected in the report", "%d of %d" % (sum(detected.values()), sum(every.values())), ""),
               ("detected mutants in the baseline file", str(in_the_file), ""),
               ("no longer detected", str(len(lost)), "lost"),
               ("gone from the report" + information, str(len(gone)), "gone"),
               ("new and detected" + information, str(len(new)), "new")],
              [("unchanged", in_the_file - len(lost) - len(gone), "kept"), ("no longer detected", len(lost), "lost"),
               ("gone from the report", len(gone), "gone"), ("new and detected", len(new), "new")])
    if not (lost or gone or new):
        print("ratchet: the detected mutants of the report are the lines of %s" % name)
        summarise("### Mutation ratchet: check, %s\n\n%s. No difference: the detected mutants of the report "
                  "are the lines of %s.\n\n%s" % (strictness, counted, span(name), paragraphs(notes)))
        check_page(page_file, strictness, said + paragraph(
            "No difference: the detected mutants of the report are the lines of %s.", name), glance)
        return 0
    counts = "%d no longer detected, %d gone from the report, %d new and detected" % (len(lost), len(gone), len(new))
    if lenient:
        print("ratchet: lenient: %s; only no longer detected fails the check" % counts)
    else:
        print("ratchet: %s" % counts)
    said += paragraph(counts + ("; only no longer detected fails the check." if lenient else "."))
    # javac numbers lambdas; a line of mutmut holds code, where such a name would be a text
    pairs = renumbered(lost + gone, new) if tool is PIT else 0
    if pairs:
        print(LAMBDA_HINT % pairs)
        said += paragraph((LAMBDA_HINT % pairs)[len("ratchet: "):] + ".")
    print("ratchet: if this is the intended state, rewrite the file and commit it: %s" % (tool.rewrite % path))
    rows = ([("no longer detected", line) for line in lost] + [("gone from the report", line) for line in gone]
            + [("new and detected", line) for line in new])
    summarise(check_summary(tool, strictness, counted, notes, counts, pairs, rows, path))
    # The kinds in the words of the job summary, the two that do not fail a lenient check marked as there
    check_page(page_file, strictness, said, glance,
               [(change, information if change != "no longer detected" else "", line) for change, line in rows],
               paragraph("If this is the intended state, rewrite the file and commit it: %s.", tool.rewrite % path))
    if lenient and not lost:
        return 0
    return 1


def update(report, path):
    tool, _, detected, counted, notes = load_report(report)
    lines = sorted(detected.elements())
    by_class = {}
    for line in lines:
        class_name = line.split(" | ", 1)[0]
        by_class.setdefault(class_name, []).append(line)
    # a line feed after every line on every platform, as the Java library writes it (#25)
    text = tool.header + "".join("# " + class_name + "\n" + "".join(line + "\n" for line in by_class[class_name])
                                 for class_name in sorted(by_class))
    try:
        # the whole text before the file is opened: a line that cannot be written leaves the file as it is
        data = text.encode("utf-8")
        with open(path, "wb") as handle:
            handle.write(data)
    except (OSError, UnicodeError) as error:
        stop("cannot write the baseline file %s: %s" % (path, error))
    print("%s: written with %d detected mutants" % (os.path.basename(path), len(lines)))
    summarise("### Mutation ratchet: update\n\n%s. %s written with %d detected mutants.\n\n%s"
              % (counted, span(os.path.basename(path)), len(lines), paragraphs(notes)))
    return 0


def read_baseline(path):
    """The lines of a baseline file compare reads, counted; a file that cannot be read ends the call
    with 2."""
    try:
        return baseline_lines(path)
    except (OSError, UnicodeDecodeError) as error:
        stop("cannot read the baseline file %s: %s" % (path, error))


def compare(files, page_file, revision):
    """Writes the page of two states of a baseline file: the lines the newer one no longer holds,
    and its new ones. Two files are the older and the newer state. One file is the newer state, and
    its older one is the file at the revision, in the repository of git it lies in; the page names
    the revision as the caller gave it. The page is the result, so a page that cannot be written
    ends the call with 2, as update ends when it cannot write its file; a difference does not,
    since compare judges nothing."""
    name = os.path.basename(files[-1])
    if len(files) == 2:
        old, new = [read_baseline(path) for path in files]
        older = os.path.basename(files[0])
        print("older: %s: %d detected mutants" % (older, sum(old.values())))
        states = paragraph("The older baseline file %%s (%d detected mutants) against the newer baseline file %%s "
                           "(%d detected mutants)." % (sum(old.values()), sum(new.values())), older, name)
        same = paragraph("No difference: the two files hold the same lines.")
    else:
        # the file on the disk first: a file that is not there needs no call of git
        new = read_baseline(files[0])
        old = lines_at(files[0], revision)
        print("older: %s at %s: %d detected mutants" % (name, revision, sum(old.values())))
        states = paragraph("The baseline file %%s: its older state at the revision %%s (%d detected mutants) against "
                           "its newer state, the file as it is now (%d detected mutants)."
                           % (sum(old.values()), sum(new.values())), name, revision)
        same = paragraph("No difference: the file holds the lines it held at the revision %s.", revision)
    print("newer: %s: %d detected mutants" % (name, sum(new.values())))
    removed, added = [], []
    for line in sorted(set(old) | set(new)):
        removed += [line] * max(old[line] - new[line], 0)
        added += [line] * max(new[line] - old[line], 0)
    counts = "%d no longer in the file, %d new in the file" % (len(removed), len(added))
    print("compare: " + counts)
    said = states + (paragraph(counts + ".") if removed or added else same) + paragraph(COMPARE_LIMIT + ".")
    rows = [("no longer in the file", "", line) for line in removed] + [("new in the file", "", line) for line in added]
    # At a glance: the two states and the two kinds of a change, and in the bar the lines of the
    # older state the newer one still holds, then the two kinds
    figures = [("detected mutants in the older state", str(sum(old.values())), ""),
               ("detected mutants in the newer state", str(sum(new.values())), ""),
               ("no longer in the file", str(len(removed)), "gone"), ("new in the file", str(len(added)), "new")]
    shares = [("unchanged", sum(old.values()) - len(removed), "kept"), ("no longer in the file", len(removed), "gone"),
              ("new in the file", len(added), "new")]
    error = write_page(page_file, page("Mutation ratchet: compare", said, rows, "", figures, shares))
    if error:
        stop("cannot write the HTML page %s: %s" % (page_file, error))
    print("compare: wrote the page %s" % page_file)
    return 0


def options_of(words):
    """The options of a call by their names, each with its value, and with None where it stands
    alone. An option is --name or --name=value: the word behind an option is never its value, since
    a check can end with a word of its own, its strictness. A wrong call: an option the script does
    not know, an option twice, one with = and nothing behind it, and --revision without a value."""
    options = {}
    for word in words:
        name, equals, value = word.partition("=")
        if (name not in ("--html", "--revision") or name in options or (equals and not value)
                or (name == "--revision" and not equals)):
            stop(USAGE)
        options[name] = value if equals else None
    return options


def main(arguments):
    mode = arguments[1] if len(arguments) > 1 else None
    # An option is a word that starts with --, at any place behind the mode; every other word is a
    # file or the strictness
    options = options_of([word for word in arguments[2:] if word.startswith("--")])
    files = [word for word in arguments[2:] if not word.startswith("--")]
    if mode == "compare":
        page_file = options.get("--html")
        # Two files are the two states; one file has its older state in git, at a revision
        if not page_file or len(files) not in (1, 2) or (len(files) == 2 and "--revision" in options):
            stop(USAGE)
        if len(files) == 2:
            keep(page_file, (("older baseline file", files[0]), ("newer baseline file", files[1])))
        else:
            keep(page_file, (("baseline file", files[0]),))
        return compare(files, page_file, options.get("--revision", "HEAD"))
    if (mode not in ("check", "update") or len(files) not in (2, 3) or (mode == "update" and options)
            or "--revision" in options):
        stop(USAGE)
    strictness = files[2] if len(files) == 3 else "strict"
    if strictness not in ("strict", "lenient"):
        stop(USAGE)
    if mode == "update":
        return update(files[0], files[1])
    page_file = None
    if "--html" in options:
        # Without a file the page stands beside the report: for a folder of mutmut beside the folder
        page_file = options["--html"] or os.path.join(os.path.dirname(os.path.abspath(files[0])), PAGE_NAME)
        keep(page_file, (("baseline file", files[1]), ("report", files[0])), files[0])
    return check(files[0], files[1], strictness, page_file)


# A line holds what the report holds, for mutmut the code of the project with whatever letters its
# texts have. A letter the console of the platform cannot show is printed as its number: the error
# Python raises otherwise would end a check with 1, the code of a difference. That holds for the two
# ways Python deals with such a letter by itself, strict and surrogateescape; what the caller asked
# for instead (PYTHONIOENCODING) stays, and a process without a standard output has none to set.
if getattr(sys.stdout, "errors", None) in ("strict", "surrogateescape"):
    sys.stdout.reconfigure(errors="backslashreplace")
try:
    code = main(sys.argv)
except Exception:
    # 1 is the code of a difference, and Python would end with it here
    traceback.print_exc()
    stop("mutation-ratchet.py: stopped by an error it does not expect, shown above")
sys.exit(code)
