# Project Codex configuration and rules

Use the [recommended Codex setup](../../recommended_setup.md#user-level-configuration) for personal defaults. Copy the selected blocks below into the trusted workspace. Keep explanations in the owning workspace notes and settings in the generated TOML. Merge with existing configuration and preserve unrelated settings and approvals.

## .codex/config.toml

Toolkit Perform discovers repository-local actions when this file exists at the workspace root under `.codex/`. If Toolkit needs the file and no project settings are selected, create an empty file. Preserve an existing file.

### Optional project reasoning defaults

Offer `high` for both modes when the selected model supports it and the user wants a workspace-specific default. Copy the selected values at the top level, before table headers. When the user prefers to inherit reasoning, omit these project keys. Existing chats can keep their current reasoning selection.

```toml
model_reasoning_effort = "high"
plan_mode_reasoning_effort = "high"
```

### Optional workspace-write roots

Offer additional writable roots only for directories the workspace needs. For an external installation document, resolve the target and use the narrowest supported grant that the user approves. The project `writable_roots` array replaces the inherited array. Include the complete selected list, including any inherited cache roots still needed, and keep it in the existing `[sandbox_workspace_write]` table if present. Preserve other keys in that table. Leave this project array absent when the inherited list is sufficient.

```toml
[sandbox_workspace_write]
writable_roots = [
    <<Write each selected cache or approved external path as a quoted TOML string followed by a comma.>>
]
```

### Optional KDE command environment

Offer this setting when the actual desktop session uses KDE. Check with the user for mixed or unknown desktop environments. The variable suppresses KConfig's [automatic startup writability warning](https://github.com/KDE/kconfig/blob/v6.24.0/src/core/ksharedconfig.cpp). Normal filesystem restrictions and application dialogs still apply. Merge it into the existing environment table if present.

```toml
[shell_environment_policy.set]
KDE_HOME_READONLY = "1"
```

## .codex/rules/git.rules

Offer these exact prefixes for staging attributable changes and fetching within an approved task. Add the matching [workspace operating rule](instructions.md#optional-agentsmd-operating-rule-git-command-allowances) after explicit acceptance.

```python
prefix_rule(pattern=["git", "add"], decision="allow")
prefix_rule(pattern=["git", "fetch"], decision="allow")
```

These [Codex rules](https://learn.chatgpt.com/docs/agent-configuration/rules) allow matching commands outside the sandbox without a tool prompt. Trusted project scope controls where the rules load. Use the intended repository as the command's working directory and follow its instructions. Trailing arguments are allowed, such as `git add -p` and `git fetch origin --prune`. Commands starting with `git -C`, aliases, and shell wrappers do not match these prefixes. Check each command in a chain under its own applicable rules. Commits, pushes, and remote creation still require separate approval.
