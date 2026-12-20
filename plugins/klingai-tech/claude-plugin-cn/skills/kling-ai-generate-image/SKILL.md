---
name: kling-ai-generate-image
description: Write or refine Kling AI image prompts, including prompt-only requests, or generate and edit images through the Kling AI MCP. Use for Kling Image 4.0 / 可灵图片 4.0, continuous image series, posters, product photography, portraits, covers, advertising stills, visual concepts, and controlled variants.
---

# Kling AI image generation

For an explicit verbatim bypass, return only the original text, whitespace intact, without tool calls. Wait for a confirmed bundled route before opening creative guides. Never preload them during routing. First follow the core [creative workflow router](../kling-ai/references/workflow-routing.md), even when this Skill is invoked directly. Reuse the selected workflow and save continuation state. After remote entry load, stop reading local Skills and references. Bypass preserves the original plan without local model routing. The local prompt, scene, model-preference, quality, and creative QA rules below apply only to the local route. Shared asset, live-capability/schema, authorization, billing, single-submission, and result checks apply to every generation route.

For prompt-only work on the local route, use [prompt construction](references/prompt-construction.md)
to decide whether the prompt needs edits. Return the requested prompt and preserve
composition requirements such as left-side copy space.
Leave out account queries, uploads, unsolicited submission settings, and invitations
to generate.

Use the workflow and quality defaults only when preparing or submitting generation.
If a required image is missing, request it and explain its role before starting
model discovery. Follow the [core Kling Skill](../kling-ai/SKILL.md) for OAuth, billing,
submission, and results.

On the local route, read [scene patterns](references/scene-patterns.md) for product, advertising, portrait, poster, or cover work when the request needs further creative direction. For Element reuse or local media on any route, also read the core [asset workflows](../kling-ai/references/asset-workflows.md).

## Workflow

For a request to continue after a top-up, start with [resuming a paused generation](../kling-ai/references/tool-workflows.md#resuming-a-paused-generation). Query a known task for the original submission before checking credits or preparing another request.

1. Use `text_to_image` for a new image. Use `image_to_image` when source media controls identity, product structure, composition, editable content, or style. An attachment alone does not determine the mode.
2. Ask only for missing information that materially changes the result: subject, destination and aspect ratio, required copy, reference roles, protected facts, or output count.
3. Create or reuse the UUIDv7 `taskTraceId` for this objective, follow [capability discovery](../kling-ai/references/capability-discovery.md), and select a compatible tool/model pair from this account's `who_am_i` response. Apply [model parameters](../kling-ai/references/model-parameters.md) before constructing arguments or reference bindings.
4. On the local route, for each new generation, edit, or variant, read [prompt construction](references/prompt-construction.md) to assess an existing prompt or write a new one. Reuse it verbatim when it already meets the request. Remote routes follow only their loaded creative instructions; bypass, status queries, and approved retries with the same parameters skip local prompt review.
5. Prepare the reference images. Reuse valid original references on continuation and refresh expired ones. Bind the exact returned URL to each live required slot, including `image_1` when declared, and use the schema's exact `inputType` literal. Never silently degrade to text-to-image after an upload failure.
6. Show the final mode, including Series Mode when selected, model, prompt summary, resolution, aspect ratio, output count, and reference roles. Obtain explicit approval under the core Skill's billing rule; honor an existing explicit authorization for the final settings.
7. Follow the [submission workflow](../kling-ai/references/tool-workflows.md#generation). Check the top-level model and required arguments and inputs, then call `query_membership_and_credits` on the same connection immediately before `text_to_image` or `image_to_image`. If the balance is unavailable, nonpositive, or explicitly insufficient, preserve the request and pause submission.
8. Once approved and the balance check permits it, submit once and follow the core Skill's [generation and results](../kling-ai/SKILL.md#generation-and-results). If image-to-image returns a resource error, follow [upload troubleshooting](../kling-ai/references/troubleshooting.md#upload-or-media-reference-fails) and keep the source image task ID separate from the current submission's task ID.

## Mode rules

- For a named model such as Kling Image 4.0 / 可灵图片 4.0, match the live name or declared alias and pass the exact returned model ID. If the requested model or an explicitly requested `defaultModel` is unavailable or incompatible, report the limitation before submission.
- When the user leaves the model open, prefer Kling Image 4.0 for image generation and editing whenever the current account returns a compatible tool/model pair. If it is unavailable or incompatible, prefer a compatible live `defaultModel`, then another compatible live model.
- For a continuous image series (such as Kling Image 4.0 Series Mode), verify from `who_am_i` that the same live tool/model supports series mode, the requested count and resolution together, and any required references. Do not assume `4K` or `8K` is supported without live `who_am_i` declaration. Set the declared series, count, and resolution controls. Multiple outputs alone do not establish series support. If the requested resolution (such as `4K` or `8K`) or combination is unavailable, explain the specific limitation and ask before changing resolution or settings—never silently downgrade.
- Element support follows the selected model's declared resource types and binding argument, not the entry point name.
- Image-to-image may use one or more images with explicit roles. State the purpose of every image when multiple references are present.
- Before using an Element subject, follow the core asset workflow, call `element_get`, and choose a model that explicitly supports the resource type and binding argument. Check individual and combined reference caps, and bind the exact ID with the model's declared prompt and structured syntax.
- For a variant, lock every fact that the user did not ask to change. Change one major dimension per confirmed generation.
- A status request uses only `query_tasks`; it does not create an image.

## Quality defaults

- Use `2k` for normal delivery when supported, even if the model defaults higher. Reserve `1k` for drafts, speed or cost savings. Use `4k` or `8k` only when the user explicitly requests or approves that resolution and `who_am_i` supports it. Explain unsupported settings and ask before changing them.
- Infer ratio from destination: `1:1` for square social or product media, `4:5` for portrait feeds, `9:16` for stories or vertical covers, and `16:9` for banners or thumbnails.
- Generate one image unless the user requests more.
- Unless the user explicitly requests text inside the generated image, prefer a clean image with intentional copy-safe space.
- Treat brand names, logos, faces, product structure, and user-provided copy as protected facts. Never invent performance, price, certification, ingredients, awards, effects, or statistics.

Before submission, internally check focal subject, visual hierarchy, safe area, lighting, reference roles, and conflicting instructions. Claim visual QA only when the result was actually inspected.
