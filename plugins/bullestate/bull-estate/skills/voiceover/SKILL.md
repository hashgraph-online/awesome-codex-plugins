---
name: voiceover
description: "Write and record property narration: a listing script timed to the shots, spoken by a stock narrator or the user's own Character, in English with ElevenLabs or Hebrew with Deepdub, with correct prices, addresses and names. Use for voiceover, narration, a script read aloud, or fixing a mispronounced word; someone speaking on camera is presenter-video."
---

# Voiceover

**What comes out:** a narration MP3 with word timings, laid under the tour when there is one, and the final script text.

**What it needs:** the property facts or their own script, the language, the tone, optionally a Character or a voice they like.

## Steps

1. Brief and voice
2. Write the script
3. Generate
4. Check
5. Put it on the video

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "voiceover" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `voiceover` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
