---
name: imagera-vfx-motion-studio
description: "Someone has a photo of a person or object and wants a short vertical clip with a visual effect: a world morph, liquid chrome, a time freeze, a hologram, explosive slow motion or a neon portal. Use when: \"Make a world-morph VFX video from my photo\", \"Liquid chrome reveal of this perfume bottle\", \"A neon portal opening behind me in this picture\", \"world morph\", \"world-morph\", \"vfx video\", \"vfx clip\". Runs the Imagera \"VFX & World-Morph\" template (one 2K keyframe and one eight-second vertical effect clip)."
---

# VFX & World-Morph

Stages the effect's peak moment on your own subject as a keyframe, then films a vertical eight-second clip that builds to it while the subject stays exactly as photographed.

## When to use

Someone has a photo of a person or object and wants a short vertical clip with a visual effect: a world morph, liquid chrome, a time freeze, a hologram, explosive slow motion or a neon portal.

## How to run it

- Ask for one clear photo of the person or object; the effect defaults to World-Morph Transition and the direction to cinematic high-contrast light with realistic physics.
- The keyframe shows the effect at its peak with the subject unchanged, and the clip builds to it; check the subject still matches the photo in the keyframe before relying on the clip. Both are delivered.
- For a plain slow orbit with no effect, offer the Orbit slow motion skill (/orbit-slow-motion); for one named camera move, the Cinema Camera Director skill (/cinema-camera-director).
- Only use a photo the person has the right to use, and never put a real person's face on someone else.

## Inputs

- `subject` (image) — a photo of the person or object
- `effect` (one of: World-Morph Transition, Liquid Chrome Reveal, Time-Freeze Orbit, Hologram Materialize, Explosive Slow-Mo, Neon Portal, optional) — the effect
- `direction` (text, optional) — any direction for the look

## Steps

1. Effect plan
2. Effect keyframe
3. Motion prompt
4. Effect clip

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "vfx-motion-studio"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/vfx-motion-studio` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
