---
name: chill
description: Use when a build seems slow to start, when the user asks why a build waited, what is building right now, or wants to free memory by shutting down idle iOS simulators and Android emulators. chill queues heavy builds and test runs (iOS, Android, Rust, Go, Docker, web, JS and Python tests) so several agents don't overheat the computer.
---

# chill

chill is installed with this plugin. Before each shell command, it checks
whether the command starts a heavy build or test run: xcodebuild, Gradle, swift,
flutter, fastlane, react-native, expo, cargo, go build/test, docker build, web
bundlers, package.json build and test scripts, Jest, Vitest, Playwright,
pytest, tox, Maven, dotnet, Bazel, cmake --build. Watch modes and dev servers
never wait. If the computer is already busy with as
many builds as it can take, the command waits for its turn, then runs
unchanged. A simulator or emulator serves one build at a time.

You don't need to do anything for this to work. Run your builds as usual.

## Commands

The binary is at `~/.chill/bin/chill` (on the PATH in Claude Code sessions).

- `chill status` shows what runs, what waits and how many builds fit at once.
  Use `chill status --json` to read it in a script.
- `chill tidy` shuts down simulators and emulators that no build uses. Run
  `chill tidy --dry-run` first and ask the user before the real run: they may
  be using one.
- `chill run -- <command>` makes any other command, such as a `make` target,
  wait for its turn.

## Settings

Environment variables, set by the user:

- `CHILL_MAX=N`: allow N builds at once (default: from memory and heat)
- `CHILL_MAX_WAIT=30m`: the longest a command waits before it runs anyway
- `CHILL_DISABLE=1`: turn chill off
