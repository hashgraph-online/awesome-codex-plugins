# Versions — the old and new version of each direct dependency

## When it applies

An item that upgrades, replaces, or removes a dependency.

## Evidence lines

- The old and new version of every direct dependency, with the manifest and lockfile paths that changed, in `versions.txt`.

## How to generate

Record the starting and resolved versions with the project's own command, such as `npm ls <package>`, `pip show <package>`, `cargo tree -i <package>`, or `go list -m all`. Write them into `versions.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

The log identifies the resolved version, not only the requested range.

```evidence-check
files: versions.txt
min: 1
type: text
```

## Never

No registry token, credentials, private package URL, or personal data.
