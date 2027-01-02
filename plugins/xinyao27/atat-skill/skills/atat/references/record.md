## `atat record` — film a demo or record the desktop

For a scripted single-window demo, `prepare` stages one app window and tells you what is on
screen, then `compose` performs the plan you wrote against that stage while recording that
window. For an ordinary desktop recording — including cross-app workflows — `start`,
`status`, `pause`, `resume` and `stop` run the app's recorder directly under a session ID.

### Ordinary desktop recording

```sh
atat record start --display main [--include-atat] [--studio]
atat record status --id <session-id>
atat record pause --id <session-id>
atat record resume --id <session-id>
atat record stop --id <session-id>
```

`start` also accepts `--rect x,y,width,height` in top-left screen points instead of `--display main`. `--include-atat` admits AtAt's product windows into the frame — the Orb with its Composer, Preview card and follow-up chat, the `/` skill picker, the Selection bar, the dictation bar, the clipboard shelf, the TabTab correction pill, Quick Access and the Image and Video Editors — while toasts, the recording toolbar, capture chrome and every other AtAt window stay out. The app owns the take independently of the CLI connection: `atat record cancel` stops the in-progress take, the session ID remains queryable after completion within the running app, and repeating `stop` for that ID returns its recorded file list. This slice does not create a project file or rendered export.

### Film a feature you drive

When you operate the app yourself — with computer use or any other way of clicking and
typing — AtAt only stages and records; it never acts for you. The result is meant to drop
straight into a launch video.

```sh
atat record start --app "Notes" --size 1600x1000 [--margin 48] [--include-atat]
# … operate the app …
atat record stop --id <id> --polish --export video [--max-idle 0.4] [--no-ui]
```

`start --app` opens or activates the app, resizes its front window to `--size` (default: its
current size, fitted to the screen), centres it on the main display, and records the window
plus `--margin` points of desktop at 60 fps with no baked-in cursor. It answers
`{"id", "state", "app", "window", "stage"}`: `stage` is the recorded rectangle in screen points.
Anything you do outside `stage` is not filmed. The window goes back where it was when the
take ends — through `stop`, `cancel`, the user's Stop button, or the system.

`stop --polish` keeps the unedited recording and adds a polished cut:

- Stretches where nothing happened — no click, scroll or key, and nothing changing on screen —
  are cut down to `--max-idle` seconds (default 0.4). Your screenshots and thinking between
  actions disappear; an answer streaming in, a page loading, an animation playing are kept.
- Your pointer is redrawn as smooth glides between the places you clicked, scrolled or
  stopped on purpose, so a computer-use pointer that jumps reads as a hand on a mouse.
  The editor adds click zooms.
- AtAt builds a Video Editor project and opens it unless `--no-ui`; `--export video` also
  writes the edited cut (drawn pointer and zooms; Free plan exports carry a small AtAt mark —
  `watermarked` says which you got).

```json
{"id": "…", "state": "…", "files": ["/…/Recording.mp4"], "video": "/…/Recording.mp4",
 "polished": "/…/Recording-polished.mp4", "duration": 94.3, "polishedDuration": 21.8, "cuts": 17,
 "project": "/…/Recording-polished.atatproject", "export": "/…/Recording-polished-edited.mp4",
 "watermarked": false, "warnings": []}
```

`--polish` only works on a take started with `--app`; on any other take it is
`invalid_arguments` and the take keeps recording.

How to make the footage good:

1. **Understand the feature before you film.** Read how it works (for AtAt's own features, the
   homepage at atatapp.com), write the steps a viewer should see, and do a dry run without
   recording. Filming is for the run you already know works.
2. **Set the stage, then start.** Close what should not be seen, open the document or page the
   demo starts from, and dismiss popups. For an AtAt feature (typing `@@`, the Composer, an
   answer, the selection bar) add `--include-atat` or its panels will be missing.
3. **Type in plain letters.** Before typing with simulated keys, switch the keyboard to an
   ASCII input source such as ABC: an input method like Pinyin turns your keystrokes into
   candidate words, in the app and in AtAt's Composer alike. Switch it back afterwards.
4. **Act like a person.** Move the pointer onto a control before clicking it, type at a normal
   pace, and leave a second after each visible result before the next action. Take as long as
   you need between actions: that time is cut.
5. **One task per take**, short enough to follow. Stay inside `stage`; never move the window.
6. **Check before you hand it over.** Look at a few frames of `export` (or `polished`) — the
   start, each result, the end — for a wrong screen, an error dialog, or private information.
   Re-film rather than ship a take with a mistake in it.
7. **Ask the user to keep their hands off** the mouse and keyboard while you film: their input
   is recorded and counts as action, and they may be using the same Mac.

### 1. `atat record prepare`

```sh
atat record prepare --app "Notes" --size 1280x800   # optional: --url <url>, --no-isolate
```

