---
name: comparing-bgs-mod-visuals
description: Show visible MO2 asset conflicts, preview the second provider in a disposable clone, or compare an enabled mod OFF/ON and rank changed REFRs, models and textures by visible pixels. Triggers - "what did this mod change visually", "compare a mod on/off", "show visible conflicts", "let the runner-up win", "这个 mod 在画面上改了什么", "模组画面对比", "冲突看图", "第二名胜出", "差异热图". Not an installer, plugin editor or permanent load-order fixer.
---

# Compare one mod or inspect visible conflicts

For **visible conflicts**, no mod name is needed. Use the same camera file, permissions and isolation as the OFF/ON flow below. With MO2 closed, use exactly one mode:

```powershell
python -B tools/bgs-mod-compare/compare.py --root "$instance" --profile "$profile" --view "$cameraJson" --conflicts --out "$inventory"
python -B tools/bgs-mod-compare/compare.py --root "$instance" --profile "$profile" --view "$cameraJson" --promote "textures/architecture/farmhouse/woodpost02.dds" --out "$preview"
```

The first call gives `current.png` and `conflicts.json`: near mesh and material bindings with at least one actual visible pixel, winner and lower-ranked providers in descending order. Pixel counts describe visible surface coverage, not necessarily a visible difference; a normal page and the same surface's model can have the same count. Do not add rows. Unmapped surfaces, terrain, distant LOD and blended pixels may not appear.

Only if asked, use the **logical path from a previewable row** for `--promote`. That mode rebuilds the list, moves the second loose mod just ahead of the first in a temporary clone, then checks the winner before and after a second render. `before.png` means current order, `after.png` means promoted order. It also returns `conflicts.json`, `heatmap.png` and `comparison.json`. Report `selected_pixels` separately from **other** changed bindings: priority is per mod, not per file. A tie in content can change the winner and produce zero changed pixels. Never silently toggle a mod or reorder plugins to force an archive over a loose file. The original profile remains untouched.

## OFF/ON comparison

Use the shipped `tools/bgs-mod-compare/compare.py` from the same checkout as the scene and MO2 MCPs. It runs two finite `scene_view` calls, not the game. This is a managed Windows operation for Skyrim SE or Fallout 4. No new MCP tool is required.

1. Resolve the intended MO2 root, exact existing profile, and exact enabled mod name. Use `mo2_session`, `mo2_status`, `mo2_modlist` if needed. Do not guess a profile, kill another organizer, change permissions or substitute a different mod. Ask for missing scope if ambiguous. Confirm the host has authorized MO2 T3 (`full-control`) and the managed desktop launcher. A read-only installation must refuse before cloning; tell the user which permission is missing, never silently raise it.
2. `--view` takes a **file path**, not inline JSON. Use the user's explicit camera; if unknown, ask for a previous scene receipt and extract its actual eye/target/up and span or FOV. Save just the following fields as one UTF-8 JSON object. For a room use `{"cell":"000133C6","camera":{"eye":[0,-300,120],"look_at":[0,0,100],"up":[0,0,1],"span":560}}`. For an exterior use `{"worldspace":"0000003C","grid":[4,-12,6,-10],"camera":{"eye":[22950,620,44500],"look_at":[22176,100,45867],"up":[0,1,0],"fov":65},"objectLod":true}`. These show the shape, not a universal camera. Use base-game CELL/WRLD IDs present on both sides. Exterior axes are `(x,height,-game_y)`; indoor cameras use the game's Z-up frame. Put the camera **inside** `camera`, never as top-level eye/target. Optional `width`/`height` default to 1280×720.
3. Use the host's CPU and Data scheduling policy. Start with MO2 closed. The xEdit supervisor obtains and restores the organizer lease itself; do not pre-acquire its slot. The script only disables the target in its own temporary no-saves clone. It refuses a target whose disappearing plugins are required by other loaded files. Do not disable those plugins as a workaround.

```powershell
python -B tools/bgs-mod-compare/compare.py --root "$instance" --profile "$profile" --mod "$mod" --view "$cameraJson" --out "$newOutputFolder"
```

Use a new output directory outside the instance. Required host dependencies: Python 3.11+ with `mcp`, `numpy`, `Pillow`, Node, PowerShell 7, installed MCP dependencies, canonical MO2 integration, `BGS_MO2_DESKTOP_LAUNCHER`, `BGS_XEDIT_STOCK_EXECUTABLE`, `BGS_SCENE_GODOT`, `BGS_ARCHIVE_EXE`, and the matching scene release binaries (or host `BGS_SCENE_EXPORTER` / `BGS_SCENE_TERRAIN`). The host may also configure `BGS_COMPARE_PROFILE_GUARD` for an additional deletion precheck. Use the configured environment rather than embedding local paths or overriding the permission ceiling.

## Read the results

Inspect `before.png` (OFF), `after.png` (ON) and `heatmap.png`. `comparison.json` contains the actual camera, changed-pixel count, source identities and rankings. A pixel changes if the maximum RGB byte difference exceeds `--threshold` (8 by default). An object or asset's count is the intersection between changed pixels and that draw's visible coverage, unioned over both frames. The same pixel may touch several rows: **do not sum row counts or call these independent causes**. Lights, landscape, distant LOD, occlusions and partial transparency may leave changes unassigned. Distinguish disabled/removed records, asset overrides, and unchanged records affected only via shared assets. Report missing assets, unmatched cameras or a blocked cleanup explicitly.

If the controller refuses to close a foreign or dirty session, or if the clone's identity changed, preserve the reported evidence. Never remove a directory based on a name prefix or a user-supplied path.
