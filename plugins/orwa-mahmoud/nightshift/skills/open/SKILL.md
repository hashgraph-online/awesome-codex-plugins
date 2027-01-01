---
name: open
description: Open the Nightshift app in the browser at this project, or at one of its plans; starts no shift.
license: MIT
metadata:
  internal: true
---

Open Nightshift's app for the owner, at the host-opened project or at the waiting plan they name. One app
serves all their projects: when it is running already, this opens that one. Opening a page starts no work.

Resolve `$NIGHTSHIFT_PLUGIN_ROOT` to the copy this host installed, as an absolute path:
`${CLAUDE_PLUGIN_ROOT}` on Claude Code, `${CURSOR_PLUGIN_ROOT}` on Cursor, `$PLUGIN_ROOT` on Codex when
set, otherwise the plugin folder this skill was loaded from, which holds `skills/open/SKILL.md`. A copy
another host installed is the wrong runtime. Run the command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"`; on native Windows that is
`& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"` in the PowerShell tool. `ns bind` prints the project it
finds from this folder.

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" ui --project .
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" ui --project . --plan "<name>"
```

`.` is the project's folder: run it from there. When the project is not set up, leave `--project .` out, and
the app opens at the owner's projects.

Run one of them **as a background command**: when no app is running it becomes the app's server and stays
until it is stopped. It opens the browser by itself; read what it printed once it has. It adds a project the
app does not list yet.

**The link it prints signs one browser in, once.** Never put that link, or the key it prints, in your reply, a file, a
log or a message. Say that the app is open and at which address, without what follows the `?`. When no browser
opened, tell the owner to run the same command in their own terminal, where the link is theirs to use.

A refusal says what is in the way, such as an app of another version that is running, and how to go on:
relay it. Outside a shift, never stop an app you did not start.
