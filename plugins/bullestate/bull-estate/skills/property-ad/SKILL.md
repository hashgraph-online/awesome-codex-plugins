---
name: property-ad
description: "Turn renders, photos, a brochure, a logo or a project page of one property or development into a scripted ad film: narration and music when there is information about the property, music only when there is none, Seedance sequences with bold camera moves, and a graphic closer with a call to action (phone, logo or link). Use for a property or project ad, a launch film for a development, a film from renders or photos, or a building that has both plans and renders; a floor plan of a home on its own is plan-to-film."
---

# Property ad

**What comes out:** an approved script, then a 30 to 90 second 16:9 ad film with narration and music or music only, captions, and a graphic closer with a call to action (phone, logo or link), labelled.

**What it needs:** any mix of renders, real photos, phone pictures, plans, brochures, the project and company logos, links or a project name; a few answers about the property.

## Steps

1. Collect and sort the material
2. Ask the user
3. Research the property
4. The property brief and the script
5. Frames and the hero frame
6. Plan the sequences, estimate, render
7. Check, finals, the closer
8. Sound, cut, deliver

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "property-ad" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `property-ad` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
