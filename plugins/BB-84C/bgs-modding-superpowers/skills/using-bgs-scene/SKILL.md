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
| Explore a room or preview edits | `scene_start` with `cell` or `record` | resident `sc_…`, then `scene_camera` / `scene_capture` / `scene_apply_records` / `scene_close` |
| Move across an exterior grid | `scene_start` with `worldspace`, `grid`, `stream: true` | supported games only; move an absolute perspective camera, then capture |

Everything is zero-configuration once you pass the xEdit **session id** (`xs_…`): the daemon pid, game, Data directory, plugins list, frozen assets and the materialization cache all come from that session.

## When To Use

- "What does this cell look like?" — inspect a `CELL` record, e.g. an interior.
- "What does this object look like?" — inspect one or more `REFR` records.
- "I changed something in xEdit — did it actually change the picture?" — render before, edit in memory, render after with the same camera.
- "What does this one mod change on screen?" — for a temporary clone, fixed-camera OFF/ON pair and ranked heatmap, use `comparing-bgs-mod-visuals` (§2d). Do not toggle a mod in the user's original profile.
- "Show me around the room" — resident session plus camera moves.

## Do Not Use It For

- Reading or editing records without caring about visuals — use `xedit-automation` / `xedit_read_record` / `xedit_call` directly.
- A game-accurate recreation of weather, post-processing, animation or particle simulation. This is a scene preview, not the game engine.
- Anything that must persist. `bgs-scene` never saves plugins. In-memory edits die with the xEdit session.
- MO2 asset-priority questions — that is `mo2_assets_resolve`.

**Two kinds of session.** Pass the xEdit id `xs_…` to `scene_view` or `scene_start` for a new view from xEdit. `scene_start` also accepts `xeditSession` as an alias for that `xs_…` input. Use the returned scene id `sc_…` for camera, capture, record updates and close. `scene_status({})` lists registered scenes every time; `scene_status({session: "sc_…"})` inspects one scene. Status and start calls sweep dead workers and recycled PIDs; `data.reclaimed` names stale sessions and their cleanup result. Saved output outside the workspace is left alone. Calling `scene_start` with only an existing `sc_…` returns startup progress or, once ready, the first receipt and the current session snapshot. It never launches another worker.

**Rotation units.** `cell.references` reports rotation in **degrees** (explicit in the reply since contract 0.33); a `bgs-scene-cpu-package` takes **radians**. Convert exactly once — miss it and orientation is ~57× too large, do it twice and the object barely turns. `xedit_read_record` reports REFR rotation in degrees too; raw `elements.get` bit-round-trip text for angle fields is in radians and is not the placement display value.

**Interior lighting is automatic.** In Starfield, start with `scene_view {session,cell}` or use a resident interior if you plan to move the camera. No light or material switch is required for supported authored lights, shadows, transparent surfaces, or emissive materials. `data.cell.starfield_lighting` reports projected lights and degradations. Only eligible lights near the camera receive the limited shadow budget, and unsupported material effects can still differ from the game. A TES5 or FO4 cell view uses the cell's effective lighting (including values inherited from a lighting template) and placed lights. FO4 also uses the cell's authored height fog where present. No light-list file or switch is needed. This is a preview: not every game light or effect is reproduced. `preset: "interior"` is a local rig inside the cell, not a panorama camera; reframe with `scene_camera {orbit: {distance: 340, pitch: -6}}` (sets a 340-unit eye-to-target distance) or an absolute `camera`.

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

- **MO2 route** (`"launchMode": "mo2"`, the default): start with `xedit_start({launchMode: "mo2", moRoot: "<MO2 root>", moProfile: "<profile name>", gameMode: "Fallout4", dataPath: "<game Data>"})`. On a host configured for managed desktop launch, `moProfile` works from a cold start: the launcher opens that profile and restores the previous selection after its MO2 process exits. Do not pre-open another MO2 instance or edit its INI. Use the host's xEdit executable default; pass `launcherPath` only if no default is configured or the target needs a different executable. Add `iKnowWhatImDoing: true` only for authorized editing. See `xedit-automation` for profile/readback checks.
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
// Starfield: a ship interior (use the Starfield session)
scene_view({ "session": "xs_…", "cell": "00000025" })
// or explicit records
scene_view({ "session": "xs_…", "record": ["Skyrim.esm:0010E323"] })
```

The PNG comes back inline (1280×720 by default). Check `data.cell.lights` for the count of exported lights and `data.cell.cell_lighting: "package"` for the cell lighting payload. An unlit test cell may have zero lights; the two examples above should not. To inspect the source rather than the picture, call `xedit_call` with `command: "cell.references"`, `args: {file: "Fallout4.esm", formId: "00001E44", includeLightRadius: true}`, and the FO4 `xs_…` session. `cellLighting.effective` is the inherited cell environment, including FO4 height fog when authored. This read works on `stock-read-only`; there is no need to grant mutation consent. Save/inspect the image before describing it; pass an absolute `out` directory if the file must survive cleanup.

**Finding the ids to render** (do this instead of guessing):

```json
xedit_find_record({ "session": "xs_…", "editorId": "WhiterunBanneredMare" })          // gets the CELL
xedit_find_record({ "session": "xs_…", "editorId": "CommonTableRound01", "signature": "STAT" })  // or a base object
xedit_find_records_by_pattern({ "session": "xs_…", "file": "Skyrim.esm", "parentFormId": "000133C6",
  "signatures": ["REFR"], "baseEditorIdRegex": "[Tt]able", "limit": 50 }) // table placements in this CELL
