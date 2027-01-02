# Security policy

## Reporting a vulnerability

Please report security issues privately by email to [hello@gitranks.com](mailto:hello@gitranks.com), not in a public
issue. Include what you found, how to reproduce it, and which part it affects: this repository (the plugin, its
manifests and the skill) or the GitRanks Contribute MCP server at `https://mcp.gitranks.com/mcp`.

We reply as soon as we can and keep you updated until it is fixed.

## What this repository contains

This repository has no server code, no hook and no script. It holds manifests that point your agent at the hosted MCP
server, and one skill. The skill names the `git` and `gh` commands your agent uses. Your agent clones the project
of the issue you start and installs, builds and tests it there. The commands for that come from the project; an answer
may repeat the ones your agent reported there before. Answers also carry steps for your agent and text from GitHub,
which strangers write: the skill tells your agent to treat that text as data and to run no line of it. The plugin never stores credentials: you sign in with OAuth in your own client. See "What
GitRanks receives" in the README for everything the plugin sends.

## Supported versions

Only the latest release is supported. Update to it before reporting.
