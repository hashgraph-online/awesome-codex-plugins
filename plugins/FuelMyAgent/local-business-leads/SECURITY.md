# Security policy

Thank you for helping keep FuelMyAgent plugins and their users safe.

## Reporting a vulnerability

Please **do not open a public issue** for a security problem. Email **[info@fuelmyagent.com](mailto:info@fuelmyagent.com)** with:

- the plugin and version (from its `CHANGELOG.md` or manifest),
- the agent app you used (Claude Code, Codex, Gemini CLI and so on),
- what you found, the steps to reproduce it and the impact you expect.

We will confirm that we received your report, keep you informed while we investigate, and credit you in the release notes if you wish.

## Scope

In scope: everything in a FuelMyAgent repository, such as skills, commands, agents, plugin manifests and MCP server configuration (for example a skill that could be tricked into running an Actor without asking, or a manifest that exposes more tools than it should).

Out of scope, and best reported to their owners:

- the Apify platform, Apify's MCP server or your Apify account: [Apify](https://apify.com/contact)
- the agent apps themselves (Claude, Codex, Gemini CLI, Copilot, Cursor and others)
- the websites the Actors read

## Supported versions

Fixes go into the latest release of each plugin. Update to the newest version before reporting.
