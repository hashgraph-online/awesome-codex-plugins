---
name: render-to-film
description: "Turn architectural visualizations and CGI renders of a development into a cinematic launch film: aerial and facade moves, lobby and amenity sequences, unit interiors, views, narration and a developer end card, labelled as an artist's impression. Use for pre-construction, off-plan or new-development marketing videos from renders; real photos are listing-video, a floor plan is continuous-tour; a first video, or 'make me a video' from fewer than 6 renders, is get-started."
---

# Renders to a launch film

**What comes out:** a 60 second 16:9 launch film, a 30 second cutdown and a 9:16 reel, with narration, titles and end card, labelled "Artist's impression".

**What it needs:** exterior, aerial, amenity and interior renders, project facts (name, developer, location, completion, unit mix, amenities, starting price, sales contact), brand assets, narration language. Fewer than 6 renders, or a first video with no format named: follow `get-started`, which makes a 15-second video from what they have.

## Steps

1. The brief
2. The story
3. Frames that do not exist yet
4. Plan, estimate, render
5. Check, finals, finish

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "render-to-film" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `render-to-film` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
