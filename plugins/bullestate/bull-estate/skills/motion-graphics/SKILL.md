---
name: motion-graphics
description: "Add branded motion graphics to a property video through the cloud motion agent: an opening title with the address, 'Just listed' or open-house badges, price tag, room labels, beds/baths/size callouts, the agent's lower third, a location card, a before/after wipe and an end card with logo and contact. Use for titles, overlays, lower thirds, end cards or branding on a listing video; subtitles of speech are captions."
---

# Branded motion graphics

**What comes out:** the same video with overlays drawn over it (picture and sound unchanged otherwise), or title and end cards to join, at the video's own size.

**What it needs:** the cut (or a video project), the brand kit (agent or agency name, phone, licence number, logo file, colours, headshot), the facts to show, the elements they want.

## Steps

1. Gather
2. Write the brief
3. One agent turn
4. Check
5. Changes and delivery

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "motion-graphics" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `motion-graphics` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
