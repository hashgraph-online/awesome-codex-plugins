# Situation playbook

Use this as a menu, not a fixed template. Load the one row matching the user's deliverable, then the edit or typography section only when applicable. Short requests should stay short. Do not add unrequested content or hard-code a provider. The [research ledger](research-ledger.tsv) is for maintainers and disputed claims, not routine prompt context.

## Compose and verify

1. Record the intended placement, one visible outcome, and the few hard constraints first. Separate hard constraints from aesthetic preferences. If there are many objects, bind one attribute and position to each object explicitly.
2. Translate aesthetic shorthand into things a viewer can see: viewpoint and framing; the direction, size, and temperature of the light source; material roughness, wear, surface grain; foreground/background separation and scale; one visual priority. Use photographic vocabulary as an appearance cue, not a promise of real EXIF or physically simulated optics.
3. Express what the image should visibly contain. Keep exact rendered copy quoted once. Keep provider settings, reference handles, mask strength, seed, ratios, and output encoding out of the portable prompt. Attach them only through the matching runtime capability if observed.
4. Before generation derive two or three binary checks, plus the request's own hard requirements. Check subject existence before scoring its attributes; check both objects before scoring a relation. Inspect final-size readability/crop and zoom where texture, edges or preserved details matter. Taste does not compensate for a hard failure.

## Scenario recipes

Each row gives a prompt skeleton rather than instructions to add every field. Examples are synthesized. Placeholder fields are dropped or concretely filled before delivery.

| Situation | Describe in the brief | Validate or change route |
| --- | --- | --- |
| Portrait/business headshot | Crop, gaze, pose, eye height, light direction, real skin texture and backdrop separation. For an edit, keep approved face and expression anchored to the original. | Inspect eye/face shape, collar, hairline and distracting skin smoothing; if face must be identical, keep its pixels on an untouched source layer. |
| Fashion/editorial/beauty | One body posture, named garment and texture at the focal plane; specular makeup or fabric response with the actual lighting conditions. | Inspect silhouette, garment fit/knit and hands; separate intentional grading from accidental skin-tone change. |
| Product/e-commerce | SKU silhouette, substrate/finish, label hierarchy, clean background, angle and contact shadow; use an actual SKU reference if supplied. | Compare cap, label, count, color and scale. Preserve the source product rather than inventing a faithful catalog photo if exact. |
| Food/still life | Key ingredient/surface, doneness cue, styling scale, focal surface, light across texture, utensil count when required. | Inspect ingredient identity, food texture, believable props and contact shadows; do not infer factual nutrition or ingredients from the result. |
| Architecture/interior | Approved plan/reference and viewpoint; specify foreground and structural lines, materials and light entry; upright verticals where appropriate. | Check opening and floor counts, continuity, vanishing points, shadows. Hard geometry follows a plan, layout control or 3D render rather than prose. |
| Landscape/documentary look | Time, weather, viewpoint/elevation, believable sky/land/water separation and scale cues; documentary date/place only if user supplied or verified. | Check shadow/sun alignment, horizon and perspective, weather consistency. A realistic look is not evidence of real provenance. |
| Hero/onboarding/thumbnail | Main focal object and simple silhouette; reserve a named quiet area for copy or controls; describe desired crop priority across breakpoints. | Inspect mobile/desktop target crops, safe area, focal contrast and copy area. Treat ratios as runtime settings, and create separate cuts only when authorized. |
| Key art/campaign/editorial illustration | Subject and story beat first, visual hierarchy, viewpoint, narrow palette role and medium/texture. Describe stylistic traits rather than leaning on names. | Read the concept at thumbnail size. Lock the approved motif/material and change only the requested concept axis across reusable briefs. |
| Icon/sticker/mascot | One readable shape, silhouette, angle, one material, clear edge and isolated destination. For avatar crops leave padding around face/ears. | Inspect at target small size and circular crop; check actual alpha if required. Raster icon is not editable vector. |
| Poster/social card/localization | Literal strings and count, reading order, position, one hierarchy and contrast; adapt scenery separately from the exact local copy. | Compare glyphs, capitalization, Hangul blocks, punctuation, spacing and other visible incidental text. Prefer verified separate typography when exactness is mandatory. |
| Chart/map/infographic/text-heavy slide | User-provided figures and labels with explicit relations, category order, contrast and uncluttered visual scaffolding. | Treat all numbers, geometry and copy as hard constraints. Use actual chart/map/type layout for exact data; an image generator can provide only the background or decorative art unless proof passes. |
| Comic/panel/sequence | Single panel framing, action, gesture, reading direction and balloon zones; separate one brief per requested image and restate recurring character cues. | Check panel reading order, speaker and text binding, continuity of props/costume; terminal still applies per authorized image. |
| 3D-look/game asset | Camera angle and projection feel, silhouette, material response, grounded shadow or uniform backdrop, defined coordinate-facing direction if needed. | Check front/readability, silhouette/crop and consistent direction; raster cannot supply a mesh, tile layout or vector deliverable. |
| Seamless material | Material grade, square patch with uniform scale and illumination, non-directional marks if intended. | Repeat the result as a grid and inspect both seams/corners. Prefer an observed tile control or deterministic seam correction when exact. |
| Concept exploration | Hold job/subject, format and hard constraints fixed. Compare one creative axis: light, crop, background, palette or material. | Keep artifact and knob values attached to each variant. Seeds are experiment aids, not portable appearance locks. Respect tool/call budget. |
| Animation-first still | Describe one start-state with readable subject silhouette, positive room for intended motion and stable background. | Check crop and contact/occlusions at frame zero. Motion timing and camera trajectory belong in a separate video brief if requested. |

