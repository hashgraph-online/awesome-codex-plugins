# Automation references

Copy only applicable blocks to the named workspace destinations. Replace placeholders with confirmed facts or explicit unknown/pending state. These are templates, not authorization to execute commands.

## automation/README.md

```markdown
# Automation

Current helper/deployment references. Create owned source directories and tests only when actual approved automation warrants them; no schedules are implied.

## Before helper work

Read this README and the relevant deployment note before changing helper sources, links, launchers, services or schedules. Maintain the note and affected indexes/paths with the effective deployment.

- Keep small owned sources in stable automation/scripts/, automation/launchers/ or automation/services/ locations only when needed, with meaningful isolated tests alongside their owning helpers or in automation/tests/ when needed. Add platform-specific subdivisions only for real content; keep independent applications in separate repositories and reference their locations. Record purpose, source/version, interpreter/dependencies, invocation/arguments, working-directory assumptions, configuration/data paths and verification/limitations.
- Distinguish source from active installation and intended from verified deployment. Prefer stable symlinks for user-owned live locations when ownership and privilege boundaries permit it. Record link or deployed-copy mappings, permissions/ownership, privileges, launcher relationships and update/removal steps. Verify mappings and account for live consumers during renames/removal; editing linked source affects its next invocation and needs the same batch approval as other operational changes.
- Privileged automation executes reviewed root-owned deployed copies with trusted interpreters/configuration, not user-writable repository sources or links into home. Source edits do not authorize deployment implicitly.
- Record service/schedule activation, reload requirements and stop/disable steps. Source changes, deployment and activation are separate approval scopes; the workspace layout authorizes none of them.
- Declare actual interpreter requirements and use explicit paths or resolve from known locations rather than the caller's working directory. Prefer an available Python 3.6+ and its standard library for small Python helpers, without assuming macOS provides system Python. Additional environments/dependencies need agreement; never modify system Python implicitly. Do not assume Linux shell features, utility flags or live installation paths on macOS.
- Use language-appropriate, host-compatible syntax/compilation/import and isolated behavioral checks for affected executable paths before later approved use; record skipped or unverified coverage. Never test destructive behavior on real data. Verify effective results and limitations and ask before installing missing tools. Keep credentials in existing stores or separately protected configuration, maintained sources trackable, generated state/caches/logs in documented ignored locations, and task evidence in local/ bundles.

## Verification and outcomes

Scale these checks to the affected helper features; a simple launcher can be qualified with a small file/interpreter check.

- Before approved activation, verify that affected source, required dependencies/assets and generated configuration form one consistent reviewed set. Check resolved destinations, permissions and rendered output; reconcile partial or unexpected state under the existing deployment approval/drift rules.
- Where status/progress exists, distinguish actual activity, completed work and uncertainty using meaningful labels/units. Keep observations low impact and independent of starting work or changing policy; slow or failed reporting must not obstruct stopping or cleanup.
- Report partial results, warnings and missing verification explicitly. Preserve useful original errors and recovery information; recheck actual state before retrying or claiming restoration/completion.

## Configuration and read-only maintenance

Read [config/README.md](../config/README.md) before helper settings or consumers change. Keep authoritative defaults there only when a real consumer exists; distinguish direct-read policy from separately approved deployment inputs.

Where software update tracking is configured, the [read-only software update checker](scripts/software-updates/README.md) evaluates local checkpoints and supplies a single task-list entry.

The [spring-clean checker](scripts/spring-clean/README.md) runs from its repository source and needs compatible Python plus Git, independently of Toolkit. It reads policy and permanent task state, starts no jobs and installs no schedule. Record missing interpreter/checker verification explicitly; ask before installing dependencies.

## Deployments

No deployments have been verified yet. Add actual approved helper notes and their links when needed.
```
