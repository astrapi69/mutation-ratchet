"""Shared by the tests of the ratchet script: run it the way a workflow step does.

The fixtures are PIT's own XML reports of the companion project astrapi69/mutantenjagd,
written by its run 46684596430 of the workflow "Chapter 8 experiment" (tag
chapter-08-measurements): the project as it is, after a test class was deleted, after a
test was weakened, and after new tested code was added.
"""
import os
import subprocess
import sys

TESTS = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(TESTS)
FIXTURES = os.path.join(TESTS, "fixtures")


def fixture(name):
    return os.path.join(FIXTURES, name)


def run_script(name, *args, cwd=None):
    """Runs a script as `python3 -I <script> <args>` and returns the finished process."""
    return subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, name), *args],
                          capture_output=True, text=True, cwd=cwd)