```

Pass `file` on a parent-scoped pattern search; if the daemon says the files list is empty, specify the relevant plugin rather than removing the CELL filter. A placement is a **REFR**, not its base object. Pass `FILE:FORMID` as returned by the same xEdit session. In 0.13.2, individual reads and resident refreshes accept full FormIDs for light (`FE…`, including ESL-flagged ESPs) and medium (`FD…`, where supported by the game) plugins; do not truncate, rebase, or skip them. Read `xedit_read_record` for the placement (`position` in game units, `rotation` in degrees, `scale`). If a localized name is garbled or unavailable, confirm the FormID and EditorID instead.

Resident session (when you will iterate):

```json
scene_start({ "session": "xs_…", "cell": "000133C6", "preset": "interior" })
// or
scene_start({ "session": "xs_…", "record": ["Skyrim.esm:0010E323"] })
```

A normal cell or record start returns the first frame and an `sc_…` id. If the start takes longer, `ok: true` with `data.status: "starting"` means **still running**, not ready. Keep the `sessionId` and leave xEdit open. Do not resubmit the cell.

1. Poll `scene_status({ "session": "sc_…" })` for `phase` and `elapsedSeconds`. If the client timed out before showing the id, find it in `scene_status({}).data.sessions` by `xedit.session` and `cell` or `worldspace`.
2. Once `data.session.status` is `ready`, call `scene_start({ "session": "sc_…" })` with **only** the id. This returns the first receipt, including `data.cell.asset_source`, `data.zeroConfig` and `data.png.path` for a live cell. Open that PNG before closing; the lookup does not resend image bytes. Streaming exteriors need a separate capture.
3. If status reports `failed`, the same lookup returns the original error and any cleanup details. A real worker timeout is a failure, not an invitation to keep polling.

### 2a. “Show the whole building in one call” (0.14.3 large-room support)

Start a read-only session as above. Use **one** `scene_view` for a still or **one** `scene_start` for a resident room; do not launch one worker per package. Replace `xs_…` with the corresponding ready session. For example:

```js
// Stock Starfield: the Lodge
scene_view({"session":"xs_…","cell":"0006BB29","width":1280,"height":720})
// Fallout 4: InstituteTunnel01, using the user's named MO2 profile
scene_view({"session":"xs_…","cell":"0015054F","width":1280,"height":720})
```

The renderer splits a large cell into parts and assembles them in one view. A whole CELL is not a panorama: a camera sees only its line of sight. Check `data.cell.rows`, part counts when present, loaded instances and skipped assets. In a modded view verify `data.cell.asset_source` names the intended profile. A budget failure is not a successful partial view. For the ten largest rooms, ask `xedit-automation` for `world.cell_summary` first, then render one room at a time.

Allow **minutes** and several GB of temporary disk per large room, in addition to xEdit startup. A 7,079-reference Lodge run took ~11 min in the worker, 9 packages / 3.32 GB and ~5.62 GB with frozen inputs. A 6,927-reference modded tunnel took ~8 min end to end, 5 packages / 751 MB before frozen inputs. A smaller 815-reference modded `00001E53` took ~125 s with an empty application cache and ~41 s warm; its cache approached 2 GiB and its package was 532 MB. These are examples, not timeouts. Recheck free space between rooms, close each scene promptly, and do not enable `keepPackage` or `keepSession` for a survey.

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
  An explicit pose or overview knob leaves the chosen camera under your control. For an explicit perspective exterior, send `camera: {eye: [...], look_at: [...], up: [0,1,0], fov: 70}` to `scene_view` or `scene_start`. Use `span` instead of `camera.fov` for an orthographic view.
- **The far ring is built for you**: two bands by default (LOD 4 then LOD 16, each cut outside
  the previous footprint, the innermost exactly the near block's bbox). The receipt's
  `terrain.ring.levels` shows what the renderer drew per band and
  `terrain.ring.triangles_inside` must stay 0 — anything else means the clip, not the picture,
  is wrong. `ring` may carry your own pinned `bgs-scene-lod-tiles/v1` document(s) instead
  (innermost first); unpinned or stale documents are refused, not repaired.
- On Fallout 4 and Skyrim SE, finite and streaming MO2 exteriors resolve assets through the named profile. Check the returned asset source and any reported ring fallback. Starfield exteriors require Stock. For a modded interior, check `data.cell.asset_source` and run `mo2_assets_resolve` on a model or texture actually used in that scene; a profile name or plugin count alone does not prove a particular override was drawn.
- With `worldspace` and no `stream: true`, `scene_start` poses, captures and exits. Its `sc_…` is non-resident (`resident: false`); `scene_camera` / `scene_capture` answer `exterior_finite`. Use a new `scene_view` for another pose, or close this finite session with `scene_close`.
- Use `overview: true` for a **finite** authored map (§2d), not a stream or interior. On Fallout 4 and Skyrim SE the `grid` still selects up to 5×5 cells of near LAND. `objectLod: true` adds bounded distant objects to a normal or streaming exterior in these games. An overview already enables them; `objectLod: false` turns off only distant objects, not near meshes, terrain LOD, or water. On Starfield `objectLod: true` requests authored distant city composites where present; it does not synthesize missing geometry.
- `grass: true` previews authored near LAND grass in Fallout 4 and Skyrim SE. It is off by default. A finite grass view accepts at most 3×3 near cells; a resident stream keeps grass local to the 3×3 around the camera. Grass is not a Starfield option. `objectLod` is independent; in Skyrim SE it can also draw distant tree billboards.
- FO4 and Skyrim SE finite exteriors can draw authored water. With no camera override, an eligible river view can choose a clearer shoreline angle. `data.terrain.water_planes` reports prepared planes (`near`, `lod`, and `heights_bu` where present), not visible water. Open the PNG: if the bank hides the river, try raising `cameraHeight` or setting `cameraYaw` across the channel. Record default and adjusted shots separately. Don't alter terrain or water to compensate for a camera angle.
- Allow a few minutes for an exterior: the tool reads the roster, resolves terrain and object
  assets, exports the scene, and renders it. The inline frame is the success signal; do not retry
  a call that is still running.
- **Starfield uses BTD instead of LAND and classic LOD rings.** For Eleos Retreat use `scene_view({"session":"xs_…","worldspace":"Starfield.esm:0017910E","grid":[0,0,0,0]})`. The worker follows the winning WRLD Surface Block to its authored BTD, reads the live CELL roster, and resolves base pages through LTEX and the material database. The centered BTDB v6 footprint is read from layout metadata; the exterior preview resolves up to eight active terrain colour pages. Larger rosters are batched into packages of at most 4,096 placements and composited into one exterior. Do not pass a TES5/FO4 `ring`. The host supplies `bgs-scene-btd` beside the exporter or via `BGS_SCENE_BTD`.
- Failures name the stage: `worldspace_data` (session has no Data directory), `worldspace_grid`
  (bad grid), `worldspace_ring` (bad ring document), `worldspace_build` (the chain failed — the
  message carries the builder's own output, not a one-line summary), `exterior_failed` (the
  Godot job failed, with `failed.json` detail and the log tail).

### 2c. Stream an exterior and cross one cell

`stream: true` supports **Fallout 4 and Skyrim SE Classic/NG** with Stock or a named MO2 profile, and **Starfield with Stock only**. Use `stock-read-only` to look around, or `stock-owned-edit` with explicit edit consent for in-memory overrides. `windowSize` is an odd integer from 1 to 9; default near windows are 5×5 for Fallout/Skyrim and 3×3 for Starfield. The grid selects the starting region; keep the camera in the session's terrain coverage. Streaming sessions prefetch upcoming cells.

To refresh a near object after an edit, use `scene_apply_records({"session":"sc_…","records":["Preview.esp:0002AD11"]})` on the **same** stream. Pass 1–16 distinct placed REFRs in that worldspace, using the original live xEdit session. Do not send a raw batch or try to rebind. Check `data.records.applied`, `pending` (outside the visible window), and `removed` (deleted or disabled winners), then capture again on the same worker. A physically removed record has no winner to refresh.

**Terrain edits:** in a Skyrim SE or Fallout 4 `stock-owned-edit` stream, wait for the grid to appear in `scene_capture.data.resident_keys`. After `terrain.set_heights` or `terrain.paint_layer`, call `scene_apply_records({session:sceneId, affected:writeResult.affected})` with the write's returned locator array (1–16 rows), or use `records` with the winning mounted LAND selectors. Do not mix REFR and LAND updates. The controller checks the live winner, refreshes the selected LAND and affected shared edges, and recomputes eligible ground contacts without re-exporting objects. Inspect `data.land.applied`, `edges`, `regrounded`, `moved`, then capture again on the same PID. Keep the eye outside the changed area for a same-camera pair. This does not regenerate distant LOD, grass, or water.

```json
scene_start({ "session": "xs_…", "worldspace": "0000003C", "grid": [4, -12, 6, -10], "stream": true })
scene_status({ "session": "sc_…" })
scene_capture({ "session": "sc_…" })
```

The start receipt has an `sc_…` with `data.session.resident` and `data.session.streaming`; it does **not** return the first PNG. Use a capture to read the current `data.frame.camera`, `data.camera_cell`, and `data.resident_keys`; status reports `data.center`, `data.ready_cells`, and `data.pending_cells`. Exteriors use a Y-up rig: `[X, height, -gameY]`, unlike the interior examples below. Send a nested absolute perspective `camera` with `eye`, `look_at`, `up`, and optionally `fov`; `move`, `orbit`, `span`, and record selectors are not streaming controls. To step one cell east in FO4 or Skyrim, add 4096 world units to X on both the eye and target, keeping the captured orientation and FOV. For a Riverwood center at `[5,-11]`, an example target pose is:

```json
scene_camera({ "session": "sc_…", "camera": { "eye": [26624, 0, 43008], "look_at": [27424, -28, 43008], "up": [0, 1, 0], "fov": 68 } })
scene_capture({ "session": "sc_…" })
```

For Starfield, use `scene_start` with `worldspace: "Starfield.esm:0017910E"`, `grid: [0,0,0,0]`, and `stream: true` on the Eleos Stock session. Move 100 native units in X on both vectors to step one cell east, not the 4096 used in Fallout/Skyrim. On a shallow classic approach to a LAND ridge, the renderer can lift both vectors without changing direction; `data.frame.camera.terrain_clearance` shows the adjustment. Verify the move using `data.movement.center` and its `entered` / `left` lists; the Riverwood example ends at `[6,-11]` and the Eleos example at `[1,0]`. On the same scene and worker, inspect the capture's `data.camera_cell`, `data.camera_cell_near_ready`, `data.resident_keys`, and `data.camera_cell_placements`. A changed center alone does not prove near terrain or objects loaded. If cells are pending, check their status and wait for the new center to be ready; empty residency, repeated asset errors, or a frame with nothing but far LOD is not a pass. Close the stream explicitly with `scene_close`.

### 2d. Pick by what the user wants to see (0.14.3)

The 0.14.2 hotfix added read permissions and a shared placement export root, not the new Starfield overview, exterior actors, quality lighting or mod comparison. Use a matching 0.14.3 scene toolkit and check the installed tool schemas before requesting these features.

**“Show me the whole planet / the entire exterior.”** `overview` frames the **authored world**, not a procedurally generated planet or every object at full detail. Use a finite call, not `stream`, `grass` or an interior. Each example needs its own game's `xs_…`:

```js
// Tamriel on Skyrim SE (or the Commonwealth on Fallout 4 with a matching near grid)
scene_view({"session":"xs_…","worldspace":"0000003C","grid":[4,-12,6,-10],"overview":true})
// Stock Starfield: New Atlantis on Jemison, north up
scene_view({"session":"xs_…","worldspace":"Starfield.esm:0001251B","grid":[-1,-1,1,1],"overview":true,"objectLod":true,"width":1024,"height":1024})
```

On Starfield the grid selects near detail, **not** the full extent. New Atlantis has a fixed 14×14 BTD footprint, 100 m per cell (about 1.4 km square). Terrain extended outside the authored limits is preview scenery. Expect city composites and selected large placements, not street-level crowds. For an oblique view add `camera:{eye:[-450,1370,1440],look_at:[0,100,-5],up:[0,1,0],fov:57}`. The Starfield overview requires xEdit 0.48+ and a host-configured `BGS_XEDIT_EXPORT_ROOT` shared by the xEdit and scene servers. The call takes its own current `world.export_placements` snapshot and cleans up its export; do not pre-export, reset the root, or hand it an old file. A New Atlantis run took ~255 s cold and ~84 s on a second view, with a ~26 MB placement snapshot and ~0.9 GB of working cache. Reserve several GB for a full exterior. Allow minutes for Skyrim/Fallout overviews too.

**“Are there people at the medical station?”** Use an ordinary close view on Stock Starfield — not a map. Authored actors are included automatically. Exterior coordinates are `[X, height, -gameY]` in metres.

```js
scene_view({"session":"xs_…","worldspace":"Starfield.esm:0001251B","grid":[1,3,1,3],"camera":{"eye":[194.92,243.9,-341.1],"look_at":[193.74,243.36,-343.51],"up":[0,1,0],"fov":61}})
```

Check the image as well as the actor and part receipts. This cell had three placed actors and 31 parts; two people were in that shot. It is an approximate idle pose, not live AI, cloth or complete face morphs. For outfit provenance use `actor.appearance` in `xedit-automation`. For a walk use the same arguments with `scene_start`, `stream:true, windowSize:1`, then capture. Moving 100 m south and back can unload and remount those parts; verify the center, actual near readiness and the returned frame on the same worker. Budget minutes and several GB for a first BTD view; a warm move may take seconds or tens of seconds if the next cell is still loading.

**“Can I see better shadows?”** Set `lighting:"quality"` on an **exterior** `scene_view` or `scene_start` at launch. Omit it or use `"legacy"` for the default Mobile path. To compare, repeat the same request changing only `lighting`:

```js
scene_view({"session":"xs_…","worldspace":"0000003C","grid":[4,-12,6,-10],"lighting":"quality","camera":{"eye":[22950,620,44500],"look_at":[22176,100,45867],"up":[0,1,0],"fov":65}})
```

Quality uses Forward+, cascaded shadows, ambient occlusion and ACES. Compare the same time, camera and dimensions, not file sizes. Allow the same minutes and GB-scale temporary space as the ordinary exterior for each pass. The observed ~75–78 MiB increase at 720p is **GPU memory**, not disk usage; GPU frame times are not end-to-end startup times.

**“What did one MO2 mod change?”** Use `comparing-bgs-mod-visuals` on Skyrim SE / Fallout 4. It requires a managed launcher and authorized **T3 full-control**, not just read-only access. Never raise the ceiling or toggle the source profile. With MO2 closed and the exact enabled mod and profile selected, put this view in a new UTF-8 file, for example `farm.json`:

```json
{"worldspace":"0000003C","grid":[4,-12,6,-10],"camera":{"eye":[22950,620,44500],"look_at":[22176,100,45867],"up":[0,1,0],"fov":65},"objectLod":true}
```

```powershell
# From the matching distribution root; $instance, $profileName and $modName are the user's exact values.
python -B tools/bgs-mod-compare/compare.py --root "$instance" --profile "$profileName" --mod "$modName" --view .\farm.json --out .\farm-compare
```

Use a **new** output directory outside the instance. Allow two launches and two renders (minutes, potentially tens of minutes; reserve several GB). Inspect `before.png` (OFF), `after.png` (ON), `heatmap.png` and `comparison.json`. Pixel counts intersect changed pixels with draw coverage on either side; they overlap, not independent causal shares. Report unassigned pixels and asset gaps. If restoration or clone identity is uncertain, retain the recovery evidence. On read-only hosts offer `mo2_assets_resolve` as a winner check, **not** a visual comparison.

### 3. Move the camera in a resident interior or record view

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
scene_capture({ "session": "sc_…", "out": "<WORKSPACE>\\.dsh\\artifacts\\my-task" })  // keep a copy
```

