# Computer workspace templates

Use these with the [computer workspace recipe](../computer_workspace_recipe.md) to establish a knowledgebase for later administration work on Ubuntu 18.04+ or macOS 14+. The collection includes fenced starter blocks and named file payloads. Templates do not authorize executing their commands or queued work. Follow the source-relative layout when using the Toolkit copies. Preserve existing records and confirmed choices during migration.

The [template permission](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/LICENSE) covers copying and adapting the templates and human overview without retaining copyright or license notices or adding a license file to the resulting workspace. Record the source URL, revision, retrieval date, and local deviations for operational traceability.

## Template conventions

- Preserve literal payload text when it applies. Treat `{{FIELD}}` as an exact substitution, such as a confirmed hostname or path. Preserve the selected spelling and case.
- For `{{STARTER_REF}}`, use `main` when the starter matches the workspace's adopted layout and the linked heading resolves there. Otherwise use the exact verified upstream commit that contains the compatible starter. Keep the revision adopted by the workspace in its provenance record.
- Treat `<<instruction>>` as a direction to write the indicated passage using verified facts and approved choices. Resolve required decisions with the user and express unknown or pending facts where applicable.
- Use the directions outside each payload to select optional blocks and place them in the destination. Check links from the destination and resolve all markers before saving the applied content.
- Follow each existing template's instructions for legacy placeholders. Use these conventions when revising a payload.
- In navigation indexes, give each link a short phrase that distinguishes what it covers. Use a descriptive label, a phrase after the link, or a purpose column where the index uses a table. Keep detailed status and procedures in the owning records.

## Choose a template

| Template group                                                   | Workspace destinations / applicability                                    |
|------------------------------------------------------------------|---------------------------------------------------------------------------|
| [Instructions](instructions.md)                                  | `AGENTS.md`                                                               |
| [Navigation](navigation.md)                                      | Root `README.md`                                                          |
| [Paths inventory](paths.md)                                      | Paths index, workspace locations, and populated topic inventories         |
| [Workspace checks](checks.md)                                    | Optional local hooks, table and language checks, and hosted CI            |
| [Human overview](../computer_workspace_overview.md)              | Verbatim `overview.md` for a new workspace                                |
| [System](system.md)                                              | Host overview, provenance, system index, and optional topic guides        |
| [Software](software.md)                                          | Software index, populated group guides, and application topics            |
| [Automation](automation.md)                                      | Automation index, optional deployment records, and starters               |
| [Backup and recovery](backup_recovery.md)                        | Optional backup operation and restore verification records                |
| [History](history.md)                                            | History and subject indexes, dated notes, and topic records               |
| [Tasks](tasks.md)                                                | Task index and actual pending tasks                                       |
| [Artifacts](artifacts.md)                                        | Local evidence guidance, `.gitignore`, and an adaptable bundle README     |
| [Installation](installation.md)                                  | Maintenance guidance and a starter installation document                  |
| [Configuration](configuration.md)                                | Configuration maintenance guide and canonical `config/agents.json`        |
| [Project Codex configuration](codex.md)                          | Project `.codex/config.toml` and optional `.codex/rules/git.rules`        |
| [Software maintenance](tasks.md#taskssoftwaresoftware-updatesmd) | Permanent task, optional local inventory, and read-only checker           |
| [Workspace actions](maintenance.md)                              | Repository Perform `actions.json` when Toolkit is installed and available |
| [Codex login startup](automation/codex-login/README.md)          | Optional Linux desktop and macOS per-user login starters                  |

For an external installation document, use a tracked absolute symlink and merge the installation maintenance guidance into the selected note. Unavailable targets stay explicitly pending; preserve existing links and follow the recipe's limited temporary-document handoff without creating a competing canonical record. Include the five workspace actions by default when Toolkit is available; if absent, the recipe asks whether to install it. Preserve existing repository config/action definitions and resolve conflicts instead of overwriting them. The general `loupe-fixes` action comes from Toolkit, while the five administration workflows, including `spring-clean`, belong in the generated workspace's single `actions.json`.

The [configuration payload](config/agents.json), [checker source](automation/scripts/spring-clean/status.py) and [checker guide](automation/scripts/spring-clean/README.md) are named file payloads, not additional competing defaults. Generate the configured recurring task and grouped automation paths even without Toolkit; verify setup tracking without marking cleanup complete. Ask before installing a missing Python and record verification limits if unavailable.

The [deployment receipt helper](automation/scripts/verify-deployment/verify-deployment.py) is an optional named file payload for preparing and checking receipts for ordinary user-owned copies. Add it to the generated automation index when selected, following the [receipt helper instructions](automation.md#optional-deployment-receipt-helper). The [standard-library tests](automation/scripts/verify-deployment/test_verify_deployment.py) are an optional companion for checking the workspace copy.
