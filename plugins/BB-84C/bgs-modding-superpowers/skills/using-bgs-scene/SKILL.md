---
name: using-bgs-scene
description: Use when an agent needs to SEE a Bethesda scene it is working on through xEdit — render one cell or a handful of records to a PNG, move the camera around a resident scene session, or confirm that an in-memory xEdit edit actually shows up in the render (before/after comparisons included). Triggers - "render this cell", "what does this record look like", "screenshot the scene", "look_at this object", "did my edit change the visuals", "before/after render", "scene_view", "scene_start".
---

# Using bgs-scene

`bgs-scene` is the DSH/OpenCode MCP that turns a **live xEdit session** into a rendered picture. It reads CELL/REFR records over the xEdit daemon pipe, exports a scene package, and renders it with the Godot worker. The xEdit daemon is the source of truth; the renderer never opens plugins itself.

Two entry points, pick by task shape:

| Task | Tool | Shape |
|---|---|---|
| One look at a cell or a few records | `scene_view` | one call in, one PNG out, worker closes afterwards |
| Explore, move the camera, iterate on edits | `scene_start` | resident `sc_…` session, then `scene_camera` / `scene_capture` / `scene_apply_records` / `scene_close` |

Everything is zero-configuration once you pass the xEdit **session id** (`xs_…`): the daemon pid, game, Data directory, plugins list, frozen assets and the materialization cache all come from that session.

## When To Use

- "What does this cell look like?" — inspect a `CELL` record, e.g. an interior.
- "What does this object look like?" — inspect one or more `REFR` records.
- "I changed something in xEdit — did it actually change the picture?" — render before, edit in memory, render after with the same camera.
- "Compare two mod states" — take the same camera on both sides and compare the PNGs (hash them, do not eyeball file size).
- "Show me around the room" — resident session plus camera moves.

## Do Not Use It For

- Reading or editing records without caring about visuals — use `xedit-automation` / `xedit_read_record` / `xedit_call` directly.
- Outdoor worldspaces, LAND terrain, LOD rings, or full exterior cells. Not supported yet (see the support matrix); ask before promising it.
- Anything that must persist. `bgs-scene` never saves plugins. In-memory edits die with the xEdit session.
- MO2 asset-priority questions — that is `mo2_assets_resolve`.

## Prerequisites

1. **The `bgs-xedit` MCP must be up.** `xedit_status({})` must answer (it launches nothing).
2. **The scene MCP must be up.** In DSH the tools appear as `mcp__bgs-scene__scene_view`, `mcp__bgs-scene__scene_start`, …; in OpenCode they are the bare names used below. Same tool, same arguments.
3. **If `scene_view` / `scene_start` are missing from your tool list**, do not hand-roll the worker CLI and do not assume the renderer is absent. The `bgs-scene` MCP server is not registered in this profile's plugin tree. Diagnose in this order:
   - `dsh --profile <profile> --dump-config | Select-String 'bgs-scene'`: if the row is missing or the dump prints `patch: entry "bgs-scene-mcp" not found`, the overlay bundle is not inserting the server (an overlay may only override rows the base bundle already declares; a new server needs an `insert` entry).
   - Check the profile's installed overlay package (`@local/bgs-dsh-native-all-<tag>`): its `cordis.patch.yml` must contain `{"insert": [{"id": "bgs-scene-mcp", …}]}`.
   - Report both findings to the toolchain owner of the DSH release/overlay build, then continue with the `bgs-xedit` half of the workflow (records can still be read and edited) until the server is registered.

## Standard Workflow

### 1. Start an xEdit session

Read-only (just looking):

```json
xedit_start({ "launchMode": "stock-read-only", "gameMode": "SkyrimSE" })
```

Editing in memory (needed later in step 5):

```json
xedit_start({
  "launchMode": "stock-owned-edit",
  "gameMode": "SkyrimSE",
  "iKnowWhatImDoing": true
})
```

Where the launch facts come from — pick whichever the host already has:

- **MO2 route** (`"launchMode": "mo2"`, the default): plugins, Data and the xEdit executable come from the MO2 install (`moRoot` / `moProfile`, defaulting to `BGS_MO2_ROOT` / `BGS_MO2_PROFILE`). Use this when the host runs the modpack through MO2 — it renders exactly what the game would load.
- **Stock routes** (`stock-read-only` / `stock-owned-edit`): an owner-attested read-only daemon plus a pinned state dir.

