# Initialize or link books

Reuse the existing kebab-case `series` id or agree one before linking. Use the same id and optional retail `series-title`. Separate publication `book-number` (unique, 0 or decimals allowed) from story chronology. For linked init or manual links, show both books’ `story.md` edits (backlinks, series and other fields). Obtain approval for both before writing. Run one from the **parent** directory:

```shell
# Sequel: set after book one
story init '{Title}' --follows '{existing-book-dir}' --series '{series-id}' --synopsis '{synopsis}'

# Prequel: set before book one
story init '{Title}' --precedes '{existing-book-dir}' --series '{series-id}' --synopsis '{synopsis}'

# Companion: set alongside book one, with no chronology link
story init '{Title}' --series '{series-id}' --synopsis '{synopsis}'
```

The title and synopsis are the user's own words, and a folder name can hold spaces, so wrap each value in single quotes. Never paste a value into double quotes, where `$(...)`, backticks, and `"` still take effect. A single quote inside a value depends on the shell: write it as `'\''` in a POSIX shell (bash, zsh, sh, Git Bash) and as `''` in PowerShell. Use POSIX for curly quotes. Never run the command in cmd.exe, which has no single quotes and runs `&` inside a value; use PowerShell or a POSIX shell.

- `follows` points to earlier stories, `precedes` to later. Use reciprocal relative paths. Linked init edits the existing book to add backlink and supplied series if missing. It inherits series, genre, sub-genre, POV, tense and available retail series title, authors and language. Check overrides and avoid conflicting series. Number defaults to next whole after highest whole if series numbered. Otherwise supply `--book-number` or number both manually.
- Companions share series id only. Set metadata and numbers explicitly in both books. No inheritance, backlinks or automated comparison. Without CLI set fields manually.
- Add Series Notes to new `story.md` for chronology, gap and fixed facts.
