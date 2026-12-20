# Matrix — one result per supported runtime or operating system

## When it applies

An item that must show the new dependency works across the project's supported range.

## Evidence lines

- `dependency-compatibility.txt` with one row per supported runtime or OS: `pass`, `fail`, or `not run`.

## How to generate

For each supported runtime or OS, save the command, version output, exit code, and relevant failure text. Add one section per row and name any platform that was not exercised. Write it to `dependency-compatibility.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

Every untested runtime or OS is marked `not run`. The lockfile contains no unrelated major upgrade or unexplained integrity change.

```evidence-check
files: dependency-compatibility.txt
min: 1
type: text
```

## Never

No registry token, credentials, personal data, or copy of a private lockfile containing internal package names.
