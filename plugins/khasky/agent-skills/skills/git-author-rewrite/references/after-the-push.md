# After the push

## Phase 6 — the config that produced the wrong identity

```
git config --show-origin --get user.email          # in the user's real checkout — which file set it
git config --global user.email                     # the usual culprit
```

- Wrong globally → `git config --global user.email '<new@email>'` and `user.name`, after confirming with the user.
- Right globally but wrong in one repo → the repo-local value wins; fix it there.
- Several identities on purpose (work and personal) → the durable fix is a conditional include in `~/.gitconfig`, not a per-repo edit that gets forgotten on the next clone:
  ```
  [includeIf "gitdir:~/work/"]
      path = ~/.gitconfig-work
  ```
- If a second machine is involved, the same config is wrong there too. Say so; you cannot fix it from here.

## Phase 7 — residuals to name when they apply

- Old commits stay reachable by direct SHA on every major host until its garbage collection runs, and the host will not promise when. If the old address must actually disappear, the reliable paths are a support request (GitHub Support can drop the dangling commits) or deleting and recreating the repository — and for a repo about to be made public, do it before publication, not after.
- A `.mailmap` file does not solve this. It rewrites what *git's own* output shows locally; the host reads the raw email out of the commit object and displays that. This is why the history has to change.
- Contribution graph — GitHub counts a commit toward the profile only when it sits on the default branch (or `gh-pages`) with an email tied to the account. Attribution can be correct on the commit page while the graph takes time to reflect it.
- Co-author trailers — `Co-Authored-By:` lines live in the commit *message*, which an identity rewrite does not touch. If the old address appears there too, say so; changing it is a message rewrite (`filter-repo --replace-message`), a separate decision.
