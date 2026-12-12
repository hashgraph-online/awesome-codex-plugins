---
name: amq-remote
version: 0.258.0 # x-release-please-version
description: "Connect the current session to its owner channel, inspect or disconnect its binding, or change session mirroring. Use for /amq-remote or $amq-remote and their native, off, status and mirror operations."
metadata:
  short-description: Reach this agent from Buzz
  compatibility: claude-code, codex-cli
---

# AMQ Remote

Give this session its own private Buzz channel (one machine agent per machine in `amq-remote serve`). Full reconnect and setup details live in [cmd/amq-remote/README.md](https://github.com/avivsinai/agent-message-queue/blob/main/cmd/amq-remote/README.md) and `amq-remote --help`.

## Modes and boundaries

- **Default (AMQ mailbox).** Owner messages arrive from `buzz`; answer with `amq reply --id <id>` (`--kind status` for progress; any other reply is the final answer). No Stop hook or wake is required.
- **`--native` (non-AMQ session).** Messages are typed into this exact conversation. Claude Code needs the AMQ Stop hook. A Claude Code link session grant also needs the prompt hook (`amq-remote claude install-prompt-hook` / `uninstall-prompt-hook`), which only the owner installs — **never install it without the owner's explicit yes**.
- **Channel isolation.** A different session never receives another session's channel.
- **Status line.** `amq-remote statusline [--plain] [--session <id>]` reads only binding files and exits 0. AMQ never edits the user's `statusLine` setting.
- **Trust limit.** `~/.amq/remote/machine/` holds the machine agent's key; the owner's grant stays valid until its signed end date (even if copied) unless revoked on the relay.

## Connect (`/amq-remote` or `$amq-remote`)

Run in order; stop and report any refusal:

1. Verify `command -v amq-remote`. If missing, tell the user to run `brew install avivsinai/tap/amq` and stop.
2. Attach:
   - Default: `amq-remote attach --self --json` (uses `AM_ROOT` and `AM_ME`). If not an AMQ participant, offer `--native`.
   - `--native`: if `$AM_ROOT` is unset, create private `(umask 077 && mkdir -p "$HOME/.amq/remote/root")`; then run `amq-remote attach --self --native --root "${AM_ROOT:-$HOME/.amq/remote/root}" --json`.
   - If exit 6 names `amq-remote claude install-stop-hook`, explain it adds one Stop hook to `~/.claude/settings.json` (`$CLAUDE_CONFIG_DIR/settings.json` if set), ask once, run it, and retry attach.
3. Report the channel, setup status, and approval carrier using [references/attach-result.md](references/attach-result.md).

## Other operations

- **Answer a Buzz DM (`from: buzz`, subject `"Buzz DM"`):** Reply with `amq reply --id <id>` (short for chat; `--kind status` for interim updates). A reply from `user` referencing your request is the owner's answer. A message from `amq-remote` labelled `post-uncertain` means the relay has not confirmed your reply; it says whether the reply may still arrive late (outcome unknown) or will not (refused). If the owner still needs it, send it with `amq send --to user --kind question`, starting with "May be a repeat:", and do not close that request yourself (a request closed before it is posted is never shown). If an image line reads `[image not attached: <name>: <reason>]`, say so and ask the owner to describe it if needed.
- **`/amq-remote off`:** `amq-remote detach --self` (session keeps running; same channel returns on reconnect).
- **`/amq-remote mirror on|off|people|status`:** `amq-remote mirror <on|off|people|status> --self` (`people` posts only person-started turns; turns that ended while suppressed are not posted later; the mode is kept when the session restarts or reconnects under the same name).
- **`/amq-remote status`:** `amq-remote bindings` (machine agent status, connected sessions, open permission dialogs).

## Completion check

- Connection request: attach JSON interpreted via `references/attach-result.md` or exact refusal reported.
- Other operations: command executed and its output reported without modifying unapproved harness settings.
