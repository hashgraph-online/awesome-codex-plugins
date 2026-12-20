# MicroKit plugin

This plugin carries one agent skill, **microinteraction-polish**. Ask your
agent to polish a screen and it audits the React interface for missing
feedback: async buttons with no pending or success state, deletes with no
safeguard, tabs that jump, numbers that snap. It proposes a fix for each gap,
installs the matching component from the open source
[`@microkit` shadcn registry](https://microkit.co) with the shadcn CLI, and
wires it to your real actions and design tokens.

The folder has a Claude Code manifest in `.claude-plugin/plugin.json` and an
[Agent Plugins 1.0.0](https://agent-plugins.org/specification) manifest in
`plugin.json`. The skill itself is in `skills/microinteraction-polish/`.

Install it as a skill for your agent:

```bash
npx skills add henriquegpb/microkit
```

Or as a Claude Code plugin:

```text
/plugin marketplace add henriquegpb/microkit
/plugin install microkit@microkit
```

More options are in the
[main README](https://github.com/henriquegpb/microkit#use-with-your-coding-agent).
Security reports: see [SECURITY.md](https://github.com/henriquegpb/microkit/blob/main/SECURITY.md).
License: MIT.
