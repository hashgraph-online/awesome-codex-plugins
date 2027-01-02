# Kimi Code Tool Mapping

Skills use Claude Code tool names. When you encounter these in a skill, use your platform equivalent:

| Skill references | Kimi Code equivalent |
|-----------------|----------------------|
| `Task` tool (dispatch subagent) | `Agent` tool (see [Agent types](#agent-types)) |
| Multiple `Task` calls (parallel) | Multiple `Agent` calls, or `run_in_background: true` when the work is independent |
| `TodoWrite` (task tracking) | `TodoList` |
| Structured choices with concrete options | `AskUserQuestion` (1 question, 2-4 options, recommended first); open-ended questions stay plain assistant text |
| `Skill` tool (invoke a skill) | Native `Skill` tool; plugin skills are qualified, `/skill:forge-anything:<skill-name>` |
| Forge commands (`/ship`, `/plan`, ...) | Namespaced slash commands, `/forge-anything:<command>` |
| `Read`, `Write`, `Edit` (files) | `Read`, `Write`, `Edit` |
| `Bash` (run commands) | `Bash` |
| `Grep` (search file content) | `Grep` |
| `Glob` (find files by name) | `Glob` |
| `WebFetch` | `FetchURL` |
| `WebSearch` | `WebSearch` |

## Agent types

Kimi Code's `Agent` tool takes a `subagent_type`. The Forge Anything plugin ships every Forge agent as a Kimi Code custom agent (`agents/<slug>.md` in the plugin), so a named agent dispatches by its own name:

| Skill instruction | Kimi Code equivalent |
|-------------------|----------------------|
| `Task tool (forge-anything:code-reviewer)` | `Agent` with `subagent_type: "code-reviewer"` |
| `Task tool (general-purpose)` for implementation or review | `Agent` with `subagent_type: "coder"` |
| Read-only codebase exploration | `Agent` with `subagent_type: "explore"` |
| Read-only planning or architecture design | `Agent` with `subagent_type: "plan"` |

Do not pass `general-purpose` as `subagent_type`; Kimi Code has no such type. Keep dependent subagent steps sequential, and parallelize only independent work.

## How the plugin wires Forge Anything

The manifest is `.kimi-plugin/plugin.json`. It points `skills` at `.agents/skills/`, loads `using-forge-anything` at session start through `sessionStart.skill`, registers the commands in `.agents/commands/` as `/forge-anything:<command>`, ships the agents in `agents/`, and declares the `forge-anything` MCP server (`forge-anything mcp`, stdio, local only), so the CLI must be installed and on PATH. The `skillInstructions` field carries this same tool mapping into every loaded Forge skill.

Install and update run through the plugin manager, not a shell command: `/plugins install https://github.com/galyarderlabs/forge-anything` installs it, and updating is selecting Forge Anything in `/plugins` and updating from there, then starting a fresh session with `/new`. `/plugins info forge-anything` shows the plugin diagnostics when something does not load.

---
 2026 Galyarder Labs. Forge Anything.
