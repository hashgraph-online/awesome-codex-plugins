---
name: git-author-rewrite
description: "Rewrites the author and committer on commits with a wrong identity, then force-pushes after access checks, a mirror backup and a confirmation gate. Use when asked to fix the name or email on commits."
disable-model-invocation: true
license: MIT
compatibility: "Requires git with push access to the target repository; git-filter-repo preferred, filter-branch as the fallback. A host CLI (gh or glab) enables the access gates; without one they are reported as unavailable."
metadata:
  author: Khasky
  tags: "git, history-rewrite, commit-author, force-push, repository-ops, safety"
  documentation: "https://github.com/khasky/agent-skills/tree/main/skills/git-author-rewrite"
---

# Git Author Rewrite

Replace the identity stamped on a commit — the `author` and `committer` name/email headers — with an identity the user actually owns, then force-push. The file tree, the commit messages, and the dates are preserved byte-for-byte; only the identity headers and, as a consequence, every affected commit hash change.

Why the ceremony: identity lives *inside* the commit object, so changing it changes the commit's hash, and every descendant commit's hash with it. That makes this an irreversible rewrite of a shared remote, not an edit. The steps below each close a specific way it goes wrong: rewriting a hash range far larger than the user pictured, pushing without write access, replacing one unowned email with another unowned email so the attribution still doesn't land, silently invalidating signatures, or force-pushing over a teammate's commit you never saw. A second clone that never got reset will push the old identity back the next day.

## Core principle

NOTHING IRREVERSIBLE UNTIL FIVE THINGS HOLD: the new identity is proven to belong to the user's account, write access is confirmed, a mirror backup exists and is verified, the hash blast radius has been counted and shown, and the user has explicitly confirmed. If any one is missing, stop at that gate.

Four invariants hold throughout:

- Never operate on the user's existing checkout. Work in a *fresh clone* in a scratch directory. If the rewrite is wrong, the scratch clone is disposable and the user's working copy was never touched.
- Author and committer are two different fields. Rewriting only the author leaves the old address in the object and on the host's commit page ("X authored and Y committed"). Rewrite both unless the user asks for one.
- One commit is never one commit. Rewriting commit `C` rewrites every commit that has `C` as an ancestor. Count them and show the number before asking for confirmation.
- Never delete the backup, and never delete a remote ref, without asking. The backup is the only rollback path.

## Guardrails

- The user's own checkout is off-limits. All work happens in a fresh scratch clone plus a mirror backup.
- Read-only until the Phase 0 confirmation gate. Everything before it can be safely abandoned.
- Every stop gate is a real stop: an unverified new email, an owner/identity mismatch, no write access, a protected branch, a changed commit count, a non-empty tree diff, or no user confirmation — each halts the skill.
- The two hard rules are absolute: the new email must be verified on the pushing account, and the repo owner must match the local identity. Neither is decided by the agent alone.
- Author and committer are rewritten together unless the user picks one; the blast radius is counted and shown before, not after.
- `--force-with-lease` on branches, never a bare `--force`; tags are force-pushed one at a time, only the ones the user names.
- The backup and any remote ref the user didn't name are never deleted by this skill.
- This re-attributes commits on a repo the user controls, to an identity the user owns. It is not a way to attribute someone else's work to a different person, and the account-ownership gate is what keeps it that way.

## Invocation

```
/git-author-rewrite <commit-url> --name '<Git Author Name>' --email '<git@email>' [--scope commit|identity] [--field author|committer|both]
```

The command is written as a standalone install names it. Installed as a plugin it carries the plugin's prefix (`/agent-skills:git-author-rewrite` in Claude Code), and an agent without slash commands takes the same arguments after the skill's name.

- `<commit-url>` — required. A web URL to a commit on any host (GitHub, GitLab, Bitbucket, Gitea/Forgejo, Azure DevOps), or `<repository-url>#<sha>` for a host whose URL shape you don't recognize.
- `--name` / `--email` — required. The replacement identity. If either is missing, ask before anything else.
- `--scope` — optional. `commit` (default): only the commit in the URL. `identity`: every commit in the repository whose author or committer email matches the one found on that commit — usually what the user means when several commits are wrong.
- `--field` — optional, defaults to `both`.

