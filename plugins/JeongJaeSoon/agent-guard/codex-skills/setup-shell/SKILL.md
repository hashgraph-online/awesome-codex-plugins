---
name: setup-shell
description: Install or refresh Agent Guard's plugin-local shell integration. Only the user starts this skill, to put agent-guard and the agx masking command in bash and zsh or when a shell-integration warning says to rerun setup-shell.
---

# Set Up Agent Guard Shell

Read and follow the canonical instructions in
`../../skills/setup-shell/SKILL.md`, relative to this file. That source is also
the Claude Code entry point; the plugin-local command and approval requirements
are identical.

Before you ask for approval, tell the user what the integration does for Codex:

- New bash and zsh shells find `agent-guard`, and `agx <command>` prints the
  output of that command with secrets masked.
- Automatic masking of commands such as `cat` works only inside Claude Code. It
  stays off in Codex, whatever the setup output says.
- Codex tool calls are protected by the plugin hooks, which do not need this
  integration.
