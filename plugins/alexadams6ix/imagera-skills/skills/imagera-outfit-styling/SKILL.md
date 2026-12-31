---
name: imagera-outfit-styling
description: "Someone wants to see their own clothes styled on themselves for different occasions. Use when: \"Show me four ways to style this jacket\", \"Style these clothes on me for work and weekend\", \"style my outfit\", \"outfit ideas\", \"style these clothes\", \"how to style\". Runs the Imagera \"Outfit styling\" template (four outfit pictures, about a minute)."
---

# Outfit styling

You, wearing the clothes from your photos, styled four ways: street, office, evening and weekend. Your face and body stay as photographed; each piece keeps its colour and details.

## When to use

Someone wants to see their own clothes styled on themselves for different occasions.

## How to run it

- Ask for a full-body photo of the person and photos of the clothes.
- Only style the person asking or someone who agreed. It shows the look, never the fit or size.
- Check each look keeps the face and every garment unchanged; re-run only the one that drifted.
- For one garment on one person, offer Virtual try-on (/virtual-try-on).

## Inputs

- `person` (image) — a full-body photo of you
- `clothes` (image) — photos of the clothes to style

## Steps

1. Street look
2. Office look
3. Evening look
4. Weekend look

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "outfit-styling"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/outfit-styling` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
