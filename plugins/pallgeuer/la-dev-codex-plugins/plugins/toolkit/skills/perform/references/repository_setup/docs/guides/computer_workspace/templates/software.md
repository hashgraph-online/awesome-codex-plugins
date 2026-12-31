# Software references

Use the [template conventions](README.md#template-conventions). Create the index and populated groups when the workspace has software to record. Choose group names by purpose and apply the same names to their directories. Add application topics only for deliberately managed software or closely related tools with shared context.

Possible group names include `system-tools`, `desktop`, `development`, `runtimes`, `coding-agents`, `documents`, `everyday`, and `access`. Choose names that fit the workspace and create only groups that have topics.

## software/README.md

If the installation target is unavailable, link to `../paths/workspace.md#pending-installation-document` in the ownership paragraph until the [installation handoff](../computer_workspace_recipe.md#4-connect-the-installation-document-early) is complete. Restore the normal link after verifying the target.

```markdown
# Software

Use this directory to find current application settings, operating limits, and software-specific maintenance guidance. Read the relevant topic before relying on or changing its settings.

## Maintain software records

- **Layout.** Group topics by purpose and use lowercase, hyphenated directories and filenames. Give each populated group a `README.md` that states what it owns and indexes every maintained topic. Use a short description in the link label or after it. Add new topics to the best-fitting group and create a group when the existing areas cannot describe its purpose clearly.
- **Format.** Use one H1 per topic and nest sentence-case headings one level at a time. Open with the selected use and relevant limits. Use sections for installation and updates, preferences, verification, and related records as the content warrants. Use relative workspace links and code spans for literal paths and settings.
- **Current state.** Distinguish selected preferences, dated observations, historical results, and pending checks. Record the observed executable or package, source, version, date, and method where relevant. Identify verification limits and recheck changeable facts before relying on them. Link to version-matched documentation for behavior that varies by release.
- **Ownership.** Keep application choices, current behavior, and application-specific recovery limits here. Link to the [installation document](../installation.md) for reproducible setup and recovery and to the [paths inventory](../paths/README.md) for locations and protection. Link to the owning records for [workspace settings](../config/README.md), [deployed integrations](../automation/README.md) and [dated decisions](../history/README.md) where applicable. When pending work has its own outcome, keep its record under [tasks](../tasks/README.md) and link to it from the relevant software topic. Keep credentials in their native stores.
- **Upkeep.** Update the group index when adding or retiring a topic and the software index when its groups change. Preserve verified choices, unique findings, and useful anchors when consolidating. Check outgoing links from each moved topic and repair incoming links in related notes, inventories, and the installation document. Follow the [local evidence rules](../local/README.md) for retained captures.

## Find a group

<<List populated group guides as linked bullets with a short phrase about each group's coverage.>>
```

## software/{{GROUP_SLUG}}/README.md

```markdown
# {{GROUP_NAME}}

<<State what this group owns. Link to neighboring groups and explain the boundary where their topics overlap.>>

## Find a topic

<<List every maintained topic as a linked bullet. Use a descriptive link label or add a short phrase about what the topic covers.>>
```

## software/{{GROUP_SLUG}}/{{APPLICATION_SLUG}}.md

Use applicable sections. Adapt section names to the application, keep anchors people already use, and keep a short note short. For Git tooling, use a published URL to the [recommended Git setup guide](../../git_setup.md) in the generated note. It covers portable selections and optional Git Cola palette settings. Keep actual preferences and deployed integrations in their owning workspace records.

```markdown
# {{APPLICATION_NAME}}

<<State the selected use, current status and any limit that affects use.>>

## Installation and updates

<<Identify the executable or package, version, source and update method when verified. Link to procedures for setup, updates, recovery, and removal where applicable.>>

## Preferences

<<Record selected settings and how changes take effect. Link to the paths inventory for recorded locations, and to owning configuration or deployment guidance for managed integrations.>>

## Verification and limits

<<Record when and how behavior was checked, what is still pending or unverified, and where the dated outcomes are recorded.>>

## Related records

<<Link to the authoritative references, installation steps or tasks needed to use or maintain this software.>>
```
