---
name: imagera-book-cover-set
description: "An author wants a book cover with the title and name set exactly, plus mockups. Use when: \"Make a cover for my fantasy novel\", \"Book cover and a post for my launch\", \"book cover\", \"cover for my book\", \"ebook cover\", \"novel cover\". Runs the Imagera \"Book cover set\" template (three pictures, about a minute)."
---

# Book cover set

A front cover with your title and author name spelled exactly, then that cover on a hardback and as a square post. The mockups are built from the cover.

## When to use

An author wants a book cover with the title and name set exactly, plus mockups.

## How to run it

- Ask for the title and author name exactly; the mood is optional.
- Set only those words: no taglines, blurbs or review quotes.
- Check the cover letter by letter; the mockups inherit it.

## Inputs

- `title` (text) — the book’s title, exactly
- `author` (text) — the author’s name, exactly
- `mood` (text, optional) — the mood or genre

## Steps

1. Cover
2. Hardback
3. Book post

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "book-cover-set"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/book-cover-set` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
