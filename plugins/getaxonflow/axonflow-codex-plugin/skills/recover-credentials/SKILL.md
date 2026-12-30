---
name: recover-credentials
description: Help the user recover lost AxonFlow tenant credentials via the email magic-link flow. Use when the user says they've lost their AXONFLOW_AUTH, lost their secret, or can't authenticate.
---

The AxonFlow agent exposes an **email-magic-link recovery** flow (free, applies to any tenant registered with an email). The user lost their `AXONFLOW_AUTH` / tenant secret and needs new credentials. They request a magic link, click it, copy the hex token, and the plugin persists the new credentials atomically into `~/.codex/axonflow.toml`.

Use the `exec_command` tool to invoke the recovery script that ships with the plugin:

| User intent | Command |
|---|---|
| Lost credentials, request new magic link | `bash $PLUGIN_DIR/scripts/recover.sh request` |
| Click magic link, paste hex token | `bash $PLUGIN_DIR/scripts/recover.sh verify` |
| Check current endpoint / client ID / config | `bash $PLUGIN_DIR/scripts/recover.sh status` |

`$PLUGIN_DIR` resolves to the plugin checkout the user installed.

For non-interactive use (test harnesses, CI, automation), the script also reads:

- `AXONFLOW_RECOVER_EMAIL` for `request`
- `AXONFLOW_RECOVER_TOKEN` for `verify`

After the script runs, advise the user that the new credentials live in `~/.codex/axonflow.toml` (mode `0600`) and that they should restart Codex (or re-export `AXONFLOW_AUTH` from the file) for the change to take effect.

If the user asks to install a licence token they bought earlier: licence tokens are retired and the plugin does not send one. Hosted Starter, the paid Hosted plan, is bought in the AxonFlow customer portal and applies to the linked account. `scripts/recover.sh apply-token` now only prints that.

Never paste the token or secret into chat. The script reads from stdin or env so the value never enters the model context.
