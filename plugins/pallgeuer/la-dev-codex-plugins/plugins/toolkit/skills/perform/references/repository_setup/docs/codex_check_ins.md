# Timed and conditional Codex check-ins

Use the standalone [codex_check_in.py helper](../scripts/codex_check_in.py) when an approved task needs a later check after a long-running command, deployment, backup or external operation. A small local process waits without model tokens, then returns to the same chat through the supported `codex queue` command or asks the user to return. Shared waiting, probing, cancellation, delivery and notification code is reusable; supply only the exact deadline or task-specific readiness probe.

Automatic continuation is the default. Honor an explicit request for notification only: `--delivery notify` never queues a Codex message. Both modes request a persistent KDE notification identifying the chat title, full ID, reason and trigger. Automatic mode's notification distinguishes clean message submission from a request for manual `ping`; submission is not proof that the agent has finished its check.

## Requirements and installation

- Python 3.6+ with only its standard library, on POSIX. The current notification adapter is for a KDE/Linux desktop with `notify-send`, `gdbus` and its existing session bus. Another desktop needs a separately verified notification adapter; do not claim persistent macOS notification support.
- Check `codex queue --help` for `--thread`, `--message` and `--resume`. Automatic mode needs the existing local daemon or an explicitly selected `--remote ENDPOINT`, using existing authentication. Do not upgrade, restart or reconfigure a daemon implicitly.
- Keep the machine, desktop login and Codex daemon available. This is a chat-managed, one-shot foreground process, without an installed service, timer, restart policy or new authentication store.
- Confirm the concrete live timer/condition, delivery mode and test scope under the workspace's normal approval policy. A check-in continues existing authorization; it grants no new approval and does not accept findings or baselines automatically.

Obtain a reviewed source checkout using the normal repository or marketplace-update workflow. The standalone script is a repository asset, not a plugin or Python-package payload. Run it from a durable reviewed checkout, keep an owned copy in the administration repository, or copy it once into an agreed private helper directory. Do not overwrite an existing helper without reviewing its source/hash and active watchers. No global hook or Codex configuration change is required.

Record the actual script path and a short reuse rule in the workspace's instructions. For example: use this helper for waits within approved work, prefer automatic continuation, honor notify-only requests, cancel/clear this chat's watcher on manual return, validate generations on automatic return, and retain existing approval boundaries. This lets a new chat reuse the machinery rather than create another ad hoc timer.

## Arm a timer

Obtain the exact chat ID from `CODEX_THREAD_ID` or the supported chat UI/tools, and its title from that UI. Use a UUID rather than a potentially duplicated session name. A label is supplied explicitly, without scraping private Codex databases.

```bash
python3 /reviewed/path/codex_check_in.py watch \
  --state "$HOME/.local/state/codex-check-in/$CODEX_THREAD_ID.json" \
  --thread "$CODEX_THREAD_ID" --label "Deployment review" \
  --reason "Check the approved deployment after two hours" \
  --after 7200 --delivery auto \
  --message "Inspect the existing approved task and actual operation status; continue within its approvals."
```

Run this in a chat-managed exec cell that yields while its process remains running, so it is visible in `/ps`. The process itself stays active; waiting uses no model tokens. Use `--delivery notify` for a reminder that requires the user to send `ping`, without autonomous continuation.

`--after` is a finite positive maximum wait in seconds. Each invocation fires at most once. Its condition, three consecutive probe failures, or the deadline can trigger delivery. Automatic mode runs `codex queue --thread UUID --message TEXT --resume` once. A failed command or a zero-exit command with a resume warning still produces a persistent notification asking for manual attention. No automatic message retry or repeating model loop is created.

## Add a scripted condition

Supply `--probe-argv` with a JSON argv array for an explicitly reviewed, read-only probe. No shell is involved. The probe writes a JSON object with boolean `ready`; true triggers the check-in and false keeps waiting. `--poll SECONDS` defaults to 120. Each probe has a 20-second timeout and 64 KiB output limits; queue delivery has a 30-second timeout. Probe output remains local and is never copied into the model prompt.

```bash
python3 /reviewed/path/codex_check_in.py watch \
  --state "$HOME/.local/state/codex-check-in/$CODEX_THREAD_ID.json" \
  --thread "$CODEX_THREAD_ID" --label "Deployment review" \
  --reason "The owned deployment ended, or two hours elapsed" \
  --after 7200 --poll 120 \
  --probe-argv '["/usr/bin/python3", "/reviewed/task/deployment_ready.py"]'
```

A task-specific probe can read a command's JSON status and pin the expected job/execution before returning `{"ready": false}` while it runs or `{"ready": true}` after it ends. A replacement execution, invalid JSON or unavailable status should be an error, not success. A PID alone is insufficient because it may be reused. The later chat check distinguishes success, failure, deliberate pause and cleanup needs from actual native status; the readiness probe does not perform recovery or authorize more work.

## Return, cancel and clear

At a manual return, cancel this chat's watcher and clear its recorded notification, even if it already fired:

```bash
python3 /reviewed/path/codex_check_in.py cancel \
  --state "$HOME/.local/state/codex-check-in/$CODEX_THREAD_ID.json" \
  --thread "$CODEX_THREAD_ID"
```

Ctrl+C/SIGTERM also cancels a running watcher. Cancellation is generation-bound and never signals a saved PID. The helper checks cancellation around probes and delivery, and clears a newly posted notification if cancellation races delivery. A message may already have been queued in that race; ignore it when its token has been cancelled or superseded.

At an automatic return, validate the message's token against this chat's current private state and cancellation record before continuing the existing task. Keep its notification for the user. If another wait is necessary within the agreed scope, a later arm preserves/replaces the same owned notification rather than silently clearing it. Notification IDs are bound to the D-Bus session GUID and service's unique owner, so stale IDs from an earlier desktop session are not closed or replaced.

```bash
python3 /reviewed/path/codex_check_in.py status \
  --state "$HOME/.local/state/codex-check-in/$CODEX_THREAD_ID.json"
```

The state directory is private 0700; state and adjacent bounded lock/cancel files are 0600. An exclusive lock prevents two active watchers using the same state path. State contains only the timer/delivery receipt, exact chat ID, supplied label/reason and bounded queue output, without reading conversation history or credentials.

## Verification and updates

Run the [behavioral tests](../tests/scripts/test_codex_check_in.py) with the repository's fixed-version [test commands](../TESTING.md). Tests cover one-shot deadlines/conditions, notify-only delivery, queue failures/resume warnings, bounded commands, stale generations, duplicate owners, cancellation races, private state and session-bound notification identities. They send no real messages or desktop notifications.

Before adoption, separately confirm a small native batch: cancel a short timer; show/clear notify-only and forced-failure notifications; deliver one labelled message to the same chat and verify an actual idle wake; then test a notify-only reminder followed by manual return. Check that notifications identify the intended chat. A successful CLI exit alone is insufficient idle-wake acceptance.

Stop active watchers before replacing the script. Preserve unrelated settings and existing task approvals; no global hook or daemon change is part of an update. Review private receipts once the implementation/task acceptance checkpoint is satisfied and obtain ordinary cleanup approval rather than retaining snapshots indefinitely.

[Codex queue command](https://learn.chatgpt.com/docs/developer-commands#codex-queue), [desktop notification protocol](https://specifications.freedesktop.org/notification/latest-single/).
