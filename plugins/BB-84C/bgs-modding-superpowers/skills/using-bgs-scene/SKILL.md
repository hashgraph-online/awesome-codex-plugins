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
- A game-accurate recreation of weather, post-processing, animation or particle simulation. This is a scene preview, not the game engine.
- Anything that must persist. `bgs-scene` never saves plugins. In-memory edits die with the xEdit session.
- MO2 asset-priority questions — that is `mo2_assets_resolve`.

**Two kinds of session.** Pass the xEdit id `xs_…` to `scene_view` or `scene_start` for a new view from xEdit. `scene_start` also accepts `xeditSession` as an alias for that `xs_…` input. Use the returned scene id `sc_…` for camera, capture, record updates and close. `scene_status({})` lists registered scenes every time; `scene_status({session: "sc_…"})` inspects one scene. Status and start calls sweep dead workers and recycled PIDs; `data.reclaimed` names stale sessions and their cleanup result. Saved output outside the workspace is left alone. Calling `scene_start` with only an existing `sc_…` returns its session snapshot without launching another worker.

**Rotation units.** `cell.references` reports rotation in **degrees** (explicit in the reply since contract 0.33); a `bgs-scene-cpu-package` takes **radians**. Convert exactly once — miss it and orientation is ~57× too large, do it twice and the object barely turns. `xedit_read_record` reports REFR rotation in degrees too; raw `elements.get` bit-round-trip text for angle fields is in radians and is not the placement display value.

**Interior lighting is automatic.** A TES5 or FO4 cell view uses the cell's effective lighting (including values inherited from a lighting template) and placed lights. FO4 also uses the cell's authored height fog where present. No light-list file or switch is needed. This is a preview: not every game light or effect is reproduced. `preset: "interior"` is a local rig inside the cell, not a panorama camera; reframe with `scene_camera {orbit: {distance: 340, pitch: -6}}` (sets a 340-unit eye-to-target distance) or an absolute `camera`.

**Changing only the span.** `span` may go alone or together with `orbit`/`move`, e.g. `{"session": "sc_…", "orbit": {"yaw": 25, "distance": 340}, "span": 520}`.

**Overrides are skeletons by default.** `records.copy_into` copies the record header only; the body stays empty until you copy it explicitly (`copyRecordBody: true`, else the body-copy command). Empty-looking override fields are this default, not a failed write.

## Prerequisites

1. **The `bgs-xedit` MCP must be up.** `xedit_status({})` must answer (it launches nothing). DSH normally exposes `mcp__bgs-xedit__xedit_status` and the other tools under `mcp__bgs-xedit__*`. Some running Hosts temporarily expose `mcp__bgs-xedit2__*` instead: use the prefix present in your tool list, with the same argument names. The normal prefix returns after a Host restart and the canonical registration is restored; do not restart the shared Host just to rename tools.
2. **The scene MCP must be up.** In DSH the tools appear as `mcp__bgs-scene__scene_view`, `mcp__bgs-scene__scene_start`, …; in OpenCode they are the bare names used below. Same tool, same arguments.
3. **If `scene_view` / `scene_start` are missing from your tool list**, do not hand-roll the worker CLI and do not assume the renderer is absent. The `bgs-scene` MCP server is not registered in this profile's plugin tree. Diagnose in this order:
   - `dsh --profile <profile> --dump-config | Select-String 'bgs-scene'`: if the row is missing or the dump prints `patch: entry "bgs-scene-mcp" not found`, the overlay bundle is not inserting the server (an overlay may only override rows the base bundle already declares; a new server needs an `insert` entry).
   - Check the profile's installed overlay package (`@local/bgs-dsh-native-all-<tag>`): its `cordis.patch.yml` must contain `{"insert": [{"id": "bgs-scene-mcp", …}]}`.
   - Report both findings to the toolchain owner of the DSH release/overlay build, then continue with the `bgs-xedit` half of the workflow (records can still be read and edited) until the server is registered.

