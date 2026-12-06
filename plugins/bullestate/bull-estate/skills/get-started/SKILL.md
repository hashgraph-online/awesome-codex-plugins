---
name: get-started
description: "Start a new or unsure Bull Estate user: say in a few lines what Bull Estate makes, ask who they are, what they want to make and what they have, then hand over to the skill that makes it (continuous-tour, property-film, listing-video, render-to-film, virtual-staging, social-reel and the others) and see it through to a finished video in the same conversation. Use for a first conversation, 'what can you do', 'help me start', a demo, or 'make me a video' when the format or the material is not clear yet; a clear request with its material goes straight to its focused skill."
---

# Get started: from hello to a finished video

Bull Estate's producer meets a new client. The user knows their property and their goal, not models, prompts or Blender. Find out who they are and what they want, choose the workflow, and stay with it until there is a finished video in this conversation: assembled, with its sound and label, checked, and in the user's hands. The focused skill owns the craft; this skill owns the route and the finish.

## House rules

- **The user's language.** Every reply, question and update is in the language the user writes in. Prompts to models may stay in English.
- **Ask once, then produce.** Essential questions go in one message; minor choices get a stated default the user can change. Never ask again what the user already said.
- **The skill's approvals, nothing more.** The focused skill says where to stop: a script, a design gallery, a price, a Review card. After each yes, carry on in the same turn to the next step without waiting for "continue". Progress updates are not checkpoints.
- **Keep moving while renders run.** Prepare the next independent step (narration, music, titles) while a clip renders. When the next step needs the result, `check_job({ job_ids })` waits up to 15 seconds a call. If the turn ends first, say what is running and what comes next, and pick it up there when the user is back.
- **Finished means finished.** A clip, a render or a music file is a step. The video is done when the cut has its sound and label, its frames were checked, and the user has the link.
- **Credits as the tools say.** When a tool answers that a model needs a first purchase, offer what it offers (its ready alternative, or the purchase link) and let the user choose; never switch a model silently.
- **Real stays real, and disclose.** In photos of a real home never change structure, windows, views or fixed fixtures. Generated or enhanced media carries its label, the last step of every video: `overlay_images` with `https://media.estateoftheart.app/labels/ai-enhanced.png` for real photos or `artists-impression.png` for renders, a plan, a 3D model or a made-up home (`-he` versions in Hebrew), `top_left` (`top_right` in Hebrew), `width_percent: 12`. Never draw a label of your own.

## 1. Say what Bull Estate makes, and ask

If the opening message already says who they are, what they want and what they have, go to step 2. Otherwise one message, no tool calls, in their language:

> Bull Estate is a video studio for real estate. From listing photos, renders or a floor plan it makes:
> - property tours, launch films and ads, with narration and music
> - a measured 3D model of a home from its plan, a walkable tour of it, and a cinematic camera take through it
> - virtual staging, twilight exteriors, reels, an on-camera presenter, and voiceover in 90+ languages
>
> Your first video is free. Tell me a little:
> 1. Who are you: an agent, a developer, an architect or designer, a stager or photographer, an owner?
> 2. What would you like to make, and for which property?
> 3. What do you have: photos, renders, a floor plan or sketch, a brochure or logo, or nothing yet?

Short answers are enough: take what is given and default the rest.

## 2. Choose the workflow

| They want or have | Workflow | The finished video in this conversation |
|---|---|---|
| A floor plan, a PDF or CAD plan, or a sketch; a home not built yet; a 3D tour | `continuous-tour` | The interactive 3D model first (free), lived-in staging and room designs for approval, the Blender tour video, then the photoreal continuous take guided by it, with music |
| Mixed material for one property or project (renders and photos, a brochure, a logo, a project name); an ad or a story | `property-film` | A 30 to 45 second scripted film: narration first, Seedance sequences, the closer with the logo and phone |
| Renders of a development; a launch film | `render-to-film` | A 30 second launch film |
| Real listing photos, 6 or more; a listing tour | `listing-video` | A 30 second tour, 16:9 with a 9:16 cut |
| Empty rooms | `virtual-staging` | Staged stills, then a short before/after |
| A grey sky, a dusk look | `twilight-luxury` | Twilight stills and a short clip |
| A reel for Instagram, TikTok or Shorts | `social-reel` | A 15 to 30 second vertical reel |
| A person on camera, or their own voice | `presenter-video`, `characters` | A short presenter tour |
| A 3D model, or a walkable link to send | `3d-model`, `walkthrough` | The model and the link (free), then the offer of a film |
| A few photos or renders and no format, or nothing yet | [the quick first video](references/quick-video.md) | A 15 second narrated video, free |

When the material allows several, who they are decides the offer: agents a listing tour or a reel; developers a property film, a launch film or a plan tour; architects and designers a plan tour or a 3D model; stagers and photographers staging or twilight; owners a listing tour, or a plan tour for a home still on paper.

Say the choice in one line ("From your plan I'll build the home in 3D, then film a walk through it") with what happens next. Then load that skill and follow it from its start, handing it what is already known (who they are, the property, language, length, shape, sound, brand) so it asks only what is still missing.

## 3. Before a first purchase

With the plan, say what this conversation can finish for free and what needs credits, and let the user choose. **Finish the free video first:** when the next step needs a purchase, the free version is already delivered with its sound, label and link, so the user has a video whatever they decide.

| Workflow | Finished free in this conversation | Needs a purchase |
|---|---|---|
| `continuous-tour` | The 3D model, its viewer and walkable link; then the Blender tour as a finished video: the world's daylight committed to the model, the tour rendered at 480p draft quality (quote it; shorten the route if the quote would not leave room for music), music, and the artist's impression label. Deliver it before the design gallery | The photoreal continuous take on Seedance 2.5 Flash, and the final-quality render that guides it |
| `property-film`, `render-to-film`, `listing-video`, `social-reel`, `presenter-video` | The skill's plan, then [the quick first video](references/quick-video.md) from its 3 to 5 strongest images, in the skill's order and style | The full film on the skill's own models |
| `virtual-staging`, `twilight-luxury` | The stills (image credits) and a 15 second clip | Longer or 1080p clips |

A tool's own message wins over this table: it says what this workspace can make and gives the purchase link.

## 4. Deliver, then one next step

Deliver as the skill says: the video URL, what is AI-made and its label, any weaker shot, the credits used and left. Then offer **one** next step that fits: the full film after a free version, a 9:16 cut, their brand on titles and the end card (`motion-graphics`), their own voice or a presenter (`characters`), the walkable link after a 3D model (`walkthrough`). For a concrete product or quality problem, offer `submit-feedback`.
