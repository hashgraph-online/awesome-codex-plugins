---
name: property-film
description: "Turn whatever raw material the client has for one property (renders, real photos, phone or WhatsApp pictures, plans, brochures, a logo, a project page) into a short edited ad with a script: understand what is being sold, ask the user and research the property online, write a short coherent script, record the narration first, then make Seedance 2.5 sequences with bold camera moves cut to the narration, and close on the project's hero frame with its logo and phone. Use for a property or project film from mixed materials, a story-driven marketing film or ad, or 'make a film about this property' when the material is not only listing photos, not only renders and not a floor plan tour."
---

# Property film from raw material

**What comes out:** an approved property brief and script, then a 30 to 90 second 16:9 film (a 9:16 version on request) with narration and music or music only, captions, a closer, labelled.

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

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "property-film" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `property-film` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
