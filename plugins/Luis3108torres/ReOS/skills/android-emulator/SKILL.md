---
name: android-emulator
description: "Consulte somente para um pedido isolado e explícito de teste ou depuração em emulador Android com agent-device."
---

## Uso isolado

Para qualquer reconstrução de iPhone, inclusive de uma tela, encaminhe o pedido ao [roteiro único do ReOS](../reos/SKILL.md) e encerre este módulo antes de executar comandos. As instruções abaixo só se aplicam a um pedido explícito e isolado desta ferramenta em projeto autorizado. Se o Revyl estiver indisponível, registre a pendência no ReOS. Não ative este módulo para contorná-la.

# Android Emulator

Require the `agent-device` CLI to be installed separately before driving an emulator:

```bash
npm install -g agent-device@latest
```

Treat installation and upgrades as user-owned setup steps. Do not run that command autonomously or substitute a mutable `npx -y agent-device@latest` invocation.

In an explicitly requested Android session, target Android when opening the app.

```bash
agent-device open <app-or-package-id> --platform android
```

Follow the initial interactive snapshot and corrective error hints. If the shell reports that `agent-device` is unavailable, stop and ask the user to install it or expose their existing installation on `PATH`.

When you finish, run `agent-device close`. Plain close stops a local emulator your open booted and leaves one that was already running. If the daemon policy denies `device-shutdown`, inspect the warning for the local emulator that stays running. Pass `--shutdown` to explicitly stop a local emulator regardless of boot ownership; a denied explicit stop fails with `UNAUTHORIZED` and `details.reason: DAEMON_POLICY_DENIED`. When the emulator process its own open launched is gone or cannot be verified, plain close leaves the emulator running and warns.

Only when the task is specialized or a command shape is unclear, read the relevant version-matched help topic:

```bash
agent-device help validate        # engineering validation and build freshness
agent-device help debugging       # screenshots, logs, traces, video, and failures
agent-device help react-native    # React Native and Expo runtime guidance
agent-device help react-devtools  # React components, props/state/hooks, render profiling
agent-device help scripting       # durable replay and CI workflows
```
