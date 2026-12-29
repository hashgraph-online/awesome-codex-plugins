---
name: imagera-depth-guided-video
description: "Someone has a photo of a building, room, landscape or object and wants the camera to move through it while every line and proportion stays true. Use when: \"Depth-guided video from this photo of my living room\", \"Slow push-in through this building without bending the walls\", \"Turn this landscape photo into a parallax video\", \"depth guided\", \"depth-guided\", \"depth video\", \"depth map video\". Runs the Imagera \"Depth & Structure Video\" template (one 2K structure plate and one eight-second clip)."
---

# Depth & Structure Video

Makes a structure plate of your photo (same geometry, depth made clear), then films a eight-second clip from both, so walls stay straight and parallax stays true.

## When to use

Someone has a photo of a building, room, landscape or object and wants the camera to move through it while every line and proportion stays true.

## How to run it

- Ask for the photo and what moves and how the camera moves (a slow push-in, a lateral slide, curtains moving); the atmosphere defaults to exact geometry with cinematic natural light.
- The structure plate keeps the photo's geometry and makes depth clear; the clip moves through it. Check the plate has not moved or added anything before relying on the clip; both are delivered.
- For the same place shown at other times of day as stills, offer the Time of day skill (/time-of-day); for a place that must recur across films, the Location ID skill (/location-id) first.
- Never add rooms, windows, furniture or features the photo does not show, and never describe a property in ways the photo cannot support.

## Inputs

- `photo` (image) — the photo of the place or object
- `motion` (text) — what moves and how the camera moves
- `atmosphere` (text, optional) — the atmosphere you want

## Steps

1. Structure plan
2. Structure plate
3. Motion prompt
4. Structure clip

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "depth-guided-video"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/depth-guided-video` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
