---
name: transfer
description: 'Create a resumable Claude Code session from the current Codex thread and print claude --resume. Args: --thread <id>, --model <model>, --effort <low|medium|high|xhigh|max>. Use when the user wants to continue this Codex thread in Claude Code.'
---

# Claude Code Transfer

Use this skill when the user wants to continue the current Codex thread in Claude Code.

Resolve `<plugin-root>` as two directories above this `SKILL.md` file. Always run the companion from that active plugin root:
`node "<plugin-root>/scripts/claude-companion.mjs" transfer $ARGUMENTS`

Run that command in the foreground, not as a background terminal or session. Do not start a second command or a detached process, and do not return before the companion command exits. If the available shell tool is `exec_command`, call it in non-interactive mode with the longest `yield_time_ms` it allows; if it returns a session id before the command exits, keep waiting on that same session with `write_stdin` and empty `chars` until it exits.

Run that companion command with `sandbox_permissions: "require_escalated"` and the justification `Allow the Claude Code companion to contact the Claude API to create a resumable session for this thread.` Do not first try the companion command in the default network-disabled sandbox.

Do not launch Claude interactively. Do not create a tracked background job. The companion prints the resume command.

Supported arguments: `--thread <id>`, `--model <model>`, `--effort <low|medium|high|xhigh|max>`

Pass `--thread` only when the user supplies a thread id. Otherwise omit it so the companion reads `CODEX_THREAD_ID`.

Companion defaults: model=CC_PLUGIN_CODEX_DEFAULT_MODEL (otherwise opus), and effort=CC_PLUGIN_CODEX_DEFAULT_EFFORT (otherwise omitted). The companion forwards `--effort` only when the user passes it or that variable is set, so `fable`, `opus`, `sonnet`, and `haiku` each keep Claude Code's own effort default when neither is set. Claude Code owns which effort levels each model supports.

When the user omits `--model`, omit it from the companion command so the configured default can apply.
When the user omits `--effort`, omit it from the companion command so `CC_PLUGIN_CODEX_DEFAULT_EFFORT` can apply. Do not invent an effort when that variable is unset.

Forward `--model` unchanged to the companion. The companion trims surrounding whitespace, canonicalizes the friendly aliases `fable`, `opus`, `sonnet`, and `haiku` to lowercase, then forwards every other `--model` value unchanged to Claude Code. Claude Code owns alias resolution and supported effort levels; `/model` is the authoritative picker for the current account and provider.

Output:
- Present the companion stdout exactly as returned.
- Do not add extra prose or reformat it.
