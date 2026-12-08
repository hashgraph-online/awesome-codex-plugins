---
name: continuous-tour
description: "Produce a plan-accurate film of a home from a validated hosted Blender model: a long continuous walkthrough (approved photoreal room designs, sequential Seedance takes guided by the Blender video, a roof-off ascent into the furnished floor plan, one timed music cue) or a 30-60 second music-driven cinematic one-shot with no cuts. Use for a seamless plan-accurate tour, an unbroken one-take walkthrough, a cinematic property film or a sales film from architectural plans, a floor plan to video, plan to 3D tour, or any video from a PDF/CAD plan or design sketch; this is the route for every video made from a floor plan (floorplan-to-video hands over to it)."
---

# Continuous tour film

**What comes out:** A long continuous walkthrough or a 30 to 60 second one-shot of a home, built from its floor plan through a hosted Blender model and Blender-guided video, with designed rooms and one music cue.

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

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "continuous-tour" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `continuous-tour` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
