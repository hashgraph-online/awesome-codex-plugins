# Adding an evidence catalog entry

An evidence catalog entry is markdown, not code. It tells the agent how to capture the evidence for one sort of change.
It touches no hooks and changes no gate, which is why the catalog can grow without the product
growing.

**Adding one is one new file and no edits to shared files:**

```text
skills/nightshift/references/evidence/kinds/<key>.md
```

The key is the file's path below the folder: <name>.md at any depth, or a folder `<name>/`
holding general.md with one file per proof beside it, each a kind of its own. A folder's
`README.md` names its group. Nothing shared changes — not the index, not a test file someone else
is also editing — so two contributors can add an entry the same week and never meet in a diff.
`ns catalog-index --catalog evidence` lists the directory, so a new file is offered the moment
it lands.

Copy `skills/nightshift/references/templates/evidence-kind.md` and fill it. The same
command names an entry it cannot read and says why.

## Shape

The H1 is `# <Title> — <which items this entry fits>`. The body is five sections, in this order:

1. **When it applies.** Which items take this entry.
2. **Evidence lines.** The `Evidence:` lines to suggest, with a concrete width, command, figure, or file name.
3. **How to generate.** The steps, tools, and settings that produce each piece, and the file name it gets in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.
4. **How to verify.** What to check when reviewing the evidence. For screenshots: the named widths, both themes, no overflow, and no placeholder text.
5. **Never.** What must not appear. Secrets, tokens, and personal data are never in a screenshot, a recording, or a log.

An optional sixth section, **Example**, shows what the evidence folder holds once the kind is
collected: the file names and a short excerpt. The app shows it as the entry's picture, and an
agent reads it as the shape to produce.

## The evidence-check block

Add one fenced `evidence-check` block, anywhere in the entry, when a file can be counted. With
`check: block`, the gate then holds the tick until those files exist. An entry with nothing mechanical
to check, such as a refactor note, has no block, and that is valid: the gate holds only the files an
item names, and `--check-draft` says so.

Both runtimes read the same three lines and no others:

```evidence-check
files: *.png
min: 1
type: image
```

- `files:` a file-name pattern.
- `min:` how many matching files must exist, a positive integer.
- `type:` `image`, `text`, `json`, or `any`.

An unknown key, a missing key, or any other `type:` is rejected. The block says a file is present. It does not say the work is right.

## Owner entries

An owner adds an entry without a pull request: in the user folder for every project
(`$XDG_CONFIG_HOME/nightshift/catalogs/evidence` on POSIX, `%APPDATA%\nightshift\catalogs\evidence` on Windows),
in this project's `.nightshift/catalogs/evidence/` for this one only, or in a folder of entries:
`ns catalog add-folder` names one for every project, `catalogs.evidence.paths` one for this project. A new one
starts as a copy of the template in force (`ns catalog-index --catalog evidence --template`) named `<key>.md`.
`ns catalog template` or `catalogs.evidence.template` names the owner's own template, and
`ns catalog-index --catalog evidence --check-draft FILE` checks what Nightshift reads from a draft.
[Owner knobs](https://github.com/orwa-mahmoud/nightshift/blob/main/docs/knobs.md#catalogs) lists the precedence.
A project entry wins over a configured folder, which wins over a user entry, which wins over the
shipped entry of the same key. Owner entries stay on the machine. Purge removes the project folder
with the rest of `.nightshift/` and does not touch the user folder. Reset and Archive leave both.
Every catalog works the same way: [Add to a catalog](https://github.com/orwa-mahmoud/nightshift/blob/main/docs/add-to-a-catalog.md).

## Concrete lines

An entry that names no concrete file, command, or figure is followed literally, and a model produces exactly the vague line it was given.
