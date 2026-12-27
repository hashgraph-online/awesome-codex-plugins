# Security Policy

This plugin bundle (`plugins/agy`) follows the repository-wide security policy defined in [`../../SECURITY.md`](../../SECURITY.md).

- **Local-only execution:** Spawns the unmodified local `agy` CLI binary directly (`shell: false`, zero npm dependencies, no proxy, no credential scraping, no telemetry).
- **Read-only guard:** Read-only runs enforce ephemeral `--settings` write-tool denials (`write_file(*)`, `edit_file(*)`) on `agy 1.5+`, `--mode plan --sandbox`, prompt-level constraints, and pre/post `git status --porcelain` diff checks.
- **Reporting vulnerabilities:** Use GitHub Security Advisories at https://github.com/CLYEH/agy-harnessless/security/advisories/new.
