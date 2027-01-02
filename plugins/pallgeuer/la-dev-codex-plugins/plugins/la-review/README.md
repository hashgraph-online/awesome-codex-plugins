# Loupe Code Review

Loupe is the `la-review` Codex plugin. Invoke `$la-review:loupe` to run independent specialist reviewers, verify their candidate findings, and consolidate the evidence for a selected Git scope.

Loupe requires stable Codex CLI 0.137.0+, Python 3.6+, Bash, Git, and at least one authenticated `codex` or `claude` reviewer executable. It supports Ubuntu 18.04+ and macOS 14+; native Windows and WSL are not supported.

## First prompt

Start in a disposable Git repository with one small uncommitted change. Choose a repository whose files and history you can share with your configured reviewer providers.

`$la-review:loupe`

Loupe reviews staged, unstaged, and untracked changes and reports its findings. Reviewers can inspect the rest of the checkout and run tests.

## Reviewer access and provider data

Loupe launches the installed Codex CLI and, when available, Claude Code with the user's provider accounts and normal CLI state. Reviewers receive the requested Git scope and can inspect the working tree, full files, Git history, and local validation output. Their context may include material beyond the verification diff and can be sent to OpenAI or Anthropic. Provider and CLI retention follow the user's settings and policies. Loupe has no hosted service, plugin-owned credential store, telemetry collector, or external data store.

Codex reviewers use `workspace-write` with on-request approvals routed to Auto-review. Claude uses automatic permission mode. The reviewers are instructed to review without editing source, staging, committing, or installing dependencies. Tests can write caches and temporary files. File and tool access depends on the CLI permission controls. If disclosure is limited to a particular export, follow the skill's verified isolation procedure for the entire reviewer run.

## Local review artifacts

The active Codex session keeps `review.diff` and `reviewers.json` in a private temporary directory. The runner writes its captured results to the JSON artifact, and the session reads summaries and evidence in bounded pages. If the primary result write fails, Loupe tries a new private artifact and can fall back to stdout if both writes fail.

Loupe removes its named artifacts after all eligible reviews, evidence reads, and consolidation succeed. When a reviewer fails, evidence is unavailable, or consolidation is blocked, Loupe retains the available artifacts and reports their location. Claude's normal local session transcript can help recover truncated findings. Codex reviewers run in ephemeral sessions. CLI and provider storage follow their own retention policies.

- [Complete Loupe guide](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/loupe.md)
- [Installation](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/plugins/installation.md)
- [Privacy](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/PRIVACY.md)
- [Terms](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/TERMS.md)
- [Security](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/SECURITY.md)
- [Support](https://github.com/pallgeuer/la-dev-codex-plugins/issues)
