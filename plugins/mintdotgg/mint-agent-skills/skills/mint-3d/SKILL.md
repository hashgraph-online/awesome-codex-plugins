---
name: mint-3d
description: Use when the user wants Mint to make, revise, open, list, or download a 3D model (GLB) from a text description, or to check Mint Credits, with Mint's 3D tools (start_modeler_generation, revise_modeler_model, open_model, list_my_assets, get_asset_artifact_manifest), or asks Mint for something outside 3D model work, such as vertex edits, publishing or selling on marketplaces, or subscription, refund or billing changes.
---

# Mint 3D

Mint Modeler builds a textured GLB model from a text description. Use only the Mint tools the current host exposes.

## Make a model

1. Agree the Credit budget with the user before paid work. Low is the default and reserves 2,000 Credits; Medium reserves 8,000, High 25,000, Max 100,000 and Ultra 625,000. Charges are actual usage up to that price. Never raise the user's budget on your own.
2. Call `start_modeler_generation` with the user's description as `prompt`, the agreed `quality_tier`, a `max_credits` that covers the tier price, and a new UUID as `request_id`. No Project is needed. If a response is lost, retry with the same `request_id` and identical input; new work needs a new ID.
3. If it returns `status: "billing_required"`, nothing started. Explain the shortfall with `billing.userMessage`. Do not poll, and do not promote subscriptions, upgrades or purchases.
4. Otherwise, follow `nextSteps` and poll `get_modeler_operation` with the returned `operation_id`, about every 10 seconds or as `pollIntervalMs` says. A Low build usually takes 5 to 20 minutes, longer when Mint is busy. If it is still running when you stop checking, say so, share `sessionUrl` and ask the user to check back; you cannot notify them later. Show `sessionUrl` when it is provided.
5. When the operation succeeds, call `open_model` with `model_id` set to `resource.id` to show the model in Mint's 3D viewer. If the host cannot render the viewer, say so and give the GLB link from step 6.
6. For the file, call `get_asset_artifact_manifest` with `asset_type: "model"` and `asset_id` set to the model ID, and give the user the GLB `downloadUrl`. The GLB can be ready before billing settles; keep polling `get_modeler_operation` until `modeler.billingState` is `settled` if the user asks about the charge.

## Revise a model

Call `revise_modeler_model` with an owned, finished `model_id`, the user's change as `prompt`, an agreed tier and cap, and a new `request_id`. The original model is kept. Then poll and deliver as above. Use `cancel_modeler_operation` only when the user wants to stop; usage already incurred can still be charged. Revisions of one model share its Modeler session, which runs one request at a time; if Mint says the session is already generating, tell the user and do not retry.

## Read without spending

- `get_credits_balance`: the account's Credits and any blocker.
- `list_my_assets`: the user's models, newest first.
- `get_asset`: one owned model's status.
- `open_model`: open an owned, finished model in the 3D viewer. It does not spend Credits.
- `open_mint`: open Mint Home only when the user asks to open Mint; to list or show models, use `list_my_assets`.
- `list_asset_artifacts` then `get_asset_artifact`: fetch one selected file.

## Limits and failures

- Mint 3D does not make images, video or audio, edit individual vertices, rig or animate models, or publish to outside marketplaces. Say so plainly instead of starting a build as a substitute.
- Mint 3D cannot cancel or change subscriptions, issue refunds or change billing. For billing or account help, point the user to Mint support at https://docs.mint.gg/support.
- Mint 3D builds from a text description. It does not use Google Maps, Street View, Airbnb or Zillow links; ask the user to describe the object instead.
- On a failed build, summarize the safe `failureReason` and `retryGuidance`. Retry unchanged only when `retryable` is true; a completed policy block needs a changed description. Never start replacement paid work automatically.
- Read IDs and links only from tool results. Do not invent or scrape URLs, and do not show raw storage, provider or internal IDs unless the user asks.
