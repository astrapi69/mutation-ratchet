#!/usr/bin/env python3
"""Holds the folders a run of scenarios.sh made against the folders of mutmut the repository keeps.

Usage: compare.py [--windows] <folder of the run> <folder of the repository>

<folder of the run> is the folder fixtures that scenarios.sh writes into its output directory,
<folder of the repository> is tests/fixtures/mutmut. A state is a folder in either of them that
holds a folder mutants. Of a state the comparison holds what the ratchet reads: the copy of every
source file, byte for byte, and the exit code of every mutant in a result file (.meta). What
mutmut measures anew in every run, the durations in a result file, is not compared. The table by
which mutmut reads an exit code (status-by-exit-code.json) is compared by what it holds.

The repository keeps one state from a run on Windows, as-it-is-on-windows; scenarios.sh makes no
state of that name, and a run on Linux leaves it out. With --windows the state as-it-is of the
run is held byte for byte against that folder, and every state against its folder from Linux
with the line ends left aside: on Windows mutmut writes its copies with the line ends of the
platform.

A state of the run that the repository does not keep is named and is no difference.

Exit code 0: the same. 1: a difference, and the output says which. 2: the comparison could not
do its work, a folder or a file that cannot be read or a wrong call.
"""
import difflib
import json
import os
import sys
import traceback

USAGE = ("usage: compare.py [--windows] <folder of the run> <folder of the repository>\n"
         "       <folder of the run> is the folder fixtures that scenarios.sh wrote,\n"
         "       <folder of the repository> is tests/fixtures/mutmut\n"
         "       --windows  the run was on Windows: its state as-it-is is held against\n"
         "       as-it-is-on-windows, and every state against its folder with the line ends aside")
TABLE = "status-by-exit-code.json"
AS_IT_IS = "as-it-is"
FROM_WINDOWS = "as-it-is-on-windows"
# A mutant one of the two result files does not name
NO_RESULT = object()


def stop(message):
    print(message, file=sys.stderr)
    sys.exit(2)


def read(path):
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError as error:
        stop("cannot read %s: %s" % (path, error))


def read_json(path):
    """The object a JSON file holds."""
    try:
        whole = json.loads(read(path).decode("utf-8"))
    except ValueError as error:
        # a text that is no UTF-8 is a ValueError too
        stop("cannot read %s: %s" % (path, error))
    if not isinstance(whole, dict):
        stop("cannot read %s: it holds no object" % path)
    return whole


def member(path, key):
    """The object a JSON file holds under a key."""
    value = read_json(path).get(key)
    if not isinstance(value, dict):
        stop("cannot read %s: it holds no object %s" % (path, key))
    return value


def states(folder, whose):
    try:
        return sorted(name for name in os.listdir(folder) if os.path.isdir(os.path.join(folder, name, "mutants")))
    except OSError as error:
        stop("cannot read the folder of the %s %s: %s" % (whose, folder, error))


def files(state):
    """The files below the folder mutants of a state: for each its path from there, with slashes,
    and where it is."""
    def refuse(error):
        raise error
    folder = os.path.join(state, "mutants")
    try:
        found = [os.path.join(directory, name)
                 for directory, _, names in os.walk(folder, onerror=refuse) for name in names]
    except OSError as error:
        stop("cannot read %s: %s" % (folder, error))
    return {os.path.relpath(path, folder).replace(os.sep, "/"): path for path in found}


def without_line_ends_of_windows(data):
    return data.replace(b"\r\n", b"\n")


def lines_of(data):
    return without_line_ends_of_windows(data).decode("utf-8", errors="replace").split("\n")


def said(code):
    return "no result" if code is NO_RESULT else "exit code %s" % ("none" if code is None else code)


def copy_differs(name, made, kept, line_ends_aside):
    """What to say of a copy that is not the one of the repository; nothing when it is."""
    if made == kept:
        return []
    if without_line_ends_of_windows(made) == without_line_ends_of_windows(kept):
        return [] if line_ends_aside else ["  %s: another copy, only the line ends differ" % name]
    changed = difflib.unified_diff(lines_of(kept), lines_of(made), "in the repository", "made", lineterm="")
    return ["  %s: another copy" % name] + ["  " + line for line in changed]


