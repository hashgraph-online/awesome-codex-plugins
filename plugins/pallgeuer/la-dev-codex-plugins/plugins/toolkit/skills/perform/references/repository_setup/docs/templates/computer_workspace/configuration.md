# Workspace configuration

Copy the canonical [agents.json payload](config/agents.json) to the selected workspace's config/agents.json after explicit setting selection. It is the only source of offered defaults; do not copy this machine's other configuration files. Merge existing user choices deliberately. Create the recurring task at the configured task_file, adapting links when the selected location differs.

## config/README.md

```markdown
# Administration configuration

Read this index before changing configuration or its consumers. Native application configuration, credentials, hardware identity guards and internal safety bounds remain with their existing owners.

## Authority and activation

- Present every proposed setting and its default/recommendation before setup or a feature addition; wait for explicit acceptance or replacements. Reuse earlier explicit selections during migration. Recommended, preselected, unanswered or dismissed choices are not consent.
- Plain AREA.json files apply at the next invocation. AREA.deployment.json files are inputs to separately approved rendering, deployment and verification; generated runtime copies and units are controlled derivatives, not competing editable defaults.
- Keep one authoritative default per setting, with explicit units and area-owned versions/types/ranges. Consumers validate required data, reject duplicate keys and unsupported versions, and report missing or invalid policy without silent fallback defaults. Freeze effective values for a run; validate and record explicit CLI overrides without rewriting saved policy.
- When configurable behavior changes, use proportionate isolated checks with a representative non-default value and any supported invocation override to verify effective behavior at the actual consumer.
- Keep native application values native instead of duplicating them here. Technical invariants, privilege/identity checks and internal safety bounds remain in code. Add settings only with a real consumer; no global parser/merge framework is required. Recovery controls must remain usable without unrelated policy.
- Before replacing deployed derivatives, compare accepted hashes/modes or an area-owned manifest. Unexpected edits or missing provenance require reconciliation. Source edits do not authorize deployment or activation. Privileged execution uses reviewed trusted deployed code/configuration, never writable repository sources.
- An ordinary workspace administers its own host. Additional host exceptions require explicit selection and grant no fleet authority.

## Files and consumers

- [agents.json](agents.json): authoritative workspace policy. document_review.lines and size_kib are soft review signals in lines and KiB, not split limits or padding targets. spring_clean.interval_months and word_change_threshold are calendar months and added-plus-removed documentation words; task_file is a repository-relative task location.
- The read-only [maintenance checker](../automation/scripts/spring-clean/README.md) consumes this policy at invocation. Completion and initialization state stay in the selected permanent task; policy does not contain a second completion date or baseline.

No background schedule, popup, workload, cleanup or publication is configured here. Record actual deployment configuration separately only when approved work creates it.
```
