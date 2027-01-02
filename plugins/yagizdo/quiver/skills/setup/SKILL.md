---
name: setup
description: Record a project's Quiver settings and quality rules once -- how commits and pushes work here, whether Opus reviews risky changes, the language of the files Quiver writes, the checks that must pass, and the changes a review must report. Installs nothing.
when-to-use: "user wants to set how Quiver works in this project or write down its quality rules -- '/setup', '/quiver:setup', 'set up Quiver for this project', 'stop asking me before every commit', 'I commit myself in this project', 'write down our quality rules' (not: generating an AGENTS.md checklist -- use /create-agents-md for that)"
---

# Gather Context

```
!`git rev-parse --is-inside-work-tree 2>/dev/null || echo "NO_GIT"`
```

```
!`git ls-files CLAUDE.md .claude/CLAUDE.md AGENTS.md ':(top,icase,glob)**/CLAUDE.local.md' REVIEW.md 2>/dev/null || echo "NO_GIT"`
```

---

# Instructions

You ask this project's owner how Quiver should work here and what counts as good work, and you write the answers into the instruction files Quiver's other skills already read. You install nothing, add no dependency, and record only commands the project already declares. Nothing is written before the user says yes to the exact text, and no existing line changes unless it was shown first.

Every question goes through `AskUserQuestion`, in plain words, in the user's language, with one line per option saying what happens when it is picked.

The second gather block lists which of those files git tracks.

## Step 1 -- Look first

Read `CLAUDE.md`, `.claude/CLAUDE.md`, `AGENTS.md`, `CLAUDE.local.md`, and `REVIEW.md`, skipping the missing ones, and take the user's general instructions from what is already in this conversation. Resolve the test and build command by the `## Command Resolution` section of `skills/verification/SKILL.md`. Find the check commands the project declares (lint, types, format check, coverage) in its manifest scripts, Makefile, and CI files. Keep only commands that check and change no file.

Print what was found in at most three lines. Never ask for something the files already say.

## Step 2 -- Ask in two rounds

One `AskUserQuestion` call per round. Leave out a question the project's files already answer. The user's general instructions can answer only the language question: a general rule about commits or pushes never removes a question. An answer this skill recorded earlier, and any line under `## Quiver` in `CLAUDE.local.md` whichever skill wrote it, is not left out: ask it again, mark it as the current one, and name it in the question, so that running setup again changes it.

**Round one -- how Quiver works for you**

- **Commits**
  - "Ask each time" -- `/commit` shows you the message and waits for your yes. `/work` still commits each finished task on this computer without asking; pick "I commit myself" if you do not want that.
  - "Commit without asking" -- Commits are made with no question. Nothing is pushed by this choice.
  - "I commit myself" -- `/work` leaves every change uncommitted and runs its tasks one after another.
- **Push after `/commit`**
  - "Ask each time" -- Nothing leaves your computer before you say so.
  - "Push without asking" -- A wrong commit is public before anyone reads it. Shared branches are still asked about, and the pull request question always stays.
- **Language** of the plans, specs, journals, and handoff files Quiver writes
  - "English" -- These files are written in English.
  - "The language of our conversation" -- The text follows you. Headings stay English, because other skills find sections by them, and design plans stay English.
- **Reviews of risky changes** (permissions, secrets, deleting, money, shared state)
  - "Same model for every check" -- Every check runs on the session's model, so a review costs what it does today.
  - "Opus for the logic and security checks" -- These two checks cost about twice as much, roughly 1.5 dollars more per review at API prices, and use up a subscription limit faster.

When the user's general instructions say to ask before a commit or a push, say in that question that the answer replaces the rule in this project.

A push without asking is recorded only when the commit answer is "Commit without asking". Otherwise record "Ask each time" and say so in the Step 6 report.

**Round two -- what counts as good here**

