---
name: chill
description: Use when a build seems slow to start, when the user asks why a build waited, what is building right now, what is eating the memory, why the computer is slow or swapping, or wants to free memory held by idle iOS simulators, Android emulators and Gradle daemons. chill queues heavy builds and test runs (iOS, Android, Rust, Go, Docker, web, JS and Python tests) so several agents don't overheat the computer.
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

- `chill` shows what holds memory: tools left running after builds, AI agents,
  the biggest apps, and how much `chill tidy` would give back.
- `chill status` shows what runs, what waits and how many builds fit at once.
  Use `chill status --json` to read it in a script.
- `chill tidy` shuts down simulators, emulators and Gradle daemons that nothing
  uses. Run `chill tidy --dry-run` first and ask the user before the real run:
  chill can't see a simulator the user is looking at.
- `chill stats` shows how much memory was given back and how builds took turns.
- `chill run -- <command>` makes any other command, such as a `make` target,
  wait for its turn.

## Settings

Environment variables, set by the user:

- `CHILL_MAX=N`: allow N builds at once (default: from memory and heat)
- `CHILL_MAX_WAIT=30m`: the longest a command waits before it runs anyway
- `CHILL_TIDY=1`: stop idle Gradle daemons when memory is short before a build
- `CHILL_DISABLE=1`: turn chill off
