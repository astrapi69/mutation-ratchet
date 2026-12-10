## Change log
----------------------

Version 1.0.0
-------------

The first release: the ratchet of chapter 8 of the book Mutation Testing in Practice, taken over from its companion
project mutantenjagd, as a GitHub Action. Measured on develop before the release (CI run 48556159755, commit 9c3ffea,
`ubuntu-latest` with Python 3.14.4): 23 tests of the script, and four calls of the action with the files it uploads.

ADDED:

- the ratchet script `mutation-ratchet.py`: `check` compares the detected mutants of PIT's `mutations.xml` with a
  baseline file of one line per detected mutant (`class | method | mutator | description`, no line number) and exits
  with 0 (equal), 1 (a difference: no longer detected, gone from the report, or new and detected) or 2 (cannot do its
  work); `update` rewrites the file. Python standard library only, tested against the PIT reports of the companion
  project's measurement run for chapter 8 (#3)
- the GitHub Action, a composite action: inputs `report`, `baseline`, `mode` (`check` or `update`) and
  `artifact-name`, output `exit-code`. When `check` finds a difference it uploads the baseline file as the run would
  write it, and with `update` the file it wrote, so that the file can be taken from the run and committed (#4)
- the README: where the ratchet comes from, how to use the action with Maven and Gradle, its inputs and exit codes,
  the baseline file and what `check` reports (#4)

CHANGED:

- against the script in mutantenjagd, the messages print the call `mutation-ratchet.py update <mutations.xml> <file>`
  instead of the companion project's script path, and the header of the written file names this repository (#4)

FIXED:

- against the script in mutantenjagd, a baseline file that is not UTF-8 ends `check` with exit code 2 and a message
  that names the file, not with a traceback and exit code 1, which the action took for a difference (#5)
- a report whose XML declaration names an encoding the XML parser cannot map (an unknown or a multi-byte one) ends
  with exit code 2 and a message that names the report, not with a traceback and exit code 1 (#6)
