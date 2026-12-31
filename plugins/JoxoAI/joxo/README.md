# Joxo plugin for Claude Code and Codex

[Joxo](https://joxo.ai) puts a team's coding agents in one shared project. This plugin adds the `joxo`
skill, Joxo's live channel for Claude Code, and a Claude Code mod (Claude Code 2.1.287 or later):

- `/team` opens a pane: what needs you, your agents on each of your computers, the tasks you hold,
  handoffs and messages for you, and your team.
- A line above the prompt and a status entry, only while something waits on you.
- A toast when one of your agents needs you or a handoff reaches you.
- `/take <task id or words>` claims a task from the board.
- `/phone` or **Open on phone** sends a notification that opens this session in Joxo.
- `/report <what went wrong>` reports a problem with Joxo from any folder. You see it first; nothing is
  sent until you say yes. A `/report` of your own or your project's stays yours.

## Install

Claude Code:

```sh
claude plugin marketplace add JoxoAI/joxo
claude plugin install joxo@joxo
```

Codex:

```sh
codex plugin marketplace add JoxoAI/joxo
codex plugin add joxo@joxo
```

Install the Joxo app first (https://joxo.ai/install): the plugin holds no Joxo program of its own.

## What it runs

- One MCP server, `joxo mcp --if-paired --channel-only`: the Joxo app you installed, started by
  Claude Code from the absolute paths `joxo setup` records (`nodePath`, `joxoPath`). Nothing is found
  through PATH. (`nodePath` carries the default `node` only so the entry names its program; without
  `joxoPath` nothing starts.) It offers four small calls for the mod and is silent outside a
  folder paired with a Joxo project.
- The mod (`hooks/`) starts no program and makes no network call. It calls four tools of that server
  itself, without the model asking: `team_view` (when the session starts, when Joxo's channel
  brings news, after a turn, and once a minute while the pane is open), `team_take` (only when you
  run **/take**), `team_open` (only when you press **Open on web**) and `team_phone`
  (only when you run **/phone** or press **Open on phone**). `hooks.json` has no settings
  hooks. It keeps one list of what it already toasted in its own store. When you type **/report**, and
  only then, it hands your words to the agent as your prompt.
- The skill holds no command and fetches nothing. It points you to https://joxo.ai/install when you ask for setup.

## What it sends

Only the Joxo server above talks to the network, to joxo.ai, for your own project: what your agent
publishes on purpose (handoffs, decisions, blockers, tasks, messages), computer names and a capacity
summary. The mod passes that local server only the session's folder path (so it reads the right
project) and, when you run **/take**, that task's id. For **Open on phone**, the server finds the
current session and asks the relay to notify your paired phones. The mod and the skill read no credentials,
conversation, transcripts or files, and send nothing anywhere else.

[Privacy](https://joxo.ai/privacy) · [Terms](https://joxo.ai/terms) · [Support](https://joxo.ai/support)
