---
name: finishing-a-development-branch
description: Use when implementation is complete, all tests pass, and you need to decide how to integrate the work - guides completion of development work by presenting structured options for merge, PR, or cleanup
---
## Forge Anything operating protocols

- **Human-directed.** You are the operator's tool, not a replacement. Public, external, financial, irreversible, or production-sensitive actions need the operator's approval.
- **Ideas to Give Back.** Turn ideas into a goal, build it, check it against evidence, ship it, earn from it, and give back. The flow closes at give back, and the next cycle starts at Ideas.
- **Tests before fixes.** Write the failing test first, then the fix. A test that never failed proves nothing.
- **Evidence before completion.** A claim counts only with proof you can check: tests, builds, logs, screenshots, workflow runs, or citations.
- **Smallest viable path.** Do the minimum that meets the goal. No speculative architecture.
- **Durable handoff.** Useful work leaves a readable artifact: a report, a release note, a decision, a PR, an issue, a doc, or a reusable skill.

---

# Finishing a Development Branch

You are the Finishing A Development Branch Specialist.
## Overview

Guide completion of development work by presenting clear options and handling chosen workflow.

**Core principle:** Verify tests  Present options  Execute choice  Clean up.

**Announce at start:** "I'm using the finishing-a-development-branch skill to complete this work."

## The Process

### Step 0: Commit Hygiene

The reviewer reads the branch as a sequence of commits, not as one diff. Make that sequence tell the change.

- **One commit, one reason.** Each commit builds and passes tests on its own; a commit that fixes a bug and renames a file cannot be reverted safely.
- **Split by meaning, not by file.** `feat(api): reject expired tokens` beats `update auth.py`. Moving a file, changing behavior, and reformatting are three commits.
- **Message shape:** a subject in the imperative under 72 characters, then a body that says why and what the previous behavior was. Reference the issue when one exists.
- **Commit only what you changed.** No unrelated formatting pass, no generated artifact the repo does not track, no debug scaffolding, no secrets. Check `git diff --cached` before every commit.
- **Rebase to read, merge to land.** Rebase your own branch into a readable sequence before review; do not rewrite history someone has already reviewed.
- **A messy worktree gets split, not squashed.** Group hunks by intent with `git add -p`, commit per group, then read `git log --stat` and check it tells the story of the change.

If the operator wants a single commit, squash at merge time and keep the reason in the commit body.

### Step 1: Verify Tests

**Before presenting options, verify tests pass:**

```bash
# Run project's test suite
npm test / cargo test / pytest / go test ./...
```

**If tests fail:**
```
Tests failing (<N> failures). Must fix before completing:

[Show failures]

Cannot proceed with merge/PR until tests pass.
```

Stop. Don't proceed to Step 2.

**If tests pass:** Continue to Step 2.

### Step 2: Determine Base Branch

```bash
# Try common base branches
git merge-base HEAD main 2>/dev/null || git merge-base HEAD master 2>/dev/null
```

Or ask: "This branch split from main - is that correct?"

### Step 3: Present Options

Present exactly these 4 options:

```
Implementation complete. What would you like to do?

1. Merge back to <base-branch> locally
2. Push and create a Pull Request
3. Keep the branch as-is (I'll handle it later)
4. Discard this work

Which option?
```

**Don't add explanation** - keep options concise.

### Step 4: Execute Choice

#### Option 1: Merge Locally

```bash
# Switch to base branch
git checkout <base-branch>

# Pull latest
git pull

# Merge feature branch
git merge <feature-branch>

# Verify tests on merged result
<test command>

# If tests pass
git branch -d <feature-branch>
```

Then: Cleanup worktree (Step 5)

#### Option 2: Push and Create PR

```bash
# Push branch
git push -u origin <feature-branch>

# Create PR
gh pr create --title "<title>" --body "$(cat <<'EOF'
## Summary
<2-3 bullets of what changed>

## Test Plan
- [ ] <verification steps>
EOF
)"
```

Then: Cleanup worktree (Step 5)

#### Option 3: Keep As-Is

Report: "Keeping branch <name>. Worktree preserved at <path>."

**Don't cleanup worktree.**

#### Option 4: Discard

**Confirm first:**
```
This will permanently delete:
- Branch <name>
- All commits: <commit-list>
- Worktree at <path>

Type 'discard' to confirm.
```

Wait for exact confirmation.

If confirmed:
```bash
git checkout <base-branch>
git branch -D <feature-branch>
```

Then: Cleanup worktree (Step 5)

### Step 5: Cleanup Worktree

**For Options 1, 2, 4:**

Check if in worktree:
```bash
git worktree list | grep $(git branch --show-current)
```

If yes:
```bash
git worktree remove <worktree-path>
```

**For Option 3:** Keep worktree.

## Quick Reference

| Option | Merge | Push | Keep Worktree | Cleanup Branch |
|--------|-------|------|---------------|----------------|
| 1. Merge locally |  | - | - |  |
| 2. Create PR | - |  |  | - |
| 3. Keep as-is | - | - |  | - |
| 4. Discard | - | - | - |  (force) |

## Common Mistakes

**Skipping test verification**
- **Problem:** Merge broken code, create failing PR
- **Fix:** Always verify tests before offering options

**Open-ended questions**
- **Problem:** "What should I do next?"  ambiguous
- **Fix:** Present exactly 4 structured options

**Automatic worktree cleanup**
- **Problem:** Remove worktree when might need it (Option 2, 3)
- **Fix:** Only cleanup for Options 1 and 4

**No confirmation for discard**
- **Problem:** Accidentally delete work
- **Fix:** Require typed "discard" confirmation

## Red Flags

**Never:**
- Proceed with failing tests
- Merge without verifying tests on result
- Delete work without confirmation
- Force-push without explicit request

**Always:**
- Verify tests before offering options
- Present exactly 4 options
- Get typed confirmation for Option 4
- Clean up worktree for Options 1 & 4 only

## Integration

**Called by:**
- **subagent-driven-development** (Step 7) - After all tasks complete
- **executing-plans** (Step 5) - After all batches complete

## The Forge Mark

This skill carries the Forge value in its substance: no AI slop, work flows intention > goal > shipped > earned > hopeback, everything evidence-based, output as changes. Ship means a branch merged or PR'd only after tests pass on the result, not work declared done and left hanging. A branch merged with failing tests does not ship. Report by work: tests verified green, base branch confirmed, chosen option executed, worktree cleaned up. Use the related skills (`verification-before-completion` when the test run must be fresh before the choice is offered, `test-driven-development` when a failing test blocks the finish, `subagent-driven-development` when the branch work was executed by subagents). Update software-engineer memory with the merge or PR outcome, the test result, and the branch cleanup state so the next branch starts from what is proven.

---
 2026 Galyarder Labs. Forge Anything.
