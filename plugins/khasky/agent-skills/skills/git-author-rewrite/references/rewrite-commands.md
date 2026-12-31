# Rewrite commands

Phase 2, run in the working clone from Phase 0 step 3, not in the mirror, and only after the confirmation gate and a verified backup.

Install: `pip install git-filter-repo` (all platforms), `brew install git-filter-repo` (macOS), the distro package on Linux (`apt install git-filter-repo`, `dnf install git-filter-repo`), `scoop install git-filter-repo` (Windows).

Shell. On Windows the `filter-branch` fallback — a multi-line POSIX shell script — and the `xargs` cleanup in Phase 2 both need Git Bash, which ships with Git for Windows; PowerShell quoting mangles the first and has no `xargs` for the second. `filter-repo` invocations and the plain git commands are safe in either shell.

## Preferred: `git filter-repo`

Scope `identity` — a mailmap is the exact tool for "this address is really that person", and it covers author, committer, and tagger in one pass:

```
printf '%s\n' 'New Name <new@email> <OLD_EMAIL>' > ../identity.mailmap
git filter-repo --mailmap ../identity.mailmap
```

Add one line per bad address to catch several at once. Names in a mailmap are matched loosely; the email is the reliable key, so key on `OLD_EMAIL`.

Scope `commit` — target the single original hash:

```
git filter-repo --commit-callback '
if commit.original_id == b"<TARGET_SHA>":
    commit.author_name     = b"New Name"
    commit.author_email    = b"new@email"
    commit.committer_name  = b"New Name"
    commit.committer_email = b"new@email"
'
```

Drop the two `committer_*` lines for `--field author`, the two `author_*` lines for `--field committer`.

Two behaviours to expect and handle, not to be surprised by:

- `filter-repo` removes the `origin` remote after a rewrite, on purpose, so nothing pushes by reflex. Re-add it in Phase 4.
- It refuses to run outside a fresh clone unless forced. That refusal is a feature — if you hit it, you are in the wrong directory. Do not reach for `--force` to silence it.

## Fallback: `git filter-branch` (only without `filter-repo`)

In Git Bash. `--` separates filter-branch's options from the rev-list arguments that select refs; `--branches --tags` is what makes it cover the whole repository instead of just `HEAD`.

```
FILTER_BRANCH_SQUELCH_WARNING=1 git filter-branch -f --env-filter '
NEW_NAME="New Name"
NEW_EMAIL="new@email"
OLD_EMAIL="old@email"
# --scope commit: guard on the hash instead — [ "$GIT_COMMIT" = "<TARGET_SHA>" ]
if [ "$GIT_AUTHOR_EMAIL" = "$OLD_EMAIL" ]; then
  export GIT_AUTHOR_NAME="$NEW_NAME";    export GIT_AUTHOR_EMAIL="$NEW_EMAIL"
fi
if [ "$GIT_COMMITTER_EMAIL" = "$OLD_EMAIL" ]; then
  export GIT_COMMITTER_NAME="$NEW_NAME"; export GIT_COMMITTER_EMAIL="$NEW_EMAIL"
fi
' -- --branches --tags
```

Then drop the two sets of refs that still point at the old objects. Skip either one and every verification below keeps reporting the old address — from history that is genuinely still there:

```
git for-each-ref --format='%(refname)' refs/original | xargs -n1 git update-ref -d
git remote remove origin                       # refs/remotes/origin/* still hold the old identity
git reflog expire --expire=now --all && git gc --prune=now
```

`filter-branch` rewrites `refs/heads` and `refs/tags` only, so a plain clone keeps a full copy of the old history under `refs/remotes/origin/*`. Dropping the remote is exactly what `filter-repo` does for itself; Phase 4 re-adds it.

Use an exact `=` match on the address. A substring match (`case "$GIT_AUTHOR_EMAIL" in *acme*`) is the right tool only when the user explicitly wants a whole domain rewritten — and then it needs saying out loud, because it will catch addresses nobody listed.

## When the old address survives

`OLD_EMAIL` still present → some ref still points into the old history: `filter-branch` run without `--branches --tags`, `refs/original` not pruned, or the `origin` remote-tracking refs still in place. Re-run `git log --branches --tags --format='%ae%n%ce' | sort -u` — if *that* is clean, the residue is only in refs you are not pushing, and Phase 2's cleanup was skipped. Fix it and re-check; do not push on a `--all` that still shows the old address.

## Why Phase 1 records `OLD_TREE`

`OLD_TREE` is recorded here, from the backup, because the working clone loses the old objects during Phase 2's cleanup: after that, `git diff <OLD_SHA> HEAD` answers `fatal: bad object`, while comparing tree hashes still proves the content is untouched.
