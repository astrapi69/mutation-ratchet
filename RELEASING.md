# Publishing a release

This document describes how a new version of mutation-ratchet is published:

- `io.github.astrapi69:mutation-ratchet-core` → Maven Central (Central Portal)
- `io.github.astrapi69:mutation-ratchet-maven-plugin` → Maven Central (Central Portal)
- `io.github.astrapi69.mutation-ratchet` → Gradle Plugin Portal

Publication runs through the GitHub workflows **Release gate** and **Publish**.

---

## Prerequisites before the release

1. All work is merged into `develop`, and the CHANGELOG entry for the new version is written.
2. A pull request from `develop` into `main` is merged. The merge commit on `main` is the release commit.
3. `gradle.properties` holds a release version, i.e. `projectVersion=X.Y.Z` (not `-SNAPSHOT`).
4. The tag `vX.Y.Z` does not exist yet, locally or at `origin`.
5. The `functionalTestGradleVersions` and `functionalTestMavenVersions` in `gradle.properties` are release versions (no milestone, RC, alpha, beta, preview).

---

## Step 1: Run the Release gate

The **Release gate** workflow (`.github/workflows/release-gate.yml`) is started manually on the merge commit on `main`:

1. GitHub → Actions → **Release gate** → *Run workflow*
2. Run on branch `main` (no tag needed).
3. All three jobs must be green:
   - `version` – version is a release version, tag `vX.Y.Z` is free
   - `script` – tests of the Python script on Linux and Windows
   - `gradle` – full build without cache, all tests, Javadoc, coverage, Java-11 class files, no snapshot and no pre-release on the runtime classpath

If a job is red, do not proceed. Fix it first, then re-run.

---

## Step 2: Create and push the tag

When the Release gate is green, the maintainer creates the tag:

```sh
git checkout main
git pull
git tag vX.Y.Z
git push origin vX.Y.Z
```

Then create a GitHub Release for the tag, with the CHANGELOG entry of the version as release notes.

**Rule:** Tags are never moved or deleted.

Pushing the tag `v*` starts the Publish workflow automatically (see below).

---

## Step 3: Publish workflow

The **Publish** workflow (`.github/workflows/publish.yml`) runs in the `publishing` environment. Each run waits for manual approval by the maintainer in that environment before the job starts.

Required repository secrets:

- `CENTRAL_PORTAL_TOKEN_USERNAME` / `CENTRAL_PORTAL_TOKEN_PASSWORD` – Central Portal (Maven Central)
- `GPG_PRIVATE_KEY` / `GPG_PASSPHRASE` – signing (optional `GPG_KEY_ID` when the key holds a subkey alone)
- `GRADLE_PUBLISH_KEY` / `GRADLE_PUBLISH_SECRET` – Gradle Plugin Portal

### Order after the tag push

| Order | Job | What happens | Manual action needed? |
|---|---|---|---|
| 1 | `validate-gradle-plugin` | The Gradle plugin is validated by the Plugin Portal, nothing is uploaded. | Approval in environment `publishing` |
| 2 | `release-maven-central` | Core + Maven plugin are uploaded as one deployment to the Central Portal and validated there. | Approval in environment `publishing`; then release the deployment **by hand in the Central Portal** |
| 3 | `release-gradle-plugin-portal` | The Gradle plugin goes to the Plugin Portal. Runs only after Maven Central serves the version (the job checks with `curl`). | `workflow_dispatch`, target `release-gradle-plugin-portal` |

Jobs 1 and 2 start automatically on the tag push, each after the `publishing` approval. Job 3 you start manually once the Central Portal has released the deployment:

1. GitHub → Actions → **Publish** → *Run workflow*
2. Target: `release-gradle-plugin-portal`
3. Run on tag `vX.Y.Z`
4. Approve in environment `publishing`

---

## Step 4: After the release

1. The **Reproducible build** workflow runs automatically for the tag and compares the build with what Maven Central and the Gradle Plugin Portal serve.
2. On `develop`, bump the version to the next snapshot (`projectVersion=X.Y.(Z+1)-SNAPSHOT`) so snapshot publishes work on `develop` again.
3. `main` stays at the release version until the next release PR.

---

## Why "I cannot publish"

Publishing is only accepted from the **tag ref** `refs/tags/vX.Y.Z`. This is checked both in the workflow step "The target, the version and the ref fit together" and in `gradle/uploads.gradle`:

```
A release uploads only from its tag. This build builds refs/heads/release/X.Y.Z,
so X.Y.Z is not uploaded.
```

If you start the Publish workflow on the **branch** `release/X.Y.Z`, then `GITHUB_REF=refs/heads/release/X.Y.Z`, not `refs/tags/vX.Y.Z`, and the upload is rejected.

**Solution:** Run the Publish workflow on the **tag** `vX.Y.Z` (automatically on tag push, or manually via `workflow_dispatch` on the tag). Do not start it on the release branch.

A snapshot publish (`target: snapshot`) runs on `develop` instead and is a rehearsal for the release without releasing a version.
