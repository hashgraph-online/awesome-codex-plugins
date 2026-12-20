---
name: imagera-car-listing-photos
description: "Someone selling a car wants cleaner listing photos from one picture. Use when: \"Make my car listing photos look professional\", \"Put my car in a showroom\", \"car listing\", \"car photos\", \"car for sale photo\", \"vehicle listing\". Runs the Imagera \"Car listing photos\" template (three pictures, about a minute)."
---

# Car listing photos

Your car from one photo in a studio, a showroom and on an open road. Every panel, mark and detail stays as photographed, and the number plate is left blank.

## When to use

Someone selling a car wants cleaner listing photos from one picture.

## How to run it

- Ask for one clear photo of the car.
- Never hide damage or change the car: buyers rely on these. Say so if asked to remove a scratch.

## Inputs

- `car` (image) — a photo of the car

## Steps

1. Studio
2. Showroom
3. Open road

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "car-listing-photos"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/car-listing-photos` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
