# macOS

The engine runs on macOS 13 or later.

## Name the app

- `bundleId`: an installed app by its bundle id or its name, such as
  `com.apple.calculator`, `com.apple.Notes`, or `Calculator`. The bundle id
  works in any system language; the name may not. To find a bundle id:
  `osascript -e 'id of app "Calculator"'`.
- `appPath`: a built `.app` bundle, such as `build/MyApp.app`, relative to
  the server's working directory.

```text
open_session {engine: "@e2e-dev/desktop", app: {bundleId: "com.apple.calculator"}}
```

## Set up

The app that starts the server needs two permissions in **System Settings >
Privacy & Security**. That app is the user's terminal, IDE, or coding agent
app, not e2e.

- **Accessibility**, to read and drive apps. Without it, `open_session`
  fails with `ENGINE_FAILURE` and says so.
- **Screen Recording**, for screenshots only.

Only the user can grant them. Ask, name the app to allow, and open the
session again once they have.

## Work in the user's own copy

By default the session launches a fresh copy of the app, with no window the
app saved at its last quit. To work in the copy the user already has open,
with their documents and signed-in accounts, attach to it (`@e2e-dev/desktop`
0.2.0 or later):

```text
open_session {engine: {package: "@e2e-dev/desktop", options: {attach: true}}, app: {bundleId: "com.apple.Notes"}}
```

- Attach only when the user asks you to work in what they have open: you
  read their own data.
- Pass no `launchArguments`: a running copy cannot take them, and opening
  fails with `INVALID_STATE`.
- `close_session` leaves that copy open. With no copy running, the session
  launches one and quits it at the end.
- With several copies running, it attaches to the one in front, and fails
  with `INVALID_STATE` when none is: ask the user to bring one forward.
- A copy with no window open, such as Finder, gets the reopen event that a
  Dock click sends, in the background, and the session opens on the window
  it shows. It gets none while another copy of the app runs, and a menu bar
  app may open none: the screen then holds its status items alone.

## Limits

- Without `physicalInput`, a `ControlOrMeta` shortcut reaches only the app's
  menu bar. A menu item's shortcut works while the item is enabled. In the
  background, an app disables the items that act on a window's content, such
  as Bold, Close, and Save: `press` fails, names the item, and sends nothing
  (before `@e2e-dev/desktop` 0.2.0, it succeeds and nothing happens). Open
  the session with `headed: true` for those. Other shortcuts the focused
  control handles, such as a SwiftUI button's, do nothing, and `press` still
  succeeds; turn on `physicalInput` for those and tell the user first.
- Select All, Copy, Cut, and Paste (`ControlOrMeta+a`, `+c`, `+x`, `+v`)
  work in a text field in the background, from `@e2e-dev/desktop` 0.2.0.
  They never touch the user's clipboard: Copy and Cut keep plain text for
  this session, and Paste inserts what this session copied last; another
  session cannot paste it. To paste the user's own text, `type` or `fill`
  it. Copy and Cut with no text selected, Paste with nothing copied, and
  Copy, Cut, and Paste in a password field fail and send nothing.
- Where `ControlOrMeta+c` and `ControlOrMeta+x` go to the app as keys, as
  in a headed session, they keep the user's clipboard: what they copy can be
  pasted inside the session, and `close_session` puts back what the user
  had, unless the user copied something since (`@e2e-dev/desktop` 0.2.0 and
  later). A Copy menu item or a button in the app that copies still
  replaces it, and a clipboard manager can still record what was copied.
- The arrow keys, alone or with `Shift` or `ControlOrMeta`, move the cursor
  and select text, in the background too.
- The menu bar is not in the tree. Trigger a menu item by its key shortcut.
- A row scrolled out of its list reads as hidden and empty: `getByText` and
  `getByTestId` don't find text or a control inside it until it is on
  screen. Scroll it into view, or sort or search the list, to read it.
- Some apps draw which option is chosen but do not tell the tree. In System
  Settings > Displays, the resolution options are buttons, and none shows
  `[selected]`, `[checked]`, or a value; `isChecked` fails on them. Do not
  take the option marked Default as the one in use. Take a `screenshot`: the
  chosen option is highlighted, and the options are in the same order as
  their buttons in the tree. Choices that tell the tree, such as Light, Dark,
  and Auto in Appearance, show `[selected]`.
- Document apps such as TextEdit, Pages, and Numbers autosave a new
  document, often to iCloud Drive (`~/Library/Mobile Documents/`), while it
  is open. To discard a document you made, close its window, found by the
  title the tree shows, before `close_session`:
  `(await context.waitForScreen({ title: 'Untitled' })).close()` in `run_code`, or
  `ControlOrMeta+w` in a headed session with that window in front. Never
  close a window you did not open. Answer a sheet that asks to save with its
  don't-save or delete button. A document still open at
  `close_session`, or closed by AppleScript with `saving no`, keeps its
  autosaved file: tell the user its path.
- Formatting in a rich text app, such as Bold in TextEdit, does not always
  take, even headed and with the text selected. Read the format back, such
  as the Bold checkbox with the cursor in the text, and say so when it did
  not take.
- A document app, such as TextEdit, may open on its Open dialog. Press
  `ControlOrMeta+n` for a new document.
- Some apps, such as document-based ones, open no window in the background.
  Opening fails and says so; open again with `headed: true`.
- Refused shortcuts: `ControlOrMeta+q`, `ControlOrMeta+Alt+Escape`,
  `ControlOrMeta+Shift+Backspace`.
- An app that runs one copy at a time and is already open makes a fresh
  launch fail, naming that copy. Attach to it, or ask the user to quit it.
- Finder always runs, so a fresh launch of it fails. Attach to it.
