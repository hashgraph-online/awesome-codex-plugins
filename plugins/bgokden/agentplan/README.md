# AgentPlan plugin

Connects Claude Code, Codex or Cursor to [AgentPlan](https://github.com/bgokden/agentplan), which stores an agent's plan as a graph of tasks. The plan survives context resets and closed sessions, and you can follow it and approve steps in a dashboard on your computer.

Install AgentPlan itself first; the plugin doesn't include it:

```bash
brew install bgokden/tap/agentplan     # or: cargo install --locked agentplan
```

Then add the plugin.

Claude Code, in a session (2.1.275 or later):

```text
/plugin install agentplan --marketplace bgokden/agentplan
```

Codex:

```bash
codex plugin marketplace add bgokden/agentplan
codex plugin add agentplan@agentplan
```

## What it runs

- The MCP server `agentplan mcp`, from the program you installed.
- The first time an agent uses it, AgentPlan starts a dashboard server in the background, which only this computer can reach. It keeps running after the session; `agentplan stop` stops it. Set `AGENTPLAN_NO_DASHBOARD=true` to prevent it.
- A skill that tells the agent when and how to use the plan.

Plans are stored in `~/.agentplan` on your computer. AgentPlan sends nothing to other services and has no account or telemetry. Your agent sees the plan's contents, as it does the rest of your conversation.

If you ran `agentplan setup` before, you are already connected and don't need the plugin.
