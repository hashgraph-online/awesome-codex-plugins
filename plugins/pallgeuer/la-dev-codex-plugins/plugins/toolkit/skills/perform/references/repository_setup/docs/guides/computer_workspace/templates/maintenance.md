# Toolkit computer-workspace actions

Copy only applicable blocks to the named workspace destinations. Replace placeholders with confirmed facts or explicit unknown/pending state. These are templates, not authorization to execute commands.

For the discovery file and optional project overrides, use the [project Codex configuration template](codex.md#codexconfigtoml).

## Use the workspace actions

The computer-workspace recipe generates the following definitions in that workspace's `.codex/toolkit_perform_actions/actions.json` when Toolkit is available. These are local administration workflows, not general bundled actions inherited by every repository.

| Action             | Mode                         | Purpose and boundary                                                                                                                                                                                                                           |
|--------------------|------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `list-tasks`       | Default, read-only           | Report unfinished work across current tasks, installation records, topic follow-ups and explicitly enabled upstream scope. Discover any maintenance policy/checker without assuming one exists; report uncertainty and execute no maintenance. |
| `reboot-checks`    | Default, interactive         | Establish reboot/login freshness, preserve startup evidence, perform authorized outstanding verification and record actual results. Keep holds and separate system-change approvals; the action does not request a reboot.                     |
| `spring-clean`     | Plan, read-only, interactive | Plan substantive review of administration records, automation, artifacts, documentation and Git branches under workspace approval boundaries; no cleanup is executed.                                                                          |
| `software-updates` | Plan, read-only, interactive | Read the workspace's software task, inventory and cadence and propose update batches for approval.                                                                                                                                             |
| `wrap-up`          | Default, interactive         | Audit completion before scoped documentation, disposable-artifact cleanup and attributable commit/push. Substantive gaps stop closeout before mutation.                                                                                        |

The software review appears as one consolidated entry in `list-tasks`.

Invoke these workflows in the existing conversation when they depend on its decisions and approvals, for example `$toolkit:perform wrap-up`. A new standalone session does not automatically recover another chat's context. In-chat execution uses the client's actual model and reasoning settings. Select those settings before invocation. All five definitions inherit the model and have empty notes. Spring-clean has xhigh/xhigh reasoning metadata and the other four have high/high metadata. Listing, inspection and rendering leave execution pending.

Spring-clean includes local Git branch review under its [permanent task guidance](tasks.md#tasksworkspacespring-cleanmd). Ask each run before including a configured editable upstream checkout and separately before reviewing merged remote branches in each selected repository. Unused local work requires individual assessment; discarding unmerged commits needs explicit branch-specific approval. Review does not authorize ref changes or make ordinary workspaces maintainers.

Where applicable instructions permit it, invoking `wrap-up` authorizes the scoped closeout described by its prompt: show exact disposable paths/reasons and intended Git contents/destination before acting. Ask for pre-existing/shared/ambiguous material, unclear attribution, unrelated outgoing commits or uncertain destinations. Stricter workspace/destination confirmation requirements still apply; the action grants no system changes, broad cleanup, force-push or automatic merge/rebase.

Use `$toolkit:perform check-work-complete` for a read-only audit of all uncommitted changes in the current repository. Use `$toolkit:perform finalize-work` for general task closeout. Use `$toolkit:perform wrap-up` when the computer workspace owns the administration task, including when that task involved changes to another repository. The workspace's administration records and evidence rules govern that closeout. Each action keeps the scope of its displayed prompt. [General Perform guide](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_perform.md)

Choose one closeout action per task. The computer workspace records the overall disposition when it owns the task, with links to each affected repository's verification and publication evidence. When publication is in scope, associate each approval with the exact staged tree, outgoing commits, target branch and repository. Agree on the order when more than one repository is involved. If a target moves, a push fails, or only part of the scope is published, record the actual remote state and confirm the revised scope before continuing.

To check setup, validate the generated JSON, list the effective catalog from the target workspace, and confirm the five workspace-local selectors resolve to the intended definitions. Inspect their modes and render their prompts. Check for layered overrides if a selector is missing or resolves differently. [Catalog discovery and precedence](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_perform.md#discover-and-customize-actions)

Existing workspaces adopt through a reviewed merge, preserving custom definitions and effective precedence. Consolidate the old maintenance file only after checking existing `actions.json` and other JSON sources for conflicts or ordering effects. A small collection conventionally uses one `actions.json`; multiple files and deliberate ordering remain supported. Do not remove deliberate local overrides merely because a bundled definition becomes available.

## .codex/toolkit_perform_actions/actions.json

```json
{
  "version": 1,
  "actions": {
    "list-tasks": {
      "agnostic": {
        "gloss": "List outstanding tasks by readiness, deferral, recurrence and upstream scope",
        "model": "default",
        "reasoning_effort": "high",
        "goal_mode": false,
        "plan_mode": false,
        "plan_reasoning_effort": "high",
        "no_edits": true,
        "prompt_vars": {},
        "prompt": "List outstanding work across this administration workspace as a read-only report. Follow workspace and destination instructions; review current working-tree tasks, the linked installation queue, topic follow-ups, any explicitly enabled upstream backlog and available conversation decisions through indexes and targeted searches. Reconcile authoritative current records with later decisions and selective history. Include only unfinished work: omit completed, declined, dropped, waived and superseded items, and do not turn historical procedures, optional suggestions or accepted limitations into tasks without a recorded reopening trigger. Use focused safe checks to resolve uncertainty; disclose inaccessible sources or missing context rather than inventing status or authorization. Discover any configured recurring-maintenance policy and read-only checker through workspace guidance, and follow them where available; do not assume paths, thresholds or helper availability. Classify due maintenance as pending, not-due maintenance as low-priority recurring, and unknown status/baselines as uncertain with the next calendar checkpoint; never reset maintenance checkpoints or remove permanent tasks. Where software update tracking is configured, use its checker's single task_list category and summary. Emit at most one consolidated Software updates entry across the entire report, with the local task link and any material uncertainty. The report convention for other tasks stays independent.\n\nUse these headings in order: Pending now; After reboot, sleep/resume or fresh login; Deferred; Future; Recurring. Append Upstream only if upstream/maintainer work is explicitly enabled for this workspace; otherwise omit that heading entirely. Give each heading a numbered list restarting at 1, or None. when empty. Assign each remaining step once, applying this precedence: enabled upstream scope, explicit deferral, required transition, not-due or unknown recurrence under Recurring, unmet prerequisites or future triggers under Future, otherwise pending now. Consolidate duplicate references and split steps whose readiness differs. Give each item an authoritative source link, concise next action and any blocker, required decision, transition or timing/trigger; order by practical dependency or supported priority. Distinguish approved execution from investigation or proposals. Report material uncertainty without routine questions. This report authorizes no edits, cleanup, Git operations, job execution or system/session changes; preserve existing safety and approval boundaries.",
        "requires_interactive": false,
        "custom_codex_args": [],
        "notes": ""
      }
    },
    "reboot-checks": {
      "agnostic": {
        "gloss": "Perform outstanding reboot and fresh-login checks and record verified completion",
        "model": "default",
        "reasoning_effort": "high",
        "goal_mode": false,
        "plan_mode": false,
        "plan_reasoning_effort": "high",
        "no_edits": false,
        "prompt_vars": {},
        "prompt": "First check this host's last reboot time/uptime and relevant login/session timing. If unexpectedly old for the pending post-reboot checks, or freshness cannot be established, report what you found and ask whether to proceed; otherwise continue without routine confirmation. Do not assume the user has left the session untouched: clarify intervening activity only where a check depends on it. Find and perform all unfinished checks and authorized actions explicitly awaiting a reboot or fresh login, then tick off and record actual passes. Follow workspace/destination instructions; discover candidates from current working-tree tasks, the linked installation queue, topic follow-ups and available decisions using indexes, targeted searches and selective history. Reconcile later closures and waivers, consolidate duplicates and keep only unfinished portions. Skip completed, declined, dropped and superseded work, historical checklists and unrelated maintenance; preserve deferrals, holds and separate resume decisions. This computer's reboot does not satisfy sleep/resume tests or another machine's transition. If nothing remains, say so without inventing checks.\n\nPreserve remaining startup evidence and compare relevant recorded baselines using bounded safe checks against actual acceptance criteria, prioritizing transient evidence. Pause freshness-dependent checks while required answers are pending; continue independent verification where possible. Do not manually start, unlock, connect or reconfigure components under automatic-startup acceptance. Distinguish saved settings, effective/automatic behavior and user observations; ask for required visual/manual results, credentials or consequential decisions that evidence cannot establish. Continue independent checks while dependent work awaits explicit input; follow any applicable check-in guidance for longer waits. Execute follow-up actions only within surviving authorization and prerequisites, and obtain applicable system-change approvals before changes or repairs. Invocation authorizes scoped verification/documentation updates: record actual checks, passes and limits in authoritative tasks/topics, dated history and relevant indexes/installation instructions; preserve reusable procedures and unrelated unfinished work. Retire resolved one-time tasks only after preserving conclusions and repairing links. Leave failed, partial or blocked checks pending with next steps; passing a reboot prerequisite does not complete the entire task. Preserve existing credential, storage, evidence-cleanup and Git approval boundaries. Finish with concise source-linked results, recorded completions, blockers/next steps and coverage uncertainty.",
        "requires_interactive": true,
        "custom_codex_args": [],
        "notes": ""
      }
    },
    "spring-clean": {
      "agnostic": {
        "gloss": "Plan spring cleaning of administration records, automation and task artifacts",
        "model": "default",
        "reasoning_effort": "xhigh",
        "goal_mode": false,
        "plan_mode": true,
        "plan_reasoning_effort": "xhigh",
        "no_edits": true,
        "prompt_vars": {},
        "prompt": "Develop an implementation-ready plan to substantively prune and consolidate this administration workspace; do not implement it. Follow workspace/destination instructions and review current documentation, untracked notes, tasks, configuration/deployment records and repository-owned automation. Remove or consolidate outdated claims, superseded procedures, duplication, stale tasks and low-value process detail based on usefulness, not age or style. For completed, declined or dropped work, retire obsolete detail/procedures after preserving useful decisions and rationale, verified results, troubleshooting lessons, recovery context and reusable installation instructions in their authoritative homes. Leave concise remaining acceptance checkpoints for partially completed work; preserve unresolved prerequisites, explicit deferrals and permanent recurring tasks without reviving closed work or merely moving clutter into archives.\n\nCheck documentation health: broken links/anchors, missing navigation, stale indexes, genuine orphans, size and navigation density, using applicable workspace thresholds as review signals. Preserve text adopted verbatim from upstream templates and deliberate local edits to template-derived text. If a difference is unexplained or an upstream update looks worthwhile, flag it for separate approval and preserve the existing text in the cleanup plan. Preserve the installation recipe's actionable structure. Review obsolete scripts, experiments, compatibility branches and fixtures against actual consumers and test/recovery dependencies; missing links alone do not prove disuse. Follow the configured spring-clean task's guidance on obsolete automation directories and ignored leftovers when available. Compare source, helper guidance, deployment mappings and safe read-only observations of installed copies/symlinks for drift, including uncommitted changes. Keep code retirement/refactoring and live deployment separate from documentation cleanup with their own approvals and validation. Inventory every local evidence bundle through its README/metadata and inspect payloads selectively; also review documented task leftovers elsewhere. Give exact keep/remove paths, purpose, durable conclusions, remaining dependencies and review checkpoints; retain uncertain material rather than justify it with vague baseline labels. Avoid broad home-directory sweeps or implicit changes to applications, caches, credentials and active data. Resolve destination ownership and incoming links before retirement, including ignored manifests and linked external documents; defer removal when a required destination cannot be reviewed or repaired. Give any explicitly enabled maintainer backlog only a light status/duplication review, preserving unpublished feedback, rationale, edge cases and acceptance criteria for its agreed batch; do not edit managed checkouts or treat proposals as delivered.\n\nReview merged or unused local Git branches and registered worktrees in this workspace and plan which to delete or retain. Ask whether to include any explicitly configured editable upstream checkout, and whether to review merged remote branches in each selected repository. In each selected repository run `git worktree list --porcelain`, check worktree candidates for active use, staged and unstaged changes, untracked and ignored files, unique commits and remaining dependencies, and report exact path and branch or detached commit dispositions. Give retained worktrees a review checkpoint and keep worktree removal and branch deletion decisions separate. Assess unused local branches individually, checking unique commits, worktree/PR dependencies and retained provenance; age or a closed PR alone does not establish disuse. Follow the recurring task's branch-cleanup guidance and propose exact repository/ref/tip dispositions with required approvals. Preserve current/default/protected branches, active worktrees, staged/uncommitted changes and unpublished work; perform no ref updates or deletions during planning.\n\nVerify questionable claims proportionately and distinguish observed state, intended settings, history and uncertainty. Ask only consequential questions evidence cannot resolve. Produce a prioritized plan of coherent changes: exact files/sections and operations, reasons, preserved information/destinations, link/index/path repairs, artifact dispositions, approvals and meaningful checks; use brief examples where helpful. Preserve existing safety, credential, storage, cleanup and publication boundaries; no execution, deletion, staging, commit or push is authorized. Where recurring maintenance is configured, discover and follow its task/helper guidance: retain permanent tasks and plan completion metadata/records only after verified implementation. Preserve the documented baseline provenance across moves and disclose pending/unavailable baselines rather than substituting an older baseline or zero change. Planning or deferral never resets completion.",
        "requires_interactive": true,
        "custom_codex_args": [],
        "notes": ""
      }
    },
    "wrap-up": {
      "agnostic": {
        "gloss": "Audit chat completion, update records, clean up, commit and push",
        "model": "default",
        "reasoning_effort": "high",
        "goal_mode": false,
        "plan_mode": false,
        "plan_reasoning_effort": "high",
        "no_edits": false,
        "prompt_vars": {},
        "prompt": "Audit the available conversation's requirements, decisions, approvals and follow-up commitments against actual results, repository changes and proportionate live checks. Follow workspace/destination instructions and disclose missing context that prevents a reliable judgment. If substantive work or validation remains, list the gaps, reasons and next actions/decisions, distinguishing required work, optional recommendations and intentional deferrals; stop before edits, cleanup or Git closeout and wait for direction. Routine documentation/cleanup and optional out-of-scope improvements do not alone block closeout; respect explicit deferrals.\n\nOnce substantive work is complete, update affected authoritative references, dated history, tasks, indexes and path records with verified results and preserved decisions. Discover the workspace's authoritative installation record, if any, and follow its destination instructions, retaining an actionable recipe and reconciling completed/remaining steps; external edits are separate from Git-tracked content. Review this conversation's artifacts under the cleanup guidance. In each repository used for the task, run `git worktree list --porcelain`. Check task-related worktrees for staged and unstaged changes, untracked and ignored files, active use, and commits or artifacts still needed. Remove verified disposable worktrees with `git worktree remove` within the cleanup authority in this prompt. Record the path, branch or base commit, reason and next review checkpoint for retained task worktrees. Forced worktree removal and branch deletion each require explicit approval. Invocation authorizes deletion only of verified task-created disposables with no remaining recovery/reference/work dependency: show exact paths/reasons, recheck for intervening changes and stay within the approved targets. Ask before deleting pre-existing, shared, ambiguous or otherwise unapproved material. Preserve useful conclusions, retain evidence only for a concrete need/checkpoint, repair manifests/links and avoid replacement archives. System changes, protected-disk operations and broader cleanup retain their existing approval boundaries.\n\nRun the smallest meaningful final checks, inspect the intended diff and affected documentation consistency/links, resolve closeout failures within scope, and pause for decisions outside it. Invocation authorizes the final commit/push of attributable conversation changes: show contents and destination, preserve unrelated working-tree/staged changes, and stage only owned files/hunks; ask when ownership is unclear. Verify branch, existing upstream and outgoing commits, asking before publishing unrelated commits or choosing a missing/ambiguous destination. Make a descriptive commit when needed and push to the verified upstream; no empty commits, remote creation, force-push, history rewriting or automatic merge/rebase. Verify publication and final status, then report checks, records updated, cleanup/retention, commit, push destination/result and remaining limitations without claiming unverified work.",
        "requires_interactive": true,
        "custom_codex_args": [],
        "notes": ""
      }
    },
    "software-updates": {
      "agnostic": {
        "gloss": "Plan recurring software and firmware maintenance using the local inventory",
        "model": "default",
        "reasoning_effort": "high",
        "goal_mode": false,
        "plan_mode": true,
        "plan_reasoning_effort": "high",
        "no_edits": true,
        "prompt_vars": {},
        "prompt": "Plan a software and firmware maintenance review for this workspace. Find the permanent software-updates task through the workspace guidance or task index. Read the local operating rules, task, cadence policy, inventory, and relevant topic notes. Use its read-only status helper when available. If tracking has not been configured, surface the missing local decisions and plan only from verified facts. Apply machine-specific rules only from the selected workspace and established user decisions.\n\nReconcile the recorded installation types with the installation recipe and scoped live inventory. Propose inventory corrections for new, changed, retired, or unclassified entries. Investigate due items and any explicitly named additions, and bring forward documented urgent triggers. Verify official sources, update eligibility, compatibility and known caveats. Distinguish stale evidence from a verified no-update outcome. Never advance dates or record completion in this action.\n\nAsk about consequential choices and prepare coherent batches with exact targets, proposed versions, source, expected changes, restart or downtime, recovery, cleanup and verification. Identify manual steps with concise numbered instructions and apply every host-specific limit on release upgrades, execution and cleanup. For routine graphical apps, use independent package or version checks where practical and accept ordinary next use. Ask the user for post-update verification only when a specific, material uncertainty remains and cannot be resolved independently. State the reason and the smallest useful check. Prepare a Default-mode handoff that requires explicit authorization for each actual batch and fresh checks when state changes. Perform no updates, deployments, cleanup, restarts or record edits in this Plan action.",
        "requires_interactive": true,
        "custom_codex_args": [],
        "notes": ""
      }
    }
  }
}
```
