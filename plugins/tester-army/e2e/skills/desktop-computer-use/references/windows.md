# Windows

The engine runs on Windows 10 or later, on x64, from `@e2e-dev/desktop`
0.2.0. If an older engine fails `open_session` with `UNSUPPORTED_CAPABILITY`,
update the MCP server first if it is older than `e2e` 0.27.0, then run
`npm install --prefix ~/.e2e/engines @e2e-dev/desktop@latest e2e@<version> @e2e-dev/core@<version>`
with the server's version for both pins.

## Name the app

- `bundleId`: an installed app by its executable's name, with or without
  `.exe`, such as `mspaint` or `notepad`. The engine looks it up as the Run
  dialog does: under App Paths in the registry, then on `PATH`.
- `appPath`: an `.exe`, such as `build/MyApp.exe`, relative to the server's
  working directory.

```text
open_session {engine: "@e2e-dev/desktop", app: {bundleId: "mspaint"}}
```

## Set up

Windows asks for no permission. The server must run in a signed-in desktop
session, not as a service.

## Which apps work

- The engine takes the first window of the process it launched, or of a
  process that one started. A launcher that shows a splash screen of its
  own, or starts an updater with a window, is taken for the app.
- An app that another process opens for the launcher, such as a packaged
  Store app, may show no window the engine finds, and opening fails.
  Win32 and Windows Forms apps work best.
- The session cannot attach to a copy the user already has open: `attach`
  fails with `INVALID_CONFIG`. A fresh copy is launched, with whatever
  windows the app restores on its own.

## Limits

- Win32 and .NET Framework Windows Forms controls are driven through their
  window messages, so the app stays in the background. WPF, WinUI, and .NET
  8 Windows Forms apps are driven through UI Automation and can come to the
  front.
- A shortcut with a modifier (`ControlOrMeta+s`, `Alt+f`) needs the real
  keyboard. Without `physicalInput` it fails with `UNSUPPORTED_CAPABILITY`
  and sends nothing. `Shift` with a letter types the capital letter.
- `ControlOrMeta` is Control and `Meta` the Windows key.
- A Copy or Cut replaces the user's clipboard, and `close_session` does not
  put it back. Tell the user before you copy.
- Refused shortcuts: every shortcut with `Meta`, `Alt+F4`, `Alt+Tab`,
  `Alt+Escape`, `Control+Alt+Delete`, and `Control+Shift+Escape`.
- A long list is read item by item, off-screen rows too, and its line
  carries no `more out of view` count. A window with a very long list can
  then be read only in part, and a locator in it keeps failing until the
  list is shorter: filter it with the app's search field. Sorting only
  moves the rows you want into the part that is read.
