---
name: imagera-editorial-fashion-film
description: "Someone has one garment and wants an editorial lookbook of it being worn plus a short fashion film of the same look. Use when: \"Make a fashion lookbook film from this dress\", \"An editorial fashion film of my new jacket\", \"Lookbook and catwalk video for this knit set\", \"fashion film\", \"editorial film\", \"fashion campaign video\", \"fashion video\". Runs the Imagera \"Editorial Fashion Film\" template (one 4K lookbook sheet and one eight-second fashion film)."
---

# Editorial Fashion Film

Turns one garment photo into a six-panel editorial lookbook on one model, then films a eight-second fashion film from it with the garment kept exactly as photographed.

## When to use

Someone has one garment and wants an editorial lookbook of it being worn plus a short fashion film of the same look.

## How to run it

- Ask for one clear photo of the garment (flat, on a hanger or worn); the concept defaults to a high-fashion editorial with architectural daylight.
- The lookbook locks the garment and one invented model across six panels, and the film is shot from it; check the garment's cut, colour and print in the lookbook before relying on the film. Both are delivered.
- For lookbook stills only, offer the Flat to lookbook skill (/flat-to-lookbook); if the model must recur across campaigns, offer the Character ID skill (/character-id) first.
- Never change the garment's design, logo or print, and never use a real person's likeness as the model unless it is the person asking.

## Inputs

- `garment` (image) — a photo of the garment (flat, on a hanger or worn)
- `concept` (text, optional) — the campaign concept

## Steps

1. Lookbook plan
2. Lookbook sheet
3. Film prompt
4. Fashion film

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "editorial-fashion-film"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/editorial-fashion-film` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