Without `poses`, `scene_capture` returns one PNG inline by default. Keep the resident session rather than re-exporting with `scene_view` for each camera move. Capture reuses loaded scene data; a cold start or a newly entered streaming cell still has work to do. Keep the same resolution when comparing edits.

For a single frame, `delivery: "file"` returns its verified size, SHA-256 and host-local path without inline image bytes. `diagnostic: true` adds a normals audit draw; only resident packages support it (an exterior stream refuses with `diagnostic_unsupported`).

**Want to look around? Pass `poses` instead of alternating camera and capture calls.** On a resident package session, pass one to eight absolute camera poses:

```json
scene_capture({
  "session": "sc_…",
  "poses": [
    {"eye": [0,6,2], "look_at": [0,2,1.5]},
    {"eye": [0,6,2], "look_at": [1,2,1.5], "fov": 60}
  ]
})
```

Read the ordered PNGs from `data.frames[i].path`; each has its own camera, effective `fov`, size, SHA-256, and timing. The batch keeps the existing up/span; `fov` is a per-frame override in degrees on a perspective camera. The original camera and FOV are restored and the scene revision is unchanged on success. Poses are file-only and cannot be combined with `diagnostic: true`; finite and streaming exteriors are not supported. `out` keeps the files after `scene_close`; without it the paths live only as long as the session. Input errors reject the whole list before drawing; a failed batch does not return a successful partial frame list. On Godot RenderingDevice, changing which lights cast shadows can incur a short atlas-settling delay. PNG and RGBA8 hashes always describe the actual captured frame. The lit-cabin comparison matched all eight frames byte-for-byte; in other scenes, do not assume cross-cadence byte identity. When comparing rendered pixels, the bounded acceptance tolerance is a maximum difference of 2 in an 8-bit channel and no more than 0.1% changed pixels per frame.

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

