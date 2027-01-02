---
name: macbox
description: Build, test and interact with native iOS, React Native and Expo apps on a remote Mac. Use for iOS build, test, and simulator work when this machine can't run Xcode, or when CLAUDE.md or AGENTS.md says to use macbox.
---

# macbox

`macbox` sends this folder to a real Mac, runs Xcode there, and streams the result back.
Each command is one-shot: no TTY, no prompts. The exit code is the answer.
If `macbox` is not installed or not logged in, follow https://api.macbox.ai/guide/ first.

## Commands

```
macbox build                  # build for the iOS simulator
macbox test                   # build, then run tests on a fresh simulator
macbox screenshot shot.png    # launch the last build, wait 3 s, save a picture
macbox status                 # minutes left, your Mac, your last job
macbox logs [job]             # follow a job again after a dropped connection
macbox cancel [job]           # stop a job
macbox run                    # build, launch, keep it running; prints a live link
macbox ui describe            # elements on screen, with ids and frames (points)
macbox ui tap --id X          # or --label X, or x y
macbox ui type <text> | swipe x1 y1 x2 y2 | button home | screen out.png
macbox stop                   # end the running app
```

To check a flow works, `run`, then `ui describe` and act on what it shows; repeat.
Share the live link privately with the user. Stop the session when finished.

To verify a UI change and show the user pictures of it, use the macbox-verify skill. Use it when
they ask, or when CLAUDE.md or AGENTS.md says "Automatic UI checks: on".

Flags: `--scheme`, `--workspace`, `--project`, `--device "iPhone 17 Pro"`,
`--only-testing Target/Class/test`, `--wait 5`, `--build <id>`, `--include path`,
`--json`, `--dry-run`. See `macbox help`.

## Exit codes

- `0` it worked.
- `1` the build or tests failed. Read the errors, fix the code, run again.
- `2` bad usage, or a problem on this machine.
- `3` macbox's side or the account (no minutes, Mac offline). Don't retry in a loop; tell the user.

## Rules

- The key may already be set (`MACBOX_API_KEY` or `~/.macbox/config`): run `macbox status` before asking. Never ask for secrets in chat.
- For local sign-in, run `macbox login`. Have the user check the code before approving in their browser. In a noninteractive shell, rerun the command after approval.
- `macbox test` prints `PASS name` / `FAIL name` per test, plus failing log lines.
- `macbox screenshot` launches the last build (builds first if none); `--wait 6` for slow apps.
- Use `--json` for NDJSON ending in a `{"t":"result",...}` line.

## What gets sent

- Review `macbox build --dry-run` before uploading. Check ignored `.xcconfig` files for secrets. Remote jobs use [Mac minutes](https://macbox.ai/#pricing).
- Files git tracks (submodules too), new files git doesn't ignore, and `.xcconfig` files.
- Git history, dependencies such as `Pods` and `node_modules`, and `.env` and `.env.*` files are excluded by default. Keep credentials outside the checkout. [Upload rules](https://macbox.ai/docs/projects/#review-the-upload).
- Pods, Swift packages, and XcodeGen projects are resolved on the Mac.
- No git history or tags on the Mac. `--dry-run` lists what is sent.

## Setup scripts

A step Xcode needs first (download frameworks, copy a template config) goes in
`.macbox/setup` (bash, repo root). It runs on the Mac before builds, again only when
it changes; its output stays there. Fetch big binaries here, don't `--include` them.

## Limits

- Run native iOS, React Native and Expo apps in the simulator. React Native and Expo need a root-level `package.json` and lockfile. Rebuild after JavaScript edits. Flutter and physical device testing are unsupported.
- `macbox build --device-build` exports an unsigned iPhone build. For [TestFlight](https://macbox.ai/docs/testflight/), experimental `macbox sign` runs locally on Linux for a single app with basic entitlements. Never upload signing credentials. Upload the IPA to Apple separately.
- Native macOS apps support unsigned builds and tests only.
- Remote builds cannot use your local SSH keys or `~/.netrc` for private packages.
