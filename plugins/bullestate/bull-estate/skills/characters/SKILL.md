---
name: characters
description: "Browse the stock presenters and narrators (luxury agent, neighbourhood agent, architect, interior designer, English and Hebrew voices) or create the user's own Character: an approved character sheet plus a stock, designed or consented cloned voice. Also update or delete a saved Character. Use for choosing who presents or narrates, a digital twin of the agent, or 'clone my voice'."
---

# Characters

**What comes out:** a chosen or new Character with its `character_id`, sheet, voice and demo, ready for every later video.

**What it needs:** a role and language to browse by, or for their own: clear photos of themselves (or a brief for a fictional presenter), a name, and how the voice should sound or their consent to clone it.

## Steps

1. Browse stock Characters
2. Create the user's own
3. Update or delete

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "characters" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `characters` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
