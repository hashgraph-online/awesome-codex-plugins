---
name: chill
description: Use when a build seems slow to start, when the user asks why a build waited, what is building right now, what is eating the memory, why the computer is slow or swapping, why a simulator or emulator was not turned on, or wants to free memory held by idle iOS simulators, Android emulators and Gradle daemons. chill queues heavy builds and test runs (iOS, Android, Rust, Go, Docker, web, JS and Python tests) so several agents don't overheat the computer.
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

You don't need to do anything for this to work. Run your builds as usual. Small
jobs, like one test file named by its path, don't wait.

If a command in the background comes back with "this command has not run yet",
run the same command again in the background with the `chill wait N;` that the
message gives in front of it. It then waits for its turn by itself, and you can
go on working.

If your own build is stuck, stop it and start the next one in one command
(`kill <pid>; xcodebuild ...`): it takes over the place of the stuck one.

If something comes back with "this was not run" because too many simulators and
emulators would be on, the message lists those that are. Use one of your own, or
turn off one it says you may, then run it again. Never turn off one that another
chat uses, and don't look for another way to start one more. Turn off your
simulator when you are done with it.

If chill says that your simulator holds too much memory, restart it at the next
pause in your work with it.

## Commands

The binary is at `~/.chill/bin/chill` (on the PATH in Claude Code sessions).

- `chill` shows what holds memory: tools left running after builds, AI agents,
  the biggest apps, and how much `chill tidy` would give back.
- `chill status` shows what runs, for which chat and for how long, what waits
  and how many builds fit at once.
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
- `CHILL_MAX_DEVICES=N`: allow N simulators and emulators to be on at once
  (default: one per 12 GB of memory, at least 2; 0: any number)
- `CHILL_MAX_WAIT=30m`: the longest a command waits before it runs anyway
- `CHILL_TIDY=1`: stop idle Gradle daemons when memory is short before a build
- `CHILL_DISABLE=1`: turn chill off
