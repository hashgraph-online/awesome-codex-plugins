# Save, compare and restore drafts

From the book folder check that `.gitignore` lists `dist/` (add if missing). Show `git status --untracked-files=all -- .`. Ask about each private file (`.env`, keys, scans). Add untracked private paths to `.gitignore` before staging unless individually approved for commit. Inspect `git ls-files -- .` and stop to ask about tracked or staged private files. Check `git ls-files --others --ignored --exclude-standard -- .` for ignored build inputs, including manuscript Markdown, covers and stylesheets. If any are ignored, skip the Git steps below and use the snapshot path.

Ask separately before each commit or tag. If the book folder is clean and matches HEAD, run only the final tag command with approval. For changes, run the chain only with both approvals. Use a POSIX shell or PowerShell 7+. On older PowerShell run each command separately and stop on any nonzero exit code.

```shell
git add -A -- . && git commit -m "Draft 1 before developmental pass" -- . && git tag draft-1
```

Never tag dirty work. Without a repository offer `git init`. For ignored inputs, unavailable Git or a failed or declined Git step, offer a snapshot or stop. Get approval for every snapshot before running `story snapshot draft-1 --path .` (list with `story snapshot --list --path .`). Snapshots save Markdown only. With approval save covers, stylesheets and other required assets in a separate folder outside the project named for the snapshot or stop. Preserve relative paths. Ask before force replacement. Never manually nest copies, push, rewrite history or delete tags without approval.

Afterward compare with `story compare . --ref draft-1` or `story compare . --snapshot draft-1`. Report chapter additions/removals, word changes and unchanged paragraph shares. Renumbered chapters with mostly unchanged paragraphs show `(moved from chapter-NN)`. Inspect apparent delete/add pairs side by side for heavily revised moves. Add `--diff` to compare for paragraph edits. Check verbatim passages with `story similarity . --against draft-1` for a Git tag or `story similarity . --snapshot draft-1` for a snapshot.

Only on request preview `story snapshot --restore draft-1 --path . --dry-run`. Show updates, creates, **all project Markdown deletions** and emptied directories. Wait for approval before applying without dry run. Report automatic before-restore snapshot for Markdown undo. Separately preview asset changes, ask before restoring assets manually and back up current assets first. Validate afterwards. Ask before git checkout or reset.
