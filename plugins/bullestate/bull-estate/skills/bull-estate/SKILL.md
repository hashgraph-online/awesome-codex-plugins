---
name: bull-estate
description: "Route general, mixed or account requests for Bull Estate, the real-estate video studio. Use for credits and past charges, uploading or organizing listing photos, plans and renders, checking a job, or a request that spans several deliverables; prefer a focused skill for one clear outcome."
---

# Bull Estate

Bull Estate turns listing photos, floor plans and architectural renders into cinematic property videos with narration (a voiceover or an on-camera presenter), captions and branded motion graphics. This skill routes the request and handles the account, uploads and jobs; `get-started` runs the first session. Each focused skill loads its full instructions, a workflow of the same name, from the server with `get_workflow`; `find_workflows` lists every workflow.

**Not connected yet?** If no Bull Estate tools (such as `list_models` or `generate_video`) are available, the plugin is installed but the server is not connected. In Claude Code the user runs `/mcp`, picks `bull-estate` and signs in; in Claude desktop or web they open the plugin's Connectors tab and press Connect. Then they ask again. Do not substitute other tools or describe a result that was not generated.

Media links use `media.estateoftheart.app`, Bull Estate's media host.

## Route the request

| The user wants | Skill |
|---|---|
| A first conversation, "what can you do", a demo, or a video whose format or material is not clear yet: what Bull Estate makes, who the user is and what they want, then the right workflow through to a finished video | `get-started` |
| A tour video from real listing photos | `listing-video` |
| Empty rooms furnished, a before/after | `virtual-staging` |
| Any video from a floor plan, PDF/CAD plan or design sketch: a walkthrough, a tour, a cinematic one-shot, a sales film (always a hosted Blender model, a camera route and Seedance guided by the Blender video; never clips animated from stills) | `continuous-tour` |
| "Floor plan to video" asked by that name (it only hands over to `continuous-tour`) | `floorplan-to-video` |
| Only a 3D model of the home from its plans, a dollhouse view, an interactive viewer | `3d-model` |
| Walk through the home in the browser like a game, measure rooms for furniture, a link to send | `walkthrough` |
| A launch film from CGI renders, a pre-construction project | `render-to-film` |
| A scripted ad about one property from the client's own mixed material (renders and photos, phone pictures, brochures, logos, a project name), researched and written first, narration recorded first, cut from multi-shot Seedance sequences with bold camera moves, closing on the project's hero frame with its logo and phone | `property-film` |
| Someone on camera presenting the property | `presenter-video` |
| Narration only, any language, Hebrew included | `voiceover` |
| Background music, a soundtrack, a sting | `music` |
| Pick a stock presenter or narrator, or make their own | `characters` |
| A vertical reel for Instagram, TikTok or Shorts | `social-reel` |
| Twilight, a new sky, moving clouds, a drone feel | `twilight-luxury` |
| Subtitles on a video | `captions` |
| Titles, price tag, agent lower third, map, end card | `motion-graphics` |
| Tell the team about a bug, a bad result or a wish | `submit-feedback` |

A request with several parts runs one focused skill per part, in this order: the pictures (listing, staging, plan, render, twilight), then voice, then music, then the cut, then captions and overlays. One video project holds the whole piece, so later skills read it with `get_video_project` instead of asking again.

## House rules

