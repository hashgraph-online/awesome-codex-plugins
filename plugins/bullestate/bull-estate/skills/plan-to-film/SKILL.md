---
name: plan-to-film
description: "Turn a floor plan (PDF, CAD or a sketch) into a cinematic film of the home, from the plan alone: the home built as a measured 3D model in Blender, its rooms designed for the user's approval, then a professional cinematic video of the home guided by the model, with one music cue. Use for a floor plan to video, a film of a home before it is built or furnished, a plan-accurate tour or one-shot, or any video from a PDF/CAD plan or design sketch of a home; renders of a whole building or project go to property-ad, and a link to walk through the home is virtual-tour."
---

# Plan to film

**What comes out:** A cinematic film of the home made from its floor plan alone: a measured 3D model, room designs approved by the user, then a professional video of the home guided by the model, with one music cue.

**What it needs:** A floor plan with dimensions. Optional: renders or photos for the design, a style, the music mood.

## Steps

1. Read the plan and register the source evidence
2. Design the plan when it is not designed
3. Build and validate the hosted Blender model, furnished
4. Animate one continuous camera route and inspect it
5. Approve the photoreal room designs that will guide the video
6. Render the Blender-guided video segments
7. Add the music cue, check the seams and deliver

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "plan-to-film" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `plan-to-film` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
