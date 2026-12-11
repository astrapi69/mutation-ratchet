## Change log
----------------------

Version 1.1.0
-------------

The ratchet on the Java side: a library, a Maven plugin and a Gradle plugin that do what the script does, for builds
that run PIT without a GitHub workflow step in between. The library and the Maven plugin are published to Maven
Central as `io.github.astrapi69:mutation-ratchet-core` and `io.github.astrapi69:mutation-ratchet-maven-plugin`, the
Gradle plugin to the Gradle Plugin Portal as `io.github.astrapi69.mutation-ratchet`. Their classes are compiled for
Java 11, the release PIT 1.30.2 itself is built for, so that a build that can run PIT can run the ratchet. Measured
before the release by the release gate (run 48736254183, commit c9860f0, Temurin JDK 25.0.5 on `ubuntu-latest`): the
74 tests of the library, the 30 of the Gradle plugin, whose functional tests run on Gradle 8.14.4 and 9.9.4, and the
34 of the Maven plugin, whose functional tests run on Maven 3.9.16 and 3.10.3, passed; they cover 98.8 % of the
instructions and 97.3 % of the branches of the library, and every instruction and branch of both plugins. The 26 tests
of the script passed on `ubuntu-latest` with Python 3.14.4 and on `windows-latest` with Python 3.12.10.

ADDED:

- the ratchet in Java, `io.github.astrapi69:mutation-ratchet-core`, without a dependency but the JDK:
  `MutationRatchet.check` and `MutationRatchet.update` do what the script does and write the same lines; the tests run
  the script beside it and compare exit code, output and the written file. Two deliberate differences: a report with
  a DOCTYPE is refused (the script reads it), and a report in an encoding the JDK knows and Python's parser does not
  is read (#12)
- the Gradle plugin `io.github.astrapi69.mutation-ratchet`: the tasks `mutationRatchetCheck` and
  `mutationRatchetUpdate`, the extension `mutationRatchet { report; baseline }`, unless set
  `build/reports/pitest/mutations.xml` and `mutation-baseline.txt`; both tasks run after a task named `pitest` when it
  is in the same call; tested on Gradle 8.14.4 and 9.9.4 (#13, #28)
- the Maven plugin `io.github.astrapi69:mutation-ratchet-maven-plugin`: the goals `mutation-ratchet:check`, bound to
  the phase `verify` unless told otherwise, and `mutation-ratchet:update`; the parameters `report` (property
  `mutationRatchet.report`, unless set `target/pit-reports/mutations.xml`) and `baseline` (property
  `mutationRatchet.baseline`, unless set `mutation-baseline.txt` beside the POM); tested on Maven 3.9.16 and 3.10.3
  (#14, #23)
- the README: how to use the Maven plugin, the Gradle plugin and the library, and how a release is made (#21)

FIXED:

- `check` right after `update`, on the same report, found a difference when the report held a mutant whose class or
  description is empty: its line was written with the space of the separator at its end or start and read without
  it. The line is now written as it is read; a file without such a mutant is written as before (#15)
- `update` of the script wrote the baseline file on Windows with a carriage return and a line feed after every line,
  while the Java library writes a line feed alone, so the same file differed in every line depending on who last
  wrote it. The script now writes a line feed on every platform too; `check` reads both, and a file written on
  Windows by an earlier version gets line feeds at its next `update` (#25)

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
