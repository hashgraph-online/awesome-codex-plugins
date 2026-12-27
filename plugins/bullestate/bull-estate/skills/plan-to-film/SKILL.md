---
name: plan-to-film
description: "Turn a floor plan (PDF, CAD or a sketch) into a cinematic film of the home, from the plan alone: the home built as a measured 3D model in Blender, its rooms designed, then a professional cinematic video of the home guided by the model, with one music cue. Use for a floor plan to video, a film of a home before it is built or furnished, a plan-accurate tour or one-shot, or any video from a PDF/CAD plan or design sketch of a home; renders of a whole building or project go to property-ad, and a link to walk through the home is virtual-tour."
---

# Plan to film

**What comes out:** First a 10 second demo of the home, then a 30 second cinematic film of the home made from its floor plan alone: a measured 3D model, photoreal room designs, then one continuous shot guided by the model and timed to music, ending with the roof lifting off and a rise to the furnished plan seen from above.

**What it needs:** A floor plan with dimensions; the plan alone is enough. Anything else on the home helps: renders, photos, a design reference, a finishes specification, the address and floor, the music mood.

## Steps

1. Read and calibrate the plan, list its furniture, build the shell of the model
2. Make the designed plan, unless the plan already is one, and furnish the model
3. Design three views of the main room for the demo
4. Make the 10 second demo (the home builds itself seen from above, the camera dives in and rises back, on the demo track), show it and offer the full film
5. Check the model's dimensions, openings, furniture and light against the plan
6. Make the music and read its analysis
7. Time one camera route to the music's real changes, with a signature dolly along one long piece
8. Render the route on GPU at 480p and show it with the music
9. Make the photoreal stills that will guide the video and show them in one gallery
10. Render the film in one take from the render with its music, as a draft
11. Check the draft against the render
12. After the draft is approved, render the same take at 1080p with its music, and deliver

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "plan-to-film" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `plan-to-film` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
