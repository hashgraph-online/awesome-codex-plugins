---
name: floorplan-to-video
description: "Entry point for a 2D floor plan, PDF/CAD plan, raw design sketch or off-plan layout that should become a video: hands the whole job to continuous-tour (hosted Blender model, camera route, Blender-guided Seedance). Use for floor plan to video, plan to 3D, visualizing an apartment before it is built or furnished; real photos of a finished home are listing-video."
---

# Floor plan to video

A plan is produced by **`continuous-tour`**, not here. Load `continuous-tour` now and follow it from intake. This page only states the rule so no other route is taken.

## The rule

- **Plan → Blender → camera route → video.** The plan becomes a validated hosted Blender model (`3d-model` tools), the film comes from a Blender camera route rendered with `render_3d_video`, and photoreal design is added by Seedance editing that Blender video. Room stills made from the model's views are design references for that edit, not start frames.
- **No video reference, no submission.** Every paid architectural video segment includes the matching Blender motion clip as `@Video1` (`video_urls`). Never animate a room still on its own (`start_frame` / image-to-video, a cut per room) and never use a frame-only chain for a plan: the video model would invent every wall and opening outside the frame, and the home would not match the plan.
- **Design the plan before Blender, when it is not designed.** Once the plan is read and its scale is known: if the plan has no realistic furniture and finishes (line-drawn furniture symbols do not count), make a designed, furnished version of the plan itself (same framing, style from the user or proposed by us) and get it approved; if it is already designed, use it as it is. Furnish the Blender model from the designed plan (`continuous-tour`, V1.62 and V1.63).
- **Plan accuracy.** Walls, openings, room sizes and adjacency come from the drawings. A room in the wrong place, a duplicated room or an invented opening is a critical failure.

## Only on explicit request

- **The 3D model alone** (a dollhouse view, a viewer, no film): `3d-model`.
- **Photoreal room stills only**, no video: build the model as in `continuous-tour`, render each `VIEW_` camera and restyle it with `generate_image` (see `continuous-tour`, "A.1. Mandatory visual design approval" and "Blender, GPT room images and Seedance", for the still recipe and checks). Label them "AI visualization from the plans".

Use `references/plan-reading.md` for reading plan symbols and writing the room table.