What you must pass on a stock route is only:

| Argument | Required | Default when omitted |
|---|---|---|
| `gameMode` | yes | — |
| `dataPath` | yes | — |
| `launcherPath` | no | the host's trusted `BGS_XEDIT_STOCK_EXECUTABLE` (a shared `xEdit.exe`) |
| `pluginsFile` | no | generated for you: a `plugins.txt` listing the official masters + DLC that exist in `dataPath`, written under the Stock state directory |

The host already sets the trusted executable, the permitted game roots and the state directory (`BGS_XEDIT_STOCK_EXECUTABLE` / `BGS_XEDIT_ALLOWED_STOCK_ROOTS` / `BGS_XEDIT_STOCK_STATE_DIR`) — **do not set those yourself**; if the MCP reports "Host must configure trusted Stock executable…", that is a host configuration problem: report the exact message, do not invent a path. A stock route cannot be combined with `moRoot` / `moProfile`.

If a field is genuinely missing the error names that field (`No dataPath: …`, `No gameMode: …`), so read the message instead of re-sending the same call with random extras.

`xedit_start` returns `sessionId: "xs_…"` and launches in the background. Poll `xedit_status({ "session": "xs_…" })` until `data.status === "ready"`.

**Then call `xedit_session({ "session": "xs_…" })` once.** `xedit_call` refuses with `state_violation: Call xedit_session first` until you do, and `xedit_session` is also where you confirm `consentEnabled: true` for an editing session.

