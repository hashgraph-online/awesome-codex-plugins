# Treecreeper for Codex

Treecreeper keeps a dated record of public agent skills and MCP servers. This plugin lets Codex look a component up in
the record before you install it, and check a project for components that are flagged or have changed since you
approved them.

## Install

```bash
codex plugin marketplace add treecreeper-dev/check
codex plugin add treecreeper@treecreeper
```

It needs `python3` on the path. Then sign in once with GitHub. This command needs [uv](https://docs.astral.sh/uv/):

```bash
uvx --from git+https://github.com/treecreeper-dev/check treecreeper login
```

Without uv, download the client and sign in with that, as shown under
[On your own machine](https://github.com/treecreeper-dev/check#on-your-own-machine). Start a new Codex session after you
install the plugin.

## What it does

The `check-before-install` skill tells Codex to look up an MCP server, skill or package in the record before it is
installed, and to report what the record says.

The plugin also has a local MCP server with two tools. `lookup_component` shows what the record holds on one skill, MCP
server or package. `check_project` checks a project folder. Both only read. They cannot approve a change or write the
lock file. Until you sign in, a call to either returns an error and sends nothing.

`check_project` reads skill folders such as `.agents/skills` and `.codex/skills`, and the MCP files listed under
[What it looks at](https://github.com/treecreeper-dev/check#what-it-looks-at). It does not read MCP servers set up in
Codex's own `config.toml`. Ask Codex to look those up one at a time.

A component with no flag is not proven safe. The record can miss things.

## What is sent

Lookups go to `https://api.treecreeper.dev`, which Treecreeper runs. A lookup holds the component's name or address, its
version and your token. What a project check sends is listed under
[What is sent](https://github.com/treecreeper-dev/check#what-is-sent). File contents, environment values and your prompts
are not sent.

The server is one Python file, `skills/check-before-install/scripts/treecreeper.py`. It uses the standard library only and
installs nothing. This copy asks the record about each component. It does not search your local files for risky patterns,
and a check says so; the command-line check and the GitHub Action do that as well.

Report a security problem as described in [SECURITY.md](SECURITY.md).
