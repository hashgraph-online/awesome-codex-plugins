# OpenDesign TV

OpenDesign TV (https://github.com/nexu-io/opendesign-tv) is a local, open-source canvas for short dramas, comic dramas and ads that agents drive over MCP. HaryAI gets into it two ways: as a model provider in its settings, so models run from the canvas, and through this skill, for any model, with the clip then imported into the project. Set up the first when the user wants HaryAI in OpenDesign TV; use the second for the models the first can't run.

Checked against OpenDesign TV's code on 2026-12-17. It changes daily: if something below doesn't match what you find, keep the goal, work it out from its current code or README, and tell the user what was different.

## In its settings

Goal: HaryAI's chat models, image models and Seedance listed in OpenDesign TV's Settings → Providers, on the user's key.

1. Find its settings. The running app serves them at `http://127.0.0.1:41730/api/providers`: GET lists them, POST adds or updates one (send the whole provider). The desktop app takes another port if 41730 is busy. With the app closed, they're the `providers` list in `~/.opentv/config.json` (`OPENTV_CONFIG_PATH` points elsewhere if set).
2. If a provider with the id `haryai` is already listed, OpenDesign TV has HaryAI built in: set its `apiKey` and `enabled: true`, and that covers chat, images and every Seedance model. Go to step 4.
3. Otherwise add two providers, both `"kind": "openai-compatible"`, `"enabled": true` and the user's key as `apiKey`:
   - `"id": "haryai"`, `"name": "HaryAI"`, `"baseUrl": "https://api.haryai.com/v1"`: chat and image models. It reads them from `/v1/models` but guesses each one's kind from its name, so give it `customModels` for the image models: one entry per id with `"kind": "image"` in this key's `/v1/models`, written as `{ "id": "<id>", "name": "<display_name>", "displayName": "<display_name>", "modality": "image", "categories": ["TEXT-TO-IMAGE", "IMAGE-TO-IMAGE"] }`. The video and audio ids it also lists there don't run from that provider; tell the user to pick video under Ark HaryAI.
   - `"id": "ark-haryai"`, `"name": "Ark HaryAI"`, `"baseUrl": "https://api.haryai.com/api/v3"`: Seedance. OpenDesign TV sends Seedance only to a provider whose id starts with `ark` (it takes it for Volcengine Ark), and that address has no model list, so give it `customModels`: one entry per `doubao-seedance-…` id that has `"kind": "video"` in this key's `/v1/models`, written as `{ "id": "<id>", "name": "<display_name>", "displayName": "<display_name>", "modality": "video", "categories": [] }`. Leave out the Unlock ids (`dreamina-seedance-…`): this version doesn't run them as Seedance.
4. Check it, for free: `GET http://127.0.0.1:41730/api/models?refresh=true` lists the Seedance ids as `video` under `ark-haryai` and the image models as `image` under `haryai`. A warning that Ark HaryAI's catalog failed is expected (that address has no model list). Don't generate anything to test it; that costs money.
5. Tell the user to reopen Settings → Providers, or to restart OpenDesign TV if you edited the file.

## Models its settings can't run

Kling, HappyWan, Seed Audio, the Unlock Seedance models, and any model added later: make the clip with this skill as usual, then put it in the project with OpenDesign TV's MCP tool `opentv_import_asset` (`projectId` and `sourcePath`; `createNode: true` also puts it on the canvas). It imports only from the project's folder, the system temp folder, Desktop, Downloads, Documents, Movies or Pictures, so save the clip in one of those (`--out` into the project's folder is simplest). Without that tool, tell the user where the file is so they can drag it onto the canvas.
