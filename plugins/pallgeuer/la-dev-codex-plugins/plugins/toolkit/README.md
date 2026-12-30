# Perform Action Toolkit

The `toolkit` Codex plugin contains Perform. Invoke `$toolkit:perform` to discover reusable actions, select an exact variant, bind required variables, and execute the displayed workflow through Codex.

Perform requires stable Codex CLI 0.137.0+ and Python 3.6+ using only the standard library. Git is an optional repository-discovery aid with a marker-walk fallback. It supports Ubuntu 18.04+ and macOS 14+; native Windows and WSL are not supported.

## Action sources and permissions

Perform reads bundled, system, user, and repository action files in that precedence order. Later filenames within a source have higher priority. The packaged Python scripts discover, inspect, and render actions. The active Codex session executes the displayed prompt under its current permissions. An action can read or change files, call tools, and use the network according to its definition and those permissions. Action prompts and repository context may enter the configured provider's model context. Perform shows the latest defining JSON file, its precedence, and the exact prompt before starting the action. Earlier files can still supply inherited fields.

Prompt-variable values passed with `--var` are process arguments and may appear in process inspection or audit logs. Use references such as environment-variable names or protected file paths for secrets. Perform has no hosted service, plugin-owned authentication, telemetry collector, or external data store. The optional `codex-perform` Python companion is installed separately.

## Invalid configuration and local writes

An applicable action file with unreadable or malformed contents blocks configured action execution because its intended overrides are unknown. Built-in help remains available. An identifiable invalid variant blocks that exact selector and any bare-name or natural-language selection of its action. Unrelated actions and explicitly selected valid sibling variants remain available. Fix or remove the invalid definition before retrying it.

When requested, `update-action-catalogue` writes local Markdown to `<repository-root>/.codex/toolkit_perform_actions/action_catalogue.md` by default. An explicit path may point outside the repository. The writer uses an atomic replacement, creates absent or empty files, and updates nonempty files only when they carry the generated marker. It refuses final-path symbolic links and skips writes when configuration errors block catalogue generation.

- [Complete Perform guide](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_perform.md)
- [Installation](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/plugins/installation.md)
- [Privacy](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/PRIVACY.md)
- [Terms](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/TERMS.md)
- [Security](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/SECURITY.md)
- [Support](https://github.com/pallgeuer/la-dev-codex-plugins/issues)