Opens the app if it is not running, moves its front window onto a separate virtual display
(unless `--no-isolate` or the system refuses), resizes it to `--size`, loads `--url` in a
browser window, and answers with everything you plan against. That window is pinned for the
take: every beat acts on it, only it is recorded, and it goes back where it was afterwards.
If `--url` cannot be opened, `prepare` fails and puts the window back.

```json
{"snapshotId": "…", "app": "Notes", "isolated": true,
 "window": {"x": 1600, "y": 180, "width": 1280, "height": 800},
 "screenshot": "/…/prepare-….png",
 "refs": [{"ref": "r4", "role": "AXButton", "name": "New Note",
           "frame": {"x": 1640, "y": 200, "width": 28, "height": 22}, "realInput": false}],
 "notes": []}
```

- **Read the screenshot first, then the refs.** The screenshot shows what is actually on
  screen; the refs tell you which controls you can press. If `screenshot` is `null` because
  AtAt could not capture the window, do not pretend you saw it; use the refs only if enough
  context is visible in them, or stop and ask the user.
- `refs[].ref` is valid **only for this `snapshotId`**. `compose` refuses a plan whose
  `snapshotId` does not match, and re-running `prepare` replaces the stage — one prepared app
  at a time, used immediately. Copy actual ref strings from the returned array; `r4` and
  `snapshotId: "from prepare"` in examples are placeholders, not values to submit.
- `refs[].frame` is in points, top-left origin. If a ref's handle goes stale, AtAt re-finds it
  only when exactly one control in the window has the same `role` and `name`; otherwise the
  beat fails rather than press a look-alike. `realInput: true` marks a page element with no
  Accessibility handle: pressing it takes the real pointer, at the element's position read
  again at that moment.
- Field `name`s come from labels and placeholders, never from what a field contains: the
  text inside text fields and web editors is not read, and password fields are left out.
- `notes` tells you what was given up: filming on the main display instead of an isolated one,
  or a browser that will not share page elements (the user can allow JavaScript from Apple
  Events in the browser's Develop menu). Mention it to the user when it matters.
- If the stage looks wrong — wrong window, wrong page, a dialog in the way — run `prepare`
  again rather than planning around it.

### 2. `atat record compose`

```sh
atat record compose plan.json         # optional: --no-ui, --export video|gif
```

AtAt performs the beats in order while recording a Studio Mode video (60 fps, no microphone or
system audio, no baked-in cursor), puts the window back, and opens the project in its Video
Editor unless `--no-ui`. The pointer and click-driven zooms live in the project/edited video,
not in the unedited `video` file.

```json
{"project": "/…/Recording.atatproject", "video": "/…/Recording.mp4",
 "duration": 14.2, "beats": 9, "isolated": true, "export": "/…/Recording-edited.mp4"}
```

- Only the pinned window's pixels are recorded — plus a sheet you open on it, which AtAt
  adds to the recording — never other apps, the desktop or AtAt's own panels. If that window closes or minimizes, or another window of the app takes focus (a new
  document, a Find panel, an alert window — a sheet on the pinned window is fine), the take
  stops with `take_failed` instead of acting on something it isn't filming. Plan demos that
  stay in one window.
- `warnings` also lists steps that ran without any visible change (focus, values, controls,
  windows). They are not failures — a Copy button changes nothing on screen — but check those
  moments in the video before handing it over.

- `project` is the `.atatproject` to hand the user, and it is what opens in the editor. It is
  `null` if AtAt could not build the project after the recording succeeded — then
  `warnings` says so and `video` is still there. Never report a `project` you did not receive.
- `export` appears only with `--export`. `--export video` produces the edited cut with the
  drawn pointer and zooms; `--export gif` converts the unedited recording into a plain
  animated GIF (15 fps, up to 960 px wide, loops) with neither. `warnings` says that when it
  applies. The separate `video` field is always the unedited MP4.
- `--export` works on every plan. On the Free plan the exported video or GIF carries a small
  AtAt logo mark in the corner; AtAt One (a plan or the preview) exports clean.
  `watermarked` (present with `export`) says which one you got — trust it over the plan. If the export itself
  fails, the available project/video paths are returned in `detail` with
  `exportFailed: true`.

### The plan

```json
{
  "snapshotId": "from prepare",
  "beats": [
    {"ref": "r4"}, {"pause": 0.6},
    {"type": "Groceries for Sunday\nApples\nBread"}, {"pause": 1.5}
  ],
  "expectedFiles": ["~/Desktop/groceries.txt"]
}
```

Beats run in order; each beat is one of:

