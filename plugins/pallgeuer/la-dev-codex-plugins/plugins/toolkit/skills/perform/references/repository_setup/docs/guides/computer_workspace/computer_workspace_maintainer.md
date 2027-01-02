# Computer workspace maintainer extension

Use this extension with the [computer workspace recipe](computer_workspace_recipe.md) when the user explicitly opts in to tracking and maintaining upstream improvements. Bring it up during setup only when the user asks about maintainer workflows or the workspace has an established opt-in. Account identity, repository permissions and installed plugins are independent of opt-in. Ordinary workspaces omit the maintainer directory, navigation and reading obligations.

After opt-in, use the [template conventions](templates/README.md#template-conventions). For a fresh workspace, copy the instruction section and fill in the index. In an existing maintainer workspace, merge the shared guidance into the existing sections and preserve local rules, active proposals, evidence links and unresolved checkpoints. Preserve existing link targets where practical and repair incoming links when headings or paths change. Add the [maintainer navigation row](templates/navigation.md#optional-readmemd-row-maintainer-extension) once the index exists. Use the same [template-specific permission](templates/README.md) as the base workspace and record the source revision when adopting the guidance.

For `la-dev-codex-plugins`, use the agreed editable `develop` checkout for patches. Codex-managed marketplace checkouts serve installed plugins. Follow the [upstream branch policy](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/AGENTS.md#branches-and-publication) for direct changes on `develop`, topic PRs and releases to `main`. A verified commit published on `develop` is eligible for separately approved adoption. Pin that exact revision for guidance still awaiting promotion to `main`.

## AGENTS.md maintainer extension

```markdown
## Maintainer extension enabled here

- Read [upstream/README.md](upstream/README.md) before preparing upstream (pallgeuer/la-dev-codex-plugins on GitHub) feedback or changes. Use the agreed editable checkout for patches.
- Preserve the disposition in history and repair incoming links before retiring a proposal.
- Maintainer opt-in, patch preparation, publication and adoption of a new source revision require separate scopes.
```

## upstream/README.md

```markdown
# Upstream

This directory holds active proposals for the enabled maintainer extension. Record completed outcomes in [history](../history/README.md).

## Maintain proposals

- **Capture.** Give each proposal one lowercase, hyphenated filename and one outcome. Record a sanitized summary of the original feedback, rationale, representative examples, agreed and rejected choices, affected sources, migration impact and acceptance checks. Keep sensitive source material in its owning private record and link to it only where readers have the appropriate access. Make the proposal understandable without chat history. Give each active index link a short phrase describing the change or next checkpoint.
- **Track delivery.** Date verified milestones and link to their evidence. Distinguish a proposal, local verification, a prepared patch, an open PR, integration, release and local adoption as applicable. Record the next prerequisite or approval. Local adoption records the revision put into use. Local acceptance records the checks that show it meets the workspace's requirements. Keep required release or downstream acceptance visible after an upstream merge.
- **Work upstream.** Read the target repository's instructions, use the agreed editable checkout and follow its branch and release policy. Preserve unrelated work. Review the disclosure scope and generalize private examples before sharing.
- **Approve and verify.** Agree on patch preparation before editing. Obtain each required publication approval for the commit and destination branch, PR creation and merge. Agree on adoption separately. Verify and record the exact revision on the approved upstream ref before adopting it. Preserve host decisions when merging the guidance locally.
- **Maintain links.** Coalesce related proposals. When combining, renaming or restructuring a proposal, update the active index and affected incoming links, including heading links.
- **Retire.** After verified delivery and required acceptance, or an explicit closure decision, record the dated disposition in history. Link the acceptance evidence or record the closure reason, and carry any remaining work forward to its owning record. Repair incoming links and check their destinations before removing the proposal and its index entry. Where readers need the original proposal, link to it at an immutable revision. Evidence or backup deletion follows its own approval and retention rules.

## Active proposals

<<List active proposals as bullets. Give each link a short phrase describing the change or next checkpoint. If the list is empty, write "No active proposals.">>
```

## upstream/{{PROPOSAL_SLUG}}.md

Use the starter for a new proposal or when restructuring one. Preserve existing status and acceptance links when revising a note.

```markdown
# {{PROPOSAL_TITLE}}

<<Summarize the current status, the date and evidence for the latest verified milestone, and the next prerequisite or approval. Link to the relevant issue, PR, commit or delivery record as it becomes available.>>

## Request and rationale

<<Summarize the original feedback and why it matters. Use sanitized examples and representative edge cases. Link to the originating discussion or local decision where readers have the appropriate access.>>

## Decisions and impact

<<Describe the proposed or agreed behavior, alternatives considered and why they were rejected, the affected sources, and the expected migration or compatibility impact. Identify unresolved choices.>>

## Verification and acceptance

<<Record checks already performed with their scope and results. Name the remaining checks or release prerequisites and the evidence needed to accept delivery or local adoption. Link to the owning records.>>
```
