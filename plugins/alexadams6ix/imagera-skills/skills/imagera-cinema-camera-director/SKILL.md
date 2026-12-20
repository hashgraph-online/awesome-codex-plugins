---
name: imagera-cinema-camera-director
description: "Someone wants one cinematic shot built around a named camera move and lens: orbit, dolly zoom, FPV dive, bullet time, crash zoom, handheld tracking or a crane reveal. Use when: \"Give me a dolly zoom shot of a detective in a hallway\", \"An FPV drone dive down a waterfall onto a hiker\", \"Bullet time shot of my sneaker splashing through a puddle\", \"cinema camera\", \"camera director\", \"dolly zoom\", \"vertigo shot\". Runs the Imagera \"Cinema Camera Director\" template (one 4K camera sheet and one eight-second continuous shot)."
---

# Cinema Camera Director

Plans the shot on a camera and lighting sheet (start-to-end frames, camera path, light plot, lens), then films one continuous eight-second take with that move.

## When to use

Someone wants one cinematic shot built around a named camera move and lens: orbit, dolly zoom, FPV dive, bullet time, crash zoom, handheld tracking or a crane reveal.

## How to run it

- Ask for the scene and what happens in it; a photo of the subject is optional, the move defaults to 360 Orbit and the lens to 35mm Anamorphic.
- The sheet shows the move from start to end, the camera path and the light plot; the shot is filmed from what the sheet shows, as one unbroken take. Check the sheet before relying on the shot; both are delivered.
- For a slow orbit around a product in slow motion, offer the Orbit slow motion skill (/orbit-slow-motion); for several angles of one scene as stills, the Camera angles skill (/camera-angles); for a multi-shot film from a story, the AI Director skill (/ai-director).
- If the subject must look the same across several shots, offer the Character ID skill (/character-id) or the Object ID skill (/object-id) first. Never build a real person's likeness from a name.

## Inputs

- `scene` (text) — the scene and what happens in it
- `subject` (image, optional) — a photo of the subject
- `camera_move` (one of: 360 Orbit, Vertigo Dolly Zoom, FPV Drone Dive, Bullet Time Freeze, Crash Zoom, Handheld Tracking, Crane Reveal, optional) — the camera move
- `lens` (one of: 35mm Anamorphic, 85mm Portrait, 24mm IMAX Wide, Macro Close-up, optional) — the lens

## Steps

1. Camera plan
2. Camera sheet
3. Shot prompt
4. Camera shot

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "cinema-camera-director"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/cinema-camera-director` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
