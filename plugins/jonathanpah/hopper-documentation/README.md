# hopper-documentation plugin package

This folder is the plugin that Claude Code, Codex, Grok Build and Antigravity install. It documents each AI conversation in 7 Markdown documents in the project's `docs-by-hopper-documentation` folder, so the next session can pick the work up from the handoff without spending its context.

The full documentation is in the [repository README](https://github.com/jonathanpah/hopper-documentation#readme).

## Install

```sh
curl -fsSL https://github.com/jonathanpah/hopper-documentation/releases/latest/download/install.sh | sh
```

`install.sh` downloads the latest release to `~/.local/share/hopper-documentation/<version>` and adds the plugin to every supported tool it finds. It needs git and Python 3.9 or newer. Running it again upgrades. The manual steps are in the [repository README](https://github.com/jonathanpah/hopper-documentation#manual-installation).

To add it by hand in Claude Code, with `PACKAGE` set to this folder of a cloned release:

```sh
claude plugin marketplace add "$PACKAGE"
claude plugin install hopper-documentation@hopper-documentation
```

## Use

- At the end of each AI turn, the hook checks the conversation and, past a token limit, a model writes the documents in the background.
- Ask the AI to "document this conversation" or "write a handoff" to run it now.
- In a new session, ask where you stopped: the skill reads the handoff and says whether the documentation is up to date.

## Security and privacy

- The program writes only to the project's documentation folder and to its data folder, `~/.local/state/hopper-documentation/`.
- The writer model receives the new part of the conversation, with recognized secrets hidden, through your own account in the tool. It runs without file tools, plugins or the project's instruction files.
- Report vulnerabilities privately, as [SECURITY.md](SECURITY.md) describes.

Folder contents: the 4 manifests (`.claude-plugin/`, `.codex-plugin/`, `.cursor-plugin/`, `.antigravity-plugin/`), the Claude Code and Codex marketplaces, the hooks (`hooks/`, `hooks.json`), the skill and program (`skills/hopper-documentation/`), the installer, the Codex listing images (`assets/`) and the [MIT license](LICENSE).
