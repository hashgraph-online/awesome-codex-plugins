# chill

Keep your computer cool while AI agents build.

When several agents work at once, they start `xcodebuild`, `./gradlew`,
`cargo test` or `npm run build` at the same moment: the computer overheats, every build crawls, and two agents fight
over the same simulator. chill puts those builds in line. Heavy builds wait for
their turn, as many run at once as your memory and temperature allow, and each
simulator or emulator serves one build at a time. Commands run unchanged.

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
  machine is busy, it waits for a free slot, then exits without output so the
  command runs exactly as written. Other commands pass at once. It never
  rewrites, blocks or approves a command, and on any error the command runs.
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
day, and totals for `chill stats` in `~/.chill`. Nothing leaves your computer: the only network access is
the binary download above. There is no telemetry.

## Settings

- `CHILL_MAX=N`: allow N builds at once (default: about one per 12 GB of memory, fewer when the computer is hot)
- `CHILL_MAX_WAIT=30m`: the longest a command waits before it runs anyway
- `CHILL_TIDY=1`: stop idle Gradle daemons when memory is short before a build
- `CHILL_DISABLE=1`: turn chill off

macOS and Linux. MIT license. Source and full documentation:
https://github.com/yerass11/chill
