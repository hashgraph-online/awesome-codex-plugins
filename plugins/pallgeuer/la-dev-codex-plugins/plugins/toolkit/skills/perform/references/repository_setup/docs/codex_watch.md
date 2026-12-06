# Codex Watch

Use `$toolkit:watch` to arrange an independent background wait and return automatically to the same Codex chat after a deadline, custom condition, or system event. Codex can end its turn while the OS-managed watcher runs without model tokens. The trigger message contains a watcher ID, short topic, trigger, and optional summary; the chat keeps its intended next steps in its own history.

## Setup

Install the [Toolkit plugin](installation.md), restart Codex, and review/trust its bundled hooks through `/hooks`. Activate the intended chat with the helper's `activate` command, then submit a new ordinary prompt after trust so the hooks can establish readiness. Activation is safe to repeat and preserves any live watch and current readiness. Unenrolled chats perform no Watch-state writes during hooks. Perform remains explicitly invoked; Watch also supports normal implicit skill selection.

Watch requires Python 3.6+ with only its standard library, a Codex CLI supporting `queue --thread --message --resume` and plugin lifecycle hooks (checked against CLI 0.174.0), and an existing systemd user manager on Ubuntu 18.04+ or launchd on macOS 14+. Automatic chat wake requires the existing Codex daemon. It does not need the repository's Python package. Windows and WSL are unsupported.

Ask Codex, for example:

```text
$toolkit:watch Wait until the deployment finishes, with a maximum wait of four hours, then investigate the result and continue our approved work.
```

For a non-mutating installation check, ask it to run the installed skill's `scripts/watch.py doctor`. Do not start a timer merely to check discovery.

## Use and reuse

The helper takes the chat UUID from `CODEX_THREAD_ID`. Codex calls it by absolute installed-skill path:

```bash
python3 /ABSOLUTE/SKILL/scripts/watch.py activate
python3 /ABSOLUTE/SKILL/scripts/watch.py start --after 4h --label "Deployment monitoring"
python3 /ABSOLUTE/SKILL/scripts/watch.py rearm
python3 /ABSOLUTE/SKILL/scripts/watch.py cancel
python3 /ABSOLUTE/SKILL/scripts/watch.py clear
python3 /ABSOLUTE/SKILL/scripts/watch.py status
```

Only one generation is current per chat. Ordinary new prompts invalidate it automatically before model work; the worker observes cancellation within five seconds, and completed delivery outcomes remain visible. `cancel` keeps the definition and saved Python code, so Codex can `rearm` after handling an unrelated question without rewriting the condition. `clear` cancels and forgets the definition while preserving enrollment. `deactivate` additionally removes enrollment, invalidates late events, and stops future prompt-state writes. Enrollment expires after 30 inactive days, with active watches and pending delivery protected. After expiry, activate again and submit an ordinary prompt. New starts and rearms receive fresh UUIDs; hooks reject obsolete and duplicate event messages, including delayed messages already queued before cancellation.

Choose `--after 4h` for a fresh relative wait on every rearm, or `--at 2026-12-06T09:00:00+01:00` for a fixed deadline. Rearm retains that form unless overridden and rejects expired absolute times. Deadlines include sleep; delivery happens after wake without waking the machine.

For custom logic, use periodic probes or long-lived newline-delimited JSON event streams. Self-contained Python files are snapshotted for reuse; explicit argv supports other languages and external dependencies. Read the [condition and operations reference](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/plugins/toolkit/skills/watch/references/conditions.md) only when needed. A broken condition triggers a monitoring-error event immediately rather than retrying silently. The watcher does not launch, own, or stop the underlying job.

## Lifecycle and delivery

Ubuntu watchers are transient systemd user services; macOS watchers are one-shot launchd jobs outside login-start directories. They survive Codex/terminal closure. macOS condition attempts use additional supervised one-shot jobs; command guardians retain process-group ownership, use selectable child-exit signals, and clean up descendants when a controller dies. They do not restart after failure, logout, reboot, or manager shutdown, and install no boot/login automation. The next helper use reports interrupted executions without automatically restarting them or queueing old work. Explicit rearm remains available while the saved definition is retained.

Temporary database contention is retried in the background while independent markers continue to enforce cancellation and replacement. Observed triggers and submission outcomes are journaled locally; delivery proceeds when the database recovers. Permanent storage errors independently attempt a bounded local failure record and a current-generation native alert. Failure alerts retain ownership when journaling is available; otherwise the fallback requests transient presentation (desktop settings still apply). Neither reboot nor maintenance replays delivery.

Each trigger makes one queue-submission attempt, with no retry that could duplicate an uncertain submission. The receipt distinguishes queue acceptance from wake warnings and failed/uncertain submission. Open the chat manually if wake is unavailable. Delivery acceptance is not evidence that the chat processed the message or completed further work.

Native notifications use a topic-first title, a readable explanation of the trigger, delivery status and a labelled `Open chat: codex resume UUID` command. Custom-condition summaries explain what happened; supplied spelling is preserved. Successful delivery says "Codex was asked to resume working." If the chat message was queued but wake is unconfirmed, open the chat to check whether Codex resumed working. Delivery failures, uncertainty and internal Watch errors give a clear prompt to check the chat; known delivery outcomes remain visible even after an internal error. Linux requests resident, non-expiring Freedesktop notifications through `gdbus`; macOS uses `osascript`, with persistence controlled by notification settings. Notifications are best available and never change settings or install dependencies. Failure to notify does not prevent queue delivery. Keep Toolkit's hooks enabled while using Watch and cancel/clear watches before removing the plugin.

Independent per-chat markers are written before SQLite access, so a failed database update cannot revalidate old work. If the marker itself cannot be written while Watch state may exist, the prompt is blocked with a clear error.

Private state lives under `${CODEX_HOME:-~/.codex}/toolkit/watchers/`, outside version caches and temporary directories. It retains one reusable definition per chat for 30 inactive days and one latest completed receipt for 30 days after completion. Event admission independently enforces receipt expiry. Execution payloads are removed on completion; subsequent helper use reaps registered state and registrations across chats with bounded indexed maintenance and reclaims database space. `gc` performs a full sweep; `doctor` does not run cleanup. `gc` exposes the same automatic cleanup; chats do not need to acknowledge or remember cleanup. Explicit, atomic state migrations preserve compatible running snapshots. Owned paths are indexed before creation, and atomic writes use one bounded pending file per destination. No transcripts, credentials, or full shell environment are saved.

Watch operates within the approved task and normal launch permissions. Its independently managed worker and conditions run as the OS user; their launch is not a way to bypass Codex permissions. An automatic return grants no new approval.

## Verification

Behavioral tests use isolated fake queue and notification executables, covering cancellation/replacement, deadlines, custom conditions, delivery outcomes, stale events, private state and retention. The dependency-free supported-platform smoke checks exercise runtime behavior on the repository's Linux/macOS matrix. Native service-manager lifecycle tests are opt-in:

```bash
TOOLKIT_WATCH_NATIVE_TESTS=1 uvx --python 3.8 --from pytest==8.3.5 --with pytest-xdist==3.6.1 pytest -n 0 tests/plugins/toolkit/skills/watch/
```

Real idle wake, hook trust/admission, and desktop presentation require a controlled in-session acceptance check. Mocked CLI success is not proof of those behaviors. Follow [Testing](../TESTING.md) for all repository checks.
