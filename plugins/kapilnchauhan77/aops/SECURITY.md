# Security policy

## Report a vulnerability

GitHub private vulnerability reporting is disabled. [Open an issue](https://github.com/kapilnchauhan77/aops/issues/new) titled
“Private contact request” and use it only to ask for a private contact channel.
Keep vulnerability details, reproduction steps, and attachments out of the issue.

Before sharing materials privately, strip credentials, tokens, account identifiers,
private paths, and personal or proprietary data from logs, configuration snippets,
diffs, and screenshots.

## Checkpoints and trusted code

Keep `$AOPS_HOME` private. Later sessions and eligible providers can receive
checkpoint notes and relative file paths. Keep sensitive data out of notes and
check logs and output for secrets before sharing them.

The checkpoint hooks execute the bundled `bin/aops`. Review the commands in
Codex `/hooks` before approving them. In Claude Code, inspect
[`hooks/hooks.json`](hooks/hooks.json) before enabling the plugin.
Use hooks only in trusted projects and configure aops to launch only
executables you trust.