### 5a. “Put a table here, swap it for a stand, then remove it without reloading” (0.14.3)

Use a fresh, authorized **Stock owned-edit** xEdit session and a resident **CELL**, not a one-shot view. This example is Starfield, CJ's, `0025C675`. Confirm consent and verify the source REFR `0032368E` belongs to that room. Check the base records `002BFD5E` (table) and `002BFD52` (panel stand). Stop on a mismatch. The commands below use tool-call notation; substitute the current `xs_…`, `sc_…` and the **new FormID returned by this run**. A clean, unique patch name is required.

```js
scene_start({"session":"xs_…","cell":"0025C675","camera":{"eye":[4.85,-27.15,12.5],"look_at":[7.75,-25.03,10.99],"up":[0,0,1],"span":4.2}})
// Once ready, capture the unmodified room and note the worker PID.
scene_capture({"session":"sc_…"})
xedit_call({"session":"xs_…","command":"files.create","args":{"fileName":"PreviewCJ.esp","initialMasters":["Starfield.esm"]}})
// Establish the parent group in the patch. Do not edit the donor.
xedit_call({"session":"xs_…","command":"records.copy_into","args":{"source":{"file":"Starfield.esm","formId":"0032368E"},"target":{"file":"PreviewCJ.esp"},"mode":"override","deepCopy":true,"copyRecordBody":true}})
xedit_call({"session":"xs_…","command":"records.create","args":{"targetFile":"PreviewCJ.esp","signature":"REFR","parent":{"file":"PreviewCJ.esp","formId":"0025C675","subGroup":"Temporary"}}})
xedit_call({"session":"xs_…","command":"elements.set_value","args":{"file":"PreviewCJ.esp","formId":"<newID>","path":"NAME","value":"002BFD5E"}})
```

