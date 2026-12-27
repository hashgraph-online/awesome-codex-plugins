---
name: imagera-rental-listing-set
description: "A host or landlord wants listing photos and a details card from a room photo. Use when: \"Make my Airbnb photos look better\", \"Listing photos and a details card for my flat\", \"rental listing\", \"airbnb photos\", \"holiday let photos\", \"apartment listing photos\". Runs the Imagera \"Rental listing set\" template (four pictures, about a minute)."
---

# Rental listing set

From a room photo: a bright cover shot, a tidied version, an evening shot and a details card with your words. Rooms, fittings and views stay as photographed.

## When to use

A host or landlord wants listing photos and a details card from a room photo.

## How to run it

- Ask for a room photo and the exact words for the card.
- Never remove or add anything built in, or improve the view: a listing must show what guests get.
- Set only the words given; never add a price, rating or claim.

## Inputs

- `room` (image) — a photo of the main room
- `details` (text) — the details card text, exactly — rooms, features, price if you want it shown

## Steps

1. Cover
2. Tidied
3. Evening
4. Details card

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "rental-listing-set"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/rental-listing-set` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
