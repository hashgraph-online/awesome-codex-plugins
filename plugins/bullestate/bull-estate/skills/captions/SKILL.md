---
name: captions
description: "Add subtitles to a property video: burned-in captions in a clean, highlighted or bold reel style, or a sidecar SRT/VTT file for YouTube and listing portals, in English, Hebrew (right to left) and other languages, with street, agent and brand names spelled right. Use for captions, subtitles, closed captions or an SRT; on-screen titles and price tags are motion-graphics."
---

# Captions

**What comes out:** a captioned video (free fixes for wording, look and position afterwards), or an SRT or VTT file, or both.

**What it needs:** a video with speech (one made here or their own), the language, optionally the approved script, the style and the names to spell.

## Steps

1. Look at the video
2. Choose the output
3. Burned-in captions
4. Sidecar files
5. Check
6. Deliver

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "captions" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `captions` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