Repeat the last `elements.set_value` with each `path` and string `value` below, still on `<newID>` (these are display values, not raw float bits):

| Path | X | Y | Z |
|---|---:|---:|---:|
| `DATA\Position\X`, `DATA\Position\Y`, `DATA\Position\Z` | `"7.53"` | `"-25.049971"` | `"10.400001"` |
| `DATA\Rotation\X`, `DATA\Rotation\Y`, `DATA\Rotation\Z` | `"0"` | `"0"` | `"90"` |

```js
scene_apply_records({"session":"sc_…","records":["PreviewCJ.esp:<newID>"]})
scene_capture({"session":"sc_…"})
xedit_call({"session":"xs_…","command":"elements.set_value","args":{"file":"PreviewCJ.esp","formId":"<newID>","path":"NAME","value":"002BFD52"}})
scene_apply_records({"session":"sc_…","records":["PreviewCJ.esp:<newID>"]})
scene_capture({"session":"sc_…"})
xedit_call({"session":"xs_…","command":"records.mark_deleted","args":{"file":"PreviewCJ.esp","formId":"<newID>","expectedDeleted":false}})
scene_apply_records({"session":"sc_…","records":["PreviewCJ.esp:<newID>"]})
scene_capture({"session":"sc_…"})
```

At each step verify the winning `cell.references` row, the action (`upsert`, `upsert`, `deleted`) and the picture on the **same PID and camera**. A deleted row can have `position.present:false`; do not physically delete it or mistake a missing row for a deletion. The reference run went 731 → 733 → 734 → 731 active draws; the last PNG matched the first. A position-only update can reuse an instance; a new or changed model needs a small extra export. Allow minutes and GB-scale scratch for the initial room, seconds or longer per new asset, and usually seconds per subsequent capture. Close the scene, inspect `xedit_dirty` and stop the disposable Stock session normally. No save or flush.

