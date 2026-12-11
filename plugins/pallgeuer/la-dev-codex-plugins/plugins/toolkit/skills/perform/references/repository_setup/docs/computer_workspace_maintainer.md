# Computer workspace maintainer extension

This optional extension accompanies the [computer workspace recipe](computer_workspace_recipe.md) for users who explicitly want to maintain upstream improvements. It is separate from the generic workspace template collection. Do not ask every workspace user to enable it or infer opt-in from installed plugins or account identity.

After explicit opt-in, merge the following blocks into the named destinations, preserving existing records and instructions. They establish feedback records, not authorization to edit upstream software or publish changes. Template adoption has the same [template-specific permission](templates/computer_workspace.md) as the base workspace; preserve source provenance for operational traceability.

Use an agreed editable checkout rather than a Codex-managed marketplace checkout. Keep patch preparation, commits/pushes/PRs, merge and local adoption as separate scopes. Preserve useful pending feedback through documentation cleanup, generalize private examples before publication, and update adopted-source revisions only after a separately reviewed adoption.

## AGENTS.md maintainer extension

```markdown
## Maintainer extension enabled here

Read [upstream/README.md](upstream/README.md) before feedback/upstream work. Capture reusable insights without private data for an explicitly agreed upstream batch. Do not edit managed marketplace checkouts. Maintainer opt-in, patch preparation, commits/pushes and adopted-source revisions are separate scopes.
```

## upstream/README.md

```markdown
# Upstream proposals

Explicitly enabled maintainer extension; ordinary workspaces omit this directory and all corresponding reading-map obligations.

Read this README before feedback/upstream work. Preserve each proposal's original feedback, rationale, concrete examples, resolved/rejected choices, edge cases, source targets, migration implications, acceptance checks and status. Generalize private examples before publication. Maintain links to actual proposals here.

Distinguish proposed, locally verified, prepared upstream, PR-open, merged and adopted changes. Use an agreed editable checkout, read its instructions and preserve unrelated work. Never edit a managed marketplace checkout or infer permission to publish. Retain useful detail until resolution; adoption requires a separate reviewed merge preserving local choices.
```
