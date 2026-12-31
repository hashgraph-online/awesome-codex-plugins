---
name: imagera-floor-plan-views
description: "Someone wants to see a floor plan as furnished rooms. Use when: \"Turn this floor plan into 3D\", \"Show me what this apartment plan looks like inside\", \"floor plan\", \"floorplan\", \"3d floor plan\", \"plan to render\". Runs the Imagera \"Floor plan to rooms\" template (four pictures, about a minute)."
---

# Floor plan to rooms

Your floor plan as a 3D cutaway and three rooms seen from inside: the living room, the kitchen and a bedroom, in the style you name. Drawn from the plan; check proportions before relying on them.

## When to use

Someone wants to see a floor plan as furnished rooms.

## How to run it

- Ask for the floor plan; the style is optional.
- If the plan has no kitchen or bedroom, say that room will be invented and offer to skip it.
- Say the views are visualisations, not measured renders.

## Inputs

- `plan` (image) — the floor plan
- `style` (text, optional) — the interior style

## Steps

1. 3D cutaway
2. Living room
3. Kitchen
4. Bedroom

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "floor-plan-views"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/floor-plan-views` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
