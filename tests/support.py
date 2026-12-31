"""Shared by the tests of the ratchet script: run it the way a workflow step does.

The fixtures are PIT's own XML reports of the companion project astrapi69/mutantenjagd,
written by its run 46684596430 of the workflow "Chapter 8 experiment" (tag
chapter-08-measurements): the project as it is, after a test class was deleted, after a
test was weakened, and after new tested code was added.

The fixtures under mutmut/ are the folders mutmut 3.10.0 left of its runs on the project in
mutmut/sample, written by run 52785852821 of the workflow CI in this repository (2026-12-30,
Python 3.14.11, on ubuntu-latest and windows-latest): of each state the copies of the source
files and their result files, as mutmut wrote them. mutmut/scenarios.sh makes the states. The
state of the deleted test file from an empty folder is from run 52790170399 of the same day, which
ran the script once more with that state added and wrote the same exit codes and the same copies
for the seven states of the first run, on both platforms. Seven more states are from run
52923011099 (2026-12-31, the same versions and platforms), which ran the script with the states
added that the review of the reader asked for and wrote the same copies for the earlier states
once more: a new line in front of the others, a comment added, a source file deleted, a source
file taken out of the mutation later, the shapes of code the sample lacks, a function whose name
Python reads in another form, and a mutant that interrupts its test run. The three baseline files
beside the folders are written by hand, from those copies.
"""
import os
import subprocess
import sys

TESTS = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(TESTS)
FIXTURES = os.path.join(TESTS, "fixtures")
SUMMARY = "GITHUB_STEP_SUMMARY"


def fixture(name):
    return os.path.join(FIXTURES, name)


def of_github_actions(name):
    """Whether GitHub Actions sets a variable of this name by default.

    Its default variables are CI and those named GITHUB_* and RUNNER_*
    (https://docs.github.com/en/actions/reference/workflows-and-actions/variables, read
    2026-12-31).
    """
    return name == "CI" or name.startswith(("GITHUB_", "RUNNER_"))


def environment(summary=None, github_actions=True):
    """The environment of the step without GITHUB_STEP_SUMMARY, or with it set to summary.

    GitHub Actions sets the variable for every step, the step that runs these tests included; a
    run of the script gets the environment without it, so that no test writes to the summary of
    that job. Without github_actions the environment holds none of the default variables of
    GitHub Actions either: what a run on a developer's machine or in another CI finds.
    """
    env = {key: value for key, value in os.environ.items()
           if key != SUMMARY and (github_actions or not of_github_actions(key))}
    if summary is not None:
        env[SUMMARY] = summary
    return env


def run_script(name, *args, cwd=None, summary=None, errors=None, github_actions=True):
    """Runs a script as `python3 -I <script> <args>` and returns the finished process.

    A test that gives summary sets GITHUB_STEP_SUMMARY to it. errors says how the output of the
    script is read where it holds bytes that are no text of the platform; without it such bytes
    fail the test. Without github_actions the script runs without the default variables of GitHub
    Actions, see environment.
    """
    return subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, name), *args],
                          capture_output=True, text=True, errors=errors, cwd=cwd,
                          env=environment(summary, github_actions))