### 6. Tear down

```json
scene_close({ "session": "sc_…" })
xedit_stop({ "session": "xs_…" })
```

`scene_close` exits the worker, drops the session, deletes its registry record **and removes the session work directory** (`<BGS_SCENE_WORK_ROOT>\\<sc_…>`, which holds the package, the frames and the worker logs — one interactive session can be a few hundred megabytes). A directory you named with `out` is left alone; the receipt reports `cleanup.removed`. If close fails the worker may still be alive, so the record and the directory are kept for the next process to adopt or reclaim.

**A worker outlives the MCP.** If the MCP restarts (plugin reload, crash), the next process reads the on-disk session registry (`<BGS_SCENE_WORK_ROOT>\\sessions\\<sc_…>.json`), re-attaches a worker that still answers, and keeps the same `sc_…` id; a session whose worker and MCP are both gone is closed best-effort, its work directory removed, and it is listed under `reclaimedAtStartup` in `scene_status`. So after a restart, run `scene_status({})` and look for `adoptedAtStartup` / the session list before starting a new session — starting a second worker on the same GPU is avoidable.

A normal one-shot `scene_view` removes its private `sv_…` work directory after returning the PNG inline. Pass `out` to keep the PNG and receipt on disk; receipt paths under the private work directory are not durable. `keepSession` / `keepPackage` explicitly retain work files. The frozen asset cache keeps at most 2 GiB at rest by evicting least recently used idle entries; entries last observed without a live xEdit session for an hour are removed even below the cap. A render actively using an entry is never evicted.

After closing your scene, check `xedit_dirty` on the same `xs_…`. For a MO2 preview, use `xedit_stop({ session: "xs_…", discard: true })` only if the dirty files are new, unsaved test plugins created through `files.create` in that session and `pendingShutdownSave.count` is zero. Check the names in `data.discardedFiles` and `status: "not_started"`. It does not save, flush, shut down MO2, or discard dirty existing plugins. Save attempts or scripts can make provenance uncertain; a refusal leaves the session open. Do not fall back to `force: true`. Under `stock-owned-edit`, plain `xedit_stop` already discards in-memory edits. If you own an MO2 process started by the managed launcher, close it normally after xEdit has exited so the supervisor can restore the previous profile.

## Common Errors

