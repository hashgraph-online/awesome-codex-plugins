# Marketplace plugin installation

Install the marketplace once, then select the plugins you want. Each plugin is installed independently, and marketplace installation is separate from installing the repository's [Python package](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/PYPI.md).

For a new empty or essentially empty repository, follow the [New repository setup recipe](../guides/repository_setup/new_repo_recipe.md). With Toolkit installed and enabled, start it in a Plan-mode chat with `$toolkit:perform setup-new-repo`.

## Prerequisites

Use the requirements table below for the selected plugin. An existing supported system Python (3.6+) is sufficient for the plugins and the base Python package; no custom interpreter or environment is needed. The optional pytest integration has its own dependency. Installing the Python package is not required to use the marketplace plugins.

For missing plugin tools, follow the Codex CLI setup below and see [Git downloads](https://git-scm.com/downloads).

## Install Codex CLI

Skip installation if a supported stable Codex CLI is already available. For a new macOS/Linux installation, use the [official standalone installer](https://learn.chatgpt.com/docs/codex/cli), which does not require Node.js or npm:

```bash
curl -fsSL https://chatgpt.com/codex/install.sh | sh
```

Follow the installer's PATH instructions and open a new terminal if requested. Run the same installer command to update a standalone installation. Verify which executable your shell selects, especially if you previously installed Codex another way:

```bash
type -a codex
codex --version
codex plugin --help
```

Start `codex` and follow the sign-in flow, then check authentication without displaying credentials:

```bash
codex login status
```

### Alternative: Install with npm

If you already manage Node.js and npm, you can install or update Codex through npm instead:

```bash
npm install -g @openai/codex
```

Repeat the executable, version, and authentication checks above. With NVM, global npm packages belong to the selected Node installation; switching Node versions can change which `codex` is available. Avoid maintaining competing installations unintentionally, and check `type -a codex` after switching.

### Optional: Node.js for plugins and MCP servers

Standalone Codex does not require a system `node`, but individual plugins or MCP servers can. For example, OpenAI Developers plugin version `1.3.16` launches its `openai-api-key-local-confirmation` MCP server with `node ./mcp/server.mjs`. Its API-key setup helpers also use Node.js. This is a separate dependency of that plugin, not of Loupe or Toolkit.

If you need such a plugin and do not already have a suitable Node installation, install NVM using its maintained [install/update instructions](https://github.com/nvm-sh/nvm#install--update-script). Review the shell-profile changes made by that installer. For its default `~/.nvm` location, initialize NVM in the current Bash/Zsh session, then install and select the current Node.js LTS release:

```bash
export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
command -v nvm
nvm install --lts
nvm use --lts
command -v node
node --version
npm --version
```

If you chose another NVM directory, use that location. Keep the initialization in your shell startup file so it runs before launching Codex. On a fresh setup, you can select LTS for future shells with `nvm alias default 'lts/*'`; retain an existing working default unless you deliberately want to change it. Check the plugin's own supported Node versions when choosing a runtime.

After changing PATH, fully restart the affected Codex client or background server from the initialized environment. A GUI launcher or existing background server might not inherit a terminal's NVM setup. Check `command -v node` in the environment that actually launches the server.

A plugin/MCP startup error such as "file not found" can refer to a missing `node`/`npx` executable, a missing script, or an invalid working directory. Inspect the named server's launch command and paths first. Either install/expose its required runtime or disable the affected plugin through `/plugins` if you do not need it. For an independently configured MCP server, set `enabled = false` in its existing `[mcp_servers.SERVER_NAME]` entry in `config.toml`, then restart. Disabling app connectors with `features.apps = false` does not disable every MCP server or plugin. See the [MCP configuration guide](https://learn.chatgpt.com/docs/extend/mcp#connect-codex-to-an-mcp-server).

### Optional: Bash completion

Once `codex` is on PATH, add this guarded block to `~/.bashrc`, after any NVM/PATH initialization:

```bash
if command -v codex >/dev/null 2>&1; then
    eval "$(codex completion bash)"
fi
```

Open a new interactive Bash shell, type `codex `, and press Tab to check completion. The [CLI customization guide](https://learn.chatgpt.com/docs/cli-customization) also covers other shells.

## Install and verify

Plugin installation requires stable Codex CLI 0.137.0+; individual skills can require a newer release as listed under [Requirements by skill](#requirements-by-skill). Check the active executable before installation:

```bash
codex --version
codex plugin --help
```

See [Plugin compatibility and stability](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/plugins/compatibility.md#codex-cli-compatibility) for the stable-release and prerelease support policy.

### 1. Add the marketplace

Use the `main` branch for the canonical first installation:

```bash
codex plugin marketplace add pallgeuer/la-dev-codex-plugins --ref main
```

This configures the user-level `la-dev-codex-plugins` marketplace. See [Pin a stable release](#pin-a-stable-release) after completing the basic installation if you prefer a fixed repository snapshot.

### 2. Install the plugins you want

Install **[Loupe Code Review](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/loupe.md)** with the `la-review` plugin:

```bash
codex plugin add la-review@la-dev-codex-plugins
```

Install the **[Perform Action Toolkit](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_perform.md)** with the `toolkit` plugin:

```bash
codex plugin add toolkit@la-dev-codex-plugins
```

Install **[Codex Watch](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_watch.md)** with the `la-watch` plugin.

```bash
codex plugin add la-watch@la-dev-codex-plugins
```

Each command installs only the named plugin into the active Codex home.

### 3. Verify the installed state

List this marketplace's plugins:

```bash
codex plugin list --marketplace la-dev-codex-plugins
```

Every plugin you selected should report `installed, enabled`. Run this command under the same `CODEX_HOME` environment that you use to launch Codex.

### 4. Restart Codex and smoke-test the skills

Start or restart Codex after installation:

```bash
codex
```

Perform the applicable non-destructive check inside the new session:

- For `la-review`, type `$la-review:loupe` and confirm that skill autocomplete recognizes it, but do not submit the invocation merely as an installation check because that would launch external reviewers.
- For `toolkit`, submit `$toolkit:perform` with no arguments. It should list the effective actions and stop without executing one.
- For `la-watch`, review and trust the Watch hooks through `/hooks`, then ask `$la-watch:watch` to run `doctor` without arming a timer. See the [Watch setup guide](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_watch.md#setup).

The plugin is ready when both the command-line listing and its applicable in-session check succeed. Loupe and Perform require explicit invocation. Watch also supports implicit skill selection.

## Requirements by skill

| Skill               | Required                                                                                                                                                         | Optional or conditional                                                                                                      |
|---------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------|
| `la-review` / Loupe | Stable Codex CLI 0.137.0+; Python 3.6+; Bash; Git; and at least one authenticated `codex` or `claude` executable                                                 | Install and authenticate both reviewer CLIs for provider diversity; Loupe still runs when only one is available              |
| `toolkit` / Perform | Stable Codex CLI 0.137.0+ and Python 3.6+ with the standard library                                                                                              | Git improves repository-root discovery but has a marker-walk fallback; individual actions can require project-specific tools |
| `la-watch` / Watch  | Stable Codex CLI 0.166.0+; Python 3.6+ with the standard library; trusted Watch hooks; an existing systemd user manager on Ubuntu 18.04+ or launchd on macOS 14+ | An existing Codex daemon for automatic chat continuation; `gdbus` on Linux or `osascript` on macOS for desktop notifications |

The in-chat Perform and Watch skills do not require the `la-dev-codex-plugins` Python package. Install that package only when you want the standalone `codex-perform` launcher or the repository's reusable Python tools.

Codex CLI prerelease builds are supported only on a best-effort basis. If the active `codex` executable is older than `0.137.0` or does not expose the `plugin` subcommand, update or switch the Codex installation before following this guide.

## Pin a stable release

Marketplace refs are Git refs. The canonical `main` path follows current repository development; a release tag selects one fixed marketplace snapshot. For a first installation that must be pinned, replace the first command's ref with a published tag:

```bash
codex plugin marketplace add pallgeuer/la-dev-codex-plugins --ref vX.Y.Z
```

A `vX.Y.Z` tag identifies version `X.Y.Z` of the repository. Each plugin has an independent version in its manifest, so plugins from one repository release can have different versions from each other and from the repository. Published repository tags are listed on the [GitHub tags page](https://github.com/pallgeuer/la-dev-codex-plugins/tags).

The plugin manifests on `main` point to the current product guides. Older installed manifests can still use earlier paths. For release-matched documentation, open the repository at the pinned tag and use its `docs/README.md` to find the guide. See [Product documentation links](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/plugins/compatibility.md#product-documentation-links).

## Optional: Auto-allow the Loupe review script

The Loupe skill calls a bundled Python script that launches external `codex` and/or `claude` subprocesses. Those processes need their normal user-level state, so Codex asks for escalated sandbox permission before launching them.

To avoid approving that exact script on every review, add the following line to `~/.codex/rules/default.rules`, replacing `YOUR_USER` with your user name and `X.Y.Z` with the installed `la-review` plugin version:

```text
prefix_rule(pattern=["/home/YOUR_USER/.codex/plugins/cache/la-dev-codex-plugins/la-review/X.Y.Z/skills/loupe/scripts/run_reviewers.py"], decision="allow")
```

See [Loupe's data and trust boundary](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/loupe.md#data-and-trust-boundary) before deciding whether this persistent permission is suitable for your environment.

## Optional: Auto-allow the Watch helper

The Watch skill calls a bundled Python script that starts independent OS-managed watchers and custom conditions with your normal user permissions. Codex may ask for escalated sandbox permission before invoking it.

To avoid approving that exact script on every Watch command, add the following line to `~/.codex/rules/default.rules`, replacing `YOUR_USER` with your user name and `X.Y.Z` with the installed `la-watch` plugin version:

```text
prefix_rule(pattern=["/home/YOUR_USER/.codex/plugins/cache/la-dev-codex-plugins/la-watch/X.Y.Z/skills/watch/scripts/watch.py"], decision="allow")
```

See [Watch's execution boundary](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_watch.md#lifecycle-and-delivery) before deciding whether this persistent permission is suitable for your environment. It covers custom conditions as well as helper commands; hook trust through `/hooks` remains separate.

Both allow-rule examples use the default Linux installation path. Substitute the actual installed path on macOS or with a custom `CODEX_HOME`, preserve existing rules, and restart Codex after editing.

After an observed or user-reported manually approved helper run, either skill can offer to replace a clearly obsolete helper rule or add a missing one. Explicit requests are also supported. Existing correct rules are not duplicated. Changes require your acceptance, and declined offers are not repeated in that chat. Neither script monitors approvals or manages rules automatically.

## Troubleshooting

| Symptom                                                   | Check and resolution                                                                                                                                                                                                                                                                                             |
|-----------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `codex plugin` is not recognized or the CLI is too old    | Run `codex --version` and `codex plugin --help`. The active executable must be stable Codex CLI 0.137.0+ and expose plugin management; update or switch the Codex installation otherwise.                                                                                                                        |
| The marketplace is missing                                | Run `codex plugin marketplace list`. If `la-dev-codex-plugins` is absent, add it with the canonical `main` command above.                                                                                                                                                                                        |
| A plugin cannot be found or appears stale                 | Run `codex plugin marketplace upgrade la-dev-codex-plugins`, then list the marketplace and retry the exact `PLUGIN@MARKETPLACE` selector. A pinned marketplace remains on its configured ref until you replace that ref.                                                                                         |
| A selected plugin is not `installed, enabled`             | Run `codex plugin list --marketplace la-dev-codex-plugins`, reinstall the exact plugin selector, and restart Codex. Confirm that installation and launch use the same `CODEX_HOME`.                                                                                                                              |
| The CLI lists the plugin but the skill is absent in Codex | Fully restart Codex and check `/plugins` plus skill autocomplete. If multiple Codex homes or executables exist, compare the environment used for installation and launch.                                                                                                                                        |
| Loupe reports no launchable reviewer                      | Check `python3`, `bash`, `git`, and the reviewer executables with `--version`. At least one reviewer CLI must be installed and authenticated.                                                                                                                                                                    |
| Perform cannot list actions                               | Check `python3 --version`, then retry `$toolkit:perform`. Follow the surfaced catalog diagnostic and the [Perform action-file troubleshooting](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/plugins/toolkit/skills/perform/references/action_files.md#troubleshooting).                           |
| `codex-perform` cannot find Toolkit                       | Confirm that `toolkit@la-dev-codex-plugins` is `installed, enabled` in the same Codex home. See [Standalone Perform troubleshooting](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/plugins/toolkit/skills/perform/references/standalone_cli.md#troubleshooting) for launcher-specific diagnostics. |

## Update plugins

### Update a marketplace following `main`

Restarting Codex can refresh plugins that follow `main`. If Watch is installed, [finish its waits and settle queued deliveries](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_watch.md#before-updating-or-removing) before restarting to update or reinstalling. To force a refresh and reinstall the selected plugin versions explicitly:

```bash
codex plugin remove la-review@la-dev-codex-plugins
codex plugin remove toolkit@la-dev-codex-plugins
codex plugin remove la-watch@la-dev-codex-plugins
codex plugin marketplace upgrade la-dev-codex-plugins
codex plugin add la-review@la-dev-codex-plugins
codex plugin add toolkit@la-dev-codex-plugins
codex plugin add la-watch@la-dev-codex-plugins
```

Remove and reinstall only the selectors you use, then repeat the [verification steps](#3-verify-the-installed-state).

### Move a pinned marketplace to another release

Upgrading a marketplace configured with `--ref vX.Y.Z` refreshes that same fixed ref. If Watch is installed, [finish its waits and settle queued deliveries](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_watch.md#before-updating-or-removing) before switching. To move to a different release, remove every installed plugin from this marketplace, replace the marketplace, and reinstall the selected plugins:

```bash
codex plugin remove la-review@la-dev-codex-plugins
codex plugin remove toolkit@la-dev-codex-plugins
codex plugin remove la-watch@la-dev-codex-plugins
codex plugin marketplace remove la-dev-codex-plugins
codex plugin marketplace add pallgeuer/la-dev-codex-plugins --ref vX.Y.Z
codex plugin add la-review@la-dev-codex-plugins
codex plugin add toolkit@la-dev-codex-plugins
codex plugin add la-watch@la-dev-codex-plugins
```

Use only the selectors available at the old and new pins for the respective removal and installation steps. After updating, check any version-specific [Loupe](#optional-auto-allow-the-loupe-review-script) or [Watch](#optional-auto-allow-the-watch-helper) allow rule whose installed helper path changed. Replace the old helper rule while preserving unrelated rules, verify the replacement, and restart Codex.

## Uninstall

Remove plugins independently. Before removing `la-watch`, [finish its waits and settle queued deliveries](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_watch.md#before-updating-or-removing).

```bash
codex plugin remove la-review@la-dev-codex-plugins
codex plugin remove toolkit@la-dev-codex-plugins
codex plugin remove la-watch@la-dev-codex-plugins
```

Keep the marketplace when another installed plugin still uses it. After removing every plugin from this marketplace, remove the marketplace itself if it is no longer wanted:

```bash
codex plugin marketplace remove la-dev-codex-plugins
```

Run `codex plugin list` and `codex plugin marketplace list` to verify the resulting state. Plugin removal does not delete user-maintained Toolkit action catalogs or Loupe/Watch allow rules manually added to the active Codex home's `rules/default.rules`; remove the corresponding rule when you no longer want that persistent permission.

The separately installed Python package has an independent lifecycle. Remove it from the environment where it was installed with:

```bash
python -m pip uninstall la-dev-codex-plugins
```

This removes `codex-perform` and the other installed Python tools together. Source activation through `activate.sh` installs nothing; its shell function disappears when that shell session ends.

After installation or an update, see [Recommended Codex setup](../guides/recommended_setup.md) for optional user-level configuration that complements the plugins.
