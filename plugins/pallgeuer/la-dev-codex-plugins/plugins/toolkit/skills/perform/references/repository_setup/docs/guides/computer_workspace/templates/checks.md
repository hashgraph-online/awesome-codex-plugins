# Optional workspace checks

Use this template with the [workspace recipe](../computer_workspace_recipe.md) and [template conventions](README.md#template-conventions). Markdown and Git are sufficient for a workspace. Select local Git hooks and hosted CI independently. The same `.pre-commit-config.yaml` supports either choice. Preserve existing checks when adopting these blocks.

## `.pre-commit-config.yaml`

This baseline checks inventory formatting and path order, JSON, TOML and YAML syntax, conflict markers, and common private-key signatures. Private-key detection covers recognizable key formats. Keep credentials and ignored evidence outside the tracked inputs. The formatting and sort hooks include new top-level Markdown topic files in `paths/` and skip the index. Keep the formatter revision pinned until a verified release supports `--sort-by Path=workspace-path`. When updating other hooks, use `pre-commit autoupdate --repo URL` for each selected hook repository so the inventory pin stays in place. Use ATX headings such as `## Heading` when a seven-character `=======` underline would look like a conflict marker.

```yaml
minimum_pre_commit_version: "4.7.0"
default_install_hook_types: [pre-commit]
repos:
  - repo: https://github.com/pallgeuer/la-dev-codex-plugins
    rev: 712e66d8b3f4687624c9b9ea40615e4d899caea0
    hooks:
      - id: markdown-tables-check
        alias: paths-format
        name: Check path inventory table formatting
        files: &path_inventories ^paths/(?!README\.md$)[^/]+\.md$
        types: [file, markdown]
        stages: [pre-commit, pre-push]
      - id: markdown-tables-check
        alias: paths-sort
        name: Check path inventory row order
        files: *path_inventories
        types: [file, markdown]
        args: [--sort-by, Path=workspace-path, --]
        stages: [pre-commit, pre-push]
      - id: markdown-tables-fix
        alias: paths-format-fix
        name: Format path inventory tables
        files: *path_inventories
        types: [file, markdown]
        stages: [manual]
      - id: markdown-tables-fix
        alias: paths-sort-fix
        name: Sort path inventory rows
        files: *path_inventories
        types: [file, markdown]
        args: [--write, --sort-by, Path=workspace-path, --]
        stages: [manual]
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: check-json
        args: [--]
        stages: [pre-commit, pre-push]
      - id: check-toml
        args: [--]
        stages: [pre-commit, pre-push]
      - id: check-yaml
        args: [--]
        stages: [pre-commit, pre-push]
      - id: check-merge-conflict
        args: [--assume-in-merge, --]
        stages: [pre-commit, pre-push]
      - id: detect-private-key
        args: [--]
        stages: [pre-commit, pre-push]
```

Run `pre-commit run --all-files --hook-stage pre-push` from the workspace root for the complete read-only check, including when the local Git hook is absent. Repair an inventory by running the format hook first and the sort hook second with `--hook-stage manual --files paths/workspace.md`, substituting the inventory path as needed. Review and stage the repaired file. Use the same commands when a check catches a newly added topic file.

### Optional formatting for other Markdown

Review a formatting-only baseline before enabling this check. Add these entries under the existing `la-dev-codex-plugins` hook list. Sorting remains limited to the inventory. Keep any exclusions for verbatim source copies, generated files, or tables the formatter cannot safely represent in the documented [formatter configuration](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/python_package/markdown_tables.md#controlling-file-selection). When an inventory file needs an exception, put the same pre-commit `exclude` regex on all four `paths-` hooks, including both manual repair hooks. Keep that file out of other Markdown formatting hooks too. The formatter JSON exclusions apply only to formatting. The sorting command processes its explicit file operands.

```yaml
      - id: markdown-tables-check
        alias: docs-table-format
        name: Check other Markdown table formatting
        args: [--]
        exclude: *path_inventories
        types: [file, markdown]
        stages: [pre-commit, pre-push]
      - id: markdown-tables-fix
        alias: docs-table-format-fix
        name: Format other Markdown tables
        args: [--]
        exclude: *path_inventories
        types: [file, markdown]
        stages: [manual]
```

### Optional ShellCheck

Append this repository block for owned ShellCheck-compatible shell code. The default hook skips tags for unsupported shells. File extensions can obscure the dialect. Exclude unsupported sources with generic extensions such as `.sh` using a Git-relative `exclude` regex. A tracked extensionless source may lack a shell type even with a shebang when its executable bit is unset. For these files, add the second entry below with a narrow confirmed path selector and the actual dialect. Use fixtures to render and verify shell templates before running ShellCheck or the appropriate shell's syntax check against them. Exclude only the raw templates and other deliberate exceptions from this hook. For a justified finding, use a rule-specific `# shellcheck disable=SC2086` directive above the applicable command with a short reason.

```yaml
  - repo: https://github.com/shellcheck-py/shellcheck-py
    rev: v0.11.0.1
    hooks:
      - id: shellcheck
        exclude_types: [cbsd, csh, fish, tcsh, zsh]
        exclude: ^-$
        args: [--]
        stages: [pre-commit, pre-push]
```

For explicitly selected shell sources, append this entry to the same ShellCheck hook list. Replace `{{SHELL_FILES_REGEX}}` and `{{SHELL_DIALECT}}` with the confirmed paths and dialect. Create separate entries when the dialects differ. Add the explicitly enrolled paths to the default hook's `exclude` regex so only the selected dialect is checked. Keep the lone `-` outside these hooks because ShellCheck interprets that operand as standard input. If such a script needs a manual check, pass `./-`.

```yaml
      - id: shellcheck
        alias: shellcheck-explicit
        name: Check explicitly selected shell sources
        files: '{{SHELL_FILES_REGEX}}'
        exclude: ^-$
        types: [file]
        types_or: []
        args: [--shell, '{{SHELL_DIALECT}}', --]
        stages: [pre-commit, pre-push]
```

### Optional Ruff and ty

Enroll owned Python by group. Record the supported minimum Python, platform, dependencies, and deployment in the helper's guide. Use the same explicit Git-relative file selector for all Ruff hooks. Record file-specific runtime minimums in `[per-file-target-version]` in `ruff.toml`. Use a separate ty entry for each reproducible combination of Python target, platform, and dependencies. Include tests with the appropriate runtime group and explicitly name extensionless Python sources in the selector. Review live-linked sources and obtain the applicable approvals before enrolling them for writes. Preserve verbatim copies and validate generated scripts using their owner tests.

Append these blocks under `repos:`. Replace `{{RUFF_FILES_REGEX}}` with a regex for the enrolled sources. Add the `repo: local` block only when at least one group is ready for ty. Replace `{{TY_FILES_REGEX}}`, `{{TY_PYTHON_VERSION}}`, and `{{TY_PLATFORM}}` with the group's actual selectors and targets. Add other pinned dependencies or typing stubs to the group's `additional_dependencies` when needed. For multiple ty entries, give each a distinct hook ID and name.

```yaml
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.17.7
    hooks:
      - id: ruff-check
        alias: python-lint-fix
        name: Ruff lint and safe fixes
        files: &ruff_files '{{RUFF_FILES_REGEX}}'
        types: [file]
        types_or: []
        args: [--config, ruff.toml, --fix, --no-unsafe-fixes, --]
        stages: [pre-commit]
      - id: ruff-format
        alias: python-format-fix
        name: Ruff format
        files: *ruff_files
        types: [file]
        types_or: []
        args: [--config, ruff.toml, --]
        stages: [pre-commit]
      - id: ruff-check
        alias: python-lint
        name: Check Python lint
        files: *ruff_files
        types: [file]
        types_or: []
        args: [--config, ruff.toml, --no-fix, --]
        stages: [pre-push]
      - id: ruff-format
        alias: python-format
        name: Check Python formatting
        files: *ruff_files
        types: [file]
        types_or: []
        args: [--config, ruff.toml, --check, --]
        stages: [pre-push]
  - repo: local
    hooks:
      - id: python-types
        name: Check Python types
        entry: ty check --error-on-warning
        language: python
        additional_dependencies: [ty==1.4.0]
        files: '{{TY_FILES_REGEX}}'
        types: [file]
        args: [--python-version, '{{TY_PYTHON_VERSION}}', --python-platform, '{{TY_PLATFORM}}', --]
        require_serial: true
        stages: [pre-commit, pre-push]
```

Create `ruff.toml` with the reviewed default target, for example `py312`. Use `py37` for Python 3.6 sources that Ruff can parse and keep the real 3.6 compatibility checks. Ty 1.4 rejects a 3.6 target. Qualify runtime-sensitive code on its actual supported interpreter. Add `[per-file-target-version]` only for confirmed exceptions to the default.

```toml
required-version = "==0.17.7"
line-length = 200
target-version = "{{RUFF_TARGET}}"

[lint]
select = ["E4", "E7", "E9", "F", "RUF100"]
```

Local Ruff hooks apply safe fixes available for the selected rules. If a hook edits a file, inspect and restage it before retrying the commit. Keep a rule-specific suppression with a reason when an import is needed for a side effect. CI runs both checks read-only. Fix real defects and use rule-specific `# noqa: F401` or `# ty: ignore[invalid-argument-type]` only for a documented exception. Use `# fmt: skip` or a paired `# fmt: off` and `# fmt: on` for an intentional statement or block layout. Use a file-level rule exception only where its reason applies across the file. Keep behavioral tests in the owning helper's suite. Add them to CI once they can run with isolated fixtures and pinned dependencies on a clean runner. Keep checks that depend on the actual device, scheduler, session, or network in the owner's deployment procedure.

## Optional `.github/workflows/workspace-checks.yml`

For an approved GitHub repository, use the same read-only stage as local full checks. Use commits and pull requests in the selected private repository and verify the first run. Use the approved host and runner equivalent for other CI providers.

```yaml
name: Workspace checks

on: [push, pull_request]

permissions:
  contents: read

jobs:
  workspace-checks:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803 # v6.1.0
        with:
          persist-credentials: false
      - uses: actions/setup-python@ece7cb06caefa5fff74198d8649806c4678c61a1 # v6.3.0
        with:
          python-version: "3.12"
      - name: Install pre-commit
        run: python -m pip install pre-commit==4.7.0
      - name: Run read-only workspace checks
        run: pre-commit run --all-files --hook-stage pre-push
```
