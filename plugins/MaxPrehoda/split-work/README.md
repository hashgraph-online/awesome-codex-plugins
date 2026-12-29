# Split Work

A Claude Code plugin that splits one big job between several agents, so no two of them edit the same file.

It reads your code and gives you:

- which parts can run at the same time, and which have to go first or last
- the files each part owns, with no file listed twice
- the exact functions or data shapes the parts share
- a prompt to paste into each session
- the order to merge them in

If one agent would be faster, it says so.

It's a set of instructions for Claude. There are no scripts or hooks, and it doesn't start agents or change your code.

## Install

In Claude Code:

```
/plugin marketplace add MaxPrehoda/split-work
/plugin install split-work@split-work
```

In Codex:

```
codex plugin marketplace add MaxPrehoda/split-work
codex plugin add split-work@split-work
```

In Cursor and other agents:

```
npx skills add MaxPrehoda/split-work
```

## Use

Ask in your own words, or run it by name:

```
/split-work:split-work add team accounts with invites, billing per seat and an admin page
```

More ways to ask:

- "Which parts of this refactor can run at the same time?"
- "Split the settings redesign between three agents and write their prompts."
- "I have these four bugs to fix. Can I give them to four agents at once?"

Then open one session per part and paste in its prompt. The prompts also work in Codex and other coding agents.

## Learn more

[Run multiple Claude Code agents at once](https://www.cadencevoice.ai/guides/run-multiple-claude-code-agents) compares seven ways to do it.

I make [Cadence](https://www.cadencevoice.ai), a free Mac app that runs all your agents in one window and moves the one waiting on you to the top. This plugin works without it.

## License

MIT