| Error you see | What it means | What to do |
|---|---|---|
| `data_occupied` (in `xedit_status` after `xedit_start`), or `pid N holds the same Data directory` on older builds | The Stock launcher found an editor or game using that Data and did not start a second process. The failure names its PID and executable | Match the PID to a session in `xedit_status`. Reuse a compatible session you own, or resolve pending changes and stop it normally before retrying. If it belongs to someone else, coordinate with the owner or use another approved Data directory. Never kill an xEdit process by name. |
| `Data parent "…" is not one of the host's allowed Stock roots: …` | The Data directory's parent is outside the roots this host approved (or the path is spelled differently from the approved one) | The message lists the approved roots; use the Data directory under one of them. Do not edit the host's allow-list from inside a task. |
| `code: "invalid_frame"`, `sessionClosed: true` on `scene_capture` | The frame had no visible shaded geometry — a camera move or a record edit took everything out of view. The worker closed itself; the `sc_…` session is gone | `scene_camera({ "look_at": "<the record you moved>" })` or `preset: "interior"` first; if the session is already closed, `scene_start` again. For edits, keep the movement small enough that the object stays in frame. |
| `mutation_not_allowed` | You tried to edit a game master | Patch plugin + `records.copy_into` override (step 5), then edit the override. |
| `state_violation: Call xedit_session first` | The session had no live daemon context to read: the daemon is not ready, or the context was lost when the toolset was rebuilt (adoption after an MCP restart, a relaunch). Domain tools re-observe automatically when the daemon is ready, so seeing this means the daemon itself is not ready | `xedit_status({ "session": "xs_…" })`; wait for `status === "ready"`, then call `xedit_session` again. |
| `code: "restart_required"` on `xedit_start` | `buildRefs` was passed to an already-ready session; the reference build is chosen at launch | If needed, use `xedit_build_references({"session":"xs_…"})` on a supporting daemon. Otherwise check dirty/pending state and restart only a clean session you own with `buildRefs:true`; do not force-discard work. |
| `references_not_built` from `records.referenced_by` | The daemon was launched without xEdit's `-buildrefs`, so it has no reference table | Only when you actually need reference counts: `xedit_start({ …, "buildRefs": true })`. It costs startup time on a large load order; `xedit_session` reports `referencesBuilt` (null = the daemon's contract does not say). |
| `xedit_start` refused with `[xedit pid N was closed …]` | The launch never reached readiness; the client closed that process in the same call and named its pid | Read the `reason:` in the message and fix that (wrong Data, pin mismatch, held target). Nothing is left holding the Data directory. |
| `code: "retained_owned_process"` | An earlier owned attempt left a process whose close was not confirmed; the latch is held | Inspect the `residual` evidence in the receipt (`occupancyFile`, pid); stop that session (`xedit_stop`) or, if it is not in any session table, close it by its recorded pid — never by process name. |
| `ambiguous_session` | More than one xEdit session exists and `session` was omitted | Pass `session: "xs_…"` explicitly. |
| `code: "worldspace_grid"` | The grid was missing, not four integers, or inverted | Pass `grid: [x0, y0, x1, y1]` with `x0 <= x1` and `y0 <= y1`. |
| `code: "unsupported_game"` (worldspace) | The session's game does not match a supported renderer profile | Check the xEdit session's game and whether the installed release supports its terrain route. |
| `code: "worldspace_ring"` | The pinned LOD4 ring document is stale or not pinned | Regenerate it with the LOD owner (fo4-world / scene-data); this tool verifies pins, it never repairs them. |
| `code: "exterior_finite"` on `scene_camera`/`scene_capture` | The exterior job already exited | For a new single frame, call `scene_view`. For a moving camera, start a supported `scene_start` with `stream: true`. |
| Stream status changes cell but `camera_cell_near_ready` is false; `failed` contains `asset_scan` / `unsafe_path` | The stream can move but no near package was mounted | Check that scene MCP and skills use the same updated release (0.13.2 fixes inherited temp on the resident worker). Report the per-cell errors if persistent. Do not disable path protection or count a far-only frame as a pass. |
| `xedit_base: no loaded file owns form prefix FE` / `FD` | An older renderer resolved only the first byte of the FormID | Confirm the updated renderer, then retry the full `FILE:FORMID` for the live record. Do not strip the index or edit a different record. |
| `missing-asset scan failed` or `no --asset-archive/--asset-source was given` for a zero-config MO2 interior | The view could not complete a required dependency from the session's asset source | Confirm mode, profile and versions; inspect the exact logical path with `mo2_assets_resolve`. Report the error and `cleanup.removed` if present. Do not pass stock archives or a manual root in place of MO2. |
| `code: "assets"` on an exterior | The xEdit session records neither an MO2 instance nor a Data directory | Start the session with an explicit `dataPath` (stock) or a bound MO2 instance. |
| `unknown_session` / `session_dead` on a scene call | The xEdit session was stopped, or its daemon died | `xedit_status({})`; start a new session; the scene session must be restarted too. |
| First frame takes minutes | The first render can include materialization, package export and Godot startup. Large interiors can exceed ten minutes. | Wait for the receipt or follow the returned `sc_…` status. A later capture on the same worker is cheaper than a new view. Check receipt cache statistics rather than inferring a hit or miss from elapsed time. |
| `cell.references` is refused on `stock-read-only`, or a cell view falls back to a script | The installed daemon or Stock launcher is older than the native read-only scene path | Verify the updated installation and run the native read again. Do not grant edit consent just to view a cell. |
| `unsupported_raster*` / material notes in the receipt | The renderer downgraded or skipped a material or model | Keep the frame and report the annotation; the preview may differ from the game. |
| `No strings file for lstring ID …` on a CELL display name | The session could not resolve localized text; this does not determine whether the cell can render | Confirm the CELL's FormID and EditorID, then check the render receipt and image. |

