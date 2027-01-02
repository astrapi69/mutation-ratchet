# mutation-ratchet

![A toothed wheel on a dark grid, and a green line that climbs toward it in steps](docs/images/banner.jpg)

[![Maven Central core](https://img.shields.io/maven-central/v/io.github.astrapi69/mutation-ratchet-core?label=Maven%20Central%20core)](https://central.sonatype.com/artifact/io.github.astrapi69/mutation-ratchet-core)
[![Maven Central Maven plugin](https://img.shields.io/maven-central/v/io.github.astrapi69/mutation-ratchet-maven-plugin?label=Maven%20Central%20Maven%20plugin)](https://central.sonatype.com/artifact/io.github.astrapi69/mutation-ratchet-maven-plugin)
[![Gradle Plugin Portal](https://img.shields.io/gradle-plugin-portal/v/io.github.astrapi69.mutation-ratchet?label=Gradle%20Plugin%20Portal)](https://plugins.gradle.org/plugin/io.github.astrapi69.mutation-ratchet)

A ratchet for mutation testing with [PIT](https://pitest.org): a check that fails when the mutants a run detects are not
the mutants of the last accepted run. The accepted state is a plain text file in the repository, one line per detected
mutant, so every change to it shows in the diff of a pull request.

The script and the GitHub Action also read the folder [mutmut](https://github.com/boxed/mutmut) works in, for a Python
project: see [Usage with mutmut](#usage-with-mutmut). The Maven plugin, the Gradle plugin and the Java library read
PIT's report only.

A failed check names the mutants that changed: in the log, in the job summary of GitHub Actions, and on an
[HTML page](#an-html-page-of-what-changed) that stands alone and opens in any browser.

![The HTML page of a failed check: 13 of 15 mutants detected in the report, 15 in the baseline file, 2 no longer
detected, a bar of these shares, and the two mutants by their lines under their
class](docs/images/html-page-check-light.png)

## From the book

This tool grew out of the book [*Mutation Testing in der Praxis: Testqualität messen mit Java und
PIT*](https://mybook.to/mutation-testing-i-p-e) by Asterios Raptis, published in English as [*Mutation Testing in
Practice: Measuring Test Quality with Java and PIT*](https://mybook.to/mutation-testing-i-p).

Chapter 8 of the book ("CI Integration" in the English edition, "CI-Integration" in the German one) sets the thresholds
of PIT's Maven plugin, which compare a run with a fixed number, against a ratchet, which compares it with a list: the
mutants the last accepted run detected. The rule is then: what was detected before has to stay detected. In the words of
the English edition: "The threshold says “87 is less than 95.” The ratchet says which two mutants were still dying
yesterday."

The book's companion project [mutantenjagd](https://github.com/astrapi69/mutantenjagd) built the ratchet as a script
and measured it in three cases: a test class deleted, a test weakened, new tested code added. The chapter prints the
outputs of the first and the last case.

This repository takes that script over. Its comparison is the one the book describes. Three things changed: the call
its messages print for a rewrite is `mutation-ratchet.py update <mutations.xml> <file>` instead of the companion
project's script path, the file it writes names this repository in its header, and a baseline file that is not UTF-8
ends with exit code 2 instead of a traceback. Tests pin all three. The four PIT reports under `tests/fixtures/` are byte
for byte the reports of one measurement run of the companion project for chapter 8; the two `.baseline.txt` files there
are checked by hand: the detected mutants of two of those reports, as the tests expect them.

The book shows the ratchet in one project. This repository makes it a tool for any project that runs PIT with the XML
report: as a GitHub Action, as a Maven plugin, as a Gradle plugin, and as the Java library the two plugins call.

## Quickstart

Three steps to make every change to the detected mutants visible in a pull request:

1. **Generate the initial baseline.** Run PIT with the XML report, then write the baseline file:

   ```sh
   mvn -B test-compile org.pitest:pitest-maven:mutationCoverage -DoutputFormats=HTML,XML
   mvn mutation-ratchet:update
   ```

   Commit the written `mutation-baseline.txt`. The comment at the head of the file names the call that rewrites it.

2. **Enforce the check in CI.** Add the check so every pull request is compared against the accepted baseline. With the
   GitHub Action:

   ```yaml
   - name: Mutation testing with PIT
     run: mvn -B test-compile org.pitest:pitest-maven:mutationCoverage -DoutputFormats=HTML,XML

   - name: Mutation ratchet
     uses: astrapi69/mutation-ratchet@d88d912c37dd9194d3fd5b9543c6b64cfe6ff94d # v1.5.0
     with:
       report: target/pit-reports/mutations.xml
       baseline: mutation-baseline.txt
   ```

   Or with the Maven plugin, the Gradle plugin, or the script: each reads the same baseline file and writes the same
   lines.

3. **Update the baseline intentionally.** When `check` finds a difference and it is the intended state (a test was
   weakened, code was deleted, or new code was added), run `update` and commit the rewritten file:

   ```sh
   mvn mutation-ratchet:update
   ```

   The new lines stand in the pull request's diff, so every accepted change to the detected mutants is reviewed.

## Typical pull request scenarios

| What changed | What `check` reports | What to do |
|---|---|---|
| A test was weakened and no longer kills a mutant | `no longer detected` | Fix the test, or accept the regression and run `update` |
| Code was deleted and its mutants left the report | `gone from the report` | Accept the deletion and run `update` |
| New tested code adds mutants | `new and detected` | Accept the new mutants and run `update` |
| A lambda was inserted or removed before others, or javac moved from JDK 23 to 24 | `gone from the report` and `new and detected` for the same mutants under new `lambda$` names, and `no longer detected` where an old name now belongs to a lambda whose mutant is not detected | See which lambdas were renamed, then run `update`; see [The baseline file](#the-baseline-file) |

With `strictness: lenient`, `check` fails only on `no longer detected`; `gone from the report` and `new and detected`
are reported as information but do not fail the check. That is useful during legitimate refactorings and deletions.

## The ratchet as a guardrail for AI-assisted coding

When an AI writes or changes code, it can also add or remove mutants without meaning to. The ratchet is a deterministic
guardrail: `check` fails whenever the detected mutants of a run are not the lines of the baseline file, so an
AI-assisted change that silently weakens tests or removes covered code shows up in the pull request before it is merged.
Run PIT, run the ratchet, review the diff.

## Usage as a GitHub Action

The action is listed on the [GitHub Marketplace](https://github.com/marketplace/actions/mutation-ratchet). Run PIT with
the output format XML, then the action:

```yaml
- name: Mutation testing with PIT
  run: mvn -B test-compile org.pitest:pitest-maven:mutationCoverage -DoutputFormats=HTML,XML

- name: Mutation ratchet
  uses: astrapi69/mutation-ratchet@d88d912c37dd9194d3fd5b9543c6b64cfe6ff94d # v1.5.0
  with:
    report: target/pit-reports/mutations.xml
    baseline: mutation-baseline.txt
```

With Gradle and the [gradle-pitest-plugin](https://github.com/szpak/gradle-pitest-plugin), set
`outputFormats = ['HTML', 'XML']` and `timestampedReports = false` in the `pitest` block and use
`report: build/reports/pitest/mutations.xml`.

| Input | Default | Meaning |
| --- | --- | --- |
| `report` | (empty) | PIT's `mutations.xml`, or for a Python project the folder mutmut works in (see [Usage with mutmut](#usage-with-mutmut)). `check` and `update` need it and end with 2 without it; `compare` reads no report |
| `baseline` | `mutation-baseline.txt` | the file with the detected mutants of the last accepted run |
| `mode` | `check` | `check` compares, `update` rewrites the file from the report, `compare` writes an HTML page of what changed in the file since a revision of git (see below; new in 1.5.0) |
| `revision` | (empty) | read with `compare` only: the commit that holds the older state of the baseline file, by whatever git reads as one commit. Empty: `HEAD` |
| `artifact-name` | `mutation-baseline` | the name of the uploaded artifact: when `check` finds a difference, the file as the run would write it, and beside it the HTML page of what changed; with `update`, the file it wrote; with `compare`, its page alone. Empty for no upload |
| `strictness` | `strict` | `strict` (default) fails on every difference; `lenient` fails only on a mutant that is no longer detected and reports deletions (`gone from the report`) and newly detected mutants (`new and detected`) as information |
| `html-report` | (empty) | the file for the [HTML page](#an-html-page-of-what-changed) of a check. Empty: the page of a check that fails on a difference goes into the artifact, as `mutation-ratchet.html`, and nothing is written into the workspace; with `artifact-name` empty too, no page is written. With a path: every check that does its work writes the page there, and the artifact holds the file alone. `compare` writes its page there too, and uploads nothing then; empty, its page goes into the artifact, and with `artifact-name` empty too it ends with 2 |
| `html-artifact` | `false` | `true` uploads the page a second time, as an artifact of its own that is not zipped, which a browser shows as the page it is: `<artifact-name>.html`, wherever the action puts the page into the artifact, so after a check that fails on a difference and after `compare`. With a path in `html-report` no page is uploaded, and with `artifact-name` empty nothing is (see below; new in 1.6.0) |

After a check that fails on a difference the artifact holds two files: the baseline file as the run would write it,
and `mutation-ratchet.html`, the page of what changed, so a workflow that takes every file of the artifact gets the
page as well. With a path in `html-report` the artifact holds the file alone, as it did before there was a page. The
folder of that path has to be there, and a relative path counts from the directory of the step, as `baseline` does. A
check that passes, a lenient one with a difference among them, uploads nothing, and `update` uploads the file it
wrote; neither has a page in its artifact. The artifact holds the file under the name it has, a name that starts
with a dot among them. The action makes the artifact in a folder of its own under the temporary directory of the
runner; where the report is a folder of mutmut that is that directory or holds it, the artifact has the file alone,
since the script writes no page into the folder of the report. It has the file alone too where the page could not be
written and where the baseline file is itself called `mutation-ratchet.html`.

One kind of name the artifact cannot hold: `actions/upload-artifact` takes no file whose name holds one of `"`, `:`,
`<`, `>`, `|`, `*`, `?`, a carriage return or a line feed. With such a baseline file the upload fails, and the step
of the action with it: after a check that fails on a difference, and after an `update` that wrote the file, whose
`exit-code` is 0 all the same. `artifact-name: ''` runs such a file without an upload.

The mode `compare` of the action is new in 1.5.0 (#106). It writes the page of what changed in the baseline
file since a revision of git, and nothing else: it reads no report, judges nothing and ends with 0 when the page is
written, with or without a difference. The input `revision` names the commit of the older state, and the newer state
is the file in the workspace. Where `html-report` names a file, the page is written there and nothing is uploaded;
with `html-report` empty the page is `mutation-ratchet.html` in the artifact, alone, and the job summary names the
artifact. With `artifact-name` empty as well the page has no place, and the action ends with 2. `strictness` is not
read. What git has to hold, and the steps for a pull request, are under
[The older state from git](#the-older-state-from-git).

The input `html-artifact` is new in 1.6.0. An artifact is a zip: to see the page of a failed check, a reader
downloads the zip, unpacks it and opens the file. With `html-artifact: true` the action uploads the page a second
time, as an artifact of its own that is not zipped, and of such an artifact GitHub says: "If your browser supports
viewing the file type natively, you can view files directly in your browser. This is great for simple HTML files
(without links to CSS or JS), images, or markdown."
([GitHub Changelog, 2026-02-26](https://blog.github.com/changelog/2026-02-26-github-actions-now-supports-uploading-and-downloading-non-zipped-artifacts/));
the page is such a file. Measured on run 53290672694 (2027-01-02): the address GitHub's API gives for the download of
the page the action uploaded that way answers with `Content-Type: text/html` and `Content-Disposition: inline`, the
one of the zip with `application/zip` and `attachment`. The second artifact has the name of the first with `.html` behind,
`mutation-baseline.html` by default, since upload-artifact names an artifact that is not zipped after its file. It is
uploaded wherever the action puts the page into the first artifact, so after a check that fails on a difference and
after `compare`, and the first artifact holds what it holds without the input. The job summary links the second
artifact, and the output `html-artifact-url` holds its address for a later step, one that writes a comment on the
pull request for example; the address works for a signed-in user ("Users must be logged-in in order for this URL to
work", README of upload-artifact v7.0.2). With a path in `html-report` the page is a file of the workspace, and the
action uploads no page, as before; a step of the workflow that uploads that file with `archive: false` gives the same.
With `artifact-name` empty nothing is uploaded, and a check that passes has no page. Two calls in one job that both
upload have two names already, and so have their pages.

The default `artifact-name` is the same in every mode, `mutation-baseline`, and in one job a name is taken once: a
second upload under it fails with "(409) Conflict: an artifact with this name already exists on the workflow run", and
the step of the action with it. So a job that calls the action twice gives each call that uploads a name of its own,
or gives `compare` a file with `html-report`, which uploads nothing. Measured in both orders (run 53278284445,
2027-01-02): after a check that failed on a difference and uploaded, `compare` wrote its page, set `exit-code` to 0
and failed in its upload; after a `compare` that uploaded its page, the upload of the failed check failed the same
way, and the file it would write was not uploaded. Two jobs of one run are no way around it: upload-artifact asks for
unique names ("Artifact names must be unique", its README at v7.0.2), and that the two jobs of that run, whose
uploads overlapped, each got an artifact of the name is nothing to build on.

The output `exit-code` is 0 (no difference, the file written, or the page of `compare` written), 1 (`check` found a
difference) or 2 (the ratchet could not do its work: the report is missing, cannot be parsed or holds no mutants, the
baseline file cannot be read or written, the mode is wrong, the page of `compare` has no place or git cannot give the
older state, Python is 3.5, 3.6 or 3.7, or the script met an error it does not expect, which it shows).
1 is the code of a difference alone, but for a Python too old to read the script, see below. The action fails on 1
and 2. With `strictness: lenient`, exit code 1 means only that a previously detected mutant survives as a regression;
code that was deleted or newly covered does not fail the check.

The output `html-artifact-url` (new in 1.6.0) is the address of the artifact that holds the page alone, where
`html-artifact` is `true` and the page was uploaded, and empty in every other case.

The action runs `python3` with the standard library only. Its tests run on `ubuntu-latest` (an Ubuntu 26.04 image with
Python 3.14 in December 2026); other runners are not tested yet.

The script needs Python 3.8 or newer. On Python 3.5, 3.6 and 3.7 every call ends with exit code 2 and one line that
names the Python it needs, before it reads or writes anything. A Python older than 3.5 cannot read the script, which
holds syntax Python has since 3.5, and does not get as far as that line: on Python 3.4 and on Python 2.7 every call
ends with a `SyntaxError` and exit code 1. The exit codes were measured once and by hand, with eight or nine calls
each, in the images `python:2.7` and `python:3.4` to `python:3.9` of Docker Hub (2027-01-01 and 2027-01-02); Python
3.0 to 3.3 were not run, and lack the same syntax as 3.4. Run 53145146508 ran the script of v1.4.0, which did not
ask for the version yet: on Python 3.8.20 and 3.9.25 all of its tests passed (274, 2 of them skipped), on 3.7.17 it
read PIT's report and no folder of mutmut, and on 3.6.15 every call ended with a traceback and exit code 1. Run
53146180635 ran the script that asks: on 3.6.15 and 3.7.17 each of its eight calls ended with 2 and that line, and
on 3.8.20 and 3.9.25 all tests passed (277, 2 of them skipped). Run 53269916159 ran both scripts on Python 2.7.18,
3.4.10 and 3.5.10, nine calls each: on 3.5.10 each call of the script that asks ended with 2 and that line, and each
call of the script of v1.4.0 with a traceback and 1; on 3.4.10 and 2.7.18 each call of either script ended with a
`SyntaxError` and 1. No workflow repeats these runs, so a later change is tested on the Python of the runners only.

Pin the action to a full-length commit SHA, or lock it in a workflow dependency lockfile: GitHub's
[secure use reference](https://docs.github.com/en/actions/reference/security/secure-use) names the lockfile as the
strongest protection and SHA pinning for repositories that cannot adopt one. Releases get fixed tags only
([`v1.0.0`](https://github.com/astrapi69/mutation-ratchet/releases/tag/v1.0.0),
[`v1.1.0`](https://github.com/astrapi69/mutation-ratchet/releases/tag/v1.1.0), ...); no tag is ever moved, so there is
no `v1`.

## Usage as a Maven plugin

From version 1.1.0, on Maven Central. Name the plugin in the POM:

```xml
<plugin>
  <groupId>io.github.astrapi69</groupId>
  <artifactId>mutation-ratchet-maven-plugin</artifactId>
  <version>1.5.0</version>
</plugin>
```

Run PIT with the output format XML, then the goal `check`:

```sh
mvn -B test-compile org.pitest:pitest-maven:mutationCoverage -DoutputFormats=HTML,XML
mvn -B mutation-ratchet:check
```

| Goal | What it does |
| --- | --- |
| `mutation-ratchet:check` | compares the report with the baseline file and fails the build on a difference; never writes |
| `mutation-ratchet:update` | rewrites the baseline file from the report; bound to no phase, a person calls it |

| Parameter | Property | Default |
| --- | --- | --- |
| `report` | `mutationRatchet.report` | `${project.build.directory}/pit-reports/mutations.xml` |
| `baseline` | `mutationRatchet.baseline` | `${project.basedir}/mutation-baseline.txt` |
| `strictness` | `mutationRatchet.strictness` | `strict` (fails on every difference; `lenient` fails only on a mutant that is no longer detected) |

The default of `report` is where `pitest-maven` 1.30.2 writes it when its `reportsDirectory` is not set and its
`timestampedReports` is left at false.

To make the check a part of the build, give the plugin an execution with the goal `check`:

```xml
<executions>
  <execution>
    <goals>
      <goal>check</goal>
    </goals>
  </execution>
</executions>
```

It then runs in the phase `verify`, which is also the default phase of PIT's goal `mutationCoverage`. Maven runs the
plugins bound to one phase in the order of the POM (since Maven 3.0.3,
[MNG-2258](https://issues.apache.org/jira/browse/MNG-2258)), so the ratchet stands below PIT's plugin there. In a build
of several modules, the report and the baseline file are those of each module that names the plugin.

Each module resolves its own `report` and `baseline` relative to its own POM, so different modules can use different
places. A module that does not name the plugin is left alone:

```xml
<modules>
  <module>app</module>
  <module>lib</module>
</modules>
```

The plugin does not run PIT and sets nothing up for it: the POM configures PIT as the project needs it. The tests of
the ratchet plugin run it with Maven 3.9.16 and 3.10.3 on Java 25, on reports PIT wrote before; the classes are
compiled for Java 11, as PIT 1.30.2 itself is.

### A multi-module Maven build

```xml
<project>
  <modelVersion>4.0.0</modelVersion>
  <groupId>example</groupId>
  <artifactId>consumer</artifactId>
  <version>1</version>
  <packaging>pom</packaging>
  <modules>
    <module>app</module>
    <module>lib</module>
  </modules>
</project>
```

Every module that names the plugin has its own `report` and `baseline`:

```xml
<!-- app/pom.xml: the default place -->
<plugin>
  <groupId>io.github.astrapi69</groupId>
  <artifactId>mutation-ratchet-maven-plugin</artifactId>
  <version>1.5.0</version>
  <configuration>
    <report>target/pit-reports/mutations.xml</report>
    <baseline>mutation-baseline.txt</baseline>
  </configuration>
</plugin>
```

```xml
<!-- lib/pom.xml: a custom place -->
<plugin>
  <groupId>io.github.astrapi69</groupId>
  <artifactId>mutation-ratchet-maven-plugin</artifactId>
  <version>1.5.0</version>
  <configuration>
    <report>custom-pit/mutations.xml</report>
    <baseline>config/ratchet/detected-mutants.txt</baseline>
  </configuration>
</plugin>
```

`mvn verify` started at the root runs the check of every module that names the plugin, each against its own files.
Maven stops at the first module whose check fails and skips the modules after it, as it does for any failure.
With `mvn --fail-at-end verify` every module that does not depend on a failing one runs its check, and the build
fails at the end with each failure; Maven skips the modules that depend on a failing one.

## Usage as a Gradle plugin

From version 1.1.0, at the Gradle Plugin Portal. Apply the plugin beside the one that runs PIT, here the
[gradle-pitest-plugin](https://github.com/szpak/gradle-pitest-plugin), and let PIT write the XML report to a fixed
place:

```groovy
plugins {
    id 'java'
    id 'info.solidsoft.pitest' version '1.19.0'
    id 'io.github.astrapi69.mutation-ratchet' version '1.5.0'
}

pitest {
    outputFormats = ['XML', 'HTML']
    timestampedReports = false
}
```

```sh
./gradlew pitest mutationRatchetCheck
```

The `pitest` block shows what the ratchet needs of PIT, the XML report in a directory without a time stamp, and keeps
PIT's HTML report beside it. What PIT needs of the project, such as `targetClasses`
or `junit5PluginVersion`, is described in the README of the gradle-pitest-plugin.

| Task | What it does |
| --- | --- |
| `mutationRatchetCheck` | compares the report with the baseline file and fails the build on a difference; never writes |
| `mutationRatchetUpdate` | rewrites the baseline file from the report |

Both are listed in the group `verification`. Unless set, the report is `build/reports/pitest/mutations.xml` and the
baseline file is `mutation-baseline.txt` in the directory of the project. The check runs with `strictness = strict`
unless set otherwise: `strict` fails on every difference; `lenient` fails only on a mutant that is no longer detected.
Other places are named in the build script:

```groovy
mutationRatchet {
    report = layout.projectDirectory.file('pit/mutations.xml')
    baseline = file('config/ratchet/detected-mutants.txt')
    strictness = 'lenient'   // optional, default 'strict'
}
```

The plugin does not run PIT and does not need the plugin that does: neither task depends on a run of PIT, so a check
can read the report of a run that is over. When a task named `pitest` of the same project is in the same call, both
tasks run after it, whatever the order on the command line. Both run on every call and work with the configuration
cache.

### A multi-module Gradle build

Every subproject that applies the plugin has its own `report` and `baseline`, set in its own `build.gradle`:

```groovy
settings.gradle
rootProject.name = 'consumer'
include 'app'
include 'lib'

app/build.gradle
plugins {
    id 'io.github.astrapi69.mutation-ratchet' version '1.5.0'
}
mutationRatchet {
    report = layout.projectDirectory.file('pit/mutations.xml')
    baseline = file('config/ratchet/detected-mutants.txt')
}

lib/build.gradle
plugins {
    id 'io.github.astrapi69.mutation-ratchet' version '1.5.0'
}
mutationRatchet {
    report = layout.projectDirectory.file('custom-pit/mutations.xml')
    baseline = file('config/ratchet/detected-mutants.txt')
}
```

`./gradlew :app:mutationRatchetCheck :lib:mutationRatchetCheck` runs the check of both subprojects, each against its
own report and its own baseline file. Gradle stops at the first task that fails and does not start the tasks after
it; with `--continue` every subproject runs its check, and the build fails at the end.

A subproject that does not apply the plugin is left alone.

Its tests run it with Gradle 8.14.4 and 9.9.4 on Java 25, on reports PIT wrote before and with a stand-in for the task
`pitest`; the classes are compiled for Java 11.

Both plugins call one library, `io.github.astrapi69:mutation-ratchet-core` on Maven Central, from version 1.1.0. It
has no dependency but the JDK and is compiled for Java 11, so another build tool can call it as they do:

```java
MutationRatchet ratchet = new MutationRatchet(
    file -> "my-tool update " + file, // the call a failed check names for a rewrite
    System.out::println,
    System.err::println);
Outcome outcome = ratchet.check(Path.of("target/pit-reports/mutations.xml"), Path.of("mutation-baseline.txt"));
System.exit(outcome.exitCode()); // 0, 1 or 2, as the script
```

`check` and `update` do what the script does. The library's tests run the script beside it on the same report and the
same file and compare the exit code, the lines printed and the bytes written, so a file written by one is read by the
other. These tests run on Linux. Three things are the library's own there: the reason it gives after a path it cannot
read or write, the reports it reads in an encoding the JDK's XML parser knows and the script's does not, and that it
refuses a report with a document type declaration, which a report of PIT does not have.

## Usage with mutmut

For a Python project the script and the action read the folder [mutmut](https://github.com/boxed/mutmut) works in,
`mutants` in the project: a folder given as the report is read as that folder, a file as PIT's report. Everything else
is the same: `check` and `update`, `strict` and `lenient`, the exit codes, the job summary and the artifact of the
action. The reader is new in 1.4.0 (v1.3.0 reads PIT's report only). Of the releases of mutmut it was measured with
3.10.0 alone.

mutmut 3.10.0 itself has no command that compares two runs and no threshold, and `mutmut run` ends with exit code 0
when mutants survive.

```sh
mutmut run
python3 mutation-ratchet.py update mutants mutation-baseline.txt
python3 mutation-ratchet.py check mutants mutation-baseline.txt
```

`update` writes the first file, which is committed; `check` compares every later run with it. In a workflow:

```yaml
- name: Mutation testing with mutmut
  run: mutmut run

- name: Mutation ratchet
  uses: astrapi69/mutation-ratchet@d88d912c37dd9194d3fd5b9543c6b64cfe6ff94d # v1.5.0
  with:
    report: mutants
    baseline: mutation-baseline.txt
```

Or run the action once with `mode: update` and take the first file from the artifact of that run, as for PIT.

### The line of a mutant of mutmut

mutmut writes no report. What a run leaves in its folder is, for every source file it mutated, a copy that holds each
function once as it is and once for every mutant, and beside it a result file (`<source file>.meta`) with the exit code
of the test run of each mutant. The ratchet reads these two and nothing else of the folder. The folder also keeps the
files of earlier runs, see [Start mutmut from an empty folder](#start-mutmut-from-an-empty-folder).

The baseline file holds one line per detected mutant: `module | function | the lines the mutant changes => what it
makes of them`. From the file of the sample project under `tests/fixtures/mutmut`:

```text
# The detected mutants of the last accepted mutmut run, one per line:
# module | function | the lines the mutant changes => what it makes of them
# mutation-ratchet (https://github.com/astrapi69/mutation-ratchet) fails when the detected mutants of a run
# are not these lines. Do not edit by hand. Rewrite with:
# mutation-ratchet.py update <mutants folder> <this file>
# shop.age_check
shop.age_check | is_adult | return age >= 18 => return age > 18
shop.age_check | is_adult | return age >= 18 => return age >= 19
# shop.price_calculator
shop.price_calculator | PriceCalculator.__init__ | def __init__(self, discount=0.1): => def __init__(self, discount=1.1):
shop.price_calculator | PriceCalculator.total | if quantity >= 10: => if quantity > 10:
```

- The lines are those of the function from the first to the last one the mutant changes, each without its indentation
  and joined by blanks. A mutant that changes the head of a function shows the head, under the name of the function; a
  method is named with its class.
- mutmut names a mutant `shop.age_check.x_is_adult__mutmut_2`. That number is not in the line: mutmut numbers the
  mutants of a function in the order of its code. In the fixtures the nine mutants of `total` are the numbers 1 to 9,
  and with one line put in front of the others they are the numbers 3 to 11; their lines stay the same, and only the
  two mutants of the new line show as `new and detected`. A line number is not in the line either: code that moves up
  or down keeps its lines, as that fixture shows. Code that is indented anew keeps them too, which is shown on a
  folder the tests build, not on one of mutmut.
- What the line holds is code. When the code a mutant changes is itself edited, a variable renamed in that line for
  example, its mutants show as `gone from the report` and `new and detected`, as the mutants of a renamed method do
  with PIT. An edit beside a change can do the same to a mutant that takes lines away: where the lines before and
  behind the removed ones start alike, two `case` heads over several lines for example, the neighbour decides which of
  them the line shows.
- A comment is no code and no part of the line: one that is added or edited at the end of a line leaves the lines of
  the mutants that change it as they are.
- One blank stands wherever white space stands, inside a text of the code too: `"a    b"` is `"a b"` in the line.
- The same change at two places of one function is the same line twice, and it is counted: two lines in the file. The
  two are not told apart. When one of them is no longer detected and the other one is detected for the first time in
  the same run, the count is what it was, and `check` passes.
- mutmut 3.10.0 writes mutants that are their function unchanged: it adds one to a number, and a float from about 1e16
  on is the same number after that (`6.02214076e+23` in the fixtures). No test can kill such a mutant. Its line has
  nothing on either side of the arrow, `module | function | =>`, and it is in the file only when its test run ends as
  a detected one does, by the time limit for example.

Comment lines, empty lines and the order of the lines are treated as in a file for PIT, and `update` writes the file
grouped by module, with the same bytes on every platform.

### Which mutants of mutmut are detected

mutmut reads the state of a mutant from the exit code of its test run. The ratchet reads the codes as mutmut 3.10.0
does (`status_by_exit_code` in its `stats.py`); a test holds its copy of that table against the table that version
printed in GitHub Actions (`tests/fixtures/mutmut/status-by-exit-code.json`).

| State in mutmut | Exit code | For the ratchet |
| --- | --- | --- |
| killed | 1, 3 | detected |
| timeout | 36, 24, -24, 152, 255 | detected |
| caught by type check | 37 | detected |
| segfault | -11, -9 | detected |
| survived | 0 | not detected |
| no tests | 5, 33 | not detected, and counted in a line of its own |
| skipped | 34 | not detected |
| suspicious | 35, and every code the table does not hold | not detected |
| check was interrupted by user | 2 | not detected, and counted in a line of its own |
| not checked | none | the run is not finished: exit code 2 |

The fixtures hold the codes 0, 1, 2 and 33 as mutmut wrote them; the other rows rest on the table alone.

A mutant whose check was interrupted is a result, not a mutant the next run checks: mutmut 3.10.0 gave the code 2 to a
mutant whose test raises `KeyboardInterrupt`, and a second run in the same folder left it there. Both commands say how
many such mutants there are.

A folder whose run did not check every mutant ends `check` and `update` with 2, and nothing is written. By the source
of mutmut 3.10.0 its next run checks a mutant that has no exit code; that was not measured. If a run leaves them
unchecked, they are in a result file an earlier run left behind: start mutmut from an empty folder.

### Start mutmut from an empty folder

mutmut goes on in its folder from run to run, tests again only what it takes for changed and takes nothing out of
the folder. Three runs of `tests/fixtures/mutmut/scenarios.sh` in GitHub Actions (52785852821, 52790170399 and
52923011099, mutmut 3.10.0 on Python 3.14, on `ubuntu-latest` and on `windows-latest` with the same exit codes)
measured what that does to the ratchet. The sample project under `tests/fixtures/mutmut/sample` has 18 mutants, and
its tests kill all of them:

| What changed in the project | In the folder mutmut went on in | From an empty folder |
| --- | --- | --- |
| A test was weakened | 17 of 18 detected: the mutant shows as `no longer detected` | not run |
| A test file was deleted | 18 of 18 detected, `check` passes: mutmut keeps its copy of the file in `mutants/tests`, and the tests in it go on killing their 2 mutants | 16 of 18 detected: the 2 mutants have no test and show as `no longer detected` |
| New tested code was added | 25 of 25 detected: 7 show as `new and detected` | not run |
| A function was renamed and no test file changed | 13 of 18 detected: the 5 mutants of the function get "no tests" under its new name, in a second run too | 18 of 18 detected |
| A source file and its tests were deleted | 18 of 18 detected, `check` passes: mutmut keeps the copy and the result file of the source file, while its own summary counts 16 mutants | not run |
| A source file was taken out of the mutation (`do_not_mutate`) | exit code 2: mutmut writes the plain source file over its copy and leaves the result file, which names mutants the copy no longer holds | not run |
| A comment was added at the end of a line that two mutants change | 18 of 18 detected, `check` passes | 18 of 18 detected, `check` passes |

So start mutmut from an empty folder wherever the result is to count. In CI a fresh checkout has no folder `mutants`,
as long as no step restores one from a cache; locally, delete the folder before the run whose file you commit.

Both commands say how many of the mutants that are not detected have no test for mutmut, in the log and in the job
summary: `update` would otherwise leave them out without a word. They say the same of the mutants whose check was
interrupted. The output of `check` for the renamed function, in the folder mutmut went on in:

```text
report: 13 of 18 mutants detected (72%)
report: 5 of the mutants that are not detected have no test (mutmut: no tests)
mutation-baseline.txt: 18 detected mutants
gone from the report: shop.price_calculator | PriceCalculator.total | return _rounded(amount) => return _rounded(None)
gone from the report: shop.price_calculator | _rounded | return round(amount, 2) => return round(2)
gone from the report: shop.price_calculator | _rounded | return round(amount, 2) => return round(None, 2)
gone from the report: shop.price_calculator | _rounded | return round(amount, 2) => return round(amount, )
gone from the report: shop.price_calculator | _rounded | return round(amount, 2) => return round(amount, 3)
gone from the report: shop.price_calculator | _rounded | return round(amount, 2) => return round(amount, None)
new and detected, not in the file: shop.price_calculator | PriceCalculator.total | return _to_cents(amount) => return _to_cents(None)
ratchet: 0 no longer detected, 6 gone from the report, 1 new and detected
ratchet: if this is the intended state, rewrite the file and commit it: mutation-ratchet.py update <mutants folder> mutation-baseline.txt
```

A `lenient` check passes this run, since nothing shows as `no longer detected`. The second line is what tells it from
a function that was removed.

### What the reader for mutmut does not do

- Of the releases of mutmut only 3.10.0 was measured. The layout of its folder is not an interface mutmut promises,
  and another version may write another one. What the reader cannot make sense of ends with exit code 2 and the
  reason: a folder without a result file, a folder below it that cannot be listed, a result file without exit codes
  or with a mutant whose name is not of the form `<module>.x_<function>__mutmut_<number>`, a mutant without its
  function in the copy of the source file. The last one is also what mutmut 3.10.0 itself leaves when a source file
  is taken out of the mutation.
- By the source of mutmut 3.10.0, a function in an `__init__.py` at the top of the source paths gets a name without a
  module, which the reader refuses in that way. That was read, not measured; the `__init__.py` of a package is read
  (`shop | currency | ...` in the fixtures).
- The copies are read with the parser of the Python that runs the script (its modules `ast` and `tokenize`). A copy
  that Python cannot parse, as when the project uses newer syntax, ends with 2. The action runs the `python3` of the
  runner, so set up the Python of the project before it.
- A method that is defined twice in one class is one name for the reader, and it holds the mutants of both
  definitions against the later one: the lines of the mutants of the first are then not what mutmut changed. That was
  read in the code, not measured; linters report such a method as redefined.
- A line has no upper length. The job summary shows at most 200 changed mutants to stay below the 1 MiB GitHub takes
  for a step, and lines of several kilobytes each can still exceed that. GitHub then does not take the summary of the
  step; the exit code and the log are not affected.
- The Maven plugin, the Gradle plugin and the Java library read PIT's report only.
- As with PIT, the file holds detected mutants only. New code without a test adds mutants that were never detected,
  and the ratchet says nothing about them.

## The baseline file

One line per detected mutant: `class | method | mutator | description`. The line number is left out, so that code
moving up or down does not look like a new mutant; a mutant that occurs twice is two lines. Lines that start with `#` and
empty lines are ignored.

A mutant inside a lambda carries the name javac gives the lambda's method, `lambda$<method>$<n>`, where `<method>` is
the enclosing method (`new` in a constructor or an instance initializer, `static` in a static initializer). The name
stands in the `method` field, and also in the `description` of a mutator whose description names the method, such as
the return-value mutators. The number `<n>` comes from a counter: javac of JDK 23 and older counts the lambdas of the
whole class (a nested class counts its own), javac of JDK 24 and newer counts them per enclosing method name. A lambda
inserted or removed before others therefore renames the later ones, in the whole class or in the methods of that name,
and a move from javac 23 or older to javac 24 or newer renames lambdas as well. `check` then reports the detected
mutants of a renamed lambda as `gone from the report` under the old name and as `new and detected` under the new one,
although their code did not change. Where an old name now belongs to another lambda, the old line is held against that
lambda's mutants instead: it shows as `no longer detected` when that lambda's mutant with the same mutator and
description is not detected, which fails a `lenient` check too, and it shows nothing when that mutant is detected, even
if the renamed lambda's own mutant is no longer detected. See in the report which lambdas were renamed before you run
`update`, then commit the file; its diff shows the renamed lines.

`check` counts these pairs for you. When new and detected lines differ from lines of the file that are gone or no
longer detected only in a lambda's number (in the `method` field or in the `description`, in both forms javac writes,
also `lambda$<method>$<hash>$<n>` for a serializable lambda), it says how many after its counts:

```text
ratchet: 0 no longer detected, 2 gone from the report, 3 new and detected
ratchet: 2 new and detected differ from a line of the file only in a lambda's number; javac renumbers lambdas when one is inserted or removed before others, or when javac moves from 23 to 24; see which lambdas were renamed before you rewrite the file
```

The line changes neither the verdict nor the file: `strict` still fails on every difference, `lenient` still only on
`no longer detected`. It cannot name a loss that `check` does not print, such as the one above where an old name
matches a detected mutant of another lambda.

`update` writes the file grouped by class: a comment line naming the class, then the mutants of that class, each sorted
by `class`, `method`, `mutator` and `description`. Running `update` twice on the same report produces byte-identical
output, so `update` diffs stay quiet. `check` reads the file as a flat list: comment lines and empty lines are ignored,
and the order of the lines does not matter. Existing baseline files therefore keep working without any change: an
unsorted legacy file passes `check` against a matching report as long as the detected mutant multiset is unchanged.

```text
# The detected mutants of the last accepted PIT run, one per line:
# class | method | mutator | description
# mutation-ratchet (https://github.com/astrapi69/mutation-ratchet) fails when the detected mutants of a run
# are not these lines. Do not edit by hand. Rewrite with:
# mutation-ratchet.py update <mutations.xml> <this file>
# io.github.astrapi69.mutantenjagd.AgeCheck
io.github.astrapi69.mutantenjagd.AgeCheck | isAdult | BooleanTrueReturnValsMutator | replaced boolean return with true for io/github/astrapi69/mutantenjagd/AgeCheck::isAdult
io.github.astrapi69.mutantenjagd.AgeCheck | isAdult | ConditionalsBoundaryMutator | changed conditional boundary
```

The first file: run the action once with `mode: update`, take the file from the artifact `mutation-baseline` of that
run, and commit it. Or write it from a report where the build runs and commit it: `mvn mutation-ratchet:update`,
`./gradlew mutationRatchetUpdate`, or the script (`python3 mutation-ratchet.py update target/pit-reports/mutations.xml
mutation-baseline.txt`). The comment at the head of a written file names the call that rewrites it, so it differs with
the tool; comment lines are ignored, and a file written by one tool is read by the others.

## What `check` reports

The output of the action's own test after a test class of the companion project was deleted:

```text
report: 13 of 15 mutants detected (87%)
all-detected.baseline.txt: 15 detected mutants
no longer detected: io.github.astrapi69.mutantenjagd.PriceCalculator | total | MathMutator | Replaced integer multiplication with division
no longer detected: io.github.astrapi69.mutantenjagd.PriceCalculator | total | PrimitiveReturnsMutator | replaced int return with 0 for io/github/astrapi69/mutantenjagd/PriceCalculator::total
ratchet: 2 no longer detected, 0 gone from the report, 0 new and detected
ratchet: if this is the intended state, rewrite the file and commit it: mutation-ratchet.py update <mutations.xml> tests/fixtures/all-detected.baseline.txt
```

- **no longer detected**: the mutant is still in the report, and no test kills it any more.
- **gone from the report**: the mutant is not in the report any more, for example because its code was removed or a
  method renamed.
- **new and detected**: a detected mutant the file does not hold yet. This fails too, so that new code is protected as
  soon as its file is committed: the pull request rewrites the file, and the new lines stand in its diff.

The Maven plugin and the Gradle plugin write these lines to the log of the build, as errors when the check found a
difference, so that a quiet build shows them too. Their last line names their own call: `mvn mutation-ratchet:update`,
or `./gradlew mutationRatchetUpdate` (in a subproject with its path, as `./gradlew :app:mutationRatchetUpdate`).

When the difference is intended, take the file from the artifact of the failed run (or run `update`) and commit it.
The file does not make a loss impossible; it makes it visible where someone looks anyway.

### The job summary

In GitHub Actions the action also writes the result to the job summary, the page of the run, so that whoever reads a
red run does not have to search the log for it: the counts and a table of the changed mutants, the rows of the log in
the same order, at most 200 (the log holds the rest). With `strictness: lenient` the rows that do not fail the check
are marked `(information)`. For the run above:

```markdown
### Mutation ratchet: check, strict

13 of 15 mutants detected (87%). 2 no longer detected, 0 gone from the report, 0 new and detected.

| Change | Class | Method | Mutator | Description |
| --- | --- | --- | --- | --- |
| no longer detected | `io.github.astrapi69.mutantenjagd.PriceCalculator` | `total` | `MathMutator` | `Replaced integer multiplication with division` |
| no longer detected | `io.github.astrapi69.mutantenjagd.PriceCalculator` | `total` | `PrimitiveReturnsMutator` | `replaced int return with 0 for io/github/astrapi69/mutantenjagd/PriceCalculator::total` |

If this is the intended state, rewrite the file and commit it: `mutation-ratchet.py update <mutations.xml> tests/fixtures/all-detected.baseline.txt`.
```

Below it the action names the artifact that holds the file, and the page beside it; with `html-artifact: true` it
links the artifact that holds the page alone. A check without a difference
writes one line, `update` one line with the number of lines it wrote. Every field of a mutant is a code span, so that
GitHub shows a class or a description as it is, without turning a part of it into a mention, a link or math.

The script writes the section whenever the variable `GITHUB_STEP_SUMMARY` names a file, which GitHub Actions sets for
every step; elsewhere, in a local run or another CI, nothing changes unless the variable is set there too, as the
next section shows. A summary that cannot be written is said on standard error and changes neither the exit code nor
the log. The Java library writes the same section through `MutationRatchet.withJobSummary(Path)`, or
`withJobSummaryFrom(System.getenv())` for the file of the variable.

The Maven and the Gradle plugin write it too, to the file of the same variable: they read it when the goal or the
task runs, so a stored Gradle configuration does not keep the file of an earlier step. Their section names their own
call for a rewrite, as their log does. In a multi-module build every module or subproject that runs the check adds
its own section. A summary they cannot write is a warning in the log of the build.

### The summary as a file, outside GitHub Actions

The variable is all that the script, the library and the plugins look at: none of them asks whether the run is one of
GitHub Actions. So wherever the variable names a file, the section above is written to it, as Markdown. On your
machine, or in a CI that does not set the variable by itself, set it yourself:

```sh
export GITHUB_STEP_SUMMARY="$PWD/mutation-ratchet.md"
python3 mutation-ratchet.py check target/pit-reports/mutations.xml mutation-baseline.txt
```

`mvn mutation-ratchet:check` and `./gradlew mutationRatchetCheck` take the file from the same variable. The file need
not exist, its folder has to. Every check or update that does its work appends its section, and a run that could not
work (the script's exit code 2) writes none. Nothing empties the file, as a step in GitHub Actions adds to the summary
of its job: for the section of one run alone, name a file that is not there yet. What becomes of the file is up to
the pipeline: keep it with the files the job keeps, or show it where Markdown is rendered.

One limit stays: the baseline file holds detected mutants only. New code without a test produces mutants that were
never detected, and the ratchet says nothing about them. That stays the job of a threshold; the ratchet complements
it.

### An HTML page of what changed

`check` writes an HTML page of what it found when it is called with `--html`, and the mode `compare` writes such a
page for two baseline files, or for one file and [its older state in git](#the-older-state-from-git):

```sh
python3 mutation-ratchet.py check target/pit-reports/mutations.xml mutation-baseline.txt --html=mutation-ratchet.html
python3 mutation-ratchet.py compare older-baseline.txt mutation-baseline.txt --html=baseline-diff.html
```

![The page of a check of a folder of mutmut, on a dark screen: 13 of 18 mutants detected in the report, 6 gone from
the report and 1 new and detected, each with its line under its module](docs/images/html-page-check-dark.png)

The page of a check shows first what a reader asks first: under its title stand the figures of the report, of the
baseline file and of each kind of change, and a bar of their shares, the lines of the file that stay as they are and
then the changed ones. Below them it says what the log says, in sentences: the report, the number of detected mutants
the file holds, the three counts, and then every changed mutant with its kind of change (`no longer detected`, `gone
from the report`, `new and detected`; with `lenient` the two kinds that do not fail the check are marked
`(information)`, in the figures too). A mutant stands as its line in the file, under the class the line begins with,
for mutmut the module; such a part folds with a click, and beside its name stand the counts of its kinds. A row has
the colour of its kind and a sign in front, a minus for a mutant the file loses and a plus for a new one; the kind
stands in words in every row, so the page reads without its colours. It takes the light or the dark colours the
reader's system asks for. The figures, the bar, the parts that fold and the dark colours are new in 1.6.0.

Every changed mutant is on the page: the 200 rows of the job summary come from the size GitHub allows a summary, and
a file has no such limit. A check without a difference writes a page that says so. Apart from a page it cannot write
or refuses to write (both below), `check` prints and returns what it does without the option, and it still never
writes the baseline file.

Three pages as the script writes them lie in [`docs/examples`](docs/examples), written from the fixtures of the tests;
a test holds each against what the script writes, so none shows a page of an older version:

- [`check-pit-test-class-deleted.html`](docs/examples/check-pit-test-class-deleted.html): a check of PIT's report
  after a test class was deleted, with 2 mutants that are no longer detected (the picture at the top of this file)
- [`check-mutmut-function-renamed.html`](docs/examples/check-mutmut-function-renamed.html): a check of the folder of
  mutmut after a helper was renamed, with 6 mutants gone from the report and 1 new one (the picture above)
- [`compare-new-tested-code.html`](docs/examples/compare-new-tested-code.html): `compare` of two baseline files with
  new tested code between them, 3 new lines

GitHub shows such a file as its source: download it and open it to see the page.

`--html=<file>` names the file. `--html` alone writes `mutation-ratchet.html` beside the report: into the folder of
`mutations.xml`, and for mutmut beside the folder `mutants`, never inside it. By default that is the directory mutmut
was started in, where git does not know the file: you may want to add `mutation-ratchet.html` to your `.gitignore`.
The word behind `--html` is never its file, so `--html lenient` is the option and the strictness. An option is a word
that starts with `--`, at any place behind the mode; a file whose name starts with `--` is given with a path in
front, as `./--name`.

`compare` takes an older and a newer baseline file and shows the lines the newer one no longer holds (`no longer in
the file`) and its new ones (`new in the file`); its figures are the detected mutants of the two states and these two
counts. It reads each file as `check` reads the baseline file, so the order of the lines and the comments play no
part, and a line that stands twice counts twice. It judges nothing: it ends with 0 when it wrote the page, with or
without a difference, and with 2 when it cannot read a file or write the page. A baseline file holds detected mutants
only, so two versions of it show that a mutant is no longer in the file, and not whether it is no longer detected or
gone from the report; a check against the report tells that.

The page is one file that stands alone: its style is inside it, it has no script and it loads nothing, so it opens
from an artifact or from a mail. Every line, every name of a file and the call that rewrites the file are encoded for
HTML. The same call on the same files writes the same bytes. The script makes no folder, and it never writes the page
over the baseline file, the report or one of the two files it compares, nor into the folder of mutmut: such a call
ends with 2. A check whose page cannot be written says so on standard error and is the check it was, and a check
that ends with 2 writes no page.

The action puts the page of a failed check into its artifact, see the input `html-report` under
[Usage as a GitHub Action](#usage-as-a-github-action); with `html-artifact: true` it uploads the page once more as an
artifact that is not zipped, which a browser shows as the page (new in 1.6.0). With `mode: compare` it writes the page of one file against
its older state in git, see the same section and the steps for a pull request
[below](#the-older-state-from-git); that mode is new in 1.5.0 (#106), and the action has no
call for two files. The Java library, the Maven plugin and the Gradle plugin do not write the page; a build that runs
the check through one of them can run the script on the same report.

#### The older state from git

With one file, `compare` takes the older state from git: the file as its repository holds it at a revision, against
the file as it is now. Without `--revision` the revision is `HEAD`, so the first call shows a rewrite that is not
committed yet. With the rewrite committed, the second shows what the last commit that changed the file changed in it,
whatever was committed since; where that commit is the one that added the file, the call ends with 2, since the
commit before it does not hold the file:

```sh
python3 mutation-ratchet.py compare mutation-baseline.txt --html=baseline-diff.html
python3 mutation-ratchet.py compare mutation-baseline.txt --html=baseline-diff.html --revision="$(git rev-list -1 HEAD -- mutation-baseline.txt)~1"
```

The revision names one commit, by whatever git reads as one: an id, a branch, a tag, a word such as `HEAD~1`. The
page names it as you gave it. The newer state is always the file on the disk. The script asks git from the folder of
the file, so the repository is the one around the file, from whatever directory you call, and also where git itself
names a repository to the call with `GIT_DIR`, as it does for a hook. It reads the file at the revision as it reads
the file on the disk: the order of the lines, the comments and the line ends play no part. It needs git 2.30.0 or
later, and on Windows it calls the `git.exe` of a folder of `PATH`, never one of the current directory.

In a workflow for pull requests, the older state is the merge base, the last commit the pull request and its target
branch share; against the head of the target branch the page would also show, as no longer in the file, what the
target branch added since. `actions/checkout` fetches a single commit by default, and for a pull request that commit
is the merge with the target branch, so the step checks out the head of the pull request with the whole history. The
mode `compare` of the action takes the merge base as its input `revision`. The mode is new in 1.5.0 (#106), so the
pin is the commit of that release or of a later one:

```yaml
- uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
  with:
    ref: ${{ github.event.pull_request.head.sha }}
    fetch-depth: 0

- name: The merge base of the pull request
  id: base
  run: |
    base="$(git merge-base "origin/${GITHUB_BASE_REF}" HEAD)"
    echo "sha=${base}" >> "${GITHUB_OUTPUT}"

- name: What the pull request changed in the baseline file
  uses: astrapi69/mutation-ratchet@d88d912c37dd9194d3fd5b9543c6b64cfe6ff94d # v1.5.0
  with:
    mode: compare
    baseline: mutation-baseline.txt
    revision: ${{ steps.base.outputs.sha }}
    artifact-name: baseline-diff
```

The merge base stands on a line of its own, so that the step ends there when git cannot give it. The page is
`mutation-ratchet.html` in the artifact `baseline-diff` of the run. A pull request that adds the baseline file ends
the call with 2, since the merge base does not hold the file.

Where the script is a file of your repository, as in the calls above, the second and the third step are one:

```yaml
- name: What the pull request changed in the baseline file
  run: |
    base="$(git merge-base "origin/${GITHUB_BASE_REF}" HEAD)"
    python3 mutation-ratchet.py compare mutation-baseline.txt --html=baseline-diff.html --revision="${base}"
```

The page is then a file in the workspace of the job: a step that uploads it as an artifact keeps it.

The call ends with 2, writes no page and says what is missing when git cannot be run, when git reads no repository
around the file, when git knows no commit of that name, when the revision does not name one commit, as a range
`a..b` does, and when the commit holds no file at that place: nothing, a folder, a link or a submodule. Where the
repository holds only a part of its history, the message for a commit git does not know says so and names
`fetch-depth`. `--revision` goes with one file only: with two files, with `check` or with `update` it is a wrong
call.

## Releasing

Work goes into `develop`; `main` takes releases only. A release takes three steps:

1. The maintainer says go for a version.
2. The version and its entry in [CHANGELOG.md](CHANGELOG.md) go into `develop`, `develop` goes into `main`, and the
   merge commit on `main` gets the tag `vX.Y.Z`.
3. The maintainer publishes the draft GitHub release with the Marketplace box ticked.

Afterwards `develop` moves to the next snapshot version.

The push of the tag starts the workflow Publish, which needs no approval and runs on its own: the Release gate on the
tag (a release version on its own tag, release versions of the Maven and Gradle versions the functional tests
download, the tests of the script on Linux and on Windows, the build with every test and the Javadoc without a cache,
the class files compiled for Java 11, no snapshot in any configuration and no pre-release on the runtime classpath), then
the validation of the Gradle plugin by the Gradle Plugin Portal, the library and the Maven plugin to Maven Central, the
Gradle plugin to the Gradle Plugin Portal, the workflow Reproducible build on the tag, and the draft GitHub release
with the CHANGELOG entry as its notes. Nothing is sent out unless the gate is green. A release that failed half-way is
resumed on its tag; every step that sends something out skips what its repository serves already. By the rules of the
project, tags are never moved or deleted; no setting of the repository prevents it. [RELEASING.md](RELEASING.md) has
the details. A change to the publishing is tried with a snapshot from `develop` before a tag depends on it; the
snapshot runs the snapshot job only, not the gate and not the release.

Reproducible build builds the tag twice, the second time in another language, time zone, umask and directory, and
compares the two builds; for a release tag it also compares the first build with what Maven Central and the Gradle
Plugin Portal serve for that version. The workflow can also be started by hand:

```sh
gh workflow run reproducible-build.yml --ref develop -f ref=vX.Y.Z
```

with `-f plugin_portal=false` while a new plugin still waits for the Gradle Plugin Portal's approval.

v1.1.0 is reproducible only in part (run 48812303723, 2026-12-11):

- The first build, in `en_US.UTF-8`, is bit-identical with what is published: with Maven
  Central in all 10 files of the core and the Maven plugin (POM, module, jar, sources jar, javadoc jar of each), and
  with the Gradle Plugin Portal in the 5 files of the Gradle plugin. The Portal serves a marker POM of its own, which
  is compared by the coordinates it declares and declares the same.
- The two builds agree in 10 of 16 files: the 3 POMs, the 3 jars, the 3 sources jars and the marker POM.
- They differ in 6: the javadoc jars of the core, the Maven plugin and the Gradle plugin, whose pages take the
  language of the build (`de_DE.UTF-8` in the second), and the 3 module files, which record the size and checksums of
  those javadoc jars.

Since #38 the build sets the javadoc's language. v1.2.1, v1.3.0, v1.4.0 and v1.5.0 are reproducible in full (the job
`reproducible-build` of the Publish runs 49550297256, 2026-12-15, 49845730169, 2026-12-16, 53137613816, 2027-01-01,
and 53273764607, 2027-01-02): in each, the two builds agree in 16 of 16 files, and the first build equals what Maven
Central serves in all 10 files of the core and the Maven plugin, and what the Gradle Plugin Portal serves in the 5
files of the Gradle plugin. The Portal's own marker POM is compared by the coordinates it declares and declares the
same. For v1.4.0 that is the second attempt of the job: the first ended before a file was compared, since Gradle did
not find a plugin of the build. 1.2.0 was tagged but never published.

## License

[MIT](LICENSE)
