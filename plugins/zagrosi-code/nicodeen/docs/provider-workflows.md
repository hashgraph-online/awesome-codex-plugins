# Run nicodeen in a coding CLI

Codex and Claude Code use the [plugin](../README.md#install), and Gemini CLI an [extension](#gemini-cli). Every other
host loads the same skills from a complete checkout and can start through a launcher. For editors, Cursor and
Windows, see [where it works](https://zagrosi-code-nicodeen.docs7.io/where-it-works).

Sign in to the host and pick a model it offers. Then set `plugin_root` to nicodeen's absolute path, `TARGET` to
your project, and the model variable below to the exact ID. The examples use a POSIX shell; in PowerShell, use
`py -3` with the same arguments. The host keeps its own approvals and sandbox. If it already has a skill called
`plan`, `debug` or another of the names, check which copy it loads. A checkout's own `AGENTS.md` is about
developing nicodeen: your project's instructions govern your project.

## Choose a writer and reviewers

The host you start writes the change, one writer per section. To change hosts between stages, open the same
checkout in the next one and [resume the plan](https://zagrosi-code-nicodeen.docs7.io/resume). Reviewers are
separate: Kimi Code can write a section while Antigravity and a local Ollama model each review the same packet.
See [reviewer setup](../skills/nicodeen/references/providers.md) and [model routing](routing.md).

## Google Antigravity

See [Antigravity setup](provider-antigravity.md) for Google's `agy` CLI.

## Gemini CLI

nicodeen is a [Gemini CLI extension](https://geminicli.com/docs/extensions/). Install it once, then start Gemini in
your project with nicodeen's folder included, because a skill may otherwise read only its own:

```sh
gemini extensions install https://github.com/zagrosi-code/nicodeen
gemini --include-directories ~/.gemini/extensions/nicodeen
```

Then say “Use nicodeen to find and fix the failing tests.” `gemini skills list` shows the skills, and
`gemini extensions update nicodeen` brings the next release. Gemini notes on its debug console that it can't read
the four files in `agents/`: they are for Claude Code. The launcher does the same for one task and a model you name:

```sh
python3 ~/.gemini/extensions/nicodeen/scripts/run_workflow.py gemini --model "$GEMINI_MODEL" --target-dir "$TARGET" \
  "Find and fix the failing tests."
```

## Grok Build

Install the package as a
[Grok plugin](https://github.com/xai-org/grok-build/blob/main/crates/codegen/xai-grok-pager/docs/user-guide/09-plugins.md),
then run the launcher from the installed copy, so the skills and helper match.

```sh
grok plugin install "$plugin_root"
# Review the preview and package source before trusting it.
grok plugin install "$plugin_root" --trust
grok inspect --json
GROK_PLUGIN_DIR="$(grok plugin list --json | python3 -c 'import json, sys
print(next(p["path"] for p in json.load(sys.stdin) if p["name"] == "nicodeen" and p["status"] == "installed"))')"
python3 "$GROK_PLUGIN_DIR/scripts/run_workflow.py" grok --model "$GROK_MODEL" --target-dir "$TARGET" \
  "Find and fix the failing tests."
```

`grok inspect --json` should list `nicodeen` under `skills` with `source.plugin_name` set to `nicodeen`. Grok
can use another model for its own background requests, such as session titles.

## OpenCode

Add the absolute path of the `skills` folder to `opencode.json`, keeping your other entries
([2.x](https://opencode.ai/docs/skills/), [1.x](https://opencode.ai/v1/docs/skills/)):

| `opencode --version` | Setting | Check from the project |
| --- | --- | --- |
| 2.x | `"skills": ["/absolute/path/to/nicodeen/skills"]` | `opencode api skill.list --param "directory=$PWD"` |
| 1.x | `"skills": {"paths": ["/absolute/path/to/nicodeen/skills"]}` | `opencode debug skill` |

If the first list is empty, repeat the command: 2.x loads skills as its server starts. Pick a model from
`opencode models`.

```sh
python3 "$plugin_root/scripts/run_workflow.py" opencode --model "$OPENCODE_MODEL" --target-dir "$TARGET" \
  "Find and fix the failing tests."
```

The launcher opens `opencode mini` on 2.x and `opencode` on 1.x
([commands](https://opencode.ai/docs/cli/commands/)).

### Z.ai GLM

Connect your Z.AI account in OpenCode, run `opencode models zai` and use an ID with its `zai/` prefix. The
[general API](https://docs.z.ai/api-reference/introduction) and the Coding Plan have separate quotas.

```sh
python3 "$plugin_root/scripts/run_workflow.py" opencode --model "zai/$GLM_MODEL" --target-dir "$TARGET" \
  "Plan and implement the requested change."
```

## Qwen Code

Add the `skills` folder to `skills.directories` in `~/.qwen/settings.json`
([docs](https://qwenlm.github.io/qwen-code-docs/en/users/features/skills/)), restart Qwen and look for
`nicodeen` in `/skills`. A project skill of the same name wins over it.

```json
{"skills": {"directories": ["/absolute/path/to/nicodeen/skills"]}}
```

```sh
python3 "$plugin_root/scripts/run_workflow.py" qwen --model "$QWEN_MODEL" --target-dir "$TARGET" \
  "Find and fix the failing tests."
```

`QWEN_MODEL` is a
[configured model](https://qwenlm.github.io/qwen-code-docs/en/users/configuration/model-providers/). The
launcher also pins Qwen's capacity fallback to it.

## Kimi Code CLI

Add the `skills` folder to the top-level `extra_skill_dirs` list, above any `[table]`, in
`~/.kimi-code/config.toml` or under your `KIMI_CODE_HOME`
([docs](https://www.kimi.com/code/docs/en/kimi-code-cli/customization/skills)), and check that `/skill:nicodeen`
exists.

```toml
extra_skill_dirs = ["/absolute/path/to/nicodeen/skills"]
```

```sh
python3 "$plugin_root/scripts/run_workflow.py" kimi --model "$KIMI_MODEL" --target-dir "$TARGET" \
  "Find and fix the failing tests."
```

`KIMI_MODEL` is a configured alias
([options](https://github.com/MoonshotAI/kimi-code/blob/main/docs/en/reference/kimi-command.md)). When Kimi
opens, **enter this first turn**:

```text
/skill:nicodeen Follow request.md in the additional nicodeen-request directory.
```

The launcher saves the task in that temporary directory and opens the interactive terminal, because Kimi's
`--prompt` allows file edits and shell commands without asking.

## GitHub Copilot CLI

Copilot can [install the plugin](https://zagrosi-code-nicodeen.docs7.io/where-it-works#copilot) itself. For one task
with a model you name, sign in or configure a custom provider and use the launcher. It loads nicodeen with
`--plugin-dir`, and `/skills` lists it
([Copilot CLI](https://github.com/github/copilot-cli),
[skills](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills)).

```sh
python3 "$plugin_root/scripts/run_workflow.py" copilot --model "$COPILOT_MODEL" --target-dir "$TARGET" \
  "Plan and implement the requested change."
```

`--model` wins over an inherited `COPILOT_PROVIDER_WIRE_MODEL`. For a saved provider, check how its model name
maps to the endpoint.

## Mistral Vibe

Add the `skills` folder to `skill_paths` in `~/.vibe/config.toml`, or under your `VIBE_HOME`
([skills](https://docs.mistral.ai/vibe/code/cli/skills),
[configuration](https://docs.mistral.ai/vibe/code/cli/configuration-reference)), and look for `/nicodeen`.

```toml
skill_paths = ["/absolute/path/to/nicodeen/skills"]
```

```sh
python3 "$plugin_root/scripts/run_workflow.py" vibe --model "$VIBE_MODEL" --target-dir "$TARGET" \
  "Plan and implement the requested change."
```

`VIBE_MODEL` is a configured alias.

## Preview a workflow

Add `--dry-run` before the task to print the native arguments, skill and helper paths and target as JSON,
without a model request. To check the helper against your project:

```sh
python3 "$plugin_root/scripts/zagrosi_skills.py" team status --target-dir "$TARGET"
```

The launcher expects the host to load the skills from its own package. If the host lists another copy, run that
copy's launcher or fix the registration.
