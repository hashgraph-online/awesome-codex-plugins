---
name: 3d-model
description: "Build and edit a hosted Blender 3D model of a property from floor plans, sections, elevations, renders or a description, step by step, with a preview render after each step and an interactive viewer for the user. Use for a 3D model, a dollhouse view, massing, 'build my house in 3D', or a camera fly-through of a planned home; real photos of a finished home are listing-video."
---

# 3D model

**What comes out:** a 3D model with numbered revisions, a viewer they can orbit, preview renders as assets, and on request photoreal stills or clips made from those renders.

**What it needs:** floor plans (images, or a PDF plan set: uploading it returns each page as an image), sections and elevations with levels, the architect's renders for materials, or a description; what they want to see.

## Steps

1. The loop
2. Writing the code
3. Plans to model
4. Fly-throughs and photoreal

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "3d-model" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `3d-model` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
