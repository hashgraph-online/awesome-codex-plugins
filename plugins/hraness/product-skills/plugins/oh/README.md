# OHputer for coding agents

A Mac workspace for swarmriding with Claude Code and Codex. Split work across sessions, answer an agent’s question and see token usage on your machines.

This package teaches a coding agent to inspect, spawn, and steer supervised
Claude Code and Codex sessions through the local `oh-router` command and
generate multi-machine pairing recipes.

## Set up OH

[Download OH](https://ohputer.com) for Apple Silicon and macOS
15.0 or newer, or install with `brew install --cask hraness/tap/oh`.
This package supports version 0.2.107 (build 119). In the app, choose
**Help → Use with Coding Agents…** to link `~/.local/bin/oh-router` and install
the skill.

Read the [setup guide](https://ohputer.com/docs/agents) and
[CLI reference](https://ohputer.com/docs/cli) for all commands and
routing options.

## License

The skill and integration files in this package use the MIT license.
The OH application has its [own terms](https://ohputer.com/terms).

## Add the skill to an agent

Set up the product as described above, then install its integration files.

For Codex CLI:

```sh
codex plugin marketplace add https://github.com/hraness/product-skills.git
codex plugin add oh@hraness-products
```

In Claude Code:

```text
/plugin install oh --marketplace hraness/product-skills
```

A Cursor team marketplace administrator can import
`https://github.com/hraness/product-skills`, then select this product. See
[Cursor's repository import instructions](https://cursor.com/docs/plugins#add-a-team-marketplace).
These repository installs are separate from public directory approval.
