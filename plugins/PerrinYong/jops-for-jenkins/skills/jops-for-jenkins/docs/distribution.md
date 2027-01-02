# Install JOps for Jenkins

English | [简体中文](distribution.zh-CN.md)

Your agent runs JOps on its execution host. Online operations need an existing account and a route to Jenkins. Enable one copy of the Skill per session.

## GitHub marketplace

With Git and a Codex CLI supporting `plugin`, register the project's marketplace and install its plugin. This works independently of the OpenAI directory. If switching from the bundled ZIP, remove `jops-for-jenkins@jops-local` first.

```sh
codex plugin marketplace add PerrinYong/jops-for-jenkins
codex plugin add jops-for-jenkins@jops
codex plugin list --marketplace jops --json
```

Open a new session and ask JOps to run its bundled offline check and report the platform and version. The plugin includes Windows, macOS and Linux binaries for x64 and ARM64. No separate CLI, PATH changes or compiler are required. Older Codex versions may display `local` as the cache version.

For [first connection](#first-connection), replace `jops` with the entry under the **loaded** Skill. Ask the agent for the absolute Skill path. Select by the machine running the command, even if the controller or worker uses a different OS.

| Command host | GitHub plugin entry |
|---|---|
| macOS (Intel or Apple silicon), Linux (x64 or ARM64), WSL | `/bin/sh "$SKILL_DIR/tools/invoke-jops.sh" -- doctor --offline` |
| Windows with a named profile | `& "$SkillDir/bin/windows-amd64/jops.exe" doctor --offline` (use `windows-arm64` on ARM64) |
| Windows with DPAPI | `& "$SkillDir/tools/invoke-jops.ps1" -- doctor --offline` |

The shell launcher uses the OS and CPU reported by `uname`. It runs only the matching bundled program and preserves arguments, working directory and exit status. Older plugins without this script use `bin/<darwin|linux>-<amd64|arm64>/jops` directly. Use a [named profile](authentication.md) on any platform. Set up WSL as a Linux host with its own paths and profile.

To update the installed copy, refresh the catalog and run `add` again.

```sh
codex plugin marketplace upgrade jops
codex plugin add jops-for-jenkins@jops
```

Restart the session and repeat the offline check. The Skill and all six binaries update together, including when upgrading from the external-CLI edition. Jenkins profiles and any standalone CLI stay untouched. To uninstall, run `codex plugin remove jops-for-jenkins@jops`, then `codex plugin marketplace remove jops`.

## Other agents

Choose one installation per agent. The Skill requires local shell access for operations. A chat client without a local executor can still read the guides.

### Claude Code marketplace

When the GitHub default branch contains `.claude-plugin/marketplace.json`, use the following commands. Before publication, replace the repository argument with the absolute path to this checkout. The [catalog](https://code.claude.com/docs/en/plugins/marketplace-reference) pins the same public tools as Codex.

```sh
claude plugin marketplace add PerrinYong/jops-for-jenkins
claude plugin install jops-for-jenkins@jops
claude plugin list --json
```

Update with `claude plugin marketplace update jops` followed by `claude plugin update jops-for-jenkins@jops`. Restart Claude Code and look for `/jops-for-jenkins:jops-for-jenkins`. To remove it use `claude plugin uninstall jops-for-jenkins@jops`, then `claude plugin marketplace remove jops`.

### Project or personal Skill

| Host | Project | Personal | Check after restart |
|---|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `~/.claude/skills/` | `/jops-for-jenkins` |
| [OpenCode](https://opencode.ai/docs/skills/) | `.agents/skills/` | `~/.config/opencode/skills/` | `opencode debug skill` |
| [GitHub Copilot CLI](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) | `.agents/skills/` | `~/.copilot/skills/` | `copilot skill list --json` |
| [Pi](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md) | `.agents/skills/` | `~/.agents/skills/` | `/skill:jops-for-jenkins` |

From a trusted project root with Node and npm, choose **one** [skills CLI](https://github.com/vercel-labs/skills) command. The first targets Claude Code. The second uses a shared project directory. Keep just the agent names you use. Review the source and destination before accepting.

```sh
npx skills@1.11.0 add https://github.com/PerrinYong/jops-for-jenkins/tree/codex-plugin/skills/jops-for-jenkins -a claude-code
npx skills@1.11.0 add https://github.com/PerrinYong/jops-for-jenkins/tree/codex-plugin/skills/jops-for-jenkins -a opencode github-copilot pi
```

Use `npx skills@1.11.0 update jops-for-jenkins -p` for project updates. Check the commit in `skills-lock.json` and review changes before committing any vendored binaries. These commands follow the packaged `codex-plugin` branch. Installing the repository root on `main` selects the development source, which requires Go. For a fixed revision substitute a verified full commit for the branch or use a [Skill ZIP](#zip-selection).

For offline installation extract that ZIP into one directory above. Check for `jops-for-jenkins/SKILL.md`, matching guides and `bin/`. Keep the directory intact. On upgrade replace only that Skill after checking the new bundle. For other hosts with Agent Skills support, use their documented search path and check discovery. Respect project trust settings. OpenCode and Copilot may also discover `.claude/skills/`. Check the reported path before adding another copy.

Ask for an offline version check, then review a local Job XML. The GitHub Skill uses `bin/<os>-<arch>/jops`, the platform ZIP uses `bin/jops` (add `.exe` on Windows). Both resolve from the loaded Skill. Keep connection profiles outside the Skill and follow [first connection](#first-connection) for online work.


## ZIP selection

Choose one ZIP for the **machine running your agent or CLI**. Each bundle works without Go, Python, daemons or additional Jenkins plugins.

| Bundle | Install | Entry |
|---|---|---|
| CLI | Extract to a private versioned directory. Add `bin` to PATH or invoke directly. | `jops` or `jops.exe` |
| Skill | Extract once into the [project or personal skills directory](#other-agents) for your host. | `jops-for-jenkins/SKILL.md` and adjacent `bin/` |
| Codex Plugin | Keep the complete extracted ZIP including `.agents/` in a stable private folder. Register it below. | One managed skill with its own `bin/` |

Look for `jops-for-jenkins-<version>-<cli|skill|plugin>-<windows|darwin|linux>-<amd64|arm64>.zip`. Choose amd64 for x64 and arm64 for native Apple silicon or Windows on ARM. Verify the exact filename and SHA-256 against trusted `SHA256SUMS` before extracting. Use `Get-FileHash FILE.zip -Algorithm SHA256`, `sha256sum FILE.zip` or `shasum -a 256 FILE.zip`. A matching checksum alone cannot establish publisher identity. On Unix use `unzip` to preserve executable permissions. Enable only one skill entry per session.

## Local Codex installation

Use a Codex CLI supporting `plugin`. Substitute the absolute path of the extracted root containing both `.agents` and `plugins`.

```sh
codex plugin marketplace add "/absolute/path/to/extracted-root"
codex plugin add jops-for-jenkins@jops-local
codex plugin list --marketplace jops-local --json
```

Check the installed version and enabled state. Start a new session and ask JOps for its local version. Resolve the program relative to the loaded SKILL.md. No public listing, MCP server or Jenkins controller change is required.

## Public directory candidate

The unpublished desktop ZIP contains the same operational Skill, guides and examples as the local packages. It has a root `plugin.json`, no marketplace wrapper, executables, hooks or MCP. Like the [CircleCI CLI Skill](https://github.com/openai/plugins/blob/main/plugins/circleci/skills/cli/SKILL.md), it uses a local CLI for authentication and execution. JOps adds job configuration plans, drift checks, recovery snapshots, queue reconciliation and artifact verification.

**User setup** — Get the matching standalone CLI and SHA256SUMS from [GitHub Releases](https://github.com/PerrinYong/jops-for-jenkins/releases) or build from the matching source revision below. Check the version in the active Skill. A plain development build may report a different version. Complete first connection outside chat. Give the agent the approved profile name, job and intended effect. For Windows DPAPI, select the configured launcher from that same installation. The CLI sends requests to the selected controller. No credential entry in the plugin is required.

**Local verification** — Build the platform packages below once. In a fresh output directory build and test the desktop candidate. Replace VERSION with the manifest version.

```sh
python -m pip install jsonschema==4.26.0
python tools/package.py --directory
python tests/distribution.py dist/VERSION --all --directory dist/directory/VERSION
```

Add `--codex` to test the extracted plugin through a temporary local catalog and private Codex home. On Windows add `-DirectoryDir dist/directory/VERSION` to the loopback test below. Keep the candidate and checksum separate from platform archives. This flow never submits the ZIP.

**Before OpenAI submission**

1. Verify publisher identity, submission access, public policy and support URLs and the matching CLI download. Check the [desktop requirements](https://developers.openai.com/plugins/deploy/desktop-only) and [submission checks](https://developers.openai.com/plugins/deploy/submission-errors).
2. On a clean desktop test missing and mismatched CLI, missing profile, and an authorized test job. Ask for preflight, inspect a change plan, decline a write and check for no change. Confirm a test build, follow its ticket and verify the artifact hash. Also test the failure path. Use disposable data.
3. Disclose the external CLI dependency, data flow, independent engineering workflows and write effects. Review [guidelines §§3.5 and 4.2](https://developers.openai.com/plugins/plugin-guidelines) on unofficial connectors and credentials. The CircleCI example establishes a design precedent only. Acceptance of this integration and portal scans remain unverified.

## GitHub plugin builds

Run `python tools/package.py --github` with the pinned CI Go toolchain. The new `dist/github/VERSION` tree contains only plugin files. Verify the six binaries against the platform builds with `python tests/distribution.py dist/VERSION --all --github-tree dist/github/VERSION`. For an installation test add `--codex`.

Commit exactly this tree on top of `codex-plugin`. Record Unix `bin/*/jops` and `tools/invoke-jops.sh` as Git mode `100755` even on Windows. Push that branch, then pin the full commit in `plugins[0].source.sha` in both `.agents/plugins/marketplace.json` and `.claude-plugin/marketplace.json` on `main`. After push, use `--codex --github` instead of `--github-tree ...` to test public installation and refresh. No CLI release is required.

## First connection

User or administrator setup outside the plugin. Keep credential files and their contents out of chat.

Here `jops` denotes the selected installed binary. Put the API token file outside the installation and worktree. Restrict its ACL or use Unix mode 0600. Substitute the controller URL, account, absolute path and job. Use `--no-proxy` during profile creation only for approved direct routes.

```sh
jops doctor --offline
jops profile add --url https://jenkins.example.com/ --user ci-agent --token-file /private/jenkins-token team
jops profile list
jops doctor --profile team folder/job
jops run preflight --profile team folder/job
```

Offline checks need no credentials. Online checks are read-only. Verify the identity and job before considering a trigger. For an existing encrypted Windows credential use the [DPAPI launcher](authentication.md) separately from named profiles.

Profiles under `profiles/<name>.json` store connection settings and the credential file path. Existing names cannot be overwritten. Use lowercase names starting with a letter. The default configuration directory is `%APPDATA%\JOps`, `~/Library/Application Support/JOps` or `$XDG_CONFIG_HOME/JOps` (default `~/.config/JOps`). Override with an absolute `JOPS_CONFIG_DIR`. Select with `--profile` per command or set `JOPS_PROFILE` for the intended process only.

## Upgrade and rollback

Keep the previous verified ZIP. Prepare a fresh directory, run `doctor --offline --expect-version VERSION`, switch PATH or the skill directory and repeat read-only checks. For the local plugin run `codex plugin remove jops-for-jenkins@jops-local` and `codex plugin marketplace remove jops-local` before registering the new folder. Register the old version to roll back. Removing this dedicated marketplace affects all its plugins. Keep receipts and settings outside the installation. Never mix skills and programs across versions.

## Build and audit from source

Maintainers need Go 1.24+ and Python 3.10+. The version in `packaging/plugin.json` drives the CLI, plugin and skill compatibility check. Run from the repository root and replace VERSION accordingly. The destination must be new.

```sh
python3 tools/package.py
python3 tests/distribution.py dist/VERSION --all --codex --upgrade
```

For a single target pass e.g. `--target windows-amd64` to the builder and omit `--all` from the test. On Windows use `py -3`. The test installs into temporary paths with a private Codex home when using `--codex`. Upgrade testing uses a synthetic previous version built from the same sources. Use `tests/e2e/test-real-jenkins.ps1 -DistributionDir dist/VERSION -WithCodex -WithPlugins` for Windows loopback acceptance. Only the temporary fixture creates jobs and triggers builds. The distribution workflow stages artifacts and supports an explicitly requested GitHub draft on a matching version tag. Public distribution is separate.
