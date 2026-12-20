# Dependency compatibility — items that upgrade, replace, or remove a dependency

## When it applies

An item that changes a package manager manifest, lockfile, runtime requirement, or third-party action and needs evidence that the new resolution works across the project's supported runtime and operating-system range.

## Evidence lines

- The old and new version of every direct dependency, with the manifest and lockfile paths that changed.
- The exact install, build, lint, and test commands run, including the runtime and package-manager versions.
- A compatibility matrix with one row per supported runtime or OS: `pass`, `fail`, or `not run`, and a link or log file for each result.

## How to generate

Record the starting and resolved versions with the project's own command, such as `npm ls <package>`, `pip show <package>`, `cargo tree -i <package>`, or `go list -m all`. Keep the lockfile diff focused on the requested dependency and its required transitive changes.

From a clean checkout, run the install command that respects the lockfile (`npm ci`, `pip install -r requirements.txt`, `cargo build --locked`, or the equivalent), followed by the project's build and test commands. For each supported runtime or OS, save the command, version output, exit code, and relevant failure text to `dependency-compatibility.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`. Add one section per matrix row and name any platform that was not exercised.

## How to verify

The log identifies the resolved version rather than only the requested range. Every claimed pass includes the command and a zero exit code, and every untested runtime or OS is marked `not run` instead of being implied by a single local run. The lockfile contains no unrelated major upgrades, replacement registry, or unexplained integrity change. Any deprecation warning or skipped platform is named with its follow-up owner or issue.

```evidence-check
files: dependency-compatibility.txt
min: 1
type: text
```

## Never

No registry token, credentials, private package URL, personal data, or copy of a private lockfile containing internal package names. Redact secrets while preserving the dependency and version evidence.