Always pass `session` to every later call. Several sessions can exist (yours and other agents'); omitting it gives `ambiguous_session`.

### 2. Look at the scene

One shot (simplest — use this first):

```json
// a whole cell
scene_view({ "session": "xs_…", "cell": "000133C6" })
// or explicit records
scene_view({ "session": "xs_…", "record": ["Skyrim.esm:0010E323"] })
```

The PNG comes back inline as an image content block (1280×720 by default) plus a receipt (`bgs-scene-view/v1`) carrying the camera, the per-record fields read, the asset stats and the file path. Save/inspect the image before describing it; if your harness cannot display images, pass `out` and read the file path from the receipt.

**Finding the ids to render** (do this instead of guessing):

```json
xedit_find_record({ "session": "xs_…", "editorId": "WhiterunBanneredMare" })          // gets the CELL
xedit_find_record({ "session": "xs_…", "editorId": "CommonTableRound01", "signature": "STAT" })  // or a base object
xedit_find_records_by_pattern({ "session": "xs_…", "signatures": ["REFR"], "file": "Skyrim.esm", "limit": 50 })
```

A REFR placed in a cell is not the same form id as its base object: `scene_view` wants the **REFR** (`FILE:FORMID` of the placed reference). `xedit_read_record` on a REFR returns the record plus a `placement` block (`position` in game units, `rotation` in radians, `scale`) — use it instead of hand-reading the seven DATA leaves; pass a `cell` when you do not care which individual reference you want.

Resident session (when you will iterate):

```json
scene_start({ "session": "xs_…", "cell": "000133C6", "preset": "interior" })
// or
scene_start({ "session": "xs_…", "record": ["Skyrim.esm:0010E323"] })
```

`scene_start` also returns the first frame and the `sc_…` id. Keep that id; every later scene call takes it as `session`.

### 3. Move the camera

```json
scene_camera({ "session": "sc_…", "look_at": "Skyrim.esm:0010E323" })   // frame that REFR
scene_camera({ "session": "sc_…", "orbit": { "yaw": 35, "pitch": 8 } })  // swing around the look-at point
scene_camera({ "session": "sc_…", "orbit": { "distance": 300 } })        // pull back / push in
scene_camera({ "session": "sc_…", "move": { "right": 40, "forward": 60, "up": 0 } })
scene_camera({ "session": "sc_…", "preset": "interior" })                // the hall camera computed for this session
```

Absolute form still works when you need an exact rig: `{ "camera": { "eye": [x,y,z], "look_at": [x,y,z], "up": [0,0,1], "span": 180 } }`, or the flat `eye` / `look_at` (array) / `up` / `span` arguments.

Notes that save a round trip:

- `look_at` as a **string** is a record selector (`"FILE:FORMID"`). `look_at` as an **array** is a camera position. Do not mix them.
- `look_at` keeps the current view direction and distance and only moves the aim, so it is safe to chain after `orbit` / `move`.
- `orbit`/`move` need a previous camera; a fresh session already has one from its first frame.
- Units are world units (Skyrim units: roughly 70 per metre) and degrees. `span` is the vertical view span; keep the session's default unless the shot is too tight or too wide.

### 4. Capture

```json
scene_capture({ "session": "sc_…" })
```

Returns the PNG inline. Hot captures are fast (about 0.6–1.5 s on this host); a **5 s per-frame budget** is the acceptance bar, so a capture that takes tens of seconds means something is wrong (see Errors).

### 5. Edit a record, then push only that record

Game masters are read-only: editing `Skyrim.esm` directly fails with `mutation_not_allowed`. Create a patch plugin in memory, override the record, edit the override:

```json
xedit_call({ "session": "xs_…", "command": "files.create",
  "args": { "fileName": "AgentPatch.esp", "initialMasters": ["Skyrim.esm"] } })

xedit_call({ "session": "xs_…", "command": "records.copy_into",
  "args": {
    "source": { "file": "Skyrim.esm", "formId": "0010E323" },
    "target": { "file": "AgentPatch.esp" },
    "mode": "override", "copyRecordBody": true, "deepCopy": true }
  })

xedit_call({ "session": "xs_…", "command": "elements.set_value",
  "args": { "file": "AgentPatch.esp", "formId": "0010E323",
            "path": "DATA\\Position\\X", "valueType": "f32",
            "value": "76.4065857" } })
```

The receipt of that call reports the daemon's index `locator` (`[3]\[0]\[0]`) **and** the `requestedPath` you passed — map the indices back only if you need them; the name you used is echoed for exactly this reason.

```
```

Two contract details that cost people an hour if missed: `copyRecordBody` needs `deepCopy: true`, and `elements.set_value.value` must be a **string** even for `f32`.

Then tell the resident worker about the change — it re-reads the placement leaves from xEdit and moves only those instances, no re-export:

```json
scene_apply_records({ "session": "sc_…", "records": ["AgentPatch.esp:0010E323"] })
scene_capture({ "session": "sc_…" })
```

Compare with the pre-edit frame by hash (or by reading both images), not by file size:

```powershell
(Get-FileHash before.png).Hash -ne (Get-FileHash after.png).Hash
```

For a pure before/after comparison you can also skip `scene_start` and call `scene_view` twice with the **same explicit camera**, before and after the edit.

### 6. Tear down

```json
scene_close({ "session": "sc_…" })
xedit_stop({ "session": "xs_…" })
```

`scene_close` exits the worker and drops the session. `xedit_stop` closes the daemon. It **refuses while the session has unsaved or pending-shutdown state** (`xedit_dirty` shows it) — `force: true` abandons that state and is never proof of durability. Under `stock-owned-edit` there is no pending save at all: the edits are in-memory and stop discards them (no save dialog, nothing written). If the same Data directory is shared with other agents, stop promptly — a live daemon blocks the next editor on that Data.

## Common Errors

| Error you see | What it means | What to do |
|---|---|---|
| `refused … pid N holds the same Data directory` on `xedit_start` | Another daemon already holds that Data (yours from a previous turn, another agent's, or an adopted session after an MCP restart) | `xedit_status({})` (or `xedit_status({"session":"xs_…"})`) to find the live session, `xedit_stop` the one you own, then start again. Never kill an xEdit process by name. |
| `code: "invalid_frame"`, `sessionClosed: true` on `scene_capture` | The frame had no visible shaded geometry — a camera move or a record edit took everything out of view. The worker closed itself; the `sc_…` session is gone | `scene_camera({ "look_at": "<the record you moved>" })` or `preset: "interior"` first; if the session is already closed, `scene_start` again. For edits, keep the movement small enough that the object stays in frame. |
| `mutation_not_allowed` | You tried to edit a game master | Patch plugin + `records.copy_into` override (step 5), then edit the override. |
| `state_violation: Call xedit_session first` | `xedit_call` was used before the session was observed | Call `xedit_session({ "session": "xs_…" })`. |
| `ambiguous_session` | More than one xEdit session exists and `session` was omitted | Pass `session: "xs_…"` explicitly. |
| `unknown_session` / `session_dead` on a scene call | The xEdit session was stopped, or its daemon died | `xedit_status({})`; start a new session; the scene session must be restarted too. |
| First frame takes 20–140 s | Materialization + package export + Godot cold start. Normal | Do not lower timeouts; wait for the receipt. Hot captures afterwards are sub-second to a couple of seconds. If it is slow on every new session, the materialization cache is not being reused (same session + same asset list should hit). |
| Cell view fails with a script-execution or consent refusal | The daemon is older than contract 0.30, so the cell roster had to fall back to a Pascal script and the session is read-only | Start the session with `stock-owned-edit` + `iKnowWhatImDoing: true` (view-only work is still in-memory), or use a newer daemon. |
| `unsupported_raster*` / material notes in the receipt | The renderer degraded an unsupported material instead of failing | Keep the frame; report the annotation. Do not reject the whole scene over one material. |

## Support Matrix

| Game | xEdit session | `scene_view` / `scene_start` (record or cell) | Resident session + `apply_records` | Notes |
|---|---|---|---|---|
| TES5 classic (SE 1.5.97) | ✅ | ✅ record and cell verified (cell `000133C6`: **484 placed references**, of which **145 distinct models** enter the package as **390 instances** — markers and model-less refs are not drawn) | ✅ verified (camera moves + edit pushed live) | Reference target; use it to check a suspected tool bug first. |
| TES5 NG (SE 1.7.x) | ✅ | ✅ cell verified (same cell: 484 references → 145 models / 390 instances) and interactive session + capture verified, 2026-12-10 | ⚠️ `apply_records` not yet exercised on NG | Same engine generation and record set; expects the classic behavior. |
| FO4 | ✅ | ⚠️ package mode only (`scene_start { "package": "<scene.json>" }`) | ⚠️ package mode: camera/capture work; `apply_records` unverified | Zero-config cell/record export for FO4 is still being brought up. |
| Starfield | ✅ | ⚠️ package mode only; NIF BS175 assets | ⚠️ package mode: camera/capture work | Outdoor LAND/worldspace rendering is not supported anywhere yet. |

**Read-only sessions can render.** `stock-read-only` is enough for both records and cells: record placement comes from native `elements.get` reads, and on contract 0.30+ the cell roster comes from the native `cell.references` command. Only on an older (0.29) daemon does the cell roster fall back to a Pascal script, which needs an editing session (`stock-owned-edit`); the receipt's `rosterSource` says which path answered (`cell.references` or `script`). If a cell view fails with a script/consent error, that daemon is older than 0.30 — start an editing session instead of reading a master.

"Package mode" means someone already exported a `bgs-scene-cpu-package/v1` `scene.json`; pass it as `package` (or `scene`) to `scene_start`. If you have no package and the game is FO4/Starfield, say that zero-config export is not available for that game yet rather than inventing a package.

Not supported yet, in any game: outdoor worldspace terrain (LAND/VHGT), LOD rings, distant terrain, weather/lighting simulation, animation.

## Verification Checklist

Before you claim a scene render worked:

1. The tool returned `ok: true` **and** a PNG — read the image, describe only what you see.
2. For "did my edit show up": the after-frame hash differs from the before-frame hash and the difference is in the expected place.
3. `scene_capture` wall time was within budget (< 5 s hot).
4. `scene_close` returned `exit_code_intent: 0`, and `xedit_stop` returned `not_started`.
5. No leftover xEdit/Godot processes of yours: check by pid / your own session directory only.

## Outputs

- Inline PNG (1280×720 by default) for `scene_view`, `scene_start`, `scene_capture`.
- Receipts: `bgs-scene-view/v1` from `scene_view`/`scene_start`, the worker's capture receipt from `scene_capture`, the applied-placement list from `scene_apply_records`.
- On disk (when you pass `out`, or under the session work root): the PNG plus the package/manifest the worker used. These are evidence, not deliverables — keep the picture, drop the intermediates when you close out the task.

## Related Skills

- `xedit-automation` — the routing hub for anything xEdit (this skill only covers what the renderer needs from it).
- `xedit-conflict-audit` — conflicts and winning overrides, when "does it look different" is really "which record wins".
- `writing-bgs-load-order` — when the edit you want to see is a plugin that is not even loaded yet.
