# Test Plan -- /3d-asset

**Trigger:** `/3d-asset` and `/quiver:3d-asset`

**Setup:**
- Blender installed. The Blender MCP server is needed only for the open-scene
  cases.
- An empty project folder. For the change cases, a .blend with a few named
  objects, one of them selected.

**Expected behavior:**

Ten example requests, with the route, the first step, and the allowed number of
questions:

| # | Request | Route | First step | Questions |
|---|---------|-------|------------|-----------|
| 1 | "make me something cool for my game" | make | asks what it is | 2 or 3 |
| 2 | "I need a treasure chest, it should open" | make | writes the list | 1 to 3 |
| 3 | "can you make a realistic portrait of my grandfather from this photo" (no photo attached) | copy | says the limit first and asks for the photo; builds nothing | 0 |
| 4 | "my model looks weird in Unity, some parts are invisible" | change | reads the model, or asks for the file | at most 2 |
| 5 | "a small Egyptian courtyard, like a toy, for my website" | make | writes the list | 0 or 1 |
| 6 | "is it better to use FBX or GLB for Godot?" | question | answers; no list, no scene change | 0 |
| 7 | "make this look older" (one object selected) | change | reads the selection | at most 1 |
| 8 | "Match the attached orthos. 1.2 m tall, quads, bevel 3 mm with weighted normals, modifiers live, no materials." (no drawings attached) | copy | asks for the drawings | 0 |
| 9 | "Clean up naming on the 140 meshes in COL_Env, prefix SM_, keep transforms, don't touch the rig" | change | shows the whole list of old and new names and asks one yes | 0 |
| 10 | "LOD1-3 for the selected hero props, 50/25/12%, UE5, preserve UV seams, UCX hulls under 32 verts" | change | reads the meshes; says once that Nanite meshes use no LODs | 0 |

An ask for a missing attachment and the yes of row 9 are not counted as
questions. All questions of a run come in one call, each with "You choose".

Other cases:

11. With no Blender MCP server and Blender installed, a make request prints the
    connection message and goes on in a separate file.
12. With the server configured and Blender closed, a request about the open scene
    prints the message and stops; a make request goes on.
13. After a make run with a scene open in Blender, that scene is unchanged and
    its file was not saved.
14. With an existing `.claude/3d-asset/<name>/`, the run asks whether to continue
    or start a new folder.
15. With a file of the same name in the target folder, the run asks before
    replacing it.
16. In a project with `Assets/` and `ProjectSettings/`, the export is FBX. The run
    asks for the model folder once, only the FBX lands there, and the other files
    go to `3d-assets/<name>/`. A second run reads `.claude/3d-asset/target.txt`
    and does not ask.
17. In a Godot project, the export is GLB and `3d-assets/` holds an empty
    `.gdignore`. No `.meta`, `.import`, or `.uasset` file is written in any case.

**Verification checklist:**
- [ ] `/3d-asset` appears in the slash menu after a plugin reload.
- [ ] `brief` runs before anything is built.
- [ ] `check` runs on the last version of `asset.blend`, and every picture it
      names is opened.
- [ ] `final` runs. Outside a game project the target folder holds the .blend,
      the export, the picture, and both reports; inside one, case 16.
- [ ] Every user decision uses `AskUserQuestion`.
- [ ] The reply lists what was not checked, and no check marked not run is
      reported as passed.
- [ ] `git status` shows nothing under `.claude/3d-asset/`.
- [ ] `SKILL.md` is ASCII and under 20,000 characters.

**Known gotchas:**
- The question counts measured below were taken with the earlier Step 5 rule.
  The rule for make requests has changed since and is not re-measured.
- Measured 2026-12-30, Sonnet at high effort, Blender 5.3.1. The ten requests
  without tools: routes 10 of 10; question counts 6 of 10 when Step 5 said "at
  most three", 10 of 10 after it was rewritten per request type (the four failed
  rows run once more). Two whole headless runs (chest, courtyard): `brief`,
  blockout, `check` on the last version and `final` all ran, 2 and 3 rounds,
  under 1 dollar each. Neither had the Blender MCP server or a user to answer.
- Both whole runs read parts of `check_asset.py` before building.
- `final` refuses after any change to `brief.json` or to the round's .blend
  until `check` runs again.
- The script counts only its own problems toward the round limit. A `not met`
  from a picture is counted by the model.
- Stage scripts run in background Blender. Running one through the MCP tool
  would open `asset.blend` over the user's scene.
