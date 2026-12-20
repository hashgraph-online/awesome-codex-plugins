---
name: imagera-time-of-day
description: "Someone wants a property, room or view shown at different times of day. Use when: \"Make a twilight version of my house photo\", \"Show this hotel room in the morning and at night\", \"day to dusk\", \"twilight photo\", \"time of day\", \"dusk photo\". Runs the Imagera \"Time of day\" template (four pictures, about a minute)."
---

# Time of day

A house, a room or a terrace from your photo at four times of day: morning, golden hour, dusk and night. Only the light changes.

## When to use

Someone wants a property, room or view shown at different times of day.

## How to run it

- Ask for one photo of the place.
- Only the light changes: for a property listing, say edited photos may need to be labelled where the listing site requires it.

## Inputs

- `photo` (image) — a photo of the house, room or view

## Steps

1. Morning
2. Golden hour
3. Dusk
4. Night

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "time-of-day"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/time-of-day` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
