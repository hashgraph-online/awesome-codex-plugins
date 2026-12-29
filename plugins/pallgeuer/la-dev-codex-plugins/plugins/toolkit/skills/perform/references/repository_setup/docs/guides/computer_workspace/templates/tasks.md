# Active work

Use the [template conventions](README.md#template-conventions). Copy only applicable blocks to the named workspace destinations.

## tasks/README.md

Use this index for active work and permanent recurring maintenance. List only subjects with actual work. Keep volatile readiness in the owning records and report it when reviewing the queue.

Use these examples when checking the readiness guidance.

- A setup index and a deployment note both mention the same completed archive run that is ready to inspect. Report one Pending now entry with a link to the owning deployment record.
- A recurring review reaches its due date during an explicit hold. Report one Deferred entry with the condition for lifting the hold.

```markdown
# Tasks

Keep one owning record for each outstanding outcome. Group records by subject and link to them from this index. When reviewing work, check the owning records, configured recurring checks and any separate installation queue.

Choose the task subject by its primary outcome. Use `tasks/software/` for application, package and software-maintenance work, including one-time tasks and recurring updates. If software is one part of a broader system, storage or workspace outcome, track it with that outcome.

Report outstanding work in this order as applicable.

- **Pending now.** The next step is ready for review or action within its existing approval boundaries.
- **After reboot, sleep/resume or fresh login.** The check needs evidence from a particular event. Record the host, event and freshness requirements in the task.
- **Deferred.** An explicit hold governs when to revisit the work.
- **Future.** A release, scheduled run or other objective prerequisite has yet to be verified.
- **Recurring.** A permanent routine is waiting for its next checkpoint or its status is uncertain.

For each step, apply these categories in precedence order. Use Upstream for explicitly enabled maintainer work, Deferred for an explicit hold, and the transition category for a required event. A held recurring checkpoint stays Deferred when it becomes due. For remaining work, use Recurring for waiting or uncertain recurrence, Future for unmet prerequisites, and Pending now when the step is ready. Report each checkpoint once and separate steps that have different readiness.

Record the intended outcome, approved scope, verified progress and precise condition for resuming. Verify the event before accepting a transition check. For automatic startup, gather evidence before manually starting the affected program or service. Preserve reusable procedures and verified outcomes in their owning records or dated history, repair incoming links, and retire only resolved one-time work. Carry forward holds, declined scope and unfinished checks.

Use the [task note starter](https://github.com/pallgeuer/la-dev-codex-plugins/blob/{{STARTER_REF}}/docs/guides/computer_workspace/templates/tasks.md#taskssubjecttask_slugmd) when adding a task. If the task needs a new subject, use the [subject index starter](https://github.com/pallgeuer/la-dev-codex-plugins/blob/{{STARTER_REF}}/docs/guides/computer_workspace/templates/tasks.md#taskssubjectreadmemd).

## Subjects

<<List the populated subject guides and any separate setup or maintainer queue. Give each linked item a short phrase that explains what work it covers.>>

## Recurring maintenance

When reviewing outstanding work or maintenance priorities, run the configured read-only checks.

<<Add one bullet for spring cleaning. Link to the permanent task and the checker, and point to the task's reporting rules.>>
```

## Optional tasks/README.md addition: Software maintenance

Append this bullet to the list under **Recurring maintenance** when software-update tracking is configured.

```markdown
- [Software updates](software/software-updates.md) - Run the [software update status checker](../automation/scripts/software-updates/README.md), use its consolidated category and summary in the task report, and follow the task's update and approval rules.
```

## Optional tasks/README.md addition: Toolkit

When Toolkit is available and the workspace actions are generated, insert this paragraph before **Subjects**.

```markdown
Use `$toolkit:perform list-tasks` for a read-only report across the workspace's task sources. After a normal reboot/login, `$toolkit:perform reboot-checks` establishes freshness and verifies outstanding transition-dependent work within its approvals. Both use Default mode. Their [definitions](../.codex/toolkit_perform_actions/actions.json) preserve holds, deferrals and required confirmations. Invoking either action leaves the machine running and starts no unrelated maintenance.
```

## tasks/{{SUBJECT}}/README.md

Create a subject guide only for a populated subject. Fill `{{SUBJECT_TITLE}}` with the display title. Keep this guide short and update it when its task list changes.

```markdown
# {{SUBJECT_TITLE}}

<<Give the subject's scope in one short sentence.>>

<<List one linked bullet per active or permanent task. Add a short phrase that explains the task's outcome or scope. Link to a procedure or external queue when it owns related work and identify its role.>>
```

## tasks/{{SUBJECT}}/{{TASK_SLUG}}.md

Use the task starter for work with an independent outcome. Fill the three fields in its path and title with the selected subject, slug, and display title. Use lowercase, hyphenated slugs. Prefer a short verb and object for one-time work, such as `verify-scheduled-backup.md`, and a stable routine name for permanent work, such as `software-updates.md`. Include a host or target when it distinguishes the task. Record dates and readiness in the note. Preserve established paths during migration.

```markdown
# {{TASK_TITLE}}

## Outcome and scope

<<State the intended result, owner, and approved scope.>>

## Progress and next checkpoint

<<Record verified progress and its limits, the next step, any blocker or hold, and the precise condition or evidence needed to resume or close the work.>>

## References

<<Link to the owning procedure, current record, and useful evidence or history.>>
```

## tasks/workspace/spring-clean.md

Create this permanent task independently of Toolkit. After verified setup, fill `{{VERIFIED_SETUP_DATE}}` with the setup date and `{{INITIALIZATION_RECORD_PATH}}` with the workspace-relative path to the distinct dated verification record. Preserve an existing completed task and baseline during migration instead of filling new initialization fields over it. Adapt this destination and relative links to the explicitly selected task_file.

````markdown
# Recurring spring cleaning

Keep this task permanently. When reviewing tasks or maintenance priorities, run the [read-only checker](../../automation/scripts/spring-clean/README.md). Follow the calendar/word policy in [agents.json](../../config/agents.json). Due maintenance is pending unless an explicit hold applies. Maintenance that is not due stays low-priority recurring. Unknown history/availability stays explicit with the calendar checkpoint rather than assuming zero change. Planning or suggesting cleanup authorizes no implementation and resets nothing.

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

Keep the original lookup paths as historical Git provenance across later consolidation; repair human-facing links separately. Existing two-field completed-cleanup state remains valid. Missing/shallow history is unknown, not zero change or a substitute baseline. Follow the [checker guide](../../automation/scripts/spring-clean/README.md) for units, exclusions and limitations.

## Automation directory housekeeping

In every spring-clean review, inspect workspace-owned automation directories for obsolete empty directories and directories containing only disposable generated files, including ignored caches. Check ownership, active consumers, and recovery dependencies, then propose exact cleanup paths for approval. Follow the [automation upkeep guidance](../../automation/README.md#maintain-automation-records).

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

## tasks/software/software-updates.md

When recurring software maintenance is selected, create this permanent task and link it under Recurring maintenance in tasks/README.md.

```markdown
# Recurring software updates

Keep this task permanently. The [read-only checker](../../automation/scripts/software-updates/README.md) reports whether a review is due or blocked. The [local policy](../../config/software-updates.json) owns cadence choices. The [local inventory](software-updates.json) owns review state. Read the host's operating rules and applicable topic notes before preparing work.

- On each review, reconcile installation methods against the installation record, topic notes, and scoped read-only inventory. Propose changes to the record for newly observed, retired, or unclassified items. Investigate due items and any explicitly named additions. Record concrete security or compatibility triggers that warrant an earlier review.
- Use `$toolkit:perform software-updates` in a High-effort Plan-mode chat when available, or request the equivalent plan directly. Gather live facts without applying updates. For each batch, show exact targets and sources, implications, recovery and verification, and which actions the user must perform. Follow local restrictions on release upgrades, devices, hosts and cleanup.
- Execute only after the required approvals and a fresh preflight. Compare actual transactions with the approved scope and obtain approval for consequential changes. Hand off unsupported or manual operations with numbered steps. Verify results before recording changes or advancing checkpoints. Preserve incomplete verification and deferred work.
- For routine graphical app updates, verify installation independently where practical and accept ordinary next use. Request a manual post-update check only when there is a specific, material uncertainty that cannot be resolved independently. Name the uncertainty and the smallest check that resolves it.

## Common operating rules

- Check the allowed release track, trusted update sources, candidate versions and active holds before proposing work. Combine overlapping reviews for the same installation. Respect declined candidates when planning a broader update.
- Preview transactions and removals where the update tool supports it. Recheck each phase against the approval. Keep the running version and a verified fallback where applicable. When material changes appear, obtain fresh approval before continuing.
- Coordinate updates to tools with active users or sessions. Confirm the selected version in a fresh instance, and verify dependent services or integrations if affected. For remote or manual work, record who performs it and what evidence closes the handoff.
- Prefer supported firmware from verified sources when it offers a relevant security, reliability or compatibility benefit. Identify the exact device, obtain device-scoped approval and verify the result and affected settings or dependencies afterward.
- Obtain separate approval for cleanup outside the approved transaction. Identify exact targets, retained versions and recovery dependencies. Distinguish disposable caches from user settings and data. Review event-driven items when their trigger occurs.

## Reporting

- The task-list action consumes the checker's single category and summary. Include the detailed status behind that entry; retain the permanent task after every run. The review schedule is advisory and starts no timers or background jobs.

Add the workspace's actual host-specific execution and approval rules to this task. Leave the policy and inventory empty until their settings and sources are selected, and never infer host data from another workspace.
```