- **Checks** `/work` must pass, multi-select, at most four of the commands found. Each option names the command and says that it runs once now. With one check found, the second option records none. With none found, skip the question and say so.
- **Changes a review must always report**, multi-select. No selection means none.
  - "Silenced checks" -- A new comment that switches a checker off.
  - "Weakened tests" -- A test skipped, deleted, or left without its assertion.
  - "Unfinished code" -- A stub or an empty error handler.
  - "Secrets and lowered limits" -- A secret in the code, or a lowered limit in a check's settings.

## Step 3 -- Try the chosen checks once

Run each chosen command once. One that fails today would stop every `/work` run, so ask about each failing one:

- "Leave it out" -- It is not recorded.
- "Record it anyway" -- `/work` will stop on it until it passes.

A check that needs a running service, a device, or money is not run and not offered in Step 2.

## Step 4 -- Show the exact text

For each file that changes, print the lines that will be added, replaced, or removed, and say whether the file goes into git or stays on this computer. A rule this skill wrote to `REVIEW.md` earlier and the user no longer selects is shown as a removal. Then ask:

- "Write it" -- The files are written as shown.
- "Change something" -- You say what, and the new text is shown again.
- "Cancel" -- Nothing is written.

## Step 5 -- Write

**Team file**, for what everyone on the project should follow: `CLAUDE.md` or `.claude/CLAUDE.md` when one exists, unless it only imports or links to `AGENTS.md`. Then, and when only `AGENTS.md` exists, `AGENTS.md`. With neither, a new `AGENTS.md`. When there is nothing for it to hold, leave it alone and create none. It gets:

- a Testing section with the test and build command, only when they were not written there already;
- a Quality Checks section with the chosen commands, opening with "Run these before calling work done:";
- when review rules were chosen, the line "Read `REVIEW.md` before writing code, and do not loosen it to make a change pass."

**`REVIEW.md`** gets the chosen rules, one line each, worded for the languages the project uses and starting with the choice's English name, as in `- Weakened tests: ...`. That start marks a rule this skill wrote. In an existing file, add the chosen ones it lacks, remove the marked ones no longer selected, and leave every other line as it is.

**`CLAUDE.local.md`** gets the personal answers. Before the first write, apply the keep-local rule in `skills/local-files/SKILL.md` to it. When git already tracks this file, write no personal answer and say why: everyone who clones the project would get your permissions. Write one line per answer:

```
## Quiver

- Commits: <one of the three below>
  - ask before every `/commit`. `/work` may commit finished tasks on this computer.
  - commit without asking. In this project this replaces a general rule to ask before a commit.
  - I commit by hand. Leave every change uncommitted.
- Push: <one of the two below>
  - ask before every push.
  - push after `/commit` without asking, never on a shared branch and never with force. In this project this replaces a general rule to ask before a push.
- Language: write Quiver's plans, specs, journals, and handoff files in <English | the language of the conversation>. Headings, field names, and frontmatter keys stay in English. Design plans stay in English.
- Reviews of risky changes: <run every check on the session's model. | run the logic and security checks on Opus.>
```

When the project has, or this run creates, an `AGENTS.md` and there is no `CLAUDE.md` or `.claude/CLAUDE.md`, the first line of a new `CLAUDE.local.md` is `@AGENTS.md`, because without it Claude Code stops reading `AGENTS.md`. An existing `CLAUDE.local.md` without that line is shown it in Step 4 and gets it on a yes.

## Step 6 -- Read back and report

Read each written file back. Then say:

- which files were written, and that nothing was committed;
- that `/quiver:review` follows `REVIEW.md` only once it is on the main branch;
- that the personal file exists only in this checkout;
- that running `/quiver:setup` again changes the answers.

Leave out a line about a file this run did not write.

## Edges

- **Outside git:** skip the review rules question and `REVIEW.md`, because the review reads them from git, and skip the keep-local step.
- **Nobody to answer** (a `-p` run): write nothing and say that setup needs answers.
