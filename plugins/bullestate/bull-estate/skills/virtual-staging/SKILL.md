---
name: virtual-staging
description: "Virtually stage empty or vacant rooms from real listing photos: furnished stills in a chosen style, before/after comparisons and short staged video clips, labelled 'Virtually staged'. Use for virtual staging, furnishing an empty apartment, decluttering, or a before/after staging reveal; a full tour of already-furnished photos is listing-video."
---

# Virtual staging

**What comes out:** one staged still per room beside its original, a before/after clip, optional staged video clips for the tour, all labelled "Virtually staged", with the originals kept.

**What it needs:** photos of empty (or cluttered) rooms, the style or the buyer they want to attract, which rooms to stage, optional room sizes.

## Steps

1. Brief
2. Stage the first room and stop
3. The other rooms
4. Before/after
5. Staged video clips
6. Deliver

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "virtual-staging" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `virtual-staging` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
