---
name: social-reel
description: "Make a vertical 9:16 property reel of 15 to 30 seconds for Instagram Reels, TikTok or YouTube Shorts: hook in the first second, quick 2 to 3 second shots, on-screen text, captions, price and call to action. Use for a reel, short, TikTok, vertical or story video of a listing; a full horizontal tour is listing-video."
---

# Social reel

**What comes out:** one 9:16 reel at 1080x1920, 15 to 30 s, with hook text, captions or on-screen text, a music bed, price and CTA, and the disclosure label.

**What it needs:** listing photos or an existing tour (video project or clips), the hook or the property's best feature, price and call to action, optional voiceover or a music track they own.

## Steps

1. The hook and the beats
2. Get the shots
3. Sound and text
4. Assemble, check, deliver

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "social-reel" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `social-reel` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
