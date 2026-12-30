---
name: imagera-banner-sizes
description: "Someone needs one banner design in several shapes for web, social and stories. Use when: \"Make my sale banner in every size\", \"Banners for web, story and square with my headline\", \"banner sizes\", \"banner set\", \"banner in every size\", \"resize my banner\". Runs the Imagera \"Banner sizes\" template (four banners, about a minute)."
---

# Banner sizes

One banner design in four shapes — wide, square, story and ultrawide — around your picture, with your headline and button text spelled exactly. The other sizes are built from the wide one.

## When to use

Someone needs one banner design in several shapes for web, social and stories.

## How to run it

- Ask for the picture, the headline and the button text, exactly.
- Set only those words; check each size letter by letter.

## Inputs

- `picture` (image) — the picture the banner is built on
- `headline` (text) — the headline, exactly
- `button` (text) — the button text, exactly — e.g. Shop now

## Steps

1. Wide
2. Square
3. Story
4. Ultrawide

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "banner-sizes"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/banner-sizes` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
