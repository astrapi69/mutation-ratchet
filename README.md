# mutation-ratchet

A ratchet for mutation testing with [PIT](https://pitest.org): a check that fails when the mutants a run detects are not
the mutants of the last accepted run. The accepted state is a plain text file in the repository, one line per detected
mutant, so every change to it shows in the diff of a pull request.

A threshold says "87 is less than 95". The ratchet says which two mutants were still killed yesterday.

The ratchet comes from chapter 8 of the book *Mutation Testing in der Praxis* (*Mutation Testing in Practice*) and its
companion project [mutantenjagd](https://github.com/astrapi69/mutantenjagd).

Work in progress: a GitHub Action first, then a Maven and a Gradle plugin.

## License

[MIT](LICENSE)
