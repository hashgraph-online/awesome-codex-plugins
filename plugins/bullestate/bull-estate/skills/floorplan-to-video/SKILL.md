---
name: floorplan-to-video
description: "Entry point for a 2D floor plan, PDF/CAD plan, raw design sketch or off-plan layout that should become a video: hands the whole job to continuous-tour (hosted Blender model, camera route, Blender-guided Seedance). Use for floor plan to video, plan to 3D, visualizing an apartment before it is built or furnished; real photos of a finished home are listing-video."
---

# Floor plan to video

**What comes out:** Sends a floor plan request to continuous-tour and holds the plan-reading rules.

**What it needs:** A floor plan.

## Steps

1. Hand the plan to the `continuous-tour` workflow
2. Follow `continuous-tour` from intake: plan, 3D model, camera route, designs, film

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "floorplan-to-video" }`, then the same with `{ "name": "continuous-tour" }`, which it hands over to. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `floorplan-to-video`, `continuous-tour` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
