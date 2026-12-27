---
name: imagera-brand-kit
description: "Create or extend a complete visual brand identity kit: logo lockups, colour palette board, stationery, packaging and social header. Use when: \"Build a complete brand kit for a specialty matcha café called Kiri\", \"Create a visual identity kit and packaging boards for our skincare brand\", \"brand kit\", \"brandkit\", \"brand identity kit\", \"visual identity\". Runs the Imagera \"Visual brand identity kit\" template (four cohesive brand-identity boards, about a minute)."
---

# Visual brand identity kit

Turns a brand concept (and optional existing logo) into four cohesive brand-book boards — logo lockup & colour palette presentation, typography & stationery system, tactile packaging showcase and wide social launch banner.

## When to use

Create or extend a complete visual brand identity kit: logo lockups, colour palette board, stationery, packaging and social header.

## How to run it

- Ask for the brand name, industry/product, aesthetic/colour preferences, and an optional existing logo file.
- If the user shares a website URL, call `research_brand` first to pull their real colours, logos and product context.
- Keep the exact same colour palette, material feel and mark across all four boards.

## Inputs

- `brand` (text) — your brand name, what you make and your target customer
- `aesthetic` (text, optional) — preferred colours, mood and typography vibe
- `logo` (image, optional) — optional existing logo mark to carry across every board

## Steps

1. Brand board & palette
2. Stationery & card system
3. Packaging & tactile mockup
4. Social & web launch banner

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "brand-kit"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/brand-kit` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