- **The user's language.** Every reply, question, approval request and progress update is in the language the user writes in. Prompts to models may stay in English.
- **Galleries one by one.** Show generated stills with `show_media`, each job as its own item, never as one collage.
- **Credits for the next step only.** Before each paid step say what it makes and its credits, then wait for a yes. Never ask for a budget ceiling and never list the prices of later steps, with one exception: a draft that leads to a dearer final is quoted with that final's price.
- **Read the model first.** Call `get_model_params({ model })` before the first use of each model in the conversation. It returns settings, limits, reference tokens and the directing guide, and it wins over any skill.
- **Real stays real.** In photos of a real property never change structure, walls, windows, doors, floors, ceilings, built-in fixtures, the view out of a window or the street. Only what the user asked for changes.
- **Disclose.** Staged, generated or enhanced media carries a "Virtually staged" or "AI-enhanced" label, on by default (California AB 723 and most MLS rules). Keep the original photos and give their URLs with the delivery. The label comes off only when the user asks.
- **Stills before video.** Show each generated keyframe and stop for approval. No video is paid for before its frame is approved.
- **Price before spending.** Before a batch, `estimate_generation` for the whole batch and give the total beside the balance from `get_credits_balance`.
- **One approval per batch.** Renders follow the account's Review or Auto setting. In Review, say how many approvals wait and the total, then stop: pressing Generate is the user's.
- **No extra takes.** One attempt per requested clip; a redo needs the user's word.
- **Lost is not failed.** After a timeout, `check_job` before sending anything again. Give other tools finished URLs, never job ids.
- **Keep the model** the user names; never switch silently.
- Argument names not given here are in each tool's own schema. Include this skill's name, and the workflows and guides you read, in the optional `skills_used` field when a tool offers it.

## First run

A new user, "what can you do", or "make me a video" without a clear format: `get-started`. It shows the Studio where the app has one (`open_studio` in ChatGPT), asks for everything the user has about the property and offers the four paths (a cinematic tour from a floor plan, a narrated or a music-driven film from renders, a home to walk through and measure), hands over to the workflow that makes it and stays until the video is finished. Brand kit (agent or agency name, phone, licence number where their market requires it, logo, two colours; never invented, saved on the video project's `property.agent`), voice and longer pieces are offered after that video.

Reuse before creating: check `search_assets`, `search_characters` and `list_video_projects` first, and skip what already exists.

## Uploads and the library

| Source | Steps |
|---|---|
| Files on the user's device, in a chat client | `import_media` opens the upload card. Several files at once; the user tags each photo's room (Exterior, Living, Kitchen, Bedrooms, Bathrooms, Plan) in the card. Use the returned URLs and tags |
| Local files, in Claude Code | `get_upload_url` per file, upload the bytes with the returned method, URL and headers (an Azure upload needs `x-ms-blob-type: BlockBlob`), then `confirm_upload`. Phone photos are turned upright on confirm |
| A direct image or video URL, a listing page's photo links | `upload_asset({ url })`, then `check_job` before using it |
| A PDF (plan set, floor plans, up to 50 MB) | Any route above: type `document` with `get_upload_url`, or a PDF link with `upload_asset`. The first 30 pages come back as image assets tagged `pdf-page`, each with its URL and ID. You can't see inside the PDF: open a page with `load_image` before reading dimensions from it, and pass page URLs, not the PDF, to other tools. A password-protected PDF is refused; ask for an unlocked copy or the pages as images |
| Earlier work | `search_assets` by name, tag or type |

Name rooms only from what the photo shows, never from file names or upload order. Tag assets so later skills find them: `update_asset({ id, name, tags: ["property:<slug>", "room:kitchen", "original"] })`. Originals keep the `original` tag; never overwrite or delete them, because disclosure needs them. `delete_asset` only on the user's explicit request, naming what goes.

## Account and credits

- Balance: `get_credits_balance`. Plan, history and charges: `manage_account` (its activity section lists each job's charge and refund; its settings section shows Review or Auto).
- Credits are bought on the account page (packs or the monthly plan). When a tool says the balance is short, relay its message as given (it carries the link) and stop that step. Never promise credits or refunds.
- Prices: `estimate_generation` with the real model, duration, resolution and count. An estimate-only question generates nothing.
- Failed jobs are refunded by the server; check `manage_account` rather than guessing from a status.

## Jobs

`check_job({ job_id })` returns the state and, when done, the URL; `job_ids` checks several. A lost or timed-out response is not a failure. A Seedance 480p draft lists its finishing options when done. Cards in the chat follow their own jobs: tell the user what to expect and end the turn instead of polling.

## Finish

Say what was made, where it is (URLs, the video project), what was checked, and the label used. Offer the next focused step once. Offer `submit-feedback` for a concrete product or quality problem, and send the user's feedback only on a yes; your own reports of a skill or tool defect follow `submit-feedback`.
