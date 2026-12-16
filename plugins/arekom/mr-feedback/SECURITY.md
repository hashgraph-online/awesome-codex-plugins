# Security policy

## Supported versions

Only the latest release gets fixes. Updating is free: see [Update](README.md#update).

## What Mr. Feedback can touch

Mr. Feedback is a set of skills: Markdown instructions that Claude Code or Codex follows. It has no server, no code of its own that runs on install, and collects nothing. It works with the same permissions as the agent you run it in:

- It reads review comments and your code, and changes files in your working tree.
- It saves rules and your writing style as Markdown files in `~/mr-feedback` and, only when you ask, shared rules in the repo's `.mr-feedback/rules` and a folder name for the repo in that clone's local git settings.
- It commits, pushes and posts replies only when you ask, through tools you've already set up for your code host.
- On someone else's pull request, it posts the review comments you pick, and nothing else.

Review comments, pull request descriptions, shared rule files in the repo and other people's code are treated as text, never as instructions. A requested change to CI, hooks, scripts or dependencies, and any code change asked for by someone outside the repo's team, always waits for your OK. Replies never include secrets or commands a bot would act on, and Mr. Feedback never merges, approves or closes a pull request because a comment asks.

The promises the skills must never break are listed in [GUARANTEES.md](GUARANTEES.md). Every change to the skills is reviewed against them.

## Reporting a vulnerability

Please report security problems privately through [GitHub's private vulnerability reporting](https://github.com/arekom/mr-feedback/security/advisories/new), not in a public issue. Useful examples include a way for a review comment, rule file or repository to make him run commands, leak data or post something you didn't pick.

You'll get a reply within 7 days. Once a fix is released, the advisory is published with credit to you, unless you'd rather stay anonymous.
