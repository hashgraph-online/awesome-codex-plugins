---
name: virtual-tour
description: "Let anyone walk through a home in the browser, like a computer game, and measure rooms and walls: a first-person tour of the home's 3D model as one public link that opens on a computer or phone with no account, with room names and sizes, a tape measure and a top view. Use when the user wants to walk through the home, a virtual tour, measurements to buy furniture by, or a link to send a buyer or family; when there is no 3D model yet it is built from the plan first."
---

# Virtual tour

**What comes out:** A first-person walkable tour of a 3D model in the browser, with room sizes, a tape measure and a top view, as one public link.

**What it needs:** A hosted 3D model of the home (or plans to build one).

## Steps

1. Use the latest approved 3D model
2. Inspect rooms, walls and openings
3. Write the tour data and export it
4. Check it before giving the link

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "virtual-tour" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `virtual-tour` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
