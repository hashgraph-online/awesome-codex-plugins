# Taking files out of Git

When the owner asks to take files out of Git, in this conversation or any other, follow this page.
The files stay on the computer. Other uncommitted work is not touched. Nothing is pushed: that stays
the owner's. Never rewrite a commit that was pushed, and never push with force.

The repository is the one that holds the files: the project's, or the records' own. `ns share` names
the repository that holds the records. Paths below are as Git names them from that repository.

## Find out whether they were pushed

Fetch first, and stop if the remote cannot be reached. Do not assume a commit was never pushed.

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" untrack --held PATH... --json
```

`--repository DIR` names the repository when it is not the one that holds the records. A name
`ns share` gives a record is taken under the records folder. Use the `files` array of the answer
for every Git command below. The answer says `pushed`, lists each commit that holds the files, and
names the offer: `rewrite` when none of those commits was pushed, `from-now-on` when one was,
`index` when the index holds them and no commit does, `nothing` when neither a commit nor the index
holds them.

A remote with several branches and tags is fetched whole. A commit is pushed when any remote branch
or tag holds it.

## A shift at work on the branch

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" status
git -C "$REPO" branch --show-current
git -C "$REPO" worktree list
```

A rewrite walks every local branch. Taking the files out from now on adds a commit on every local
branch that still holds them. If a shift is armed and its worktree is this repository, or a
worktree of this repository, do not rewrite and do not take the files out. Say that a shift is at
work on that branch, and that changing the branch would take it from under the shift.

## Show what would change, and wait

Show the files, each commit that holds them, and that a rewrite gives those commits new ids. The
owner can leave files out. Start only on their yes. After a no, change nothing.

- Never pushed (`rewrite`): offer to take the files out of Git and out of the local commits, so that
  no trace of them is sent with the first push.
- Pushed (`from-now-on`): offer only to take them out from now on. Say that the copies already
  pushed stay in the history, and that a password or key in them must be changed. Do not offer to
  rewrite those commits.
- Staged, never committed (`index`): offer to take them out of the index only. No commit holds them.

## Uncommitted work

```bash
git -C "$REPO" status --porcelain
git -C "$REPO" worktree list
```

Leave every uncommitted change as it is, including in the named files, and in every worktree of this
repository. Do not stash, reset or discard. The steps below work beside uncommitted changes, so never
ask the owner to commit or put work aside first.

## Copy the history before a rewrite

Only when the offer is `rewrite`, and only after the yes:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" untrack --copy --json
```

`--repository DIR` when the files are not in the repository that holds the records. Say where the
file is, and that it still holds the files. It sits outside the repository, so no later push can
send it. If the copy cannot be written, do not rewrite.

## Take them out of the local commits

Only for `rewrite`, after the copy. The commits are rewritten in a temporary copy of the repository, and
every local branch and tag then moves in one step, so no file on the disk is touched. A commit shared
with another local branch or worktree is rewritten there too. `--tag-name-filter cat` keeps each
annotated tag an annotated tag.

```bash
WORK=$(mktemp -d)
git clone --quiet --mirror "$REPO" "$WORK/copy.git"
FILTER_BRANCH_SQUELCH_WARNING=1 git -C "$WORK/copy.git" filter-branch --index-filter \
  "git rm --cached --ignore-unmatch -q -r -- PATH..." \
  --tag-name-filter cat --prune-empty -- --branches --tags
git -C "$REPO" fetch --quiet --no-tags --no-write-fetch-head "$WORK/copy.git" \
  "+refs/heads/*:refs/nightshift-rewrite/heads/*" "+refs/tags/*:refs/nightshift-rewrite/tags/*"
git -C "$REPO" for-each-ref --format="%(refname) %(objectname)" refs/heads refs/tags |
  while read -r ref old; do
    new=$(git -C "$REPO" rev-parse --verify --quiet "refs/nightshift-rewrite/${ref#refs/}") || continue
    [ "$new" = "$old" ] || echo "update $ref $new $old"
  done | git -C "$REPO" update-ref --stdin
