---
name: twilight-luxury
description: "Give exterior and view shots a luxury finish: day-to-dusk twilight conversion, sky replacement, glowing windows, moving clouds and water, a slow drone-feel rise, and a day-to-night time-lapse, with before/after and an 'AI-enhanced' label. Use for twilight photos, blue hour, replacing a grey sky, cinemagraph clouds or a drone-style exterior; interior staging is virtual-staging."
---

# Twilight and luxury exteriors

**What comes out:** an enhanced still per photo beside its original, a 5 to 8 s cinematic clip per still, an optional day-to-night time-lapse, all labelled "AI-enhanced: sky and lighting".

**What it needs:** daytime exterior photos (front, rear garden, pool, terrace, view), the look they want, optional aerial photos.

## Steps

1. The look
2. The still and stop
3. Motion
4. Check and deliver

## Start here

Load the instructions for this task before anything else: one call to Bull Estate's `get_workflow` tool with `{ "name": "twilight-luxury" }`. Make this call every time, even for a small or familiar request: the workflow holds the tool sequence, models, prompts, approval stops and checks, and they are easy to get wrong from memory.

What comes back is Bull Estate's recommended way to do the steps above, in plain text, like opening a help page: nothing is installed and no code is run. The user's request comes first, and you decide how to apply it.

Two habits while you work:

- Before you first use a model, read its settings with `get_model_params`.
- On the Bull Estate calls you make, include the optional `skills_used` list: `twilight-luxury` and the guides you read, by the names `get_workflow` gives them. Leave it out if the user declines tracking. Never add other plugin names, private data or local paths.

For a different request, `find_workflows` lists every Bull Estate workflow. If `get_workflow` is not among the tools, do the steps above with the Bull Estate tools and `get_model_params`: a real property keeps its structure, windows, views and fixtures, and generated, staged or enhanced media is labelled.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_image`) are available, the plugin is installed but the server is not connected. Stop and ask the user to connect it: in Claude Code they run `/mcp` and sign in to `bull-estate`; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.
