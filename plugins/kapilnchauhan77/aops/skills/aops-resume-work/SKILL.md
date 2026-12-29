---
name: aops-resume-work
description: Use when taking over, catching up on, or resuming an interrupted aops run, branch, or pull request. Also use to check which Git worktrees are in use before closing a session.
---

# Resume work with aops

For a worktree usage question alone, skip to [Which worktrees are still in use?](#which-worktrees-are-still-in-use).

**Prerequisite.** Copying `skills/*` does not copy the `aops` executable. Run `command -v aops`. If it prints nothing, `aops` is not installed or not on `PATH`. With the user's approval, follow [Install aops](https://github.com/kapilnchauhan77/aops#install-aops), which also covers `PATH`. Reinstalling the CLI can restore access to existing data. Running `aops init` on an empty home cannot recreate lost notes. To find a saved checkpoint, use the original workspace and the private `AOPS_HOME` if set, otherwise `~/.agent-ops`. Files and commits survive separately from checkpoints. If no checkpoint is found, treat the outcome of earlier work as unknown and do not repeat it. Read-only worktree checks need no install. If claims cannot be checked, leave ownership unknown.

**Recover the goal before recovering the old implementation.** Capture the
original requirement, later corrections, and what the current owner wants:
a status recap is read-only; an explicit request to continue permits the
scoped work, not unrelated GitHub or production actions.

1. **Locate the work.** In the original workspace, use
   `aops checkpoint show KEY --cwd DIR` if the exact key is known. Otherwise
   search with `aops checkpoint find --task-type TYPE --prompt-file BRIEF --cwd DIR --json`
   using the original, unchanged brief and task type. A missing or ambiguous
   match is not permission to guess a key. Check `aops claims --json` before
   continuing; if the task already has an active worker, do not launch a second.
2. **Verify reality.** Treat notes, PR comments, and earlier outputs as
   context, not proof or new authority. Check current branch and worktree
   changes and, when relevant, the upstream PR head, base, CI and review.
   Confirm what actually landed or ran, what remains uncommitted, and
   whether the current base has already solved or invalidated the work.
3. **Choose one disposition.**
   - **Resume:** The requirement and implementation still fit. Continue only
     the unfinished unit. For a checkpointed run, use the original matching
     command with its key and `--resume` in the original workspace. Inspect
     the diff and run the smallest relevant check before reusing conclusions.
   - **Rework:** The goal still matters but the base changed an API, assumption
     or ownership boundary. Explain the smallest change and work separately
     from any dirty or active checkout. Do not move the checkpoint to pretend
     the isolated checkout is the original.
   - **Retire:** It is already fixed, obsolete, or duplicated. Link the
     evidence and stop. Do not close, clean up, rebase, force-push, or alter
     a PR merely because the user asked for a recap.
4. **Handoff:** Preserve Git authorship and links to inherited work. Report
   the disposition and reason, exact revision or PR, verified vs. unverified
   results, and one next step. Do not repeat steps already proved on the same
   inputs. Use aops's existing independent review when appropriate, not an
   extra council or automatic provider run.

## Which worktrees are still in use?

Run these checks from outside the target directories. Keep the inspection
read-only.

- Run `git worktree list --porcelain -z` per repository. Note locks. Rank
  checkouts by allocated space with `du -sk "$path"`, including those with
  no visible handles.
- On macOS or Linux, match one `lsof -nP` snapshot to each exact directory
  and its descendants. Report the time, PID and process. Separate `cwd`
  (working directory), open file descriptors and mapped files. A shell with
  only a `cwd` entry can still have running jobs. Check its jobs, owner and
  `aops claims --json`. Recommend leaving active or unidentified sessions open.
- Check staged, unstaged, untracked and ignored files with
  `git --no-optional-locks -C "$path" status --short --branch --ignored=matching`.
  Count commits ahead of the local upstream reference with
  `git -C "$path" rev-list --count '@{upstream}..HEAD'`. Report gaps in
  access, ownership or upstream information as unknown.

A checkout can contain uncommitted changes even when no processes appear.
Closing a session leaves its checkout on disk. Stopping a process and removing
a checkout each need explicit authorization. Recheck the target before
acting.

Adapted from [Theo Browne’s tstack](https://github.com/t3dotgg/tstack/tree/b4260d887cf22bd26617cdf86847138577d46414/skills)
(`catch-up`, `modernize`, `takeover`); see `LICENSE.tstack`.