## Standard Workflow

### 1. Start an xEdit session

Read-only (just looking):

```json
xedit_start({ "launchMode": "stock-read-only", "gameMode": "SkyrimSE",
  "dataPath": "C:\\Games\\Skyrim Special Edition\\Data" })
// Or switch both fields for Fallout 4:
xedit_start({ "launchMode": "stock-read-only", "gameMode": "Fallout4",
  "dataPath": "C:\\Games\\Fallout 4\\Data" })
```

Editing in memory (needed later in step 5):

```json
xedit_start({
  "launchMode": "stock-owned-edit",
  "gameMode": "SkyrimSE",
  "dataPath": "C:\\Games\\Skyrim Special Edition\\Data",
  "iKnowWhatImDoing": true
})
```

Replace the example `dataPath` with the host-approved **game Data directory**, not the game root or the MO2 root. Do not start the edit route unless you actually need to edit.

Where the launch facts come from — pick whichever the host already has:

- **MO2 route** (`"launchMode": "mo2"`, the default): plugins, Data and the xEdit executable come from the MO2 install (`moRoot` / `moProfile`, defaulting to `BGS_MO2_ROOT` / `BGS_MO2_PROFILE`). Use this when the scene depends on that profile's plugin load order. The preview may not reproduce every game asset override (see exterior limits in step 2b).
- **Stock routes** (`stock-read-only` / `stock-owned-edit`): a host-approved Stock target with isolated xEdit state. Use `stock-read-only` for steps 1–4, then skip to teardown if no edit is requested.

What you must pass on a stock route is only:

| Argument | Required | Default when omitted |
|---|---|---|
| `gameMode` | yes | — |
| `dataPath` | yes | — |
| `launcherPath` | no | the host's trusted `BGS_XEDIT_STOCK_EXECUTABLE` (a shared `xEdit.exe`) |
| `pluginsFile` | no | generated for you: a `plugins.txt` listing the official masters + DLC that exist in `dataPath`, written under the Stock state directory |

The host already sets the trusted executable, the permitted game roots and the state directory (`BGS_XEDIT_STOCK_EXECUTABLE` / `BGS_XEDIT_ALLOWED_STOCK_ROOTS` / `BGS_XEDIT_STOCK_STATE_DIR`) — **do not set those yourself**; if the MCP reports "Host must configure trusted Stock executable…", that is a host configuration problem: report the exact message, do not invent a path. A stock route cannot be combined with `moRoot` / `moProfile`.

If a field is genuinely missing the error names that field (`No dataPath: …`, `No gameMode: …`), so read the message instead of re-sending the same call with random extras. Paths are normalized before they are compared (surrounding quotes, trailing separators and mixed slashes are tolerated; Windows compares them case-insensitively), and a scope refusal names the path it rejected and lists the roots the host allows.

`xedit_start` returns `sessionId: "xs_…"` and launches in the background. Poll `xedit_status({ "session": "xs_…" })` until `data.status === "ready"`. A large MO2 profile can take several minutes on a cold launch: the organizer and VFS may still be preparing before xEdit starts, and then xEdit has to load the plugins. Leave the host's 900-second launcher readiness budget in place and do not launch a duplicate while status is `starting`. In one Fallout 4 profile with 786 enabled mods, the first xEdit daemon answered its native readiness probe about 3 minutes 18 seconds after the launch request; a retry with MO2 already open reached MCP `ready` in about 29 seconds. These are examples, not deadlines. Once xEdit is ready, the first render can still take a few minutes to resolve and export assets.

**Then call `xedit_session({ "session": "xs_…" })` once the status is `ready`.** The session context is built from the live daemon, so an `xedit_session` call made while it is still `starting` builds nothing — it returns the current status and `contextEstablished: false`. The other domain tools re-observe automatically when the daemon is ready (the receipt then carries `contextAutoObserved: true`), so a lost context is not a dead end; `xedit_session` is still where you confirm `consentEnabled: true` for an editing session and read `referencesBuilt`.

