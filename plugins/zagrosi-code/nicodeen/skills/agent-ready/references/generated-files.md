# Files a tool wrote, or that come from elsewhere

Such files hold the words of many requests, so searches open them first, and nobody edits them. Something may still need
them where they are. Ask the user before you hide or remove any.

1. **Find out who needs them in Git:** a published site, a package, a build without network, or a GitHub Action, which
   runs its `dist/` straight from the repository. Look at CI files, package manifests and the project's docs.
2. **By default, only hide them.** Put the line that the report gives into `.ignore` at the top of the repository.
   `rg` follows that file, and with it the searches of Codex and Gemini CLI. Nothing else changes.
3. **Where the report sees no sign of a tool,** look at the files it names. If people wrote one, use the lines it gives
   for leaving that one in searches: below a folder that is ignored as a whole, nothing can be let in again.
4. **For Claude Code's `grep`,** which follows only `.gitignore` files, add one to the folder itself, holding `*` and
   `!.gitignore`. Git keeps what it tracks there, but a new file needs `git add -f`. npm leaves the files of such a
   folder out of the package it builds, so don't do this to a folder that a package ships.
5. **Remove them only on the user's word,** and only where a build writes them again: name them in `.gitignore` and run
   `git rm -r --cached`. Lock files and migrations stay.

Measure again. A line that hides code people wrote shows up at once: the report names the files, and counts their changes
as not found.
