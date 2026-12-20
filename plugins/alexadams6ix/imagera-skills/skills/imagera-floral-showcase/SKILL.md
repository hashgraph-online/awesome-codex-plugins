---
name: imagera-floral-showcase
description: "A florist wants an arrangement shown in several settings for a site or social. Use when: \"Show my bouquet on a wedding table\", \"Photos of my arrangement for my florist site\", \"flower arrangement\", \"bouquet photo\", \"florist photos\", \"floral arrangement\". Runs the Imagera \"Flower arrangement shots\" template (five pictures, about a minute)."
---

# Flower arrangement shots

Your arrangement from one photo in a studio, close up, on a wedding table, in a hotel lobby and as a gift. The flowers stay the ones you arranged.

## When to use

A florist wants an arrangement shown in several settings for a site or social.

## How to run it

- Ask for a clear photo of the arrangement.
- Keep the flowers honest: customers order from these.

## Inputs

- `arrangement` (image) — a photo of the arrangement

## Steps

1. Studio
2. Close-up
3. Wedding table
4. Lobby
5. Gift

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "floral-showcase"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/floral-showcase` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