## Edit and references

- Label images by ordinal plus role: base/edit target, subject identity, structure/layout, style/color, or insert. Name what each may contribute and what it must not change. If roles conflict, prefer the approved base's invariants, then required composition, then optional style unless the user specified another precedence. References alone do not authorize modifying them.
- Use an explicit delta: change only the named target; preserve the named invariants. For insertion, specify position, scale, light/shadow and perspective relative to the base. For removal, describe replacement texture/geometry and what happens to its old shadow. For outpainting, identify the anchored original, expansion direction, perspective, crop-safe area and any prohibition on rescaling.
- Distinguish a suggestive mask/selection from a hard pixel contract. If an unchanged region really must stay unchanged, use an authorized separate derivative that composes the protected source pixel layer with only the changed region; check decoded pixel differences outside the allowed region after agreeing image dimensions/orientation/color handling. If the tool cannot provide or verify that, disclose the limitation, don't imply a guarantee, and don't silently switch workflows.
- If the user calls for revision, reuse the approved source/brief, state one delta, and restate invariants. Do not expand retry permission. Recurring drift should return to the good source and a new authorized revision rather than accumulating edits to a failed derivative. Inspect against the original, not only the last output.

## Exact text, transparency and no magic flags

- Split visual prose from literal copy. Use one short quoted string per text element, role and placement; don't translate or normalize literal copy. Keep descriptive prose in whatever language is best for the active surface; locale is not a promise that glyphs are accurate. OCR only assists inspection. For exact editorial, data, or legal text, prefer generating a clean visual plate and typesetting from the user's exact copy in a separately authorized layout step; never quietly patch a text-only or generation-only task.
- Real transparency is an alpha feature of the actual format and endpoint, not a checkerboard, white background, or word in a prompt. Inspect decoded alpha and halos at actual output size. If neither observation nor verification is possible, do not promise transparent output.
- Treat size, ratio, counts, quality, seeds, guidance, negative inputs, weights, reference strength, structure/pose control and prompt upsampling as endpoint-specific. Inspect supported controls separately. Never copy undocumented weights or flags into a portable brief. Use positive appearance when a negative control is unavailable, obey the existing exclusion policy, and check input truncation or rewriting rather than assuming the string reaches the model unchanged.
- If an attractive image fails a hard requirement, report the specific failure. Preserve the existing terminal and retry calculus; a new generation, deterministic layer, or new provider is not implicitly authorized by the appearance of a defect.

## Examples

- **Product hero:** A cylindrical amber glass bottle stands on a pale limestone plinth. Three-quarter eye-level view, broad soft light from camera left, restrained reflections and a short contact shadow. Keep the right third visually quiet for copy. Image 1 supplies only the bottle silhouette and approved label. Preserve both if editing the original.
- **Hangul poster:** A deep green paper poster with off-white ink, a single leaf drawing in the lower half and a quiet upper area. Top-center headline "여름의 기록" appears exactly once, in a broad sans-serif with generous spacing. All remaining surfaces are unlettered. Inspect every syllable in the delivered crop.
- **Object removal:** In Image 1, remove only the cup at the lower right and its shadow. Continue the original tabletop grain and perspective through that area. Keep the existing crop, vase, wall, and light direction unchanged. Treat Image 2 as table-grain reference only.
- **Onboarding still:** High three-quarter viewpoint over a stone castle, placed low enough to leave an uninterrupted upper sky for the headline. Clear blue sky with small broken clouds, sunlit green grass and distinct shadow under battlements. Keep tower silhouettes and stone edges crisp in the portrait crop.
- **Hard preservation:** In Image 1, change only the background behind the approved subject. Render the new backdrop as soft, pale stone lit from the left. Keep the source silhouette, face, hair, and clothing untouched. The exact preservation requirement is a compositing/check step, not a claim about the prompt.

