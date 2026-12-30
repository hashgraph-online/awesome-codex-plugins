# Claude Code to Antigravity map

Translate Claude tool names in a skill to the Antigravity tools, which the App, the `agy` CLI, and the IDE share.

| Claude Code | Antigravity |
|---|---|
| `Bash` | `run_command` |
| `Read` | `read_file` |
| `Edit`, `MultiEdit` | `edit_file` |
| `Write` | `write_file` |
| `Grep`, `Glob` | `run_command` with `rg`, `grep`, or `find` |
| `WebSearch` | `search_web` |
| `WebFetch` | `run_command` with `curl`, or `search_web` with `domain` |
| `Agent`, `Task` | `invoke_subagent`: `TypeName` names a plugin agent such as `staff-reviewer`, `Prompt` carries the task |
| Follow-up or status of a subagent | `send_message`, `manage_subagents` |
| `Skill` | Read the skill's `SKILL.md` with `read_file`; the user can also type `/<skill-name>` |
| `TaskCreate`, `TaskUpdate`, `TaskList` | `update_steps` |
| `AskUserQuestion` | `ask_question` |
| `EnterPlanMode`, `ExitPlanMode` | No tool: show the plan in chat and ask `Approve`, `Edit`, or `Cancel` with `ask_question` |

On macOS `run_command` runs zsh, where an unquoted glob that matches nothing stops the command: quote patterns such as `'--include=*.md'`.

Hooks get `PLUGIN_ROOT`, but the commands you run do not. Resolve plugin files from the loaded skill. Global installs live in `~/.gemini/config/plugins/`, workspace installs in `.agents/plugins/`.

Use `Model: inherit` for subagents to keep the session model and effort.

A tool name in a skill does not make that tool available or change its permission rules.
