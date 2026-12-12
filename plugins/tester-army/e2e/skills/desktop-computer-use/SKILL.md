---
name: desktop-computer-use
description: Operates native desktop apps on this computer for the user through the e2e MCP server, with no e2e project or config. Opens an app, reads its controls as text from the accessibility tree, clicks, types, and presses keys, and reads results back, without screenshots and, in most apps, with the user's mouse and keyboard left free. Use when asked to open, use, or control a desktop app (a calculator, a notes or settings app, a native app the user built), to do a task in one, or to read something from one. Not for web pages in a browser, or for content an app draws on a canvas, such as a spreadsheet grid.
---

# Use desktop apps with e2e

The e2e MCP server drives a native app on this computer through the OS
accessibility tree, with the `@e2e-dev/desktop` engine. The screen comes back
as text, one line per control with an id, and an action goes to a control,
not to a point on the screen. No screenshot is needed to find a button, and
in most apps the session runs in the background, so the user's pointer and
keyboard stay free. The OS reference names the apps that come to the front.

You need no e2e project and no config: `open_session` names the engine and
the app.

## When to use it

Use it for a task in a native desktop app on this computer: compute
something in a calculator, change a setting, read a value from an app, fill
in a form in an app the user built.

Do not use it for:

- A web page or web app. Open it in a browser session instead:
  `open_session {engine: "@e2e-dev/web", app: {url: "https://example.com"}}`.
- An Electron app (Slack, VS Code, Discord) or another app that draws its
  window as web content. The tree shows little or nothing of it, and this
  skill does not cover it yet.
- Content an app draws itself: a spreadsheet's cell grid, a design or
  drawing canvas, a map, a game. The tree does not list it, and typing into
  it is refused. Say so to the user, and use the app's own scripting
  interface if the user agrees to it.
