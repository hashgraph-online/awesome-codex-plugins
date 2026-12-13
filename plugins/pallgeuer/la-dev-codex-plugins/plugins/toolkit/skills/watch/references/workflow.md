# Watch workflow

Read this for setup, deadlines, lifecycle commands and continuation. For code, use [trigger authoring](conditions.md); for diagnosis, use [operations](operations.md). Resolve `scripts/watch.py` from this installed skill, never an assumed checkout path. The commands below are agent calls.

- [Setup and first use](#setup-and-first-use)
  - [Review updated hooks](#review-updated-hooks)
- [Start a watch](#start-a-watch)
- [Deadlines](#deadlines)
- [Handle a trigger](#handle-a-trigger)
- [Rearm or replace a watch](#rearm-or-replace-a-watch)
- [Cancel, clear, or deactivate](#cancel-clear-or-deactivate)
- [Activate a chat](#activate-a-chat) (optional)

## Setup and first use

Watch requires stable Codex CLI 0.166.0+, Python 3.6+ with the standard library, trusted Toolkit hooks, and an existing systemd user manager on Ubuntu 18.04+ or launchd on macOS 14+. Automatic chat continuation requires an existing Codex daemon. For installation, use the [product guide](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_watch.md#setup); [doctor](operations.md#doctor) checks local prerequisites without starting a watch.

Call `start` directly. Both `start` and `rearm` establish enrollment automatically when needed, then check readiness before launching. They reuse existing enrollment without repeating activation. No enrollment history or routine diagnostic preflight is required. Explicit [activation](#activate-a-chat) remains optional.

With trusted hooks, the helper can verify a cached receipt from the original genuine `UserPromptSubmit` hook against the chat's current running turn and start during that turn. The receipt is bounded metadata, not enrollment or permission. For cache limits and the handoff, see [first-use evidence](internals.md#first-use-evidence).

If readiness blocks launching, the command returns an error and `readiness.next_action` without starting a worker. Enrollment is retained. For `send-prompt`, evidence was absent or could not be verified: end the turn and ask for a new ordinary prompt, whose hook establishes readiness, then retry the intended command. Do not repeatedly request prompts if the fallback fails; inspect hook failures. Other [readiness results](operations.md#readiness-results) distinguish missing/disabled hooks and actual approval needs. Unknown approval is not evidence that hooks need trust. The user performs hook review/trust and ordinary prompt submission. Never manufacture a prompt or invoke hooks manually. Session startup alone does not establish readiness. Keep Toolkit's hooks enabled while using Watch.

The helper takes the exact chat UUID from `CODEX_THREAD_ID`; use `--thread UUID` only when explicitly targeting another chat. Idle enrollment expires after 30 inactive days, with active watches and pending delivery protected. The next valid start enrolls again automatically. Cleared or expired definitions cannot be rearmed. See [retention rules](internals.md#storage-and-retention).

### Review updated hooks

After a plugin update, `/hooks` sometimes does not offer review/trust for the updated hooks in an already-open chat. The most reliable recovery in that situation is for the user to close and resume the current chat, then complete the hook review/trust prompt shown at startup. Give the user `codex resume UUID` with this chat's actual UUID, taken from `CODEX_THREAD_ID`.

Codex must direct the user to perform the review. It cannot grant the user's hook trust or manufacture a prompt. After recovery, retry the intended `start` or `rearm` directly. The user's ordinary prompt after startup review updates enrolled readiness or supplies first-use evidence. Resuming alone does not establish Watch readiness.

## Start a watch

Start a deadline-only wait:

```bash
/ABSOLUTE/SKILL/scripts/watch.py start --after 4h --label "Deployment monitoring"
```

A valid first start enrolls automatically; missing enrollment alone is not an error. Readiness failures return exit status 1 with `error` and structured recovery guidance. Invalid definitions fail before enrollment or replacement.

Both a concrete deadline and readable `--label` topic are required for a new definition. Supplied spelling is preserved. Supply one custom condition, or none for a timer: [polled probes](conditions.md#write-a-polled-probe) test for readiness; [event streams](conditions.md#write-an-event-stream) subscribe to events. [System events](conditions.md#watch-system-events) use these same interfaces. The deadline bounds every condition wait. A broken condition triggers a monitoring-error event immediately rather than retrying silently.

`--cwd` selects the condition working directory (default: the initial helper working directory). `--codex` selects the queue executable (default: `codex` on PATH). See [files and execution context](conditions.md#files-dependencies-and-execution-context) for resolution and snapshot rules, and [rearm](#rearm-or-replace-a-watch) for retained options.

The helper starts an OS-managed worker, acknowledges readiness and returns. Keep intended next steps in chat history, then end the turn. Watch monitors independently; it does not launch, own or stop the underlying job, and does not guarantee that job survives terminal closure. Workers and conditions use OS-user permissions outside Codex's sandbox; their launch requires normal permission and existing task authorization.

## Deadlines

Choose one deadline form:

| Option                   | Meaning on start and rearm                                                           |
|--------------------------|--------------------------------------------------------------------------------------|
| `--after 4h`             | Relative wait; starts afresh on every arm.                                           |
| `--at RFC3339_TIMESTAMP` | Fixed instant; rearm preserves it and rejects an expired deadline unless overridden. |

Durations accept positive seconds or `s`, `m`, `h`, `d` suffixes. Absolute deadlines use whole-second RFC 3339 timestamps with `Z` or an explicit `HH:MM` offset, for example `2027-01-15T09:00:00+01:00`; choose a future instant for the actual task.

Deadlines include sleep and follow wall-clock adjustments. An overdue watcher fires after wake without waking the machine. Stream lifetime follows the wall-clock deadline; per-probe execution timeouts use monotonic time.

## Handle a trigger

A deadline, ready condition/event or condition failure ends the one-shot wait. The worker makes one queue-submission attempt to the launching chat using `codex queue --thread UUID --message TEXT --resume`, requests continuation, and attempts a desktop notification. The compact message contains the watcher ID, topic, trigger and optional summary. It carries status data, not workflow instructions or raw condition output.

On return, investigate actual task state and continue only within existing authorization. Trusted hooks reject stale, cancelled, modified, expired or duplicate Watch events before model work. If an event's identity or outcome is unclear, inspect [status and receipts](operations.md#status-and-list); admission is not proof that subsequent development work succeeded.

Queue acceptance and automatic wake are separate outcomes. If wake is unavailable, the user can open the chat manually. Inspect [delivery receipts and notifications](operations.md#delivery-receipts-and-notifications) for uncertainty or failure; do not retry an uncertain queue submission. For another wait, explicitly [rearm](#rearm-or-replace-a-watch). There is no automatic repeating schedule.

## Rearm or replace a watch

```bash
/ABSOLUTE/SKILL/scripts/watch.py rearm
/ABSOLUTE/SKILL/scripts/watch.py rearm --after 1h
```

`rearm` reuses the saved definition and Python snapshots after triggering or cancellation; the original Python source file is no longer needed. It can override the deadline, label, directory, condition, polling interval, probe timeout or Codex executable. A relative deadline restarts; an absolute deadline stays fixed and requires an override if expired. Cleared or expired definitions cannot be rearmed.

Rearm automatically establishes enrollment if a saved definition exists but its marker is missing. It never reconstructs a cleared or expired definition.

A new `start` replaces the definition. Only one generation is current per chat; each successful arm gets a fresh UUID. Failed validation leaves an existing watch intact. A service launch failure after replacement leaves a failed receipt rather than restoring the superseded run. See [execution context](conditions.md#files-dependencies-and-execution-context) before changing directories or condition commands on rearm.

## Cancel, clear, or deactivate

```bash
/ABSOLUTE/SKILL/scripts/watch.py cancel
/ABSOLUTE/SKILL/scripts/watch.py clear
/ABSOLUTE/SKILL/scripts/watch.py deactivate
```

| Command      | Monitoring                     | Saved definition/code | Chat enrollment                                          |
|--------------|--------------------------------|-----------------------|----------------------------------------------------------|
| `cancel`     | Cancel the current generation. | Keep for rearm.       | Keep.                                                    |
| `clear`      | Cancel the current generation. | Forget.               | Keep.                                                    |
| `deactivate` | Cancel the current generation. | Forget.               | Remove; retain only the optional first-use receipt path. |

Ordinary new prompts invalidate the current generation automatically before model work. Rearm explicitly if the approved task still needs a wait. Cancellation invalidates immediately; monitoring observes it within five seconds and stops condition descendants, never the underlying job. Cancellation also attempts to clear owned notifications. An already-started queue submission may finish later; the hooks block its obsolete message. For races and ownership, see [hooks](internals.md#hooks-and-invalidation) and [notification ownership](internals.md#notification-ownership).

Clearing forgets reusable code immediately but preserves the latest receipt until expiry or replacement so delayed events can be classified. Cancel/clear watches before disabling or removing Toolkit. After logout/reboot, a later helper use reports interrupted executions without rearming them or replaying delivery; an explicit rearm is a new start. See [supervision and interruption](internals.md#process-supervision-and-interruption).

## Activate a chat

Explicit enrollment remains available for compatibility or deliberate preparation without a watch:

```bash
/ABSOLUTE/SKILL/scripts/watch.py activate
```

This is optional: normal `start` and `rearm` commands perform enrollment themselves. Repeating activation preserves existing enrollment, live watches and readiness. It returns `readiness.next_action`; successful preparation reports `start`, while missing verification can require `send-prompt`. Neither activation nor automatic enrollment bypasses hook trust or grants new task approval. A later valid start can also enroll again after explicit deactivation.
