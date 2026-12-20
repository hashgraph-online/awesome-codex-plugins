# Cherry Blossom for AI assistants

[Cherry Blossom](https://www.trycherryblossom.com) is a schematic and PCB editor in the browser. This
plugin connects your AI assistant to your Cherry Blossom projects and teaches it how to design with
them:

- **The MCP server** (`https://www.trycherryblossom.com/api/mcp`): the tools Sakura, Cherry Blossom's
  own copilot, designs with. Your assistant can create projects, build and wire schematics, make parts
  from supplier data, lay out and route the board, pour copper and run checks. Every edit shows live in
  the editor.
- **A skill**: how to go about it. It has your assistant read Cherry Blossom's guide for the task:
  designing a board from an idea or a spec to a checked schematic that reads like a professional
  drawing, and a routed board when you ask; placing and routing a PCB; or a read-only review of an
  existing design, worst problem first.

The guides are on Cherry Blossom's server, so your assistant follows the current one even if you
never update the plugin.

It works on every Cherry Blossom plan, Free included, and spends none of your Cherry Blossom AI
credits: the tools run on Cherry Blossom and the model on your own subscription. You sign in from the
assistant the first time it uses the server. There is no API key.

## Install

### Claude Code

```sh
claude plugin marketplace add cherryblossomhq/skills
claude plugin install cherryblossom@cherryblossom
```

Or, inside a session: `/plugin install cherryblossom --marketplace cherryblossomhq/skills`.

### Codex

```sh
codex plugin marketplace add cherryblossomhq/skills
```

Then run `codex`, open `/plugins` and install **Cherry Blossom**.

### Cursor

An admin can add it for a team: **Dashboard → Plugins & MCPs → Add Marketplace → Import from Repo**,
with `https://github.com/cherryblossomhq/skills`. To try it alone, clone this repo into
`~/.cursor/plugins/local/cherryblossom` and run **Developer: Reload Window**.

### Gemini CLI

```sh
gemini extensions install https://github.com/cherryblossomhq/skills
```

It adds the MCP server and the skill. Gemini CLI signs you in the first time it connects; `/mcp auth cherryblossom` signs in again.

### Any other agent

The skills follow the [Agent Skills](https://agentskills.io) format, which most coding agents read:

```sh
npx skills add cherryblossomhq/skills
```

Then add the MCP server to your agent as a remote (Streamable HTTP) server at
`https://www.trycherryblossom.com/api/mcp`. [Steps for each app](https://www.trycherryblossom.com/docs/mcp).

## Try it

> Make a new Cherry Blossom project for a 555 LED blinker

> Review my USB-C power board in Cherry Blossom before I order it

## Good to know

- Your assistant's edits aren't on your undo stack. To go back, open the project's
  [version history](https://www.trycherryblossom.com/docs/sharing#version-history).
- To disconnect, uninstall the plugin, or remove Cherry Blossom from your assistant's connectors.
- [Privacy policy](https://www.trycherryblossom.com/privacy) ·
  [Terms](https://www.trycherryblossom.com/terms) · [Contact](https://www.trycherryblossom.com/contact)