If the user invokes the skill without a URL, ask for one before doing anything else.

## Tooling check (run first)

- `git --version` — required.
- `git filter-repo --version` — preferred rewrite engine. It is what git's own documentation points to, it preserves author and committer dates, and it *strips* signatures that the rewrite invalidates instead of leaving a broken one behind.
- `git filter-branch` — the always-present fallback, used only when `filter-repo` is absent and the user does not want to install it. It is deprecated, it is slow, and it keeps the now-invalid `gpgsig` header — say so before using it.
- A host CLI — optional but strongly preferred: it verifies that the *new* email belongs to the user's account, plus write permission, branch protection, and open pull/merge requests, *before* the destructive step. Without one, none of those can be checked — say so explicitly and proceed only after the user accepts that blind spot.

Confirm each is on `PATH` (exit 0) before relying on it. Never assume `filter-repo` or a host CLI is installed.

Which host CLI. Detect the host from the URL, then use its tool; the table is in [`references/preflight-checks.md`](references/preflight-checks.md).

Where the `curl` fallback is used, read the token from an environment variable and pass it from there. Never print it in a command, a log line or the report, and if the user pasted one into the chat, say so and advise revoking it and issuing a new one.

For a host with no CLI and no token, treat every gate below that needs one as unavailable, not as passed: list which checks you could not run, and get the user's explicit acceptance before Phase 1. An unrunnable gate is a blind spot to disclose, never a gate to skip silently.

Shell. Detect the platform before running anything (`uname -s`, or `$IsWindows` in PowerShell) and pick the shell from that check rather than from habit. Which commands need Git Bash on Windows: `references/rewrite-commands.md`.

---

## Phase 0 — Input, identity, and access verification (stop gates)

Do every check your available tools allow. Each failure is a hard stop, not a warning to push past.

Steps 1 to 14 in full, with the commands and how to read each answer, are in [`references/preflight-checks.md`](references/preflight-checks.md) under the same numbers. Read it before step 1, and again when step numbers are redone after a stale push.

1. Parse the commit URL into a clone URL, an `owner/repo` path, and a SHA. The repo in the URL is the repo you are about to rewrite, a fork included; confirm with the user if the path is not the one they named.

2. Read access + existence. Non-zero exit or an auth prompt → stop.

3. Fresh clone into a scratch directory — never the user's checkout.

4. The commit exists, and this is the identity on it. Record the full SHA as `TARGET_SHA` and the old email as `OLD_EMAIL`, and show the author and the committer to the user. A commit that is not here → stop and ask.

5. Validate the replacement identity. An email with no `@`, a display name pasted into the email field, or a placeholder is a stop.

6. Hard rule — the new email must belong to the user's account, as a *verified* address or its noreply form. Not in the verified list → stop and report it; do not rewrite to an address the account does not own. A check that cannot run is unavailable, and the user confirms the address by hand.

7. Hard rule — the repo owner must match your git identity. Mismatch → stop and report it, naming the repo owner and the local identity side by side; proceed only on explicit user confirmation.

8. Decide the scope, and count what it costs: the rewrite set, every identity in the repo, the total. More than one commit carries the old identity and the user asked for `commit` → show the number and ask.

9. Blast radius — how many hashes change. Count the branches, the tags and the descendants of the earliest rewritten commit, and state the result as `N of M commits change hash`.

10. Write / admin permission and token scopes (needs a host CLI). `READ` / `null` on GitHub, or an access level under `40` (Maintainer) on GitLab → stop, you cannot push.

11. Branch protection and push protection (needs a host CLI). Force-push disallowed → stop; the user lifts protection or grants a bypass first. An unreadable push-protection state is unknown, never off.

12. Open pull / merge requests (needs a host CLI). Any in the blast radius → surface the list with its count against the total, a truncated list marked as truncated; the user closes or merges them first.

13. Signatures. Any in range → tell the user those commits come out unsigned.

