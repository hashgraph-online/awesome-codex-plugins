---
name: imagera-brand-trims
description: "A clothing brand wants to see its logo on patches, labels and tags. Use when: \"Make a woven label and hang tag from my logo\", \"Show my logo as an embroidered patch\", \"woven label\", \"care label\", \"hang tag\", \"embroidered patch\". Runs the Imagera \"Labels and patches\" template (four pictures, about a minute)."
---

# Labels and patches

Your logo as an embroidered patch, a woven neck label, a care label and a hang tag. The only words are the logo’s and the care text you type, spelled as you wrote it.

## When to use

A clothing brand wants to see its logo on patches, labels and tags.

## How to run it

- Ask for the logo; care label text is optional and is set exactly as typed.
- Never invent care instructions, fibre content or sizes.

## Inputs

- `logo` (image) — your logo
- `care` (text, optional) — the care label text, exactly as it should read

## Steps

1. Patch
2. Woven label
3. Care label
4. Hang tag

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "brand-trims"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/brand-trims` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
