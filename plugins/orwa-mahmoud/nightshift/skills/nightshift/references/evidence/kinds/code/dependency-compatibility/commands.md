# Commands — the install, build, and test commands that were run

## When it applies

An item that changes a dependency and needs the commands that showed the new resolution works.

## Evidence lines

- The exact install, build, lint, and test commands, including the runtime and package-manager versions, in `commands.txt`.

## How to generate

From a clean checkout, run the install command that respects the lockfile (`npm ci`, `pip install -r requirements.txt`, `cargo build --locked`, or the equivalent), then the project's build and test commands. Write each command, the version output, and the exit code into `commands.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

Every claimed pass includes the command and a zero exit code.

```evidence-check
files: commands.txt
min: 1
type: text
```

## Never

No registry token, credentials, or private package URL.
