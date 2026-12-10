# mutation-ratchet

A ratchet for mutation testing with [PIT](https://pitest.org): a check that fails when the mutants a run detects are not
the mutants of the last accepted run. The accepted state is a plain text file in the repository, one line per detected
mutant, so every change to it shows in the diff of a pull request.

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
report: first as a GitHub Action, then as a Maven and a Gradle plugin.

## Usage as a GitHub Action

Run PIT with the output format XML, then the action:

```yaml
- name: Mutation testing with PIT
  run: mvn -B test-compile org.pitest:pitest-maven:mutationCoverage -DoutputFormats=HTML,XML

- name: Mutation ratchet
  uses: astrapi69/mutation-ratchet@58f4c710998b9c63f0fe69ea4012a238fff01521 # v1.0.0
  with:
    report: target/pit-reports/mutations.xml
    baseline: mutation-baseline.txt
```

With Gradle and the [gradle-pitest-plugin](https://github.com/szpak/gradle-pitest-plugin), set
`outputFormats = ['HTML', 'XML']` and `timestampedReports = false` in the `pitest` block and use
`report: build/reports/pitest/mutations.xml`.

| Input | Default | Meaning |
| --- | --- | --- |
| `report` | (required) | PIT's `mutations.xml` |
| `baseline` | `mutation-baseline.txt` | the file with the detected mutants of the last accepted run |
| `mode` | `check` | `check` compares, `update` rewrites the file from the report |
| `artifact-name` | `mutation-baseline` | the name of the uploaded artifact: when `check` finds a difference, the file as the run would write it; with `update`, the file it wrote. Empty for no upload |

The output `exit-code` is 0 (no difference, or the file written), 1 (`check` found a difference) or 2 (the ratchet
could not do its work: the report is missing, cannot be parsed or holds no mutants, the baseline file cannot be read or
written, or the mode is wrong). The action fails on 1 and 2.

The action runs `python3` with the standard library only. Its tests run on `ubuntu-latest` (an Ubuntu 26.04 image with
Python 3.14 in December 2026); other runners are not tested yet.

Pin the action to a full-length commit SHA, or lock it in a workflow dependency lockfile: GitHub's
[secure use reference](https://docs.github.com/en/actions/reference/security/secure-use) names the lockfile as the
strongest protection and SHA pinning for repositories that cannot adopt one. Releases get fixed tags only
([`v1.0.0`](https://github.com/astrapi69/mutation-ratchet/releases/tag/v1.0.0), ...); no tag is ever moved, so there
is no `v1`.

## The baseline file

One line per detected mutant: `class | method | mutator | description`. The line number is left out, so that code
moving up or down does not look like a new mutant; a mutant that occurs twice is two lines. Lines that start with `#` and
empty lines are ignored.

```text
io.github.astrapi69.mutantenjagd.PriceCalculator | total | MathMutator | Replaced integer multiplication with division
```

The first file: run the action once with `mode: update`, take the file from the artifact `mutation-baseline` of that
run, and commit it. Or run the script on a report (`python3 mutation-ratchet.py update target/pit-reports/mutations.xml
mutation-baseline.txt`) and commit the file it writes.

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

When the difference is intended, take the file from the artifact of the failed run (or run `update`) and commit it.
The file does not make a loss impossible; it makes it visible where someone looks anyway.

One limit stays: the file holds detected mutants only. New code without a test produces mutants that were never
detected, and the ratchet says nothing about them. That stays the job of a threshold; the ratchet complements it.

## Releasing

Work goes into `develop`; `main` takes releases only. A release is two pull requests: one into `develop` that writes
the version's entry in [CHANGELOG.md](CHANGELOG.md), then one from `develop` into `main`. The workflow CI runs by
`workflow_dispatch` on the merge commit on `main`; the master step follows when it is green: that commit gets the tag
`vX.Y.Z` and a GitHub release with the CHANGELOG entry as its notes. Tags are never moved or deleted.

## Later

A Maven and a Gradle plugin ([#2](https://github.com/astrapi69/mutation-ratchet/issues/2)).

## License

[MIT](LICENSE)
