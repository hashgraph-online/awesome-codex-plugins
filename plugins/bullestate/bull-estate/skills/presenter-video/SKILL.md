---
name: presenter-video
description: "Put an on-camera presenter in a property video: a stock agent, architect or designer Character, or the user's own digital twin, standing in the real rooms and speaking the script in their saved voice, intercut with tour shots. Use for a presenter, host, talking agent or 'someone walking viewers through the home'; narration with nobody on screen is voiceover."
---

# Presenter video

**What comes out:** a 30 to 90 second video, presenter shots intercut with tour shots, in 16:9 and 9:16, labelled "AI-generated presenter" (and "AI-enhanced" for the rooms).

**What it needs:** a stock or own Character (or photos to make one), the script or the property facts, listing photos for the rooms the presenter stands in, language.

## Steps

1. Presenter and script
2. Plan the video
3. Lines first
4. Presenter keyframes and stop
5. Clips
6. Check, finals, assemble

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "presenter-video" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `presenter-video` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