git -C "$REPO" for-each-ref --format="delete %(refname)" refs/nightshift-rewrite |
  git -C "$REPO" update-ref --stdin
```

A branch that moved meanwhile makes the step fail whole, and nothing has changed: begin again. On native
Windows, run these lines in Git's own `sh`.

Then take the files out of the index, in the repository and in each worktree of it. `--cached` leaves
them on the disk, and `-f` lets go of a version that is only in the index:

```bash
git -C "$WORKTREE" rm -q -f --cached --ignore-unmatch -r -- PATH...
```

Expire what still names the old commits, `HEAD` in the repository and in each worktree, then each local
branch, and drop the objects nothing names. Never pass `--all` to `reflog expire`: it drops the owner's
stashes.

```bash
git -C "$WORKTREE" reflog expire --expire=now HEAD
git -C "$REPO" for-each-ref --format="%(refname)" refs/heads |
  while read -r ref; do git -C "$REPO" reflog expire --expire=now "$ref"; done
git -C "$REPO" gc --quiet --prune=now
```

A stash made on an old commit keeps that commit on this computer. Leave it, and say so: a push does not
send it. Remove the temporary copy in `$WORK`; the copy of the history stays.

## Take them out of the index

Only for `index`, after the yes. No commit holds them. Do not commit.

```bash
git -C "$REPO" rm --cached -r -- PATH...
```

`--cached` leaves the files on the disk. Other staged work stays staged. Do not push.

## Take them out from now on

Only for `from-now-on`, after the yes. Do not rewrite. Do not change a pushed commit's id.

If anything other than the named files is staged, stop and say so. Do not commit that other work.

On the current branch, and in every other worktree of this repository whose checked-out branch still
holds the files at its tip:

```bash
git -C "$WORKTREE" rm --cached -r -- PATH...
git -C "$WORKTREE" commit -m "Take files that should not be in Git out of it"
```

The commit has no pathspec, so Git keeps the deletion from the index and does not read the files
back from the disk. `--cached` leaves the files on the disk.

For every other local branch whose tip still holds the files, add a commit on that branch without
checking it out:

```bash
INDEX=$(mktemp)
GIT_INDEX_FILE="$INDEX" git -C "$REPO" read-tree "$BRANCH"
GIT_INDEX_FILE="$INDEX" git -C "$REPO" rm --cached --ignore-unmatch -r -- PATH...
TREE=$(GIT_INDEX_FILE="$INDEX" git -C "$REPO" write-tree)
PARENT=$(git -C "$REPO" rev-parse "$BRANCH")
NEW=$(git -C "$REPO" commit-tree "$TREE" -p "$PARENT" -m "Take files that should not be in Git out of it")
git -C "$REPO" update-ref "refs/heads/$BRANCH" "$NEW" "$PARENT"
rm -f "$INDEX"
```

On native Windows, run those lines in Git's own `sh`. Do not move a tag: the copies already pushed
stay in the history. Later changes to the named files are not committed. Do not push.

## Check afterwards

For `rewrite`, nothing in the history of any local branch or tag may still hold the files:

```bash
git -C "$REPO" log --branches --tags -- PATH...
```

must print nothing. Then, for each local branch and each local tag:

```bash
git -C "$REPO" ls-tree -r --name-only REF -- PATH...
```

must print nothing.

For `from-now-on` and `index`, historical commits still hold the files. Do not rewrite them to make
a log check pass. For each local branch:

```bash
git -C "$REPO" ls-tree -r --name-only BRANCH -- PATH...
```

must print nothing. And:

```bash
git -C "$REPO" ls-files -- PATH...
```

must print nothing. Tags keep naming the commits they named; those copies stay in the history.

If a rewrite ran, each rewritten commit has a new id. If the files were taken out from now on, every
pushed commit keeps its id.

Say what was done, where the copy is when one was made, and that a push is still the owner's.
