# chill

Keep your computer cool while AI agents build.

When several agents work at once, they start `xcodebuild`, `./gradlew`,
`cargo test` or `npm run build` at the same moment: the computer overheats, every build crawls, and two agents fight
over the same simulator. chill puts those builds in line. Heavy builds wait for
their turn, as many run at once as your memory and temperature allow, and each
simulator or emulator serves one build at a time. Commands run unchanged. An
agent also can't turn on more simulators and emulators than the computer has
memory for.

## Install

```sh
claude plugin install chill --marketplace yerass11/chill
```

In Codex: `codex plugin marketplace add yerass11/chill`, then install chill from
`/plugins` and trust its hooks in `/hooks`.

## What the plugin does

- **SessionStart hook** (`bin/chill-hook session`): the first time, it downloads
  the `chill` binary for your computer from this repository's GitHub releases
  (`https://github.com/yerass11/chill/releases`), checks it against the SHA-256
  checksum written in `bin/chill-hook`, and installs it in `~/.chill/bin`. It
  adds that folder to the session's PATH.
- **PreToolUse hook on Bash** (`bin/chill-hook hook`): before each shell command,
  `chill hook` reads the command. If it starts a heavy build (`xcodebuild`,
  Gradle, `swift build`, `flutter`, `fastlane`, `react-native`, `expo`) and the
  machine is busy, it waits for a free slot, then the command runs exactly as
  written. Other commands and small jobs pass at once. It never rewrites or
  approves a command, and on any error the command runs. In Claude Code only:
  after a wait of 15 seconds it tells the agent what the command waited for, and
  a command in the background that has waited that long is sent back once, to be
  started again with `chill wait <ticket>;` in front, so that the agent can go on
  working.
  One more case for every agent: a command that would turn on more simulators and
  emulators than the limit (`simctl boot`, `emulator -avd`, tests on a simulator
  that is off) isn't run, and the agent is told which are on and which one it may
  turn off. chill itself never turns them off.
- **PreToolUse hook on the simulator panel** of the Claude app
  (`mcp__Claude_Code_iOS_Simulator__control`): the same limit, and a note of which
  chat uses which simulator.
- **PostToolUse hook on Bash** (`bin/chill-hook done`): after each shell
  command, `chill hook-done` gives back the turn of a build command that has
  ended, so a quick build doesn't hold its place until the turn expires. It
  never changes the command's result.
- **Skill** `chill`: tells the agent about `chill`, `chill status`,
  `chill tidy`, `chill stats` and `chill run`.

`chill` on its own shows what holds memory after builds, and `chill tidy` shuts
down simulators, emulators and Gradle daemons that nothing uses. Nothing is shut
down on its own, unless you set `CHILL_TIDY=1`: then idle Gradle daemons stop
when memory is short before a build.

## Data

chill reads the list of running processes on your computer to see which builds
run, and keeps its queue, a short history of waits (build commands and wait times), how
much memory builds took, which simulators and emulators agents used in the last
day and from which chat or folder, and totals for `chill stats` in `~/.chill`. Nothing leaves your computer: the only network access is
the binary download above. There is no telemetry.

## Settings

- `CHILL_MAX=N`: allow N builds at once (default: about one per 12 GB of memory, fewer when the computer is hot)
- `CHILL_MAX_DEVICES=N`: allow N simulators and emulators to be on at once (default: one per 12 GB of memory, at least 2; 0: any number)
- `CHILL_MAX_WAIT=30m`: the longest a command waits before it runs anyway
- `CHILL_TIDY=1`: stop idle Gradle daemons when memory is short before a build
- `CHILL_DISABLE=1`: turn chill off

macOS and Linux. MIT license. Source and full documentation:
https://github.com/yerass11/chill