- An OS the engine does not support. Only the OSes in
  [OS references](#os-references) work; on any other, opening the session
  fails.
- Writing a test of a desktop app. That is the `e2e` skill's job.

## Set up

1. **The server.** Look for `open_session` among your tools
   (`mcp__e2e__open_session` in Claude Code). The e2e plugin for Claude
   Code, Codex, and Cursor registers the server. Without it, ask the user
   before you change their config, then register it for every directory,
   since there is no project:

   ```bash
   claude mcp add --scope user e2e -- npx -y e2e mcp
   ```

   Codex reads `[mcp_servers.e2e]` with `command = "npx"` and
   `args = ["-y", "e2e", "mcp"]` from `~/.codex/config.toml`. The tools load
   in a new session.
2. **The engine.** The first `open_session` fails with
   `ENGINE_NOT_INSTALLED` and names the command that installs the engine
   once for every directory. Run the command from the error, which uses
   the server's version for both pins in
   `npm install --prefix ~/.e2e/engines @e2e-dev/desktop e2e@<version> @e2e-dev/core@<version>`.
   Ask the user to run it if your sandbox blocks it. Then open again.
   If an import from `~/.e2e/engines` fails, run the refresh command from
   the error; if the server is older than `e2e` 0.27.0 and omits one,
   update the MCP server first, then rerun the pinned install command with
   the server's `e2e` version and restart the MCP server before opening
   again. To update the engine, use `@e2e-dev/desktop@latest` in the same
   command.
3. **The OS.** Read the reference for this OS for its permissions and limits.
   When `open_session` fails with `ENGINE_FAILURE`, its message names what is
   missing. In an e2e project whose config has a desktop target,
   `npx e2e doctor` checks the same things; it needs a config, so in a
   directory without one, the `open_session` error is the check.

## Open the app

```text
open_session {engine: "@e2e-dev/desktop", app: {bundleId: "<app>"}}
```

How to name `<app>` (`bundleId` or `appPath`) depends on the OS: see its
reference.

- The session launches a fresh copy of the app and quits it at
  `close_session`. A copy the user already has open is left alone, unless
  the OS reference lists `attach`.
- The app stays in the background. Pass `headed: true` when the user wants
  to watch or keep the app, when opening fails because the app opened no
  window in the background, or when you will edit a document: format text,
  save, or close it. An app may turn off those commands while it is in the
  background. On macOS, Select All, Copy, Cut, and Paste work in a
  focused text field in the background, with the limits its reference lists. `headed` brings the app to the front, and the user's pointer
  stays free; tell the user that their typing goes to that app while it is
  in front.
- To pass engine options, write `engine` as an object:
  `{engine: {package: "@e2e-dev/desktop", options: {physicalInput: true}}, app: {...}}`.
  `physicalInput` brings the app forward and moves the user's real pointer
  and keyboard: use it only for what fails without it, and tell the user
  first.

## Work in the app

1. `call {tool: "observe"}` lists the window, one control per line:
   `#n14 button "4" testid="Four"`. Names follow the user's language; a
   `testid` does not, so prefer it in code. On a large screen, hidden nodes
   and long runs of like nodes, such as the rows of a list, are counted on
   one line each, and `observe` again shows the same. Read them in
   `run_code`, such as `screen.getByRole('row').allTextContents()`.
2. When you know the steps, do the task in one `run_code`. It runs
   JavaScript with `screen`, `expect`, and `desktop` in scope, and shows
   what you `return`:

   ```js
   await screen.getByRole('textbox', 'Search').fill('quarterly report');
   await screen.getByRole('button', 'Search').tap();
   return await screen.getByRole('row').allTextContents();
   ```

3. When you need to see each step, act one control at a time:
   `call {tool: "tap", args: {target: "n14"}}`. Each action reports what
   changed on the screen; `observe` again only for nodes it did not list.
4. Press keys by their portable names: `ControlOrMeta+a`, never `Cmd` or
   `Ctrl`. `Meta` is the OS key. Shortcuts that quit, lock, or log out are
   refused; `close_session` ends the app.
5. The app's menu bar may not be in the tree, so you cannot tap a menu
   item. Press the item's key shortcut instead, such as `ControlOrMeta+n`
   for a new document. The OS reference says which shortcuts reach the app:
   on Windows, a shortcut needs `physicalInput`.
6. Typing with no target goes to the focused field: tap the field first.
   Text typed key by key passes through the app's autocorrect, which can
   change it; `fill` sets the text as written. Read it back either way.
7. A long list or table, such as every process or every file in a big
   folder, can show only the rows on screen, and its line then counts the
   rest: `#n3 tree (1125 more out of view)`. Never rank or
   count the rows of one screen as if they were the whole list. Sort the
   list by its column header, or narrow it with the app's search field or a
   filter, then read the rows on screen, and scroll for more. A snapshot
   reads at most a few thousand controls, so a window can still be read
   only in part: `screen.tree()` then ends with a line that starts
   `[observation truncated`, and a locator fails saying the window was read
   only in part. Never count, rank, or search the rows of a partial read.
8. Take a `screenshot` only for what the tree does not show, such as a chart
   or a picture.
9. Report what you read from the app, not what you expected it to show.

## Finish

Call `close_session` when the task is done, and give the user the result in
your reply: closing quits the app the session launched. Keep a session open
only when the user asks to keep the app open, and open that session with
`headed: true` so its window is in front: an app in the background shows the
user nothing. An open session closes, and quits the app it launched, after
30 idle minutes, after 4 hours in all, or when your client exits: tell the
user so.

## When it fails

| Error | What to do |
| --- | --- |
| `ENGINE_NOT_INSTALLED` | Run the install command the message names, once, then open again. |
| `ENGINE_FAILURE` at open | The message names the cause: a missing permission, no app by that name, or no window. Fix it as the OS reference says. |
| `INVALID_ARGUMENT`: a config file exists | The server runs in an e2e project, where `engine` is refused. Open a desktop target of that config if it has one; otherwise tell the user the server must start outside the project. |
| `ACTION_FAILED`: no field has keyboard focus | Tap the field, then type. |
| `ACTION_FAILED`: a menu item is disabled while the app is in the background | Nothing was sent. Ask the user to bring the app's window to the front, then press again. Close and reopen with `headed: true` only when nothing in the app would be lost: closing quits the app. |
| `UNSUPPORTED_CAPABILITY` | The engine cannot do that on this OS, or not without `physicalInput`. The message and the OS reference name another way. |

## OS references

Read the one for the OS you run on. Each says how to name an app, what to
set up, and what does not work.

| OS | Read |
| --- | --- |
| macOS | [references/macos.md](references/macos.md) |
| Windows | [references/windows.md](references/windows.md) |
