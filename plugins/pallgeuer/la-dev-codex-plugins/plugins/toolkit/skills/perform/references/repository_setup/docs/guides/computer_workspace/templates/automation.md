# Automation references

Use the [template conventions](README.md#template-conventions). Generate the main index. Add the other records when the workspace has material for them. The templates describe how to organize approved automation work.

## automation/README.md

Preserve the maintenance guidance and fill navigation from the actual workspace. Keep optional upstream tools distinct from local installations. The generated workspace includes the spring-clean checker. Use the conditional entries below for optional workspace helpers.

```markdown
# Automation

Use this directory to find workspace-owned helper sources and their operating and deployment records. Read this guide and the relevant source or deployment record before changing a helper, launcher, service, schedule or linked live source. Keep the index current.

## Maintain automation records

- **Layout.** Use lowercase, hyphenated names and put a `README.md` in an owned topic directory. State what the directory owns and link to its maintained records. Give each index link a short phrase about what it covers. Keep shared rules in this guide.
- **Format.** Use one H1 and nest descriptive sentence-case headings one level at a time. Use bullets for decisions and checks, numbered steps for procedures, tables for comparable mappings, and code spans for literal paths and settings. Link within the workspace using relative paths.
- **Current state.** Open operating records with the current status and verification limits. Distinguish intended setup, observed behavior, historical results and pending checks. Date observations and identify their sources. Give entries enough context to make sense on their own.
- **Record boundaries.** Give each fact one owner. Use helper guides for interfaces, dependencies and offline checks, and deployment notes for current installed mappings and operating decisions. Keep selected settings in their [configuration](../config/README.md), reproducible machine setup in the installation document, dated outcomes in [history](../history/README.md), pending actions in [tasks](../tasks/README.md), and retained evidence in [local bundles](../local/README.md).
- **Upkeep.** Update affected links, indexes and mappings when records or sources change. Before consolidating or retiring them, preserve useful decisions and limits, repair incoming links, and follow the evidence retention rules. Keep old commands and results as dated history when they still explain an outcome. When retiring a helper, check its directory for leftover generated files, including ignored caches. Include verified disposable paths and any now-empty directory in the same cleanup proposal.

When adding an automation record, use the [helper guide starter](https://github.com/pallgeuer/la-dev-codex-plugins/blob/{{STARTER_REF}}/docs/guides/computer_workspace/templates/automation.md#optional-helper-source-guide) for source and offline checks or the [deployment note starter](https://github.com/pallgeuer/la-dev-codex-plugins/blob/{{STARTER_REF}}/docs/guides/computer_workspace/templates/automation.md#optional-deployment-note) for installed mappings, acceptance and rollback.

## Source layout

- A standalone helper can live directly in `automation/scripts/`. If it has a dedicated test, module, or other companion file, put those files together in `automation/scripts/<helper-name>/`. Use a shared tests directory for cross-helper coverage. Keep shared launch and service assets in `launchers/` or `services/` and platform-specific assets in content-driven locations such as `udev/`. Keep independent applications in their own repositories.
- Record the actual interpreter, dependencies, supported platforms, entry points and working-directory assumptions in the owning guide. Use explicit paths or resolve from known locations. For small Python helpers, prefer an available Python 3.6 or newer and its standard library. Check the actual interpreter. On macOS, check Python availability and use platform-appropriate shell features, utility flags and paths. Keep system Python intact and agree on any additional dependencies or runtime environment before installation.
- Track maintained sources. Document ignored locations for generated state, caches and logs. Keep credentials in their existing stores. Use isolated inputs to qualify a helper without operating on real data.
- If several helpers have different runtime targets, check exceptions, or live-source handoffs, keep a shared `automation/source-checks.md` and link to it from this index. For a small workspace, keep shared check commands here and helper-specific details in the owning guides. Organize a separate note with these headings.
  - **Run the checks.** Give the read-only command, say what CI runs, and identify any local hooks that rewrite files.
  - **Coverage and exceptions.** Summarize which source groups are checked, where coverage is incomplete, and why. Link to the hook configuration for exact selectors and pins.
  - **Deployment handoff.** Identify sources whose edits take effect on the next live invocation. Link to the owning procedures for verification and rollback.

## Activation and verification

- Record how repository-run sources, live links, deployed copies and generated outputs become effective. Name the source, live path, manager, account, mode and required privileges where applicable. Use stable symlinks for user-owned live locations when ownership and privilege boundaries permit it. Editing a live-linked source can affect its next invocation, so include the source handoff in the approved operational scope.
- For privileged execution, use reviewed root-owned deployed copies, trusted interpreters and trusted configuration. Keep user-writable source and symlinks into home outside that execution path.
- Treat source changes, deployment and activation as separate approval scopes. Cover any reload, schedule, stop or disable step in its applicable scope. Verify the approved source, dependency and generated-output set before activation. Compare existing targets to the accepted receipt or owning manifest and reconcile missing, partial or unexpected state before replacement.
- Scale verification to the affected path. Use relevant syntax, import and isolated behavior checks before approved use. Verify actual mappings and effective operation separately. Report partial outcomes and preserve useful errors, recovery information and any unverified limits. Recheck actual state before retrying or claiming restoration or completion.
- Where progress reporting exists, distinguish active, completed and unknown work using meaningful units. Keep observation independent of starting a workload or changing policy and keep stop and cleanup usable if reporting fails.

## Find a record

### Reusable tools

Use this list to find existing automation by task. Link to each tool's owning guide and identify how it is available, such as a workspace source file, an installed command, or an optional upstream tool. Record the verified version or source revision with the owning record for local installations. Update the list when tools are adopted, moved, or retired.

- [Format Markdown tables](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/python_package/markdown_tables.md) with the optional upstream package or published pre-commit hooks. [Sort table rows](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/python_package/markdown_tables.md#sort-table-rows) with a command version or pinned hook that supports `--sort-by`.
- [Generate SHA-256 manifests for release artifacts](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/python_package/release_checksums.md) with the optional upstream package.
- [Isolate pytest tests from the checkout](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/python_package/pytest_isolation.md) with the optional pytest integration.
- [Launch a saved Codex action from a terminal](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_perform.md#use-the-standalone-cli) with the optional `codex-perform` command and a compatible Toolkit plugin.
- [Check whether spring cleaning is due](scripts/spring-clean/README.md) with the workspace's read-only checker.
- [Wait for a deadline or condition and resume this chat](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_watch.md) with the optional Watch plugin.

<<Add task-oriented links for other available or optional tools. State how each is available. Link to a local helper only if its files exist. If the workspace has path inventory sort checks, link to their repair procedure.>>

### Topics and deployments

<<List populated topic guides and deployment records. Give each link a short phrase about what it owns.>>
```

## Conditional reusable tool entries

If a qualified version of the upstream Python distribution includes `la-dev-sqlite-snapshot`, add a reusable tool entry for making coherent copies of individual SQLite databases. Link to the SQLite snapshots guide at that version or verified development commit. State how this workspace can invoke the tool and link any existing local backup policy separately.

If a qualified version of the upstream Python distribution includes `la-dev-directory-checksums`, add a reusable tool entry for recording and comparing directory trees. Link to the Directory checksum manifests guide at that version or verified development commit. State how this workspace can invoke the tool.

If a qualified version of the upstream Python distribution includes `argparse_completion`, add a reusable tool entry for generating Bash completion from a Python argument parser. Link to the Bash completion guide at that version or verified development commit. State where the script is generated and how the owning application activates it.

Add entries for workspace-local helpers when their files are present. Add entries for qualified package tools based on their verified availability. Link to the workspace's inventory sort procedure when its sort hooks are configured.

For workspaces with software update tracking:

```markdown
- [Check when installed software is due for review](scripts/software-updates/README.md) with the workspace's read-only checker.
```

For workspaces with the optional receipt helper and guide:

```markdown
- [Prepare or verify a deployment receipt](deployment-verification.md) with the workspace helper for user-owned regular file copies.
```

## Optional backup and recovery records

Use the [backup and recovery starters](backup_recovery.md) for actual or explicitly selected planned backup work. Link the owning topic under Topics and deployments and make its operating record and restore procedure easy to find. Reuse an existing topic or helper guide when it already owns the work.

## Optional topic directory guide

Use as `automation/<topic>/README.md`. The main automation guide already supplies the shared rules. Keep this index focused on its ownership and current links.

```markdown
# <<Name the topic>>

<<State what this directory owns and where adjacent subjects belong.>>

## Find a record

<<List the maintained notes as linked bullets. Give each a short description in the label or after the link. Include independently owned sources or deployments when they help readers find this topic's records.>>
```

## Optional helper source guide

Use as the helper directory's `README.md`. Combine it with a deployment note when a single record owns both and stays easy to scan. Use the fixed content sections where they apply.

```markdown
# <<Name the helper>>

<<Summarize its purpose, current use and important limits. Link to its deployment record when separate.>>

## Sources and configuration

<<Identify source and generated payload roles, configuration owner, runtime and dependency requirements, entry points, arguments and working-directory assumptions.>>

## Verify and maintain

<<Give isolated checks and their limits, update and removal requirements, and links to the deployment, recovery and retention guidance.>>
```

## Optional deployment note

Put this in the relevant automation topic directory, or combine it with the owning helper guide. Keep current operating facts at the top and link longer dated findings to history. Use the applicable sections.

```markdown
# <<Name the deployment>>

<<State the selected purpose, current observed status, verification date and limits.>>

## Sources and configuration

<<Link to the owning source, configuration, and input and generated-output provenance.>>

## Installed mappings and activation

<<Map actual source and live locations with copy or link type, ownership, permissions and privilege. Name the activation, reload, stop and schedule boundaries.>>

## Verification and recovery

<<Record offline and live checks separately. Link to any accepted receipt or area-owned manifest by its documented location, without pasting sensitive contents. Give update, fallback and removal steps or link to their owners.>>
```

## Optional hardware deployment section

Add this section to an owned deployment note for hardware-specific automation or rules. Keep device values, platform commands and actual operation decisions in the local record. Link to the host's approval and storage constraints before any direct physical-disk operation.

```markdown
## Hardware identity and operating limits

<<Record needed device identities and topology, including model and serial for direct physical-disk operations. Link to applicable holds and state what operation has been approved. Describe checks that must pass before changing or activating the deployment, and how to stop on mismatch. Use the installed mappings and verification sections below for ownership, effective state, separate offline and native checks, and recovery.>>
```

## Optional desktop and diagnostic starters

For selected desktop, access or diagnostic work, use the canonical files from the same upstream revision as the workspace recipe. Find these source-relative paths in the [upstream repository](https://github.com/pallgeuer/la-dev-codex-plugins). Use the verified commit in a pinned link of the form `https://github.com/pallgeuer/la-dev-codex-plugins/blob/<commit>/<source-relative-path>`. If the installed Toolkit revision cannot be identified, select and verify a published revision with the matching starter before copying, or record the starter as pending until a source is verified.

- `docs/guides/computer_workspace/templates/automation/desktop-integrations.md` covers KDE SSH key loading, lock-before-standby, KRdp and remote launchers, the KDiff3 XWayland workaround, a read-only GPU sensor preview, and macOS alternatives.
- `docs/guides/computer_workspace/templates/automation/diagnostic-examples/README.md` covers counter observations, offline sample summaries and monotonic deadline budgets.

Prepare only what the user selects. Link sources and actual deployments from the owning topic indexes. Include each selected reusable helper in Reusable tools with its status. The canonical files and optional assets are available from the upstream revision.

## Optional deployment receipt helper

Offer the [receipt helper source](automation/scripts/verify-deployment/verify-deployment.py) for workspaces that use private receipts for ordinary user-owned regular copies. Copy it verbatim to `automation/scripts/verify-deployment/verify-deployment.py` and generate the guide below as `automation/deployment-verification.md` if selected. Link it from Reusable tools in the automation index. Use an existing supported Python interpreter to generate and verify a receipt for a disposable fixture. Create actual receipts only after a separately approved and verified deployment.

Offer the [standard-library regression suite](automation/scripts/verify-deployment/test_verify_deployment.py) as an optional companion, especially for workspaces that use the verifier before deployment or run their own CI. If selected, copy the test file verbatim next to the verifier and run the command in the guide. Agree separately whether to add it to workspace CI.

````markdown
# Deployment receipt verification

Use this guide for private receipts that describe accepted ordinary user-owned regular file copies. Keep each receipt with its deployment owner and consult the owning deployment record for live activation, recovery and any separate manifest.

## Record an accepted deployment

- Record a receipt only after an approved deployment has been verified. The deployment owner decides which files the receipt must cover. Use the owning area's documented private state directory outside the Git checkout. Keep the directory owner-only (`0700`) and receipt files owner-readable and writable (`0600`). Preserve the preceding receipt with necessary rollback evidence under the same access restrictions.
- Use a UTF-8 JSON object with integer `version` set to `1` and a nonempty `files` array. Each entry carries the actual absolute `path`, integer permission `mode` written in decimal (for example `420` for `0644`), and lowercase hexadecimal `sha256` for the accepted bytes. List each literal path once and use the accepted deployed output. Duplicate JSON keys and nonfinite numbers such as `NaN` and `Infinity` are rejected. Other valid JSON fields are allowed and do not affect the check.
- Before a proposed replacement, compare the live targets with the accepted receipt. Reconcile differences, an absent receipt or an incomplete check. Record the replacement receipt after verification.

## Prepare a candidate receipt

From the workspace Git root, run the helper as the owning user with an available Python 3.6 or newer. Pass `--candidate` once with all the absolute paths of the user-owned regular copies approved for this deployment. Use a Python filesystem encoding that decodes any non-ASCII names to Unicode, normally UTF-8. The candidate must be able to represent its paths as UTF-8 text. Keep the files stable throughout preparation because they are inspected in sequence.

```bash
python3 -B automation/scripts/verify-deployment/verify-deployment.py --candidate "$FIRST_DEPLOYED_FILE" "$SECOND_DEPLOYED_FILE"
```

The helper prints version 1 receipt JSON to stdout in the supplied path order. Exit `0` means the complete candidate was printed. Exit `2` means the selection is invalid or could not be inspected, with no receipt JSON printed. Review the listed paths before saving the candidate as an accepted private receipt. Each literal path is checked separately. Aliases and hardlinks can refer to the same copy. If saving the candidate output for review, use a separate owner-only file outside Git. Redirecting stdout into an accepted receipt can truncate it before the candidate is ready. Receipt output contains private local paths.

## Check the receipt

From the workspace Git root, run the repository helper as the owning user with an available Python 3.6 or newer. Pass `--receipt` once with the path of the trusted regular receipt file from the deployment record. The receipt and all checked copies must be readable by the running user. The reader also supports existing escaped POSIX byte paths when the current filesystem encoding can represent them.

```bash
python3 -B automation/scripts/verify-deployment/verify-deployment.py --receipt "$RECEIPT_PATH"
```

Exit `0` means all listed paths matched as each was inspected. Exit `1` means a listed target is missing or its type, owner, mode or hash differs. Both results report JSON with `matches` and the affected paths in `changed`. Exit `2` means the receipt is unavailable or invalid, or the check could not complete, including a changed receipt during verification, an unreadable file, or a target changing during its inspection. Keep the receipt and targets stable throughout the check. The results are sequential observations, so the owning deployment procedure must independently account for concurrent writers and receipt coverage.

Both modes check the file type before opening and refuse final-component symlinks. They verify the opened file's identity and metadata again to detect replacements. Use the helper with trusted paths and their parent directories, since a pathname can still change between inspection and open. The helper hashes user-owned regular copies without printing file contents and takes no deployment or activation action. Verify symlink mappings, privileged files, native activation and area-owned manifests through their owning procedures.

## Test the local copy

If you installed the optional regression suite, run it from the workspace Git root with Python 3.6 or newer. It exercises the adjacent verifier with disposable fixtures and uses only the standard library. Include the same command in workspace CI if selected.

```bash
python3 -B automation/scripts/verify-deployment/test_verify_deployment.py
```
````
