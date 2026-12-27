# Workspace configuration

Use the [template conventions](README.md#template-conventions). Copy the canonical [agents.json payload](config/agents.json) after explicit setting selection. Merge confirmed local choices into the selected workspace's `config/agents.json` and create the permanent task at its configured location. This payload is the only source of offered workspace defaults.

## config/README.md

Preserve the maintenance guidance. Fill the inventory from the selected workspace's actual files and consumers. Link to the owning records for current deployment details.

```markdown
# Administration configuration

Read this guide before relying on or changing workspace-owned settings or their consumers. Keep the inventory current so a reader can find each setting's owner and know when a change takes effect.

## Maintain configuration

- **Layout and format.** Use lowercase, hyphenated area names. Use `AREA.json` for policy read at invocation and `AREA.deployment.json` for an input to rendering or deployment. Use UTF-8 JSON with two-space indentation and a final newline. Give each inventory row a file link, setting purpose and units, consumer, and activation model. Use code spans for field names and relative paths for workspace links.
- **Ownership.** Store selected settings here when a real workspace consumer needs them. Keep one authoritative default per setting and put units, types, required fields and ranges in its area-owned contract. Let native applications own their own settings. Keep credentials in their existing stores and technical invariants, privilege checks and identity checks with the code or native components that enforce them.
- **Maintenance.** Update inventory entries and owner links when files, consumers or activation models change. Put details about deployed outputs, copies and activation in their owning automation records. Keep run records and completion dates with their owning tasks or dated evidence. Preserve useful decisions and repair links when consolidating superseded records.

## Authority and activation

- Present proposed settings with their units and recommended defaults before setup or a feature addition. Wait for explicit acceptance or replacements. Reuse earlier explicit selections during migration and resolve conflicts with the user. Recommendations, unanswered or dismissed choices, and preselected options grant no consent.
- Invocation-time policy applies when its consumer next reads it. Freeze effective values for each operation. Validate supported overrides and record their effective values for that run without rewriting saved policy. When configurable behavior changes, check the actual consumer with a representative non-default value and any supported override.
- Deployment inputs take effect through the approved rendering, deployment and verification scope. Generated runtime files and units are controlled derivatives. Before replacing them, compare actual state to the accepted receipt or owning manifest and reconcile drift or missing provenance. Follow the [automation rules](../automation/README.md) for staging outputs, live-linked sources, deployment and activation.
- Each consumer validates the fields it owns, including required data, supported schema versions and ranges. Reject duplicate keys and report missing or invalid required policy. Use only explicitly selected defaults. Keep recovery controls usable when unrelated policy is absent or invalid. Use one activation model per file.
- The workspace ordinarily administers its own host. Additional host exceptions require explicit selection of scope. Deployment inputs grant no authority to administer another computer.

## Files and consumers

| File | Purpose and units | Consumer and activation |
| --- | --- | --- |
| [agents.json](agents.json) | `document_review.lines` and `document_review.size_kib` are soft review signals in lines and KiB. `spring_clean.interval_months` is in calendar months, `spring_clean.word_change_threshold` counts added-plus-removed documentation words, and `spring_clean.task_file` is repository-relative. | [Workspace instructions](../AGENTS.md) use the document-review signals. The [maintenance checker](../automation/scripts/spring-clean/README.md) reads spring-clean policy at invocation. Use those thresholds only to trigger review. Store initialization, completion and baseline provenance in the selected permanent task. |

<<Add rows for other workspace-owned settings with existing consumers.>>
```