| Beat | Does |
| --- | --- |
| `{"ref": "r4"}` | glide to that control and press it: buttons, links, tabs, menu items, rows and cells; a text field gets focus |
| `{"find": {"name": "Sign In"}}` | find a control in the window **now** by exact name (case-insensitive) and press it; `"role": "AXButton"` narrows it, `"index": 2` picks the second match (default 1) |
| `{"type": "text"}` | type into the focused field, one character at a time at a human pace; `\n` presses Return |
| `{"key": "cmd+s"}` | one keystroke: `cmd`/`shift`/`alt`/`ctrl` plus a letter, a digit, `return`, `tab`, `space`, `delete`, `escape`, an arrow, `home`, `end`, `pageup`, `pagedown`, or `, . / = -` |
| `{"pause": 1.2}` | hold still, 0–30 s |
| `{"scroll": {"by": 600}}` | scroll the window down 600 points (negative scrolls up), in small steps |
| `{"scroll": {"ref": "r30"}}` | scroll that control into view |
| `{"open": "https://…"}` | load a URL in the prepared browser window and wait for it; the beat fails if the browser refuses or the page is still loading after about 10 s |
| `{"point": {"x": 640, "y": 360}, "action": "click"}` | a real click at a screen point; `"action": "doubleClick"` clicks twice |
| `{"handoff": "Sign in to your account"}` | pause filming and let the person do this step |

Rules for a plan that works:

- **Prefer `ref`.** An Accessibility-backed ref presses the control without taking the user's
  mouse, but a page-only ref marked `realInput: true` uses a real click. `point` is a last
  resort for something no ref covers (a canvas, a hover menu) — measure it from `refs[].frame`
  or the screenshot, never from memory.
- **Use `find` for what does not exist yet.** The ref table is a snapshot; a page loaded after
  an `open`, or a dialog opened by an earlier beat, has no refs. `find` reads the AX tree
  again, and in a browser supplements it with currently visible page elements when Apple
  Events JavaScript is allowed. Use the exact accessible name you expect; if it is missing,
  the take fails instead of guessing a different button.
- **Real pointer and keyboard beats run without asking.** A `point` beat, a ref to a page
  element with `realInput: true`, a `find` beat in a browser, and every `type` or `key` beat
  move the real pointer or keyboard, so tell the user not to touch them during the take.
  Only presses that act for the user — send, delete, pay, submit, or a control outside the
  prepared app — open an approval dialog first; declining it is `needs_approval`.
  Coordinate clicks must stay inside the prepared window and are hit-tested before each
  mouse-down; an overlapping window from another app stops the take. Unclassified targets
  and keys that may submit or delete ask too. Newlines are inserted through AXSelectedText only in a writable multiline
  text field; failed insertion never falls back to unapproved Enter. Other Return/Enter
  input follows the action approval rule.
- **`type` refuses password fields and Secure Input.** Give those steps to the user with
  `handoff`. Do not put passwords or one-time codes anywhere in a plan.
- **`handoff` is for what you cannot do**: signing in, a captcha, choosing a file. Filming
  pauses and the user gets a "your turn" prompt; their work is not recorded, and only Hand
  back resumes it (the user's own pause/resume shortcut does nothing during a take). On a
  virtual display, AtAt moves the window back so the user can reach it, then restores it when
  they hand back. The user can also stop the take there → `handoff_cancelled`; check `detail`
  for any footage saved.
- **Pace it for a viewer.** After each visible result give a `{"pause": …}` of 0.6–1.5 s. The
  take already opens with a moment of stillness and holds at the end.
- **One task per demo.** Keep it short enough that a viewer can follow it.
- `expectedFiles` (optional; relative paths resolve against your working directory, `~` is
  expanded) are checked after the take. Use it when the demo is supposed to save something; a
  missing file fails the take as `take_failed` with the project still delivered.

`atat record cancel` stops a take that is running in another shell, discards a stage you no
longer want, or throws away a `record start` recording without saving it (its status becomes
`cancelled`), and answers `{"cancelled": true}`. Stop — this command, the Stop button, or
interrupting the `compose` command itself — halts the step in progress immediately (typing
stops mid-word, a pending click never lands) and the take ends as `take_failed`.

One `prepare` or `compose` runs at a time; a second one meanwhile is `busy`. A demo films with its own recorder, so it works while `atat record start` or
the user's own recording is running (that take can film you making the demo); with both
running, `atat record cancel` stops the demo first and `record stop --id` ends the take. A `compose` that
is refused before filming (`needs_approval`, a stale or invalid plan) keeps the stage, so you
can fix the plan and compose again; once filming starts, the stage is used up.

### If a take fails

For a failed beat, AtAt stops, keeps any footage it successfully saved, holds the last frame
to the moment it stopped, puts the window back, and clears the stage. `take_failed` or `handoff_cancelled` can return `detail.beat` (the step),
`detail.screenshot` (when a failed beat could be captured), and `detail.project` /
`detail.video` (when saved). An early failure may have none of these. `busy` means another
take was already running; it does not include a take to inspect.

Then: look at `detail.screenshot`, fix that beat (usually a wrong ref, a control that moved, or
a step that needed a `find`), **run `atat record prepare` again** — the old refs and
`snapshotId` are dead — and ask the user before refilming. Say what you changed.