14. Forks and other clones. A rewrite reaches neither; say both plainly.

15. Confirmation gate. State exactly what will happen, then get an explicit yes:

    > This will rewrite `<field>` from `<Old Name> <OLD_EMAIL>` to `<New Name> <new@email>` on N commit(s) in `<owner>/<repo>`, changing the hash of M of T commits across branches `<list>` (and tags `<list>`), then force-push. The old hashes become unreachable from the remote tip (a verified backup is kept locally). Signatures on these commits are lost. Open PRs break; forks and other clones keep the old identity. Proceed?

    No explicit confirmation → stop here. Everything up to this point was read-only.

---

## Phase 1 — Backup (mandatory, verified)

A mirror clone is the rollback path. Make it before touching anything.

```
git clone --mirror <clone-url> <scratch>/<repo>-backup-<shortsha>.git
cd <scratch>/<repo>-backup-<shortsha>.git
git rev-list --all --count            # must be > 0 — record as OLD_COUNT
git show-ref --heads                  # record each branch tip: OLD_SHA per branch
git show -s --format=%T <OLD_SHA>     # record OLD_TREE per branch — Phase 3 compares against it
git fsck --full                       # no missing or broken objects
```

Git LFS: `git lfs ls-files` non-empty → a mirror clone holds pointers, not blobs. Run `git lfs fetch --all` inside the backup, or the backup cannot restore the files.

Record every branch tip. Rollback, if ever needed:

```
git push --force <clone-url> <OLD_SHA>:refs/heads/<branch>
```

Report the backup's absolute path. Never delete it as part of this skill.

---

## Phase 2 — Rewrite the identity

Run in the working clone from Phase 0 step 3, not in the mirror.

The commands are in [`references/rewrite-commands.md`](references/rewrite-commands.md): `git filter-repo`, preferred, for either scope, and the `git filter-branch` fallback with the ref cleanup it needs. Read it before running either. When `filter-repo` refuses to run, the directory is wrong; `--force` is not the answer.

---

## Phase 3 — Verify before pushing

Nothing here touches the remote. Run all five; each one catches a different failure.

```
git log --all --format='%ae%n%ce' | sort -u          # 1. OLD_EMAIL must be gone
git show -s --format='A: %an <%ae>%nC: %cn <%ce>%nD: %ad / %cd' <NEW_SHA>   # 2. target commit
git rev-list --all --count                            # 3. must equal OLD_COUNT
git show -s --format=%T <branch>                      # 4. must equal OLD_TREE, per branch
git log --format='%h %an <%ae>' -5                    # 5. eyeball the tip
```

1. `OLD_EMAIL` still present → some ref still points into the old history. Find which under "When the old address survives" in `references/rewrite-commands.md`, fix it and re-check; do not push on a `--all` that still shows the old address.
2. The identity is the new one and the dates are unchanged. A changed author date means the wrong tool was used (an interactive rebase, not a filter) — start over from the backup.
3. A different commit count means commits were dropped or merges were flattened. Stop; a filter must not change the shape of the graph.
4. A different tree hash → the file tree changed. This must never happen for an identity rewrite: same tree hash, different commit hash, is the whole shape of a correct result. Stop and restore from the backup.
5. Sanity check by eye before anything irreversible.

Also confirm every branch and tag from Phase 0 step 9 still exists locally (`git branch -a`, `git tag`). A branch that never made it into the working clone will be left un-rewritten on the remote, and the old identity survives through it.

---

## Phase 4 — Force-push (the irreversible step)

