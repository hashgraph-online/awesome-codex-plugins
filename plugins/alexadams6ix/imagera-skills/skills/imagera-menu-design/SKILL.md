---
name: imagera-menu-design
description: "A restaurant or café wants a menu designed with its exact dishes and prices. Use when: \"Design a menu for my café with these prices\", \"Make a menu board for my food truck\", \"menu design\", \"restaurant menu\", \"menu board\", \"design a menu\". Runs the Imagera \"Menu design\" template (three pictures, about a minute)."
---

# Menu design

A printed menu page, a wall menu board and a square post, setting your restaurant name, dishes and prices exactly as you typed them. The board and post are built from the page.

## When to use

A restaurant or café wants a menu designed with its exact dishes and prices.

## How to run it

- Ask for the name and each dish with its price, one per line; the look and a dish photo are optional.
- Set only what they typed: never invent dishes, prices or descriptions.
- Check every line letter by letter and every price digit by digit; re-run a picture with a slip. Long menus set less reliably: suggest splitting them.

## Inputs

- `restaurant` (text) — the restaurant’s name
- `dishes` (text) — each dish with its price, one per line, exactly as it should read
- `look` (text, optional) — the look — colours, type, mood
- `photo` (image, optional) — a photo of a signature dish, if you have one

## Steps

1. Menu page
2. Menu board
3. Menu post

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "menu-design"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/menu-design` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
