# Freeze a reader round

From the book folder with `story.md` choose human or simulated throughout. Use the next integer N free under `feedback/`, `story snapshot --list --path .` and matching tags (`git tag --list 'feedback-round-*'` for humans, `git tag --list 'panel-round-*'` for simulations). Never reuse names or mix rounds.

**Simulated rounds without CLI only** — replace the snapshot list with manual inspection of `.snapshots/`. Require an approved Git baseline per the rules below. Stop if that fails. Skip the build, use chapter and paragraph positions and compare manually against the tag.

For a Git round, check that `.gitignore` lists `dist/` (add if missing). Show `git status --untracked-files=all -- .`. Ask about each private file (`.env`, keys, scans). Add untracked private paths to `.gitignore` before staging unless individually approved for commit. Inspect `git ls-files -- .` and stop to ask about tracked private files. Check `git ls-files --others --ignored --exclude-standard -- .` for ignored build inputs, including manuscript Markdown, covers and stylesheets. If any are ignored, skip the Git steps below and use the snapshot path.

Ask separately before each commit or tag. If the book folder is clean and matches HEAD, run only the final tag command with approval. For changes, run the chain only with both approvals. Use a POSIX shell or PowerShell 7+. On older PowerShell run each command separately and stop on any nonzero exit code.

Run only the applicable chain.

Human:

```shell
git add -A -- . && git commit -m "Feedback round {N}" -- . && git tag feedback-round-{N}
```

Simulated:

```shell
git add -A -- . && git commit -m "Simulated reader panel round {N}" -- . && git tag panel-round-{N}
```

Without Git, with ignored build inputs or after a declined or failed commit or tag, save `story snapshot feedback-round-{N} --path .` (human) or `story snapshot panel-round-{N} --path .` (simulated) or stop. Snapshots save Markdown only. For every snapshot, get approval to preserve all referenced covers, stylesheets and other build assets separately under the round name, regardless of Git status. Save them before the build or stop.

Require approval for any push or tag move or deletion. Build only the saved text. Use `story build . --format html --stamp feedback-round-{N}` for humans or `story build . --format html --stamp panel-round-{N}` for simulation.
