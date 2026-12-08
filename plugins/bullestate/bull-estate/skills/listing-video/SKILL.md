---
name: listing-video
description: "Turn real listing photos of a home into a cinematic property tour video, a 16:9 master plus a 9:16 cut, with slow dolly, push-in, reveal and parallax moves that keep every room exactly as photographed. Use for a listing video, house tour, property tour or 'animate my listing photos'; staging empty rooms is virtual-staging, a floor plan (with or without photos) is continuous-tour; a first video, or 'make me a video' from fewer than 6 photos, is get-started."
---

# Listing video from real photos

**What comes out:** a 30 to 60 second 16:9 tour and its 9:16 version, both labelled, with the original photos' URLs; optional voiceover, captions and overlays from the other skills.

**What it needs:** 6 to 25 listing photos (exterior, rooms, view), optional floor plan, property facts (address, beds, baths, size, price, highlights), optional brand kit and narration wishes. Fewer than 6 photos, or a first video with no format named: follow `get-started`, which makes a 15-second video from what they have.

## Steps

1. Gather the photos
2. Plan the shots
3. Save the plan and stop
4. Drafts, check, finals
5. Narration, captions, overlays
6. Assemble and deliver

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "listing-video" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `listing-video` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
