# simreceipt

**Before/after receipts for UI changes in the iOS Simulator.** Built for Claude Code and Codex, works by hand too.

Your agent snaps the simulator before it touches UI code and again after it rebuilds. simreceipt then gives you:

- one image with **before | after | changes**, ready to drop into a PR
- a looping GIF
- a markdown summary with **how much** changed and **where** (top, bottom-left…)
- a loud `NO VISIBLE CHANGE` (exit code 3 with `--expect-change`) when the "fix" never reached the screen: build not reinstalled, app not relaunched, wrong screen

![before | after | changes](assets/demo-receipt.png)

<img src="assets/demo.gif" width="240" alt="before/after GIF">

*Real output from the demo app in [`demo/`](demo): a low-contrast, too-narrow button fixed by an agent. 5.39% of pixels changed, all at the bottom.*

## Install

Needs macOS 14+ and Xcode (it uses `xcrun simctl`, `swiftc`, CoreGraphics and ImageIO; nothing else).

```bash
# Claude Code
claude plugin marketplace add miguelangelxramirez/simreceipt
claude plugin install simreceipt@simreceipt

# Codex CLI
codex plugin marketplace add miguelangelxramirez/simreceipt
codex plugin add simreceipt@simreceipt
```

Just the CLI:

```bash
git clone https://github.com/miguelangelxramirez/simreceipt ~/.simreceipt-src
ln -s ~/.simreceipt-src/skills/simreceipt/scripts/simreceipt /usr/local/bin/simreceipt
```

The first run compiles a small Swift binary into `~/.cache/simreceipt` (a few seconds).

## Use

With the plugin installed, just ask: *"fix the button on the checkout screen and show me a before/after"*. The skill tells the agent to snap before editing, reinstall and relaunch, snap after, compare, and check that the changed region is the one it meant to change.

By hand:

```bash
simreceipt snap before checkout     # app open on the screen you will change
# edit, build, install, relaunch, go back to the same screen
simreceipt snap after checkout
simreceipt compare --expect-change
```

```
checkout: 5.39% changed · bottom (x 48–1158, y 2327–2472 px; 92%×6% of the screen)
  image: .simreceipt/receipt/checkout.png
  gif:   .simreceipt/receipt/checkout.gif
  markdown: .simreceipt/receipt/receipt.md
```

| Command | What it does |
|---|---|
| `snap before\|after [screen]` | Screenshot of the booted simulator. `--device <udid\|name>` when several are booted (or `SIMRECEIPT_DEVICE`), `--delay <s>` to let animations settle. |
| `compare [screen...]` | Builds the receipt for every screen that has both shots. `--expect-change` exits 3 if a screen didn't change, `--include-status-bar` stops ignoring the clock/battery strip, `--open` reveals the folder. |
| `devices` · `list` · `reset` | Booted simulators · captured shots · clear `.simreceipt/`. |

Files go to `./.simreceipt/`, which gets its own `.gitignore` so screenshots never end up in a commit. GitHub needs images uploaded, so drag the PNG/GIF into the PR and paste `receipt.md` around them.

## Limits

- iOS Simulator only. It never boots, shuts down or changes your simulators; it only reads screenshots.
- Pixel diff, not semantic diff: a blinking cursor or a live clock inside your app will show up as a change.
- If the screen size changes between shots (rotation, different device), you get the side-by-side without a diff.

## Repo layout

`skills/simreceipt/` is the skill plus the CLI (`scripts/simreceipt` launcher + `simreceipt.swift`). `.claude-plugin/` holds the Claude Code plugin and marketplace, `codex/` and `.agents/plugins/marketplace.json` the Codex ones (`tools/sync-codex.sh` copies the skill there). `demo/` is the tiny SwiftUI app used for the screenshots, built with plain `swiftc`.

MIT licensed.

---

<sub>Want to annotate on your real iPhone and get the fix reinstalled? → [QUARE](https://getquare.com) (getquare.com, 3-minute demo)</sub>
