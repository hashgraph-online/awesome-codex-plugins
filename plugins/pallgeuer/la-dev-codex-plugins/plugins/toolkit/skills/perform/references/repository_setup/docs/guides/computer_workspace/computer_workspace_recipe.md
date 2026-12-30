# Computer workspace recipe

## For humans: How to use this recipe

Use this recipe to establish `~/Agents` as a private Git repository and knowledgebase for administering one computer. It sets up the workspace, its records and its operating conventions. The [computer workspace overview](computer_workspace_overview.md) introduces day-to-day use after setup.

For quick to-dos, draft prompts, and chats to resume, consider a root `TODO.txt`. See the [personal scratchpad guidance](computer_workspace_overview.md#keep-a-personal-scratchpad).

With Toolkit installed and enabled, start a Codex Plan-mode chat with high or xhigh reasoning in the intended workspace, provide any existing documentation, and run:

```text
$toolkit:perform setup-computer-workspace
```

The action follows this recipe to plan fresh setup or a reviewed migration of an existing administration workspace, preserving useful content and decisions. It asks for missing choices and confirms suitability before applying the workflow to an unrelated repository. After explicitly settling consequential choices, switch to Default mode and request implementation in the same chat. This Plan-mode action cannot be launched by the standalone codex-perform command.

Without Toolkit, give Codex this recipe and any existing documentation directly in Plan mode with high or xhigh reasoning, and ask it to inspect the relevant state and plan the workspace setup or migration. Use the same handoff to Default mode for implementation. The base workspace is ordinary Markdown and Git. For software-development repositories, use the separate [new repository recipe](../repository_setup/new_repo_recipe.md).

## For Codex: Detailed instructions

Follow this recipe and its applicable [workspace templates](templates/README.md) to create or migrate the administration workspace. Preserve existing files, stronger instructions and confirmed choices. Record justified deviations rather than treating templates as inspiration or replacing established records wholesale.

### Assumptions, scope and editing rules

- First-class supported hosts are Ubuntu 18.04+ and macOS 14+, following the repository's [operating-system support policy](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/README.md#operating-system-support). Do not extend that guarantee to other Linux distributions, native Windows or WSL.
- `~/Agents` is the proposed home-relative location, not a hardcoded account path. Resolve the actual user's home and confirm the workspace location. Each computer has its own independent private repository and locally verified records.
- Markdown and Git are the base requirements. No notes application, Python environment, Python distribution, build system, CI or release machinery is necessarily required (even though for future computer administration tasks it would be very useful to have Python available, e.g. via system or `uv`). Codex is the agent following the recipe; check its availability and authentication rather than replacing a working installation.
- Optional Python tooling in these generic instructions must work with Python 3.6+ and its standard library unless separately agreed requirements justify an additional environment. On a specific machine the used Python tooling must work on the Python version available. Verify the actual interpreter; do not assume macOS provides a usable system `python3`, replace system Python or install into it implicitly.
- Setup includes workspace records, navigation, operating rules, installation-document integration, approved prerequisites, optional private Git publication and approved Codex integrations. A directory, template, historical command or pending task is not authorization to administer the machine.
- Actual application configuration, storage/network changes, helper implementation/deployment and schedule activation belong to separately requested work. Do not execute the machine installation queue, restore unrelated applications/data or invent jobs to populate the workspace.
- Maintain this recipe as agent-facing workspace orchestration. Keep the human introduction brief, general operating conventions in the templates, and detailed tool procedures in their maintained guides. Future edits must preserve this scope: add rules about ownership, placement, verification, approvals and lifecycle, not incidental task examples or preferences from an originating machine. State applicability and cover both supported OS families whenever advice differs by platform.

### 1. Inspect relevant state and agree on the result

Read applicable instructions and supplied documentation. Inspect the live hostname, account, home, OS/architecture, intended directory, relevant files and links, enclosing/nested Git roots, Git identity/branch/status/remotes, and required tools. Inspect other system facts only when needed to establish accurate workspace records. Do not perform an exhaustive inventory or treat another computer's settings as defaults.

Distinguish observed, intended, historical and unknown information. Date changeable observations and record their sources. Historical commands are evidence, not instructions to execute; investigate conflicting records before reconciliation. Reconfirm imported preferences and protected-storage boundaries rather than inferring them.

Ask about unresolved consequential choices: workspace location, local Git identity/branch, installation-document ownership/location, important operational constraints, synchronization/backup, and whether a private remote is wanted. Resolve discoverable facts first. Reuse earlier explicit answers and approvals. Unanswered, skipped, dismissed, timed-out, recommended or preselected responses are not consent; stop dependent work while awaiting required input.

Group related setup changes by outcome and verification. Before each group, show the proposed changes, affected targets, and verification steps. Obtain explicit approval unless that scope is already approved. Tool permission and authentication are separate from the user's approval to act. Keep credentials and private keys in their existing stores and avoid printing secrets. Record confirmed storage holds and links to their owning notes in the host overview.

### 2. Establish only the selected prerequisites

Verify actual executable paths, versions and authentication before dependent commands. Preserve working tools and unrelated settings. Use [Codex installation](../../plugins/installation.md) and [recommended Codex setup](../recommended_setup.md) for applicable guidance, not as instructions to install every optional feature.

Offer [recommended Git setup](../git_setup.md) as optional user-level configuration: core defaults, Delta and a safe native word-diff alias, editor selection and individually selected terminal/desktop tools. Inspect existing choices and obtain approval before installation or global changes. These recommendations also work without an administration workspace; declining them does not block this recipe. Record actual selections and verification in the owning software topic and installation instructions rather than copying the generic guide into workspace policy.

When a required tool is missing, explain the exact installation scope and obtain approval. Use maintained platform-appropriate sources: [Git on Ubuntu/Linux](https://git-scm.com/install/linux), [Git on macOS](https://git-scm.com/install/mac), and [Python on macOS](https://docs.python.org/3/using/mac.html) when a selected tool needs it. Reuse an existing appropriate package manager or agree on another installation method; do not impose one. Do not assume GNU utility options, a particular interactive shell or Linux installation paths on macOS. Verify any PATH change in the environment that actually launches Codex.

If authentication or administrator work requires the user's action, prepare the reviewed steps, preserve a precise handoff and verify the result after they respond. Never ask for passwords/tokens in chat. Missing optional tools do not block the base workspace; record a declined or blocked integration accurately.

### 3. Establish the repository and reading map

After approval, initialize an independent Git root with the agreed identity/branch, or preserve the existing arrangement after resolving repository conflicts. Use the template collection to establish this ownership map:

| Location        | Authoritative purpose                                                              |
|-----------------|------------------------------------------------------------------------------------|
| AGENTS.md       | Always-applicable operating rules and task-specific reading directions             |
| README.md       | Codex navigation, including the installation-document entry point                  |
| overview.md     | Concise introduction for people using the workspace                                |
| paths/          | Important locations, managers, availability, sync/backup and lifecycle             |
| installation.md | Chosen machine installation recipe, as a regular file or external absolute symlink |
| system/         | Host overview, workspace provenance and relevant system references                 |
| software/       | Current application preferences/configuration, when actually managed               |
| automation/     | Grouped owned sources, source/deployment conventions and actual helper records     |
| config/         | Authoritative selected workspace policy and helper configuration contracts         |
| history/        | Dated notes and long-running topic records organized by subject                    |
| tasks/          | Active work and precise resumption conditions                                      |
| local/          | Versioned conventions README; all other contents ignored task evidence             |

Create only applicable records with real content. Replace placeholders with confirmed facts or explicit unknown/pending state; do not fabricate inventories, tasks, histories or deployments. Create navigation indexes for the records that exist and the conventions they own. Include a short description or purpose column so each link helps readers choose a destination. Use the [paths inventory template](templates/paths.md) to create the index and applicable topic files. When migrating a flat inventory, account for every existing row and repair links to the old file. Do not create empty helper-source directories or a project environment merely to match a layout.

Use the [instructions template](templates/instructions.md) for the guidance Codex loads from `AGENTS.md`. Use the [navigation template](templates/navigation.md) for the root map. Use the [system templates](templates/system.md) for the concise host overview, system index and workspace record. Keep the shared rules in the system index and the file-specific guidance in the records it applies to. Group applicable system topics by purpose and place maintained bundles with their owning group. Keep the overview and provenance paths stable. Verify incoming links, structured references and reproduction commands when moving records or bundles.

Use the [software templates](templates/software.md) when the workspace records managed applications or tools. Copy the shared software index guidance and populate group guides and topics with existing or verified material. When moving existing notes into groups, preserve useful anchors and repair references in the workspace, inventories, and installation document. Check that the navigation reaches each topic and that software settings and deployment records still have clear owners.

When updating a workspace, apply the task-specific reading triggers and preserve deliberately stricter local requirements. Apply the [host overview template](templates/system.md#systemoverviewmd) to the existing overview. Move detailed settings to their owning topics and link to them. Apply the system directory rules to existing topic notes and check the affected links and headings. Carry forward the direct disk rule, local holds and existing scoped approvals. Before replacing the old root rules in `AGENTS.md`, verify that the host overview requires model and serial identification and explicit approval for each device and operation. Follow its storage links to verify the affected devices, approved operations and applicable conditions. Confirm that the task index points to the configured recurring checks.

Copy the [human overview](computer_workspace_overview.md) verbatim to `overview.md` and link to it from the root `README.md`. On migration, review an existing overview against the upstream source and preserve additions that describe real local differences. Keep shared workflows in the upstream overview.

Use the [workspace provenance template](templates/system.md#systemworkspacemd) to record the exact adopted source revision, date, scope, and deviations. Keep dated earlier adoptions in history. Record an editable checkout and installed or managed plugin revisions separately. If an exact revision cannot be retrieved, state that limitation. Do not clone just to fill provenance or edit Codex-managed marketplace checkouts. The template-specific [permission](templates/README.md) requires no copyright/license notice or license file in generated workspaces; private visibility does not itself choose a repository license.

For migration, capture relevant existing records in a protected evidence bundle before restructuring. Map old sections to current references, history, tasks or an explained consolidation, preserving useful decisions, source mappings, hashes and original dates. Do not infer capture times or silently advance adopted revisions. Update indexes and incoming links as content moves. Follow section 6 for retention and cleanup; migration is not permission to discard uncertain material.

### 4. Connect the installation document early

Unless already explicitly selected, ask: "Where should I keep this computer's installation instructions?"

- Inside Agents: `installation.md` at the workspace root, a regular Markdown file recommended for a new standalone workspace. Use the [installation starter](templates/installation.md).
- Outside Agents: an explicitly selected existing or new Markdown document; the workspace's installation.md is a tracked absolute symlink to its actual path. Follow the destination's instructions and conventions.

Establish usable Codex administration, the workspace and its installation document early, respecting prerequisites. Merge the [maintenance guidance](templates/installation.md) into the selected document while preserving existing procedures and destination conventions. Creating the entry and recording setup are workspace work; executing its installation procedures or restoring unrelated notes/sync infrastructure requires separately agreed work.

An external choice needs an actual path, not just an option label. Preserve established documents and names. Inspect entry and target with link-aware checks: dangling links still exist. Resolve conflicting files, loops or mismatched destinations with the user rather than overwriting them. Expand the home path before storing an absolute target; a literal tilde does not expand inside a symlink.

Verify an external target before creating a new link. If unavailable, use the [pending handoff template](templates/paths.md#optional-workspace-section-pending-installation-document) to record the intended absolute target, the owner and next action, and the resumption condition in `paths/workspace.md`. Point the root README to that handoff. If necessary, create a verified temporary workspace installation note, label it temporary, and link it from the handoff. Preserve an existing dangling installation.md link and use a separately named temporary note. Do not implicitly commit temporary content or change Git file types. Unsupported symlink creation blocks that integration; it does not authorize substituting a copy.

When the target becomes available within approved work, reconcile useful temporary entries into it. Verify the entry, the content handoff, and that the [installation maintenance guidance](templates/installation.md#installationmd) is present in the target. Before retiring the pending handoff, link any still-needed temporary note from the dated migration record and state its remaining dependency there. Restore the normal installation links after verification. Retain temporary material for its concrete dependency until separately approved cleanup. Report a missing external integration as pending.

Before editing any linked document, resolve its actual destination, read that destination's applicable instructions/overrides and obtain scoped access. Edit the target deliberately without replacing the symlink. A link neither grants sandbox access nor loads external instructions automatically; do not broaden home access or weaken approval/sandbox boundaries for convenience.

### 5. Encode documentation and source conventions

#### Optional repository checks

Offer [workspace checks](templates/checks.md) for automatic path inventory formatting and sorting, structured-file validation, conflict markers, and common private-key signatures. Agree separately whether to install the local hook and whether to run hosted CI. For either selection, create or merge the shared configuration and preserve deliberate local rules. Offer general Markdown table formatting and language checks only when the workspace has suitable files and a reviewed baseline.

Use a separate supported tooling interpreter on Ubuntu or macOS. Pre-commit 4.7 needs Python 3.11 or newer. Use a durable isolated pre-commit environment for an installed Git hook, and ask before installing tools or configuring Git hooks. After approval, run `pre-commit install --hook-type pre-commit --install-hooks` to install the local commit hook without changing other hook types. The `pre-push` stage is the shared read-only check entry point; the starter setup does not install a Git pre-push hook.

After substituting paths and writing the intended inventory rows, run the manual format and sort hooks on the populated files. Review their changes. Then run `pre-commit validate-config` and `pre-commit run --all-files --hook-stage pre-push`. In a disposable repository using the selected config, create an unformatted and unsorted inventory. Run `pre-commit run paths-format --hook-stage pre-push --files paths/fixture.md` and the corresponding `paths-sort` command. Verify that both fail and leave the file unchanged. If publishing CI, use the approved remote and verify the first run after publication. Add the configured commands and their locations to the workspace paths guide.

#### Record ownership and upkeep

Give each fact/procedure one authoritative home. Keep generic procedures upstream (in this repository, i.e. in this guide and referenced templates), machine-specific reproduction instructions in the selected installation document, current settings/preferences in topic notes, decisions/results in dated history, and unresolved work in tasks. Preserve essential local context when linking upstream; do not duplicate changing procedures wholesale.

Use the [history templates](templates/history.md) for a subject index, a bounded dated note, or a continuing topic record. Populate the applicable subjects and keep existing decisions, dates, source references and incoming links during migration. Identify any required external links and confirm the handoff for updating them before moving their targets.

Include links to the applicable starters in the top-level guides for `history/`, `automation/`, `tasks/` and `local/`. Add missing links during migration while preserving local guidance. Use the [template conventions](templates/README.md#template-conventions) to select each reference and verify its target and heading from the workspace guide. When adopting a newer starter, check that its record fields, paths and maintenance rules fit the workspace. Update the guide's link, record the new revision and any adaptations with the workspace provenance, and preserve earlier adoption history.

Use the installation documents' maintenance guidance for recipe format and upkeep. Keep the update trigger in `AGENTS.md` and the installation entry or pending handoff in the root README.

After verified work, maintain affected references, path inventories, READMEs, history, tasks and installation instructions. Update important location/purpose/manager/sync/backup changes, not every transient detail. Close resolved tasks after preserving useful results. Use the smallest relevant consistency check rather than a blanket rewrite.

Shared-document links must resolve inside their shared collection or to actual cross-device web resources, not host-absolute/file URLs, escaping relative paths or host-only symlinks. Paths may appear as descriptive prose/code. Retain essential context inline when no portable link exists. Private GitHub links require access and represent the last pushed state; verify targets before linking. Ignored files, unpublished content and external symlink contents have no usable GitHub file target. Git stores the symlink target text only: external content changes do not appear in workspace diffs, and cloning requires separate restoration. Follow existing sync/backup policies without enrolling new folders implicitly.

#### Configuration and recurring maintenance

Generate the [configuration guidance](templates/configuration.md) and its single canonical agents.json payload independently of Toolkit. Present every offered setting, unit and default from that payload, including the repository-relative task location; wait for explicit acceptance/replacements. Preserve existing settings, schemas and stronger constraints. Do not copy machine-specific deployment inputs, native application values or hidden defaults. Keep single-authority and activation details in `config/README.md`. Use the `AGENTS.md` trigger to read them for relevant work.

Generate the configured permanent task and the checker source/README under automation/scripts/spring-clean/. Use an available Python 3.6+ and Git; do not assume macOS supplies Python or silently install it. Ask before a missing interpreter installation, and retain explicit verification limitations if declined. The task/policy still support calendar review and direct Plan-mode maintenance requests without Toolkit. Do not create a timer, notification, service or cleanup job.

Carry the permanent task's Git branch-housekeeping guidance into the workspace independently of Toolkit, preserving its per-run scope questions and Plan-only approval boundaries. Keep the detailed review/implementation policy in that task rather than duplicating it in the recipe.

After actual setup verification, initialize tracking_started with that date and tracking_record with a distinct newly created dated setup-verification record. Leave last_completed/completion_record null: setup starts tracking without claiming cleanup. The first commit adding that distinct record supplies the word baseline; before it is committed, including an unborn repository, volume is pending while the calendar remains usable. Do not force a commit merely for measurement. Existing completed-cleanup tasks keep their date/record/baseline; do not initialize over them or reset them during migration.

After verified cleanup, update completion fields with its actual date and distinct outcome record and retain initialization provenance. The original creation commit supplies the new baseline through the normal approved Git workflow. Keep lookup paths across later consolidation, repair human-facing links separately, and never substitute an older target record or assume zero change with missing/shallow history. Check tasks/priorities through the read-only helper: a due checkpoint is pending unless an explicit hold applies, one that is not due stays low-priority recurring, and unknown history remains explicit. Only verified cleanup advances completion; the task is permanent.

Group active and recurring task records by subject, and use the [task index and starters](templates/tasks.md) for reporting and resumption. When migrating an existing workspace, map links and move existing task state before running its checkers. If the spring-clean task moves, update `spring_clean.task_file` in `config/agents.json` in the same migration. Keep the original tracking and completion record lookup paths, then check that the helper resolves the same baseline commit and calendar checkpoint.

Offer recurring software maintenance with the [permanent task template](templates/tasks.md#taskssoftwaresoftware-updatesmd), its [empty cadence policy](templates/config/software-updates.json) and [empty inventory](templates/tasks/software/software-updates.json). Copy the [checker source](templates/automation/scripts/software-updates/status.py) and [guide](templates/automation/scripts/software-updates/README.md) verbatim. Confirm local cadences and approval limits, then populate only verified local installation methods and sources. Preserve all existing inventory, dates and outcome records on adoption. Use the permanent task's common operating rules and record the selected host-specific restrictions separately. Add the [software maintenance instructions for the task index](templates/tasks.md#optional-tasksreadmemd-addition-software-maintenance) when tracking is configured. An APT completion marker is optional and requires a separately approved modification of the host's existing alias. Setup performs no upgrades, device changes, scheduling or cleanup.

When migrating an existing workspace with a flat software inventory, move `tasks/software-updates.json` to `tasks/software/software-updates.json` before copying any starter or using the updated checker. If both files exist, reconcile the items and their history into the new path before running the checker or retiring the old file. Verify that every existing item and checkpoint is present in the new report.

#### Owned sources and live deployment

Generate the [automation index](templates/automation.md#automationreadmemd). Fill its Reusable tools list by task and link each entry to its owning guide. Include the [conditional entries](templates/automation.md#conditional-reusable-tool-entries) for software update tracking and the receipt helper when present. State whether the tool is available in the workspace, installed locally, or optional upstream. Link to the actual topics and deployment records. On an existing workspace, map source, deployed and live-linked paths before changing layout. Preserve live source paths and installed mappings until their owners approve a change. Verify any moves and repair incoming links, including links in the installation document.

Use the [automation record templates](templates/automation.md) to add topic indexes, source guides and deployment notes when there is actual material for them. Apply their maintenance guidance and keep machine-specific mappings and checks in the owning records.

For selected desktop, hardware or diagnostic work, use the [optional starters](templates/automation.md#optional-desktop-and-diagnostic-starters) and [hardware deployment section](templates/automation.md#optional-hardware-deployment-section). Copy or render selected sources, run their offline checks and link the actual records. Record any native verification that still needs a separately approved activation.

Offer the [optional receipt helper](templates/automation.md#optional-deployment-receipt-helper) if the workspace uses or wants receipts for ordinary user-owned copies. If accepted, copy the source and guide, link the guide from Reusable tools, and generate and verify a candidate for a disposable fixture with the available Python interpreter. If the optional standard-library suite is selected, copy it beside the helper and run it with the same interpreter. Agree separately on CI enrollment. Preserve existing receipts and their owners. Use the existing area procedure for symlink or privileged deployments and request separate approval for actual deployment or scheduling.

For an existing backup workflow or a backup design the user has selected, offer the [backup and recovery records](templates/backup_recovery.md). If accepted, fill the applicable starters or update the existing owners. Preserve observed operating state and record planned changes and outstanding checks separately. Link the operating and restore records from the automation topic and bring the paths inventory up to date from verified coverage. Check the links during handoff. Use a separate approved operations task for any preview, backup, restore or schedule change.

#### Optional PyCharm project setup

If the user wants to work on this workspace in PyCharm, open its Git root in the existing IDE and follow the [project configuration guide](../repository_setup/pycharm_setup.md#configure-a-project). Use a suitable existing Python interpreter for any helpers the user wants to run from the IDE. Leave documentation, configuration, and mixed helper and test folders as ordinary project folders. Mark Python source and test roots only where the workspace contains suitable dedicated directories.

Offer to exclude `local/` from project analysis if the user wants evidence bundles out of the index. This also excludes the tracked `local/README.md` from analysis. Keep the workspace's `.idea/` metadata out of Git.

#### Privileged command authentication

Carry the [instruction template's](templates/instructions.md) authentication rule into generated operating instructions. For an independently approved Linux administrative batch, inspect the graphical session, `pkexec` availability and registered polkit agent without triggering authentication. Use an exact trusted executable and arguments with `--disable-internal-agent` so an absent graphical agent cannot fall back to captured textual authentication. A running agent alone does not prove that the calling process is associated with its session. Follow the [polkit manual](https://www.freedesktop.org/software/polkit/docs/latest/pkexec.1.html); preserve the approved operation when presenting a terminal fallback, and verify the actual command result. Do not run a privileged test merely to demonstrate a dialog. macOS keeps its native terminal flow; no polkit installation or policy change is implied.

### 6. Establish evidence retention and deliberate cleanup

Copy or merge the [local evidence guidance](templates/artifacts.md#localreadmemd) into `local/README.md`. This is the workspace authority for capture, record ownership, ongoing retention review and approved cleanup. During migration, preserve deliberate local rules and existing purposes, dates, source mappings and checkpoints.

Use the [workspace `.gitignore` template](templates/artifacts.md#gitignore) as a baseline and preserve intentional local exclusions. Track `local/README.md` and ignore everything else under `local/` with `/local/*` and `!/local/README.md`. Keep `/TODO.txt` for the optional personal scratchpad. Preserve an existing scratchpad and ask the user before changing its tracking if it is already tracked.

Verify that Git can track the root README and ignores sample bundle READMEs and nested payloads. When migrating existing evidence, inspect the index with `git ls-files -- local/` and check actual evidence paths with `git check-ignore --no-index`. Skip source mounts and inspect symlinks without following them. Resolve any tracked path other than `local/README.md`, or any evidence missing an effective exclusion, with the user before changing tracking or publishing. Ignore rules leave existing index entries in place.

Use the [bundle README starter](templates/artifacts.md#localutc_timestamp-task_slugreadmemd) when capture or migration needs a retained bundle. Include the applicable evidence passages and link to the owning deployment record, recovery procedure and dated results where they exist.

### 7. Configure approved Codex integrations

Present the applicable settings and proposed changes before installation, reuse prior explicit selections and wait for an explicit answer. Preserve unrelated configuration, stronger rules and platform differences. The following workspace integrations are independent of Toolkit availability. Record selected locations, effective scope, verification, rollback and declined/pending choices in the appropriate workspace references and installation instructions.

#### Project Codex settings

Use the [project config template](templates/codex.md#codexconfigtoml) to merge the selected reasoning defaults and writable roots. Verify model support and inspect the effective list before offering external write access. In a fresh trusted session, check the loaded config and effective settings with `/debug-config` and `/status`.

#### Project Git command allowances

Offer the [project Git rules and matching operating-rule exception](templates/codex.md#codexrulesgitrules). Inspect existing project and user rules, preserve stronger rules, and resolve conflicts explicitly. The TUI's persistent allow-list shortcut normally writes to the user layer. Install these entries directly in the project rules file after approval.

Check matching without running the Git commands, using the workspace as the working directory:

```bash
codex execpolicy check --pretty --rules .codex/rules/git.rules -- git fetch origin --prune
```

Also check add/fetch variants and nonmatches for commit, push, pull, remote creation and `git -C ... add/fetch`; compare combined effective rules using additional `--rules` arguments for existing rule files. Distinguish parser/matching checks from actual loading in a fresh trusted Codex session. Rollback removes only the accepted entries and matching operating-rule exception, preserving unrelated rules, then restarts Codex.

#### KDE configuration commands

Determine the desktop from the actual session before offering the [KDE command environment block](templates/codex.md#optional-kde-command-environment). Installed KDE libraries and remote shell variables alone are insufficient. Merge the block after explicit acceptance, preserving existing options and permissions.

Start a fresh trusted Codex session to check inheritance. Existing sessions can prefix relevant commands with `KDE_HOME_READONLY=1`. Verify an actual bounded configuration read and, only within approved write scope, an isolated permitted write/read. Do not broaden home access, redirect configuration to another profile or change shell/desktop startup environments to silence a dialog. Rollback removes only this entry and starts a fresh session; the warning can then recur.

#### Optional Bash workspace shortcut

Once the selected workspace exists and Codex is on PATH, offer this optional interactive Bash alias, adapting the quoted path when the workspace differs:

```bash
alias agent='codex --cd "$HOME/Agents"'
```

Check the actual shell and existing `agent` aliases, functions and executables first. For Bash, inspect the real startup path: merge the alias into `~/.bash_aliases` only when it is sourced, or agree the appropriate existing startup file. Preserve unrelated content and resolve conflicting definitions; repeated setup must not duplicate the alias. Do not install Bash configuration for zsh or another shell implicitly; agree a shell-specific equivalent separately.

Fresh interactive Bash terminals load the definition; an existing Bash shell can source its selected alias file once. `agent resume` forwards arguments, and exiting Codex leaves the caller's directory unchanged. Verify with an isolated argument-printing stub, including arguments/pathnames containing spaces, then `agent --help`; do not launch a model conversation merely to test forwarding. Aliases are not executables for scripts or other shells. Remove only this definition and run `unalias agent` in existing shells to undo it.

#### Toolkit integrations

Check effective Toolkit installation/availability, not just old cache directories. When Toolkit is absent, ask whether to install it using the [installation guide](../../plugins/installation.md) so the workspace can use its local actions. If the user declines, record the choice and skip generating the workspace action files and the conditional Toolkit additions to `README.md` and `tasks/README.md`. Keep the shared overview verbatim.

When Toolkit Perform is available, include the [computer-workspace actions](templates/maintenance.md) by default as part of the approved setup. Generate `.codex/toolkit_perform_actions/actions.json` containing `list-tasks`, `reboot-checks`, `spring-clean`, `software-updates` and `wrap-up`; these administration workflows are workspace-local, not global Toolkit defaults. Copy the conditional usage/navigation additions from the task and navigation templates so future sessions can discover them. Toolkit separately bundles the general Plan-only `loupe-fixes` action; do not generate a redundant local copy without a deliberate override.

Follow the [project config template](templates/codex.md#codexconfigtoml) to create the discovery file if needed. Inspect the complete layered catalog before consolidating any `spring-clean-docs.json` into `actions.json`. Preserve custom variants, ignore rules and other actions, and account for filename ordering. Resolve conflicts explicitly. Retire a superseded definition only after the merged file and effective catalog are verified.

Validate the JSON and verify effective discovery, listing, inspection, and rendering using the [workspace action guide](templates/maintenance.md#use-the-workspace-actions). Preserve the selected modes and review boundaries. Do not install an approval exception in `AGENTS.md`. Leave maintenance, transition checks, cleanup, commits and pushes out of setup verification.

#### Optional Codex daemon login startup

Offer the [graphical-login starter](templates/automation/codex-login/README.md) only for an existing, verified managed CLI daemon. If the user declines or defers, record the choice and skip rendering and deployment. If selected, follow the starter guide to choose and qualify one startup mechanism. Keep the approved deployment scope, rollback and fresh-login result in the owning deployment record.

#### Optional Watch and attention sounds

Recommend [Watch](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_watch.md) for independent background waits and [attention sounds](../codex_notifications.md) for completion, approval and question alerts. Watch is a separate optional plugin, independent of Toolkit and of attention sounds. Obtain explicit approval separately for installing Watch, configuring its hooks, and setting up sounds. Within approved Watch use, starting enrolls the chat automatically without a separate activation step. Preserve existing working setups, handlers, model choices and prior explicit preferences. Follow the dedicated guides for prerequisites, exact diffs, choices, hook trust, restart and verification. Watch uses an existing systemd user manager on Ubuntu or launchd on macOS; sounds use platform-specific playback tools. Do not arm a watch or manufacture approval events just to test setup. Record declined/deferred setup and concrete outstanding checks without silently downgrading requested coverage.

Generated instructions may recommend Watch only when available, within approved work, with a concrete deadline/topic and trusted hooks. Reuse saved conditions with rearm and keep next steps in chat history; automatic continuation grants no new approval.

#### Optional maintainer extension

Use the [maintainer extension](computer_workspace_maintainer.md) only when the user explicitly opts in to tracking and maintaining upstream improvements. Bring it up during setup only when the user asks about maintainer workflows or the workspace has an established opt-in. It provides optional instructions, an active proposal index and a proposal starter. Normal setup omits the extension and its navigation row. Repository permissions, account identity and installed plugins are independent of opt-in.

### 8. Publish the private workspace only when requested

Inspect root/branch/history/identity/remotes/status and present the intended publication contents, including private machine metadata. Ask before commits, remote creation or pushes and preserve unrelated changes and existing history/remotes. Review staged paths/diffs and likely credentials without printing values; scans do not prove absence. Include root artifact guidance and the installation file or symlink metadata, not dereferenced external contents, authentication state or ignored snapshots. No force-push or blanket ignore bypass.

For GitHub, verify authenticated account, agreed owner/name and actual private visibility before transmitting records. Prefer sufficient connected tools; otherwise agree installation/authentication of [GitHub CLI](https://github.com/cli/cli#installation). HTTPS authentication with `gh auth login --hostname github.com --git-protocol https --web` requires no SSH key; a device URL/code can be used on another trusted device. Do not install a browser or create/upload keys implicitly. Review SSH key creation/storage/registration separately if that protocol is chosen.

Preserve working credential managers and review helper changes. Verify authentication with `gh auth status` and check secure storage without exposing tokens. Credential-store availability and configuration locations differ by host; follow the [authentication guidance](https://cli.github.com/manual/gh_auth_login). If checking hosts.yml for plaintext fallback, check only the presence of `oauth_token`, never its value. Stop and agree a remedy when secure storage fails. Do not put tokens/device codes in durable notes, captures or command arguments.

Create an explicitly private empty remote without a competing generated README/license/commit, verify its destination and add the agreed origin. Commit the reviewed tree and push with tracking only within authorization. Verify actual local/remote branch commit IDs, default branch, visibility, tracking and clean status. Preserve unexpected existing repositories/remotes and ask before changes. If blocked, retain local work and record the precise pending stage.

Record verified publication results in references/history, close resolved tasks and put reusable publication instructions in installation.md rather than a dated delivery report. If a follow-up documentation commit records the first push, verify it is pushed too. Publication does not authorize automatic future pushes, external-document publication or upstream changes. No repository-wide license is required merely to establish this private workspace.

### 9. Verify the workspace and hand off

Check the independent root, identity/branch, task-specific reading paths, human overview, replaced placeholders/explicit unknowns, source provenance and documentation ownership. Verify the shared rules in the system index, the applicable file-specific guidance, and that the host overview identifies the target host and workspace, surfaces applicable constraints, and links to the owning notes. Verify evidence exclusions and local/README.md eligibility for Git, the installation entry's type/target/availability, and portable links. Review symlink metadata without treating external contents as repository-owned text.

Verify the configured maintenance policy, task, checker and initialization provenance independently of Toolkit. Check publication state when configured. Confirm the workspace guides lead to the relevant approval rules, records and read-only checks. Resolve links from the destination of every copied starter. Verify that navigation and resumption steps are understandable without chat history.

Verify each selected integration and confirm setup made no changes for declined integrations. If Toolkit integration was selected and Toolkit is available, check action discovery and inspect and render the effective workspace actions without executing their prompts. Distinguish file and CLI checks from checks that need a restarted Codex UI, a native platform or a missing prerequisite such as an interpreter. Record any unrun checks and what will allow them to resume.

Before closing a setup or migration task, verify the external installation handoff if applicable. Verify the final entry and any content transferred to the document. If the handoff is pending, confirm that the root README leads to the [pending handoff](templates/paths.md#optional-workspace-section-pending-installation-document) in `paths/workspace.md` and that the recorded target, owner, next action and resumption condition are current. In a migration, verify that local overrides remain effective or were deliberately replaced with approval, and that existing checkpoints still have usable records and resumption steps.

Record actual setup/migration outcomes in history and update installation instructions where relevant. In the handoff, point the user to `overview.md` and mention the optional root `TODO.txt` scratchpad. Summarize checks, deviations, intentionally skipped integrations, blockers and exact resumption conditions in the final response. Review any setup/migration evidence under section 6, offer exact disposable paths only after preserving useful conclusions, and retain necessary handoff/recovery material until its dependency ends and deletion is approved. State when no deferred work remains.
