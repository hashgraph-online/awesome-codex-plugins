---
name: split-work
description: Splits one big coding job into parts that several coding agents can do at the same time in separate sessions, with no two parts editing the same file. Use when the user wants to run several agents in parallel, split a feature or refactor between sessions, or asks which parts of a job can be done at once. Plans and writes the prompts. Does not start agents or edit code.
---

# Split work between agents

Give the user a plan they can start right away: which parts run at once, which files each part owns, and a prompt to paste into each session.

## 1. Read before splitting

Read the code the job touches. Find:

- the files each piece of the job would change
- shared files that several pieces would want to change, such as routes, schemas, types, config, lockfiles, translations and generated files
- how the project runs its tests, and whether two copies can run at once (ports, databases, caches)

Don't guess file names. If you can't tell which files a piece touches, say so and look further.

## 2. Decide whether to split

Don't split when the job is small, when most of it lives in one or two files, or when each step depends on the last. Say "one agent is faster here", give the reason in one sentence, and stop.

Otherwise use the smallest number of parts that removes real waiting. Two to four is usual. More parts mean more to review and merge.

## 3. Draw the lines

1. **Every file has one owner.** List each part's files or folders. No file appears twice.
2. **Shared files go first or last.** Put them in a short first part that lands before the others start, or give them to one part that runs at the end. Adding a dependency counts as changing a shared file.
3. **Agree on the seams first.** When one part calls another's code, write down the exact function signature, data shape or endpoint, so both can work before either is finished.
4. **Each part can be checked alone.** Name the command that proves it works without the others.

If two parts need the same file and neither rule 2 nor rule 3 fixes it, merge those parts.

## 4. Write the plan

Use this shape:

**Order:** which part runs first, which run together, which runs last.

| Part | Owns | Depends on | Check |
|---|---|---|---|

**Seams:** the exact signatures or shapes the parts share. Leave this out if there are none.

**Setup:** one git worktree per part that runs at the same time, with real names filled in:

```
git worktree add ../<project>-<part> -b <part>
```

A new worktree has no untracked files. List what must be copied or installed, such as `.env` files and dependencies. Give each part its own port or database when tests need one.

**Prompts:** one code block per part, ready to paste into a new session. Each prompt has to work for an agent that hasn't seen this conversation, so include:

- the goal, and what finished looks like
- the files it owns, and the instruction to change nothing else
- the seams it must match exactly
- the command to run before it says it's done
- what to do if it needs a file it doesn't own: stop and say which file and why

**Merge order:** which branch goes in first, and the check to run after each merge.

## 5. Stop there

Don't create worktrees, start agents or edit files unless the user asks. End with the one thing most likely to go wrong with this split.