Always pass `session` to every later call. Several sessions can exist (yours and other agents'); omitting it gives `ambiguous_session`.

### 2. Look at the scene

One shot (simplest — use this first):

```json
// TES5: a lit interior (start with the Skyrim session)
scene_view({ "session": "xs_…", "cell": "000133C6" })
// FO4: a lit interior (use the Fallout 4 session instead)
scene_view({ "session": "xs_…", "cell": "00001E44" })
// or explicit records
scene_view({ "session": "xs_…", "record": ["Skyrim.esm:0010E323"] })
```

The PNG comes back inline (1280×720 by default). Check `data.cell.lights` for the count of exported lights and `data.cell.cell_lighting: "package"` for the cell lighting payload. An unlit test cell may have zero lights; the two examples above should not. To inspect the source rather than the picture, call `xedit_call` with `command: "cell.references"`, `args: {file: "Fallout4.esm", formId: "00001E44", includeLightRadius: true}`, and the FO4 `xs_…` session. `cellLighting.effective` is the inherited cell environment, including FO4 height fog when authored. This read works on `stock-read-only`; there is no need to grant mutation consent. Save/inspect the image before describing it; pass an absolute `out` directory if the file must survive cleanup.

**Finding the ids to render** (do this instead of guessing):

```json
xedit_find_record({ "session": "xs_…", "editorId": "WhiterunBanneredMare" })          // gets the CELL
xedit_find_record({ "session": "xs_…", "editorId": "CommonTableRound01", "signature": "STAT" })  // or a base object
xedit_find_records_by_pattern({ "session": "xs_…", "parentFormId": "000133C6",
  "signatures": ["REFR"], "baseEditorIdRegex": "[Tt]able", "limit": 50 }) // table placements in this CELL
```

A REFR placed in a cell is not the same form id as its base object: `scene_view` wants the **REFR** (`FILE:FORMID` of the placed reference). `xedit_read_record` on a REFR returns the record plus a `placement` block (`position` in game units, `rotation` in radians, `scale`) — use it instead of hand-reading the seven DATA leaves; pass a `cell` when you do not care which individual reference you want.

Resident session (when you will iterate):

```json
scene_start({ "session": "xs_…", "cell": "000133C6", "preset": "interior" })
// or
scene_start({ "session": "xs_…", "record": ["Skyrim.esm:0010E323"] })
```

`scene_start` also returns the first frame and the `sc_…` id. Keep that id; every later scene call takes it as `session`.

### 2b. Look at an exterior

One call renders an inclusive cell grid of a worldspace: the near LAND block, its ground
pages and the placed objects, with a grid-centre overview camera aimed toward the busiest side.

```json
// Tamriel at Riverwood, cells x 4..6, y -12..-10
scene_view({ "session": "xs_…", "worldspace": "0000003C", "grid": [4, -12, 6, -10] })
// Commonwealth 3x3, keeping the frame somewhere that survives cleanup
scene_view({ "session": "xs_…", "worldspace": "0000003C", "grid": [6, 6, 8, 8], "out": "D:\\shots" })
```

- **Grid order** is `[x0, y0, x1, y1]`, inclusive; both corners of the grid matter more than
  the cell count (9 cells is the tested size).
- The receipt carries `camera` (grid centre, ground + 750 units, 5° down, fov 70 by default),
  `roster` (rows, models, instances, markers skipped), `land` (cells, layers), `pages`
  (resolved of total) and `ring` (per-band tiles/textures). Read the image before describing it.
- To tune this overview, pass `cameraHeight` (eye above sampled ground, in game units),
  `cameraDistance` (absolute eye-to-target distance, default 2600), or `cameraYaw` (degrees;
  omit to let the tool choose a bearing). For example, use
  `scene_view {session: "xs_…", worldspace: "0000003C", grid: [6, 6, 8, 8], cameraHeight: 1000, cameraDistance: 3000, cameraYaw: 90}`.
  These knobs apply to exterior calls, not the resident `scene_camera` rig. With the default
  TES5/FO4 overview, `data.camera.occluder` estimates how much of the central view is blocked
  by geometry within 600 game units and reports the blocking instance and any adjustment.
  An explicit pose or overview knob leaves the chosen camera under your control.
- **The far ring is built for you**: two bands by default (LOD 4 then LOD 16, each cut outside
  the previous footprint, the innermost exactly the near block's bbox). The receipt's
  `terrain.ring.levels` shows what the renderer drew per band and
  `terrain.ring.triangles_inside` must stay 0 — anything else means the clip, not the picture,
  is wrong. `ring` may carry your own pinned `bgs-scene-lod-tiles/v1` document(s) instead
  (innermost first); unpinned or stale documents are refused, not repaired.
- The chain itself is `tools/bgs-scene/scripts/exterior_job_build.py` — the same builder the
  release smoke drives. It freezes assets straight out of the game's archives, so what the call
  needs from the session is the **Data directory the daemon loaded**; an MO2 profile's loose
  files are therefore not part of an exterior frame yet (use a cell view for modded interiors).
- `scene_start` accepts the same arguments. It records a **non-resident** `sc_…` session
  (`resident: false`) because the exterior job poses, captures and exits: `scene_camera` /
  `scene_capture` on it answer `exterior_finite` — call `scene_view` again with another
  camera instead. `scene_close` still removes the session's work directory.
- Allow a few minutes for an exterior: the tool reads the roster, resolves terrain and object
  assets, exports the scene, and renders it. The inline frame is the success signal; do not retry
  a call that is still running.
- **Starfield uses BTD instead of LAND and classic LOD rings.** For Eleos Retreat use `scene_view({"session":"xs_…","worldspace":"Starfield.esm:0017910E","grid":[0,0,0,0]})`. The worker follows the winning WRLD Surface Block to its authored BTD, reads the live CELL roster, and resolves base pages through LTEX and the material database. The centered BTDB v6 footprint is read from layout metadata; the exterior preview resolves up to eight active terrain colour pages. Larger rosters are batched into packages of at most 4,096 placements and composited into one exterior. Do not pass a TES5/FO4 `ring`. The host supplies `bgs-scene-btd` beside the exporter or via `BGS_SCENE_BTD`.
- Failures name the stage: `worldspace_data` (session has no Data directory), `worldspace_grid`
  (bad grid), `worldspace_ring` (bad ring document), `worldspace_build` (the chain failed — the
  message carries the builder's own output, not a one-line summary), `exterior_failed` (the
  Godot job failed, with `failed.json` detail and the log tail).

### 3. Move the camera

```json
scene_camera({ "session": "sc_…", "look_at": "Skyrim.esm:0010E323" })   // translate the rig to aim at that REFR
scene_camera({ "session": "sc_…", "orbit": { "yaw": 35, "pitch": 8 } })  // swing around the look-at point
scene_camera({ "session": "sc_…", "orbit": { "distance": 300 } })        // set the eye-to-target distance to 300 units
scene_camera({ "session": "sc_…", "move": { "right": 40, "forward": 60, "up": 0 } })
scene_camera({ "session": "sc_…", "preset": "interior" })                // the hall camera computed for this session
```

For an exact rig, use the nested object: `{ "camera": { "eye": [x,y,z], "look_at": [x,y,z], "up": [0,0,1], "span": 180 } }`. The top-level `scene_camera.look_at` is a record selector, not a coordinate array. Resident camera moves do not collide with walls or props; inspect the next frame and reset to `preset: "interior"` if a move takes you inside a mesh.

Notes that save a round trip:

- `look_at` as a **string** selects a placed record (`"FILE:FORMID"`). It translates **both** the eye and the target by the same offset, preserving their direction and separation; it does not pivot the camera in place. As an **array** in an absolute camera it is the target coordinate, independent of `eye`.
- `orbit.distance` is the **absolute** eye-to-target distance, not an increment. Setting it to `300` moves closer if the current distance is greater than 300, and farther away if it is less. `yaw` and `pitch` are relative angles.
- `orbit`/`move` need a previous camera; a fresh session already has one from its first frame.
- `scene_view {record: [...]}` renders only the selected records. A cell session renders the surrounding geometry too: at the same camera a wall, floor or neighboring prop can fully hide an otherwise visible record. Use the isolated view to inspect the object and a cell capture to judge its actual visibility in context.
- Units are world units (Skyrim units: roughly 70 per metre) and degrees. `span` is the vertical view span; keep the session's default unless the shot is too tight or too wide.

### 4. Capture

```json
scene_capture({ "session": "sc_…" })
scene_capture({ "session": "sc_…", "out": "D:\\RE\\.dsh\\artifacts\\my-task" })  // keep a copy
```

Returns the PNG inline. Hot captures are fast (about 0.6–1.5 s on this host); a **5 s per-frame budget** is the acceptance bar, so a capture that takes tens of seconds means something is wrong (see Errors).

Pass an absolute `out` directory to keep images. A live-cell `scene_start` writes its first frame as `<sc_id>-view.png` and returns `data.png.path`. One-shot `scene_view` also returns `data.png.path` (temporary without `out`). Both write a JSON sidecar by default; pass `receipt: "inline"` to save only the PNG while retaining the receipt in the tool response. Later `scene_capture` copies use `<sc_id>-<timestamp>.png` and return `data.outFile`; they already write only PNG to `out`. Set `width` and `height` on `scene_view` or `scene_start`, e.g. `640` and `360`; the default is 1280×720. Measure whole-call time separately from `draw_to_capture_us`, which measures rendering and readback inside the worker.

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

`scene_close` exits the worker, drops the session, deletes its registry record **and removes the session work directory** (`<BGS_SCENE_WORK_ROOT>\\<sc_…>`, which holds the package, the frames and the worker logs — one interactive session can be a few hundred megabytes). A directory you named with `out` is left alone; the receipt reports `cleanup.removed`. If close fails the worker may still be alive, so the record and the directory are kept for the next process to adopt or reclaim.

**A worker outlives the MCP.** If the MCP restarts (plugin reload, crash), the next process reads the on-disk session registry (`<BGS_SCENE_WORK_ROOT>\\sessions\\<sc_…>.json`), re-attaches a worker that still answers, and keeps the same `sc_…` id; a session whose worker and MCP are both gone is closed best-effort, its work directory removed, and it is listed under `reclaimedAtStartup` in `scene_status`. So after a restart, run `scene_status({})` and look for `adoptedAtStartup` / the session list before starting a new session — starting a second worker on the same GPU is avoidable.

A normal one-shot `scene_view` removes its private `sv_…` work directory after returning the PNG inline. Pass `out` to keep the PNG and receipt on disk; receipt paths under the private work directory are not durable. `keepSession` / `keepPackage` explicitly retain work files. The frozen asset cache keeps at most 2 GiB at rest by evicting least recently used idle entries; entries last observed without a live xEdit session for an hour are removed even below the cap. A render actively using an entry is never evicted.

After closing your scene, call `xedit_stop({ session: "xs_…", discard: true })` to end a MO2 preview and discard only new, unsaved test plugins created in that session. Check `data.discardedFiles`. It refuses pending saves, dirty existing plugins, or changes of uncertain origin. `force: true` is not a workaround; it can abandon other state. Under `stock-owned-edit`, plain `xedit_stop` already discards the in-memory edits. A live daemon blocks another editor on the same Data directory, so close your session when you finish.

## Common Errors

| Error you see | What it means | What to do |
|---|---|---|
| `data_occupied` (in `xedit_status` after `xedit_start`), or `pid N holds the same Data directory` on older builds | The Stock launcher found an editor or game using that Data and did not start a second process. The failure names its PID and executable | Match the PID to a session in `xedit_status`. Reuse a compatible session you own, or resolve pending changes and stop it normally before retrying. If it belongs to someone else, coordinate with the owner or use another approved Data directory. Never kill an xEdit process by name. |
| `Data parent "…" is not one of the host's allowed Stock roots: …` | The Data directory's parent is outside the roots this host approved (or the path is spelled differently from the approved one) | The message lists the approved roots; use the Data directory under one of them. Do not edit the host's allow-list from inside a task. |
| `code: "invalid_frame"`, `sessionClosed: true` on `scene_capture` | The frame had no visible shaded geometry — a camera move or a record edit took everything out of view. The worker closed itself; the `sc_…` session is gone | `scene_camera({ "look_at": "<the record you moved>" })` or `preset: "interior"` first; if the session is already closed, `scene_start` again. For edits, keep the movement small enough that the object stays in frame. |
| `mutation_not_allowed` | You tried to edit a game master | Patch plugin + `records.copy_into` override (step 5), then edit the override. |
| `state_violation: Call xedit_session first` | The session had no live daemon context to read: the daemon is not ready, or the context was lost when the toolset was rebuilt (adoption after an MCP restart, a relaunch). Domain tools re-observe automatically when the daemon is ready, so seeing this means the daemon itself is not ready | `xedit_status({ "session": "xs_…" })`; wait for `status === "ready"`, then call `xedit_session` again. |
| `code: "restart_required"` on `xedit_start` | `buildRefs` was passed to an already-ready session; the reference build is chosen at launch | `xedit_restart({ "session": "xs_…", "buildRefs": true, "force": true })`, or `xedit_start` a fresh session with the flag. |
| `references_not_built` from `records.referenced_by` | The daemon was launched without xEdit's `-buildrefs`, so it has no reference table | Only when you actually need reference counts: `xedit_start({ …, "buildRefs": true })`. It costs startup time on a large load order; `xedit_session` reports `referencesBuilt` (null = the daemon's contract does not say). |
| `xedit_start` refused with `[xedit pid N was closed …]` | The launch never reached readiness; the client closed that process in the same call and named its pid | Read the `reason:` in the message and fix that (wrong Data, pin mismatch, held target). Nothing is left holding the Data directory. |
| `code: "retained_owned_process"` | An earlier owned attempt left a process whose close was not confirmed; the latch is held | Inspect the `residual` evidence in the receipt (`occupancyFile`, pid); stop that session (`xedit_stop`) or, if it is not in any session table, close it by its recorded pid — never by process name. |
| `ambiguous_session` | More than one xEdit session exists and `session` was omitted | Pass `session: "xs_…"` explicitly. |
| `code: "worldspace_grid"` | The grid was missing, not four integers, or inverted | Pass `grid: [x0, y0, x1, y1]` with `x0 <= x1` and `y0 <= y1`. |
| `code: "unsupported_game"` (worldspace) | The session's game does not match a supported renderer profile | Check the xEdit session's game and whether the installed release supports its terrain route. |
| `code: "worldspace_ring"` | The pinned LOD4 ring document is stale or not pinned | Regenerate it with the LOD owner (fo4-world / scene-data); this tool verifies pins, it never repairs them. |
| `code: "exterior_finite"` on `scene_camera`/`scene_capture` | The `sc_…` session came from an exterior job, which has no resident worker | Call `scene_view` (or `scene_start`) with `worldspace` + `grid` and the camera you want. |
| `code: "assets"` on an exterior | The xEdit session records neither an MO2 instance nor a Data directory | Start the session with an explicit `dataPath` (stock) or a bound MO2 instance. |
| `unknown_session` / `session_dead` on a scene call | The xEdit session was stopped, or its daemon died | `xedit_status({})`; start a new session; the scene session must be restarted too. |
| First frame takes 20–140 s | Materialization + package export + Godot cold start. Normal | Do not lower timeouts; wait for the receipt. Hot captures afterwards are sub-second to a couple of seconds. If it is slow on every new session, the materialization cache is not being reused (same session + same asset list should hit). |
| `cell.references` is refused on `stock-read-only`, or a cell view falls back to a script | The installed daemon or Stock launcher is older than the native read-only scene path | Verify the updated installation and run the native read again. Do not grant edit consent just to view a cell. |
| `unsupported_raster*` / material notes in the receipt | The renderer downgraded or skipped a material or model | Keep the frame and report the annotation; the preview may differ from the game. |
| `No strings file for lstring ID …` on a CELL display name | The session could not resolve localized text; this does not determine whether the cell can render | Confirm the CELL's FormID and EditorID, then check the render receipt and image. |

If a frame is entirely black or filled with a single material, first suspect that the eye is inside a wall, floor or another mesh. Reset to `preset: "interior"` or set an absolute eye in clear space and capture again before diagnosing assets or lighting. `look_at: "FILE:FORMID"` does not avoid collisions.

**Isolate standalone exterior probes.** A probe starting its own xEdit and scene MCP processes must set `BGS_XEDIT_SESSION_REGISTRY` to the **same private directory for both servers**, and set `XEDIT_CLIENT_SESSION_BASE_PATH` for its xEdit client to a private directory. Give the probe `BGS_SCENE_WORK_ROOT` of its own as well. Sharing a production registry can let another host's startup reclaim invalidate the probe's live `xs_…` during rendering. These are launcher environment variables for standalone probes, not arguments to tools in a configured client. This isolates bookkeeping, not the game's Data directory: a real same-Data conflict still has to be resolved separately.

## Support Matrix

| Game | xEdit session | `scene_view` / `scene_start` (record or cell) | Resident session + `apply_records` | Notes |
|---|---|---|---|---|
| TES5 classic (SE 1.5.97) | ✅ | ✅ record and cell verified (cell `000133C6`: **484 placed references**, of which **145 distinct models** enter the package as **390 instances** — markers and model-less refs are not drawn) | ✅ verified (camera moves + edit pushed live) | Reference target; use it to check a suspected tool bug first. |
| TES5 NG (SE 1.7.x) | ✅ | ✅ cell verified (same cell: 484 references → 145 models / 390 instances) and interactive session + capture verified, 2026-12-10 | ⚠️ `apply_records` not yet exercised on NG | Same engine generation and record set; expects the classic behavior. |
| FO4 | ✅ | Zero-config `scene_view` for interiors (including lights and height fog) and exterior grids | Camera/capture available for resident scenes; `apply_records` unverified | Use `00001E44` for a lit interior or Commonwealth `[6,6,8,8]` for an exterior. |
| Starfield | ✅ | Interior `scene_view {session,cell}` is not supported in this release. For exteriors use `scene_view {session,worldspace,grid}` with a supported BTD grid. | ⚠️ package mode: camera/capture work | Fixed BTDB v6 exterior overlay only; no classic LOD ring. Supplying a CDB does not make the interior path supported. |

**Read-only sessions can render.** `stock-read-only` is enough for both records and cells in supported games. `data.cell.rosterSource: "cell.references"` confirms the cell was read by the native daemon. Older builds can fall back to `script` or refuse the native read. Use a current daemon and Stock launcher for read-only rendering; do not switch to edit mode as a workaround.

"Package mode" means someone already exported a `bgs-scene-cpu-package/v1` `scene.json`; pass it as `package` (or `scene`) to `scene_start`. It is not required for the TES5 and FO4 examples above.

Exterior coverage: **TES5 and FO4 render near LAND, placed objects and distant LOD rings** for an inclusive cell grid in one call. Supported Starfield fixed BTD overlays use the same call with a Starfield WRLD selector (see step 2b). A preview does not simulate game water, weather, animation or particle effects.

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
