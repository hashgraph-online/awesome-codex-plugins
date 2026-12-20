---
name: imagera-hairstyle-try-on
description: "Someone wants to see different haircuts on their own face before a salon visit. Use when: \"What would I look like with a bob?\", \"Try four haircuts on my selfie\", \"hairstyle\", \"haircut\", \"try a new hair\", \"hair try on\". Runs the Imagera \"Hairstyle try-on\" template (four pictures, about a minute)."
---

# Hairstyle try-on

Four haircuts on your photo, one per picture, each written in its own box so you can change any of them. Your face stays as photographed.

## When to use

Someone wants to see different haircuts on their own face before a salon visit.

## How to run it

- Ask for a clear, front-facing photo; the four haircuts are editable.
- Only the person asking or someone who agreed. Keep the face exactly.

## Inputs

- `photo` (image) — a clear, front-facing photo of you
- `cut_1` (text, optional) — the first haircut
- `cut_2` (text, optional) — the second haircut
- `cut_3` (text, optional) — the third haircut
- `cut_4` (text, optional) — the fourth haircut

## Steps

1. Haircut 1
2. Haircut 2
3. Haircut 3
4. Haircut 4

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "hairstyle-try-on"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/hairstyle-try-on` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
