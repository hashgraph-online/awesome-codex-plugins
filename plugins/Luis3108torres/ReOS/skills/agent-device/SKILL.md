---
name: agent-device
description: "Consulte somente para uso isolado e explícito de agent-device em um alvo autorizado, incluindo navegação, instalação e captura."
---

## Uso isolado

Para qualquer reconstrução de iPhone, inclusive de uma tela, encaminhe o pedido ao [roteiro único do ReOS](../reos/SKILL.md) e encerre este módulo antes de executar comandos. As instruções abaixo só se aplicam a um pedido explícito e isolado desta ferramenta em projeto autorizado. Se o Revyl estiver indisponível, registre a pendência no ReOS. Não ative este módulo para contorná-la.

# agent-device

Use the CLI commands `install`, `reinstall` and `uninstall` for explicitly authorized app management. Limit captures to public UI on the selected device.

For an explicit standalone session on the authorized target, open the app directly.

```bash
agent-device open <app>
```

That starts the session and returns the initial interactive snapshot with `@refs`. If a first `snapshot` on a local iOS simulator prints `Attached: <bundle id>`, it bound the app already on screen, and a plain `close` leaves that app running.

Loop: act with `press|click|fill|longpress <target> ... --settle`, `scroll <direction> --settle`, or `back --settle`; continue from the printed diff, verify the named expectation with a read-only command (`wait text "..."`, `is`, or `get`; bare `find` clicks, so check with `find text "..." exists`), then run `agent-device close`. Plain close also stops a local simulator or emulator your open booted, and leaves one that was already running; if the daemon policy denies `device-shutdown`, inspect the warning for the local device that stays running. Pass `--shutdown` to explicitly stop a local simulator or emulator regardless of boot ownership; a denied explicit stop fails with `UNAUTHORIZED` and `details.reason: DAEMON_POLICY_DENIED`. When the emulator process its own open launched is gone or cannot be verified, plain close leaves the emulator running and warns. When a result needs time, wait with `wait stable` or `wait absent <selector>` instead of sleeping and reading again. Pull to refresh is `scroll refresh`. To restart the app, or make it load new JavaScript, run `open <app> --relaunch`; for a JS-only change, `metro reload`. There is no `reload` command.

For exploratory QA, read `agent-device help dogfood`; its platform checks run `agent-device audit`.

For an accessibility review of a whole app, read `agent-device help accessibility`.

Reaching an off-screen target is one command, not a scroll-and-check loop: `scroll down --until <selector>` scrolls until that element is on screen, and `scroll bottom` runs to the end of the content. Repeated bare `scroll down` calls are the slow way to find something.

Copy refs byte-for-byte: `@e12`, `@e12-s4` — keep the `@` and any `-sN`. Prefer current refs, then `id`/`label`/`role` selectors; coordinates are a last resort. If snapshot reports sparse/AX-unavailable, its refs and selectors are invalid: run `agent-device screenshot`, inspect the image, use coordinates, then retry `snapshot -i` after navigating. Otherwise run `snapshot -i` only when the diff lacks the next target. Save a capture to a file you keep: `agent-device screenshot evidence.png` (or pass `--out <path>`).

Error output includes corrective hints; follow them instead of re-planning. When your host runs commands in a sandbox and allows `agent-device` by command name, run each call as its own command: do not chain it with `;`, `&&`, or `|`, and do not quote its binary path, or the host's allow rule misses the call and it cannot reach the daemon or the device. If the error is `DEVICE_IN_USE`, another session holds the device: open with `--wait <ms>`, or run `agent-device device status --stale` and then `agent-device device release --stale` to clear a reclaimable owner. Never kill daemon processes with `pkill -f agent-device`. Only when the task is specialized (for example gestures, scripting, TV, macOS, remote, or debugging) or a command shape is unclear, run `agent-device help <topic>`. `agent-device --help` lists topics, `agent-device help commands` lists commands; neither is a startup step.

When a React Native screen shows a wrong or missing value, run `agent-device react-devtools find <Screen>`, then `agent-device react-devtools inspect @c<id>` before you edit code; `agent-device help react-native` has the details.
