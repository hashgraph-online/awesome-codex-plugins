---
name: imagera-pet-portraits
description: "Someone wants artistic portraits of their pet. Use when: \"Make an oil painting of my dog\", \"Royal portrait of my cat\", \"pet portrait\", \"portrait of my dog\", \"portrait of my cat\", \"my dog as a painting\". Runs the Imagera \"Pet portraits\" template (three pictures, about a minute)."
---

# Pet portraits

Your pet as a classical oil painting, a regal portrait in costume and a die-cut sticker, each recognisably your animal.

## When to use

Someone wants artistic portraits of their pet.

## How to run it

- Ask for a clear, well-lit photo of the pet.
- Check the markings match; re-run a portrait that drifted.

## Inputs

- `pet` (image) — a clear photo of your pet

## Steps

1. Oil painting
2. Regal portrait
3. Sticker

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "pet-portraits"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/pet-portraits` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
