# Clamshell plugin for Claude Code and Codex

This plugin lets Claude Code and Codex keep a MacBook awake with the lid closed during long local runs, with no external display, sudo or admin rights. Using Clamshell's `clamshell` command, the agent checks whether Clamshell is already armed (leaving sessions armed by you or by Clamshell's Arm While Agents Work module alone), arms it before you close the lid, explains any refusal, and disarms its own session when the work finishes so normal lid sleep returns. If Clamshell is not installed, the agent can check Mac compatibility and install it with Homebrew after you agree. Requires the Clamshell for Mac app (paid, free 7-day trial) on an Apple Silicon MacBook running macOS 14 or later, with version 2.1.0 or later for the `clamshell` command.

## What it does

The plugin adds one skill, `clamshell-lid-closed`. Your agent uses it when you
say you are about to close the lid, leave a long task running, or ask how to
keep the Mac awake. With it, the agent:

- finds Clamshell's `clamshell` command, or offers to install Clamshell with
  Homebrew (`brew install --cask clamshell`) if you agree;
- checks `clamshell status` first, and leaves a session alone if you or one of
  Clamshell's modules already armed it;
- runs `clamshell arm` before you close the lid and tells you if arming was
  refused, quoting the reason (for example, the trial has ended or the Mac is
  too hot);
- runs `clamshell disarm` when the work is done, so the Mac sleeps normally
  again.

## Requirements

- Clamshell for Mac (https://clamshell.dev/), version 2.1.0 or later for the
  `clamshell` command. Older versions work through `clamshell://` URLs, which
  report no result.
- An Apple Silicon Mac laptop on macOS 14 or later.
- Clamshell is a paid app: free for 7 days, then $9.99 once for one Mac. It is
  also included in Setapp. The plugin itself is free.

## Install

Claude Code:

```sh
claude plugin marketplace add matyasrathonyi/clamshell-for-mac
claude plugin install clamshell@clamshell-for-mac
```

Codex:

```sh
codex plugin marketplace add matyasrathonyi/clamshell-for-mac
codex plugin add clamshell@clamshell-for-mac
```

Other agents that read `SKILL.md`: `npx skills add matyasrathonyi/clamshell-for-mac`.

## What it runs and sends

The plugin has no hooks, MCP servers or scripts. It is one Markdown file of
instructions. Following it, your agent may run these commands on your Mac,
and tells you before it arms, disarms or installs anything:

- `clamshell arm`, `clamshell disarm` and `clamshell status` (or the same
  command inside `Clamshell.app/Contents/Helpers/`);
- `mdfind`, `uname -m` and `sw_vers` to find Clamshell and check the Mac;
- `brew install --cask clamshell` and `open -a Clamshell`, only after you agree.

None of these send your data anywhere. Installing with Homebrew downloads
Clamshell from clamshell.dev.

## Why there are no hooks

Clamshell's own Arm While Agents Work module (Settings > Modules > Agents)
already arms Clamshell while your agents work and lets the Mac sleep about 2
minutes after they stop. Hooks that armed and disarmed on every session would
take over that module's sessions and could disarm while another agent is
still working, so the plugin leaves automatic arming to the module.

## Support

Issues: https://github.com/matyasrathonyi/clamshell-for-mac/issues.
Email: hello@clamshell.dev.

The skill and this plugin are licensed under CC BY 4.0. The Clamshell app is
proprietary.
