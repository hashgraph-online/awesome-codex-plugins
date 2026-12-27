---
name: imagera-invitation-suite
description: "Someone wants a matching invitation, save-the-date and menu card with their exact wording. Use when: \"Wedding invitations with our names and date\", \"A save-the-date and invitation for my party\", \"wedding invitation\", \"invitation suite\", \"save the date\", \"party invitation\". Runs the Imagera \"Invitation suite\" template (three cards, about a minute)."
---

# Invitation suite

An invitation, a save-the-date and a menu card in one design, each setting only the words you type, spelled exactly. The second and third are built from the invitation.

## When to use

Someone wants a matching invitation, save-the-date and menu card with their exact wording.

## How to run it

- Ask for each card’s wording exactly; the look is optional.
- Set only the words given: never fill in a date, place or name.
- Check every card letter by letter, dates and times included.

## Inputs

- `invitation` (text) — the invitation wording, exactly — names, date, time, place
- `save_the_date` (text) — the save-the-date wording, exactly
- `menu` (text) — the menu card wording, exactly
- `look` (text, optional) — the look — style, colours, paper

## Steps

1. Invitation
2. Save the date
3. Menu card

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "invitation-suite"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/invitation-suite` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