If a frame is entirely black or filled with a single material, first suspect that the eye is inside a wall, floor or another mesh. Reset to `preset: "interior"` or set an absolute eye in clear space and capture again before diagnosing assets or lighting. `look_at: "FILE:FORMID"` does not avoid collisions.

**Isolate standalone exterior probes.** A probe starting its own xEdit and scene MCP processes must set `BGS_XEDIT_SESSION_REGISTRY` to the **same private directory for both servers**, and set `XEDIT_CLIENT_SESSION_BASE_PATH` for its xEdit client to a private directory. Give the probe `BGS_SCENE_WORK_ROOT` of its own as well. Sharing a production registry can let another host's startup reclaim invalidate the probe's live `xs_…` during rendering. These are launcher environment variables for standalone probes, not arguments to tools in a configured client. This isolates bookkeeping, not the game's Data directory: a real same-Data conflict still has to be resolved separately.

## Support Matrix

| Game | xEdit session | `scene_view` / `scene_start` (record or cell) | Resident session + `apply_records` | Notes |
|---|---|---|---|---|
| TES5 classic (SE 1.5.97) | ✅ | ✅ record and cell verified (cell `000133C6`: **484 placed references**, of which **145 distinct models** enter the package as **390 instances** — markers and model-less refs are not drawn) | ✅ verified (camera moves + edit pushed live) | Reference target; use it to check a suspected tool bug first. |
| TES5 NG (SE 1.7.x) | ✅ | Record, cell and exterior grid | Resident cameras and `scene_apply_records` for selected REFRs; mounted LAND refresh only in `stock-owned-edit` streams, not distant LOD | Use `[4,-12,6,-10]` for Riverwood. |
| FO4 | ✅ | Zero-config `scene_view` for interiors (including lights and height fog) and exterior grids | Interior REFR edits, exterior REFR updates and Stock owned-edit LAND refresh | Use `00001E44` for a lit interior or Commonwealth `[6,6,8,8]` for an exterior. |
| Starfield | ✅ | Stock interiors, including automatic multi-part rooms and CDB | Camera/capture, live REFR add/swap/remove in CJ's, selected near-object updates in Stock streams | 100 m BTD cells, finite authored overview, nearby idle actors; no classic LOD ring. |

**Read-only sessions can render.** `stock-read-only` is enough for both records and cells in supported games. `data.cell.rosterSource: "cell.references"` confirms the cell was read by the native daemon. Older builds can fall back to `script` or refuse the native read. Use a current daemon and Stock launcher for read-only rendering; do not switch to edit mode as a workaround.

"Package mode" means someone already exported a `bgs-scene-cpu-package/v1` `scene.json`; pass it as `package` (or `scene`) to `scene_start`. It is not required for the TES5 and FO4 examples above.

Exterior coverage: **TES5 and FO4 render near LAND, placed objects and distant LOD rings**; supported finite views include authored water planes, not a simulation of game water, weather or effects. Starfield exteriors require Stock and a Starfield WRLD selector. Use a 100 m BTD grid, `objectLod: true` for authored city composites, or `overview: true` for finite fixed-world coverage. No classic `ring` or `grass`. For nearby actors use an ordinary view or a stream.

## Verification Checklist

Before you claim a scene render worked:

1. The tool returned `ok: true` **and** a PNG — read the image, describe only what you see.
2. For "did my edit show up": the after-frame hash differs from the before-frame hash and the difference is in the expected place.
3. `scene_capture` wall time was within budget (< 5 s hot).
4. Resident `scene_close` confirmed exit (streaming reports `data.exitCode: 0`; an interior worker may report `exit_code`), and `xedit_stop` returned `not_started`. A one-shot view need not expose a worker PID; do not invent a `scene_close` target for it.
5. No leftover xEdit/Godot processes of yours: check by pid / your own session directory only.

## Outputs

- Inline PNG (1280×720 by default) for `scene_view`, `scene_capture`, and live-cell `scene_start`. Exterior stream start returns readiness metadata; request a capture for its first PNG.
- Receipts: `bgs-scene-view/v1` from `scene_view`/`scene_start`, the worker's capture receipt from `scene_capture`, the applied-placement list from `scene_apply_records`.
- On disk (when you pass `out`, or under the session work root): the PNG plus the package/manifest the worker used. These are evidence, not deliverables — keep the picture, drop the intermediates when you close out the task.

## Related Skills

- `xedit-automation` — the routing hub for anything xEdit (this skill only covers what the renderer needs from it).
- `xedit-conflict-audit` — conflicts and winning overrides, when "does it look different" is really "which record wins".
- `writing-bgs-load-order` — when the edit you want to see is a plugin that is not even loaded yet.
