# Automation references

Copy only applicable blocks to the named workspace destinations. Replace placeholders with confirmed facts or explicit unknown/pending state. These are templates, not authorization to execute commands.

## automation/README.md

```markdown
# Automation

Current helper/deployment references. Create owned source directories and tests only when actual approved automation warrants them; no schedules are implied.

## Before helper work

Read this README and the relevant deployment note before changing helper sources, links, launchers, services or schedules. Maintain the note and affected indexes/paths with the effective deployment.

- Keep small owned sources in stable scripts/, launchers/ or services/ locations only when needed, with tests/ for meaningful isolated checks. Add platform-specific subdivisions only for real content; keep independent applications in separate repositories and reference their locations. Record purpose, source/version, interpreter/dependencies, invocation/arguments, working-directory assumptions, configuration/data paths and verification/limitations.
- Distinguish source from active installation and intended from verified deployment. Prefer stable symlinks for user-owned live locations when ownership and privilege boundaries permit it. Record link or deployed-copy mappings, permissions/ownership, privileges, launcher relationships and update/removal steps. Verify mappings and account for live consumers during renames/removal; editing linked source affects its next invocation and needs the same batch approval as other operational changes.
- Privileged automation executes reviewed root-owned deployed copies with trusted interpreters/configuration, not user-writable repository sources or links into home. Source edits do not authorize deployment implicitly.
- Record service/schedule activation, reload requirements and stop/disable steps. Source changes, deployment and activation are separate approval scopes; the workspace layout authorizes none of them.
- Declare actual interpreter requirements and use explicit paths or resolve from known locations rather than the caller's working directory. Prefer an available Python 3.6+ and its standard library for small Python helpers, without assuming macOS provides system Python. Additional environments/dependencies need agreement; never modify system Python implicitly. Do not assume Linux shell features, utility flags or live installation paths on macOS.
- Use host-compatible syntax and isolated behavioral checks before later approved use; never test destructive behavior on real data. Verify effective results and limitations and ask before installing missing tools. Keep credentials in existing stores or separately protected configuration, maintained sources trackable, generated state/caches/logs in documented ignored locations, and task evidence in local/ bundles.

## Deployments

No deployments have been verified yet. Add actual approved helper notes and their links when needed.
```
