# Active work

Use the [template conventions](README.md#template-conventions). Copy only applicable blocks to the named workspace destinations.

## tasks/README.md

```markdown
# Tasks

Link active work and permanent recurring maintenance. Preserve useful results in references or history before closing a one-time task. Link to the installation document if it owns the detailed setup queue.

## Recurring maintenance

When reviewing outstanding work or maintenance priorities, run the configured spring-clean read-only checker and follow the permanent task's reporting rules.

<<Link to the configured permanent spring-clean task and its checker guide.>>
```

## Optional tasks/README.md addition: Software maintenance

Add this paragraph under **Recurring maintenance** when software-update tracking is configured.

```markdown
When reviewing outstanding work or maintenance priorities, also run the [software update status checker](../automation/scripts/software-updates/README.md). Use its consolidated category and summary in the task report. Follow the update and approval rules in the [permanent task](software-updates.md).
```

## Optional tasks/README.md addition: Toolkit

When Toolkit is available and the workspace actions are generated, insert this paragraph before **Recurring maintenance**.

```markdown
Use `$toolkit:perform list-tasks` for a read-only report across the workspace's task sources. After a normal reboot/login, `$toolkit:perform reboot-checks` establishes freshness and verifies outstanding transition-dependent work within its approvals. Both use Default mode; their [definitions](../.codex/toolkit_perform_actions/actions.json) preserve holds, deferrals and required confirmations. Neither invocation requests a reboot or starts unrelated maintenance.
```

## tasks/{{TASK_SLUG}}.md

Fill each legacy `{{DETAILS}}` field separately for its labeled topic and state any unknown or pending facts. Replace `{{LINKS}}` with relevant Markdown links.

```markdown
# {{TASK_TITLE}}

- Intended outcome/status: {{DETAILS}}.
- Approved scope and verified progress: {{DETAILS}}.
- Remaining decision/blocker and precise resumption condition: {{DETAILS}}.
- Authoritative procedure, current references and useful evidence: {{LINKS}}.
```

## tasks/spring-clean.md

Create this permanent task independently of Toolkit. After verified setup, fill `{{VERIFIED_SETUP_DATE}}` with the setup date and `{{INITIALIZATION_RECORD_PATH}}` with the workspace-relative path to the distinct dated verification record. Preserve an existing completed task and baseline during migration instead of filling new initialization fields over it. Adapt this destination and relative links to the explicitly selected task_file.

````markdown
# Recurring spring cleaning

Keep this task permanently. When reviewing tasks or maintenance priorities, run the [read-only checker](../automation/scripts/spring-clean/README.md). Follow the calendar/word policy in [agents.json](../config/agents.json). Due maintenance is pending; not-due maintenance stays low-priority recurring. Unknown history/availability stays explicit with the calendar checkpoint rather than assuming zero change. Planning or suggesting cleanup authorizes no implementation and resets nothing.

## Tracking state

```json
{
  "tracking_started": "{{VERIFIED_SETUP_DATE}}",
  "tracking_record": "{{INITIALIZATION_RECORD_PATH}}",
  "last_completed": null,
  "completion_record": null
}
```

Verified setup starts tracking without claiming completed cleanup. The original commit adding that distinct record supplies the word baseline; before it is committed, volume is pending and the calendar remains usable. After actual verified cleanup, set last_completed and completion_record to its date and distinct outcome record, retaining the initialization fields and this task. The first commit adding that outcome becomes the new baseline through the normal approved workflow; no extra bookkeeping commit or self-referencing hash is needed.

Keep the original lookup paths as historical Git provenance across later consolidation; repair human-facing links separately. Existing two-field completed-cleanup state remains valid. Missing/shallow history is unknown, not zero change or a substitute baseline. Follow the [checker guide](../automation/scripts/spring-clean/README.md) for units, exclusions and limitations.

## Automation directory housekeeping

In every spring-clean review, inspect workspace-owned automation directories for obsolete empty directories and directories containing only disposable generated files, including ignored caches. Check ownership, active consumers, and recovery dependencies, then propose exact cleanup paths for approval. Follow the [automation upkeep guidance](../automation/README.md#maintain-automation-records).

## Git branch and worktree housekeeping

Include this workspace's local branches and registered worktrees in every spring-clean review, whether using Toolkit or requesting a plan directly.

- When an explicitly enabled maintainer configuration identifies an agreed editable upstream checkout, ask whether to include that repository for this run before dependent review. Read its destination instructions after scope is accepted. Ordinary workspaces acquire no maintainer duties; do not infer additional repositories, search unrelated checkouts or edit managed marketplace copies.
- Ask separately for each selected repository whether merged remote branches should be included. Previous one-off approvals do not establish persistent consent. Unanswered scope questions leave dependent work pending while independent local review may continue.
- Keep planning read-only: inventory branch tips, retained/default branches, worktrees, pull requests and documented work/recovery dependencies using local and remote observations. Stale, unavailable or shallow merge evidence remains uncertainty. Do not fetch, prune or update/delete refs during planning.
- Run `git worktree list --porcelain` in each selected repository. For each retirement candidate, record its exact path, branch or detached commit, owner or task if known, and any staged, unstaged, untracked or ignored material, active use, unique commits or remaining dependency. Give retained worktrees a review checkpoint. For approved removals use `git worktree remove`; review a dirty or locked worktree separately and obtain explicit approval for any forced removal. A branch deletion approval covers only the ref.
- Identify fully merged local candidates through ancestry against the retained published branch. Describe squash/rebase equivalence separately rather than assuming it proves ancestry. A merged tip alone does not make an active or protected branch disposable.
- Assess potentially unused local branches individually, showing unique commits, useful material retained elsewhere, remaining dependencies and the reason for recommending retirement. Age or a closed pull request alone is insufficient. Retain uncertain or needed branches; discarding unmerged local work requires explicit branch-specific approval identifying what is intentionally discarded or already retained elsewhere. Remote cleanup candidates require the same proven ancestry into the retained published branch.
- Preserve current/default/protected branches, active worktrees, indexes, staged/uncommitted changes, unrelated unpublished work and tags. Check all worktrees and relevant PR/job/recovery dependencies. A detached worktree is still active work; branch housekeeping does not authorize removing it or its files.
- Present exact repository/ref/tip recommendations with merge evidence, dependency status, retained/uncertain candidates, approvals and verification. For separately approved implementation, refresh/revalidate candidates immediately before operations. Use ordinary local deletion for merged refs; never silently fall back to forced deletion. Any explicitly approved discard of unmerged local work must identify that operation separately. Guard remote deletion against changed tips and stop on mismatches rather than overriding new work.
- Record actual deletions, original tips, retained provenance and preservation checks in dated history. Updating this guidance or planning branch cleanup does not advance spring-clean completion. No deletion, fetch/prune, commit, push or other mutation is authorized by the review itself.

When due, request a spring-clean plan in Plan mode. With Toolkit available, use `$toolkit:perform spring-clean`; otherwise make the equivalent Plan-mode request directly. Only verified implementation advances completion. No schedule, popup, deletion, job or publication is authorized by this task.
````

## tasks/software-updates.md

When recurring software maintenance is selected, create this permanent task and link it under Recurring maintenance in tasks/README.md.

```markdown
# Recurring software updates

Keep this task permanently. The [read-only checker](../automation/scripts/software-updates/README.md) reports whether a review is due or blocked. The [local policy](../config/software-updates.json) owns cadence choices. The [local inventory](software-updates.json) owns review state. Read the host's operating rules and applicable topic notes before preparing work.

- On each review, reconcile installation methods against the installation record, topic notes, and scoped read-only inventory. Propose changes to the record for newly observed, retired, or unclassified items. Investigate due items and any explicitly named additions. Record concrete security or compatibility triggers that warrant an earlier review.
- Use `$toolkit:perform software-updates` in a High-effort Plan-mode chat when available, or request the equivalent plan directly. Gather live facts without applying updates. For each batch, show exact targets and sources, implications, recovery and verification, and which actions the user must perform. Follow local restrictions on release upgrades, devices, hosts and cleanup.
- Execute only after the required approvals and a fresh preflight. Compare actual transactions with the approved scope and obtain approval for consequential changes. Hand off unsupported or manual operations with numbered steps. Verify results before recording changes or advancing checkpoints. Preserve incomplete verification and deferred work.
- For routine graphical app updates, verify installation independently where practical and accept ordinary next use. Request a manual post-update check only when there is a specific, material uncertainty that cannot be resolved independently. Name the uncertainty and the smallest check that resolves it.
- The task-list action consumes the checker's single category and summary. Include the detailed status behind that entry; retain the permanent task after every run. The review schedule is advisory and starts no timers or background jobs.

Add the workspace's actual host-specific execution and approval rules to this task. Leave the policy and inventory empty until their settings and sources are selected, and never infer host data from another workspace.
```
