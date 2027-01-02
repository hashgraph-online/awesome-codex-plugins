---
name: pendulum-review-here
description: "Review one Pendulum Objective's pull request by number, in this session or in local mode's sandbox, posting only on the user's yes. Use when the user asks to review a Pendulum PR. Not for other pull requests, or for answering a review's comments, which Pendulum's worker does."
---

# Review an Objective's pull request

One review, with two passes on a PR's first review. `<plugin root>` is `${CLAUDE_PLUGIN_ROOT}` in Claude Code, elsewhere two directories above this SKILL.md; where `pendulum` is not on PATH (only Claude Code puts the plugin's `bin/` there), run `node <plugin root>/scripts/local.mjs` instead.

## Gather

1. `gh pr view <pr> --json number,title,body,headRefName,baseRefName,baseRefOid,isDraft,headRefOid`; the head is a `pendulum/<issue>` branch, or the user said to review it anyway.
2. The Objective issue: the number from the branch, then `pendulum issue <issue> --out <file outside the clone>`; read that file, never the issue on GitHub. It refuses an issue whose author, last editor or latest title renamer cannot push and is no pinned maintainer: stop and relay its message; the review job Blocks such an Objective, and `post-review` posts nothing for it.
3. The diff: `gh pr diff <pr>`.
4. `gh pr checks <pr>`: if validation has not passed, say so; reviewing a red PR is the user's choice.
5. Check the PR's reviews for `<!-- pendulum:<issue>:review -->` from Pendulum or someone who can push. If present, stop unless the user wants another review. Later commits get the first pass alone.

## Ask

Offer two ways, the default first, saying what each writes and spends:

- **In this session (default).** Review here on this session's account; it is posted only on a second yes, once the user has read it (Review, below).
- **Sandboxed with `pendulum review <pr> --wait`.** Local mode uses this machine's harness login. The reviewer posts findings and the worker can commit answers. A third consecutive held answer gets one last review without an answer or fix pass. Findings Block. With `auto_merge` on, Pendulum follows checks and the merge queue through merge. Without `--wait`, a pending PR needs `pendulum serve` or the Action. The stage stops at `max_usd` (doctor's `settings` row) and counts toward `daily_usd`. Local mode requires pendulum-setup. Relay any refusal and its fix.

Either posts a public review as the user (local mode's token, else their `gh` login). Ask which; act only on a yes.

## Sandboxed

Run it in the background and tell the user its exit and the review's link, not every line; for any exit but 0, relay its last lines (75 is paused; they name the resume command). Where this harness cannot, give the user the command to run in their own terminal, and read its output once they say it ended.

## Review

Give the `reviewer` agent the issue, diff, base (`baseRefOid`), PR body and absolute path to `<plugin root>/skills/pendulum-review-pr/SKILL.md`. On that agent's pinned model you may follow the skill yourself. Keep its JSON judgments and comments.

On a first review, run the bug pass independently beside it. Follow [reference.md](reference.md) for that pass, review policy and posting.

Write that JSON to a file outside the clone. Show the user the judgments and the comments, one per line as `path:line: first sentence`, and ask whether to post them. On a yes, run `pendulum post-review <pr> <file>` ([reference.md](reference.md), Posting). Post nothing yourself; never approve, never request changes.

## After

Say how many comments were posted. The worker (the pendulum-run skill on the branch, or the Action's worker pass) answers them, not you. The Action's answer pass answers this review like its own, since it carries the marker and comes from someone who can push.
