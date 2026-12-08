---
name: music
description: "Generate a music bed for a property video with ElevenLabs Music: a calm underscore under narration, a punchy track for a reel, an intro or outro sting, timed to the video's length, then laid on the timeline so it dips under the voice. Use for background music, a soundtrack, a music bed or a jingle; spoken narration is voiceover."
---

# Music

**What comes out:** an instrumental MP3 at the right length, on the video's timeline under the voice, and in the 16:9 and 9:16 exports.

**What it needs:** the video (or its project), the mood, optionally a genre, tempo or a reference feeling ("calm and expensive", "upbeat Sunday open house").

## Steps

1. Brief
2. Write the prompt
3. Generate and place
4. Check

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "music" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `music` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