def codes_differ(name, made, kept):
    """What to say of the mutants whose result is not the one of the repository."""
    return ["  %s: %s: %s, in the repository %s" % (name, key, said(made.get(key, NO_RESULT)),
                                                   said(kept.get(key, NO_RESULT)))
            for key in sorted(set(made) | set(kept)) if made.get(key, NO_RESULT) != kept.get(key, NO_RESULT)]


def state_differs(made, kept, line_ends_aside):
    """The differences of a state, and how many source files and mutants the repository keeps of
    it."""
    of_the_run, of_the_repository = files(made), files(kept)
    said_of_it, sources, mutants = [], 0, 0
    for name in sorted(set(of_the_run) | set(of_the_repository)):
        if name not in of_the_run:
            said_of_it.append("  %s: not made" % name)
        elif name not in of_the_repository:
            said_of_it.append("  %s: not in the repository" % name)
        elif name.endswith(".meta"):
            codes = member(of_the_repository[name], "exit_code_by_key")
            mutants += len(codes)
            said_of_it += codes_differ(name, member(of_the_run[name], "exit_code_by_key"), codes)
        else:
            sources += 1
            said_of_it += copy_differs(name, read(of_the_run[name]), read(of_the_repository[name]), line_ends_aside)
    return said_of_it, sources, mutants


def table_differs(made, kept):
    """What to say of a table of exit codes that is not the one of the repository."""
    of_the_run, of_the_repository = member(made, "by_exit_code"), member(kept, "by_exit_code")
    said_of_it = ["  exit code %s: %s, in the repository %s" % (code, of_the_run.get(code, "not in the table"),
                                                                of_the_repository.get(code, "not in the table"))
                  for code in sorted(set(of_the_run) | set(of_the_repository))
                  if of_the_run.get(code) != of_the_repository.get(code)]
    others = read_json(made).get("any_other_code"), read_json(kept).get("any_other_code")
    if others[0] != others[1]:
        said_of_it.append("  any other code: %s, in the repository %s" % others)
    return said_of_it


def compare(made, kept, windows):
    of_the_run, of_the_repository = states(made, "run"), states(kept, "repository")
    output, different, same = [], [], 0
    if not os.path.isfile(os.path.join(made, TABLE)):
        output.append("%s: not made" % TABLE)
        different.append(TABLE)
    else:
        said_of_it = table_differs(os.path.join(made, TABLE), os.path.join(kept, TABLE))
        output += ["%s: %s" % (TABLE, "different" if said_of_it else "the same")] + said_of_it
        if said_of_it:
            different.append(TABLE)
    for state in of_the_repository:
        from_windows = state == FROM_WINDOWS
        if from_windows and not windows:
            output.append("%s: written on Windows, not compared here" % state)
            continue
        of_the_state = AS_IT_IS if from_windows else state
        if of_the_state not in of_the_run:
            output.append("%s: not made" % state)
            different.append(state)
            continue
        said_of_it, sources, mutants = state_differs(os.path.join(made, of_the_state), os.path.join(kept, state),
                                                     windows and not from_windows)
        if said_of_it:
            output += ["%s: different" % state] + said_of_it
            different.append(state)
        else:
            output.append("%s: the same (%d source files, %d mutants)" % (state, sources, mutants))
            same += 1
    output += ["%s: made, not kept in the repository" % state for state in of_the_run
               if state not in of_the_repository]
    if different:
        output.append("compare: not the same as in the repository: %s" % ", ".join(different))
    else:
        output.append("compare: the table of exit codes and %d states are the same as in the repository" % same)
    print("\n".join(output))
    return 1 if different else 0


def main(arguments):
    folders = [argument for argument in arguments[1:] if argument != "--windows"]
    if len(folders) != 2 or any(folder.startswith("--") for folder in folders):
        stop(USAGE)
    return compare(folders[0], folders[1], len(folders) < len(arguments) - 1)


# The name of a mutant holds a letter (U+01C1) the console of a platform may not show: it is printed
# as its number then, as the ratchet does it, since the error Python raises otherwise would end
# the comparison with 1, the code of a difference.
if getattr(sys.stdout, "errors", None) in ("strict", "surrogateescape"):
    sys.stdout.reconfigure(errors="backslashreplace")
try:
    code = main(sys.argv)
except Exception:
    # 1 is the code of a difference, and Python would end with it here
    traceback.print_exc()
    code = 2
sys.exit(code)
