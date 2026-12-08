---
name: get-started
description: "Start a new or unsure Bull Estate user: show the Studio where the app has one, ask for everything they have about the property and offer the main paths (a cinematic tour from a floor plan, a narrated or a music-driven film from renders, a home to walk through and measure), then hand over to the skill that makes it (continuous-tour, property-film, listing-video, render-to-film, virtual-staging, social-reel and the others) and see it through to a finished video in the same conversation. Use for a first conversation, 'what can you do', 'help me start', a demo, or 'make me a video' when the format or the material is not clear yet; a clear request with its material goes straight to its focused skill."
---

# Get started: from hello to a finished video

**What comes out:** Shows the Studio, gathers what the user has about the property, offers the main paths and hands over to the workflow that makes the first video.

**What it needs:** Nothing. Whatever the user has about the property.

## Steps

1. Show the Studio, and ask about the property
2. Choose the workflow
3. Deliver, then one next step

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "get-started" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `get-started` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
