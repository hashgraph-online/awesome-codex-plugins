---
name: imagera-class-promo-set
description: "A studio or coach wants promo images for a class. Use when: \"Promo images for my spin class\", \"A poster for my yoga class with my photo\", \"fitness class\", \"gym promo\", \"class promo\", \"yoga class poster\". Runs the Imagera \"Class promo set\" template (three pictures, about a minute)."
---

# Class promo set

A wide cover of your studio, a portrait of the coach and a poster, with your class name spelled exactly. The studio and coach stay as photographed.

## When to use

A studio or coach wants promo images for a class.

## How to run it

- Ask for a studio photo, a coach photo and the class name exactly.
- Only a coach who agreed. Set only the class name: no times, prices or claims unless they add them to the name.

## Inputs

- `studio` (image) — a photo of the studio or gym
- `coach` (image) — a photo of the coach
- `class_name` (text) — the class name, exactly

## Steps

1. Cover
2. Coach portrait
3. Poster

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "class-promo-set"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/class-promo-set` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
