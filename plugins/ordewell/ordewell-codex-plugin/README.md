# Ordewell for Codex

Plan one goal with [Ordewell](https://ordewell.ai) and run its tasks on Codex, Claude Code and OpenCode, without leaving Codex.

Type `$ordewell:ordewell-plan` and a goal. Ordewell reads your repository and writes a plan: a list of tasks with what each waits for, and the coding agent and model each one is given. You read it and change it before anything runs. Then `$ordewell:ordewell-run` runs the tasks side by side, each one its own agent session on its own git branch and worktree. A task passes only when its agent reports it done, or its script exits cleanly. In a git repository, your branch stays as it is until you merge the run yourself. In a folder that isn't one, the tasks edit its files directly.

## Install

From your shell:

```
codex plugin marketplace add ordewell/ordewell-codex-plugin
codex plugin add ordewell@ordewell
```

Or add the marketplace with the first command, then install Ordewell from `/plugins` in Codex. Start a new Codex session afterwards.

The plugin drives the `ordewell` command-line tool, version 0.14.9 or later, which you install yourself: follow [Ordewell's install instructions](https://ordewell.ai/docs#install). The plugin never installs or upgrades it. If `ordewell` isn't found, or is older than 0.14.9, both skills say so, point you to those instructions, and stop.

## Use

From your project's folder, type `$ordewell` and pick **Plan with Ordewell**, or type the skill's full name, then your goal:

```
$ordewell:ordewell-plan add a multiply function to math.js, with a test
```

```
$ordewell:ordewell-plan add a parseDate helper in utils/date.js, then use it in report.js
```

The second asks for two tasks, the second waiting for the first. Say which agent should do what, such as "use Claude Code for the tests", and the plan follows it, if that agent is installed and signed in.

Codex shows the plan as Ordewell printed it, and names the agent and model each task got. Ask Codex to change it ("give task 2 to Claude Code"), or edit it yourself with `ordewell task-runner`, `ordewell task-deps`, `ordewell add-task` and `ordewell remove-task`, or in `ordewell tui` in your own terminal.

Then:

```
$ordewell:ordewell-run <session id>
```

When the run ends, Codex summarises the diff from `ordewell merge review`. You land it with `ordewell merge`, or drop it with `ordewell merge discard`, in your own terminal: both ask you first. Codex never runs either.

A manual task is yours to do: no run starts it, and the tasks that wait for it start once you mark it complete, by asking Codex, in `ordewell tui`, or in the Ordewell desktop app. If a task stops at a checkpoint with a question, tell Codex your answer and it passes it to the task.

The skills are only used when you call them: Codex doesn't pick them on its own.

## Codex's sandbox and approvals

Ordewell doesn't run inside Codex's sandbox. It keeps its state in `~/.ordewell`, talks to its own local server on 127.0.0.1, and starts agent sessions of its own on your logins. The sandbox blocks the first two. So the skills ask Codex to run each `ordewell` command that talks to the server outside the sandbox, and Codex asks you to approve each one. What we saw with Codex CLI 0.172.0 and Ordewell 0.14.18:

| Codex mode | What happens |
|---|---|
| Sandbox on, approvals on request (Codex's default) | `command -v ordewell`, `ordewell --version`, `git rev-parse` and `grep` run in the sandbox. `ordewell planner`, `ordewell runners`, `ordewell plan`, `ordewell status` and `ordewell run` each ask for your approval first. Approved, they work. Declined, Codex stops and the skill doesn't try another way. |
| Sandbox on, approvals never | The skills can't ask, so they say Ordewell can't run inside Codex's sandbox, and stop. Nothing runs. |
| Full access | The commands run without a prompt, as any other command does in that mode. |

Codex offers "don't ask again" for a command on its approval prompt. The skills never ask for that, and never suggest changing your sandbox or approval settings: that choice is yours.

## What it runs on your machine

The plugin is two skills: text instructions that Codex follows. It has no hooks, no MCP server, and no code of its own, and it sends nothing anywhere. On your machine, Codex runs the commands below. Once a plan or a run has named its session, it writes every `ordewell` command with `--session-id` and that session, so that it acts on that plan and not on the last one made in the folder.

- `command -v ordewell`, `test -x ~/.local/bin/ordewell` and `ordewell --version`, to find the tool and check its version;
- `git rev-parse --is-inside-work-tree`, to tell whether the folder is a git repository;
- `ordewell planner` at the start of a plan, and `ordewell status` at the start of a run. If no Ordewell server is running, each starts one on port 3742 of 127.0.0.1, which stays running. If no planner is chosen yet, `ordewell planner codex` saves Codex as the planner in Ordewell's settings;
- `ordewell runners`, which lists the agents and whether each is signed in;
- `ordewell plan --goal="..." --no-chat`, which starts a planner session of your coding agent, which reads the repository and changes nothing in it;
- `ordewell status --session-id <id> --output .ordewell/plugin-plan-<id>.json`, which writes the plan as JSON to Ordewell's own folder, and `grep` on that file, so that Codex can read which agent runs each task, which tasks are manual tasks still open, and whether a run is going;
- `ordewell run --unattended`, which starts the tasks: agent sessions of Codex, Claude Code or the other agents in the plan, on your own logins, each in a git worktree under `.ordewell/worktrees/`. If your working tree has uncommitted changes, and you agree, `ordewell run --unattended --stash`, which stashes your tracked changes first: `git stash pop` brings them back;
- `ordewell status` and `ordewell merge review`, which only read;
- only when you ask for it or agree to it: `ordewell runners <id> on`, the plan edits (`ordewell task-runner`, `ordewell task-model`, `ordewell task-effort`, `ordewell task-deps`, `ordewell add-task`, `ordewell remove-task`), and the answers to a waiting or failed run (`ordewell checkpoint`, `ordewell cancel`, `ordewell retry`, `ordewell skip`, and the others the run names). Codex runs `ordewell complete` only on a manual task; for any other task it gives you the command to run in your own terminal, where it asks you first.

The skills tell Codex never to pass `--yes`, never to turn on Ordewell's Full mode, autorun or automerge, never to install or upgrade Ordewell, and never to run `ordewell merge` or `ordewell merge discard`: merging is yours.

Ordewell keeps its state in `~/.ordewell` and in `.ordewell/` in your project, where the `.gitignore` it writes keeps that state out of git. Its server stays running after a run; `ordewell stop --server` stops it. When Ordewell prints its one-time notice about its daily version check, Codex shows it to you. What the `ordewell` tool itself sends is described under [What Ordewell sends](https://github.com/ordewell/ordewell#what-ordewell-sends) in Ordewell's README, with the setting that turns each off: a daily version check to ordewell.ai, which [Ordewell's privacy notes](https://ordewell.ai/docs#privacy) also describe, and a read of the public model catalog from models.dev, which carries no data about you or your work. Your coding agents talk to their own providers as they always do.

## Requirements

- Codex CLI or the Codex app, signed in. The plugin was tested with Codex CLI 0.172.0.
- The `ordewell` command-line tool, version 0.14.9 or later, installed as [Ordewell's install instructions](https://ordewell.ai/docs#install) describe.
- macOS, Linux or Windows. On Windows, Node.js 20.3 or later and Git for Windows.
- git 2.38 or later is recommended: it gives each task its own worktree. Without git, tasks run in your folder.
- Optional: Claude Code, OpenCode or another agent Ordewell supports, installed and signed in, to give tasks to it.
- No Ordewell account and no API key.

## Links

- Ordewell: [ordewell.ai](https://ordewell.ai), [documentation](https://ordewell.ai/docs)
- Ordewell's source: [github.com/ordewell/ordewell](https://github.com/ordewell/ordewell)
- This plugin: [github.com/ordewell/ordewell-codex-plugin](https://github.com/ordewell/ordewell-codex-plugin), [issues](https://github.com/ordewell/ordewell-codex-plugin/issues)
- The same skills for Claude Code: [github.com/ordewell/ordewell-claude-plugin](https://github.com/ordewell/ordewell-claude-plugin)

## License

The plugin is licensed under the [Apache License 2.0](LICENSE). The name "Ordewell", the Ordewell wordmark and the Ordewell logos, including the icon assets/icon.png, are not licensed under Apache-2.0: see [NOTICE](NOTICE).