## Diagnose a miss before revising

| Observed miss | Revise one thing | Do not do |
| --- | --- | --- |
| Subject missing, object attributes swapped | Break the scene into individually named objects and bind count, material and position to each. Example: two mugs, the blue ceramic mug in front and the cream enamel mug behind it. | Add a pile of adjectives before the objects or count the colors as passed when the object is absent. |
| Face or silhouette drifted in an edit | Return to the approved original. Bind it to identity/shape; remove conflicting style influence from that region or use a source composite. | Anchor a follow-up to the already drifted face or claim a seed reinstates identity. |
| Light feels synthetic | Name a broad real-world source, direction and visible shadow/contact; distinguish surface sheen, warm reflected light and environmental fill. | Ask for unobservable model internals or pile on generic quality boosters. |
| Hero looks good but gets clipped | Specify the focal subject, reserved space and which edge can bleed; compare actual use-size crops. | Request a single exact layout for incompatible canvases and assume that the host obeyed dimensions. |
| Copy is wrong or type is too small | Reduce the amount, pin one literal per element and check the exact rendered text against the user source. Use a separate type layout when allowed and needed. | Pseudo-translate, normalize the requested string, lower the inspection standard, or silently retry. |
| Foreground edges have a halo or painted checkerboard | Inspect actual alpha, crop edges at full size, and use a supported transparent format or transparent derivative workflow if authorized. | Accept any visually white/checkered backdrop as transparent. |
| Iterations keep getting worse | Save the approved source and settings, identify which constraint regressed, then change one axis in a new authorized revision. | Blindly resample with larger creativity, stronger guidance or more references. |

## Provider adapter reminders

Keep the reusable brief neutral. Read the current endpoint/model contract only if a requirement depends on it; use the local ledger to find the original source. A hosted feature is not proof that the installed tool exposes it.

| Family | Observe separately from visual prompt | Common invalid inference |
| --- | --- | --- |
| OpenAI Image API / ChatGPT Images | API mask or markup, optional controls for dimensions/format/transparency, and UI selection are separate surfaces (O01–O04, O09). | A selected region or prompt ensures unchanged outside pixels, or all ChatGPT hosts expose API knobs. |
| Gemini / Vertex Imagen | Check native alpha, image role conventions, prompt rewriting, ratio and legacy negative support by concrete model/endpoint (G03–G04, G11, G16–G22). | A feature in one Gemini/Imagen endpoint applies to the other; an API language option guarantees exact Hangul. |
| Firefly | Structure vs style references, masking/inversion and side inputs depend on API/UI/model; conflicting guide examples require live schema (A07–A14). | A style ref locks structure or a legacy API field is portable. |
| FLUX hosted / Diffusers | Hosted FLUX models and local pipelines expose different controls; sampler/seed/weights/conditioning/position belong to the chosen surface (F01–F04, F11–F22, F29–F33). | Local weighted syntax, negative guidance or seeds transfer to hosted FLUX; structural conditioning locks pixels. |
| Midjourney / Ideogram / Runway | Observe version, named ref type, negative/variation capabilities, actual size and editable layers before using provider features (C04–C05, C18, C22–C24, C34–C43). | A route from an older model, UI or another provider is universally supported. |

## Sources

> Checked 2026-12-16. All review dates use Asia/Seoul. Entries in the [research ledger](research-ledger.tsv) record scope and local reference IDs. These procedures are synthesis; provider behavior remains model/endpoint dependent.

- Composition and evidence: O01, O12–O19, G01–G03, C01, C36, F01, F33.
- Edits and reference roles: O02, O04, O09, O24–O26, G05–G10, G12–G13, A07–A10, C21–C24, C37, C41, F07–F10, F12–F14, F23–F34.
- Exact type and alpha: O03, O20–O23, G17, G19–G20, C14, C33, C38, F05–F06. Use endpoint documentation and output inspection, not benchmark ranks, as capability proof.
