---
name: imagera-cartoon-3d
description: "Someone wants their photo turned into a 3D animated character and figure. Use when: \"Make me a 3D cartoon character\", \"Turn my photo into a toy figure\", \"3d cartoon\", \"cartoon version of me\", \"animated version of me\", \"collectible figure of me\". Runs the Imagera \"3D cartoon me\" template (three pictures, about a minute)."
---

# 3D cartoon me

You as a 3D animated character: a portrait, the character in a scene you name and a collectible vinyl figure on a shelf.

## When to use

Someone wants their photo turned into a 3D animated character and figure.

## How to run it

- Ask for a clear photo; the scene is optional.
- Only the person asking or someone who agreed; never a real public figure.

## Inputs

- `photo` (image) — a clear photo of the person
- `scene` (text, optional) — where the character is

## Steps

1. Portrait
2. Scene
3. Figure

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "cartoon-3d"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/cartoon-3d` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
