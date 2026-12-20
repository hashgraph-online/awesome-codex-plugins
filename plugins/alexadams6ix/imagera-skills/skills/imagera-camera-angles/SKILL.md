---
name: imagera-camera-angles
description: "A filmmaker has one frame and wants coverage of the same moment from other angles. Use when: \"Give me more angles of this frame\", \"Coverage of this scene: wide, close-up, reverse\", \"camera angles\", \"more angles of this shot\", \"different angles of this scene\", \"coverage of this shot\". Runs the Imagera \"Camera angles\" template (six pictures, about a minute)."
---

# Camera angles

The same moment from your frame seen from six more angles: wide, low, high, over the shoulder, close-up and reverse. Same people, set, wardrobe and light.

## When to use

A filmmaker has one frame and wants coverage of the same moment from other angles.

## How to run it

- Ask for one frame.
- Parts of the set the frame never shows are invented: say so, and check continuity before cutting them together.
- To move an angle, offer Next shot that matches (/next-shot-that-matches).

## Inputs

- `frame` (image) — a frame from your shot

## Steps

1. Wide
2. Low angle
3. High angle
4. Over shoulder
5. Close-up
6. Reverse

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "camera-angles"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/camera-angles` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
