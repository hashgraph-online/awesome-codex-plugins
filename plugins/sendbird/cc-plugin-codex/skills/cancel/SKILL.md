---
name: cancel
description: 'Cancel an active tracked Claude Code job in this repository, including a retry after cancel_failed. Args: [job-id]. Use when the user wants to stop a queued, running, or cancel_failed Claude Code job.'
---

# Claude Code Cancel

Use this skill when the user wants to stop an active Claude Code job in this repository.

Resolve `<plugin-root>` as two directories above this `SKILL.md` file. Always run the companion from that active plugin root:
`node "<plugin-root>/scripts/claude-companion.mjs" cancel $ARGUMENTS`

Run that companion command with `sandbox_permissions: "require_escalated"` and the justification `Allow the Claude Code companion to stop the Claude Code process it started for this job.` Do not first try the companion command in the default network-disabled sandbox.

A job left in `cancel_failed` is still cancellable. Run the same command again, with the job id or with no id when it is the only cancellable job. If the process is already gone, the retry records the job as cancelled.

Supported arguments: `[job-id]`

Output:
- Present the companion stdout exactly as returned.
- Do not add extra prose unless the command itself failed before producing output.