The remote is gone by now (`filter-repo` removes it; the fallback's cleanup does too). Re-add it, then push each rewritten branch with a lease rather than a bare `--force`, so a commit that landed after your clone aborts the push instead of being destroyed:

```
git remote add origin <clone-url>                                  # removed during Phase 2
git push --force-with-lease=<branch>:<OLD_SHA> origin <branch>     # one line per branch
```

- Rejected as *stale info* → someone pushed after your backup. Stop. The confirmation was given for the numbers shown at the gate, and the tip they described has moved: go back to Phase 0, re-clone, recompute steps 8, 9, 12 and 13 (rewrite set, blast radius, open PRs, signatures) and branch protection against the new tip, show the changed numbers, and ask at step 15 again before Phase 1. Never switch to `--force` to steamroll it.
- Rejected as *protected branch* → step 11 was skipped or protection was added since; lift it and retry.
- Rejected by *push protection* (a secret found in a pushed commit) → stop. Do not scrub the secret by amending or rebasing: that changes the tree and breaks the same-tree-hash proof from Phase 3. The bypass link in the rejection is the user's decision, never taken on their behalf; report the rejection, where the secret is, and that rotating it is the fix that matters.
- Rejected with `refusing to allow an OAuth App to create or update workflow` → the token lacks the `workflow` scope (step 10); the user refreshes it, then retry.
- Tags that contain a rewritten commit moved too. A lease does not apply to them; push them explicitly and only the ones the user names: `git push --force origin refs/tags/<tag>`. A tag left un-pushed keeps the old identity reachable and the rewrite incomplete; a tag force-pushed after a release changes what that release points at. Name the tradeoff per tag, never batch it.

---

## Phase 5 — Verify on the host

The local repo being right proves nothing about what the remote and the profile page show.

```
git ls-remote origin <branch>                        # tip matches the new local HEAD
gh api repos/<owner>/<repo>/commits/<NEW_SHA> -q '.commit.author.email, .commit.committer.email, .author.login'
glab api projects/<url-encoded-path>/repository/commits/<NEW_SHA>    # read author_email, committer_email
```

- The two emails must be the new address.
- `.author.login` must not be `null`. That field is the host's own answer to "is this commit linked to an account" — a non-null login is the proof the attribution worked, and `null` means the email is not verified on the account (back to Phase 0 step 6). It is the single most useful check in this skill, because everything else can be perfect while the commit still shows an unlinked name.
- No host CLI → open the commit page in a browser and check that the avatar and account link render, and state in the report that verification was visual, not programmatic.

---

## Phase 6 — Fix what produced the wrong identity

The wrong email came from a git config, and if it is still there the next commit reintroduces it. Fixing the history without fixing the source is a symptom fix.

Find the file that set it in the user's real checkout and fix it there, after confirming with the user. The commands and the cases (global, repo-local, several identities on purpose, a second machine) are in [`references/after-the-push.md`](references/after-the-push.md); read it when this phase starts.

---

## Phase 7 — Report

Close with what happened, the evidence, and what the user must still do by hand:

```text
Repository:   <owner>/<repo>
Rewrite:      <Old Name> <old@email> → <New Name> <new@email>   (author + committer)
Scope:        N commit(s) rewritten; M of T commits changed hash
Branches:     <branch> <OLD_SHA> → <NEW_SHA>   (+ one line per branch)
Tags:         <tag> force-pushed | left at old hash (old identity still reachable)
Content:      tree <OLD_TREE> unchanged — same tree hash before and after, no files changed
Dates:        author/committer dates unchanged
Identities:   git log --all: only <new@email> remains | also <bot@address> (expected)
Backup:       <absolute path to *-backup-*.git>   (verified: OLD_COUNT commits, fsck clean)
Host check:   commit.author.email = <new@email>; author.login = <login> (attribution linked)
Signatures:   N commits lost their signature | none were signed
Config fix:   git config --global user.email now <new@email> | unchanged (was correct)
```

Manual residuals (cannot be done by command):

- Every other clone — on any other machine, the old history will be pushed back the next time someone commits there. Each one needs, before its next push:
  ```
  git fetch origin && git reset --hard origin/<branch>
  ```
  A stale clone is the single most common way this rewrite silently undoes itself.
- Open PRs — close or recreate; they reference commits that no longer exist.
- Forks — keep the old identity; a rewrite cannot reach them.
- Backup — tell the user where it is and that they can delete it once the remote is confirmed good. The skill never deletes it.
- Old commits by direct SHA, `.mailmap`, the contribution graph and co-author trailers — say which apply, from the notes in `references/after-the-push.md`.
