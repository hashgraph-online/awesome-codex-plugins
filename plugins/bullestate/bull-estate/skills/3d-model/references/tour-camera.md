# Tour camera

A camera move through the model that a viewer can read, and that a video model can later make photoreal without inventing space.

## Rules

- **Eye height 1.6 m** inside; exteriors start higher (8–15 m) and settle lower.
- **Lens about 15–18 mm** full-frame equivalent for interiors (`camera.data.lens`, default 36 mm sensor), level verticals, physical dolly not zoom; `continuous-tour` holds the full camera rules and wins over this page.
- **One continuous take** through the home for a plan-based film, passing only through real openings, smooth eased travel (about 1.2 m/s and 50°/s at most); split into `CAM_tour_<n>` clips only at stable poses for rendering, never as edit cuts between rooms.
- **Through real openings only.** A path enters a room through a door or a glazed opening in the model, never through a wall, a slab, a pergola or furniture.
- **Collision check before rendering.** Sample the path every few frames and keep at least 0.3 m from every surface:

```python
scene = bpy.context.scene
depsgraph = bpy.context.evaluated_depsgraph_get()
from mathutils import Vector
hits = []
for frame in range(scene.frame_start, scene.frame_end + 1, 3):
    scene.frame_set(frame)
    p = cam.matrix_world.translation
    for d in [Vector((1,0,0)), Vector((-1,0,0)), Vector((0,1,0)), Vector((0,-1,0)), Vector((0,0,1)), Vector((0,0,-1))]:
        ok, loc, *_ = scene.ray_cast(depsgraph, p, d, distance=0.3)
        if ok: hits.append((frame, tuple(round(c, 2) for c in loc)))
result = {"too_close": hits[:20]}
```

## Keyframing

`CAM_tour_<n>`: keyframe location at the start and end frames (and the look target with a `TRACK_TO` constraint on an empty `CAM_target_<n>`), Bezier interpolation for ease. 24 fps.

## Storyboard before rendering

Render a still of each shot's first, middle and last frame with Workbench in one operation (`commit: false`, 640×360, about 1 s each) and look at them. A shot that ends on a blank wall, or a target inside a wall, is fixed in the keyframes before any clip renders. A path through a glazed door needs the door open in the model (slide a panel aside), or the camera flies through the glass.

## Rendering the tour

Commit the `CAM_tour_<n>` cameras, then `render_3d_video({ id, quality: "draft" })`. It renders every `CAM_tour_<n>` camera over its keyframes with Blender Cycles on GPUs, joins them into one tour, and shows the user a card with the tour, each clip, what rendered them, and buttons to use them in a video project or make them photoreal. Renders are 480p (854×480, 16:9) by default, and that is right for almost every tour: it is what the photoreal Seedance edit takes and it renders fastest. A 45 s draft (32 samples) takes about a minute, and `quality: "final"` uses 128 samples for cleaner frames. Set `resolution: "720p"` or `"1080p"` only when the user asks for a sharper clay render, and tell them it takes about 2× or 4–5× as long. Poll with `get_3d_model({ id, render_id, wait_seconds: 55 })` when you need the clip URLs.

It costs credits for the GPU time it takes. Price it with `estimate_generation({ operation: "3d_render", params: { quality, resolution, duration_seconds } })`, tell the user, and get a yes before rendering. The estimate is held when the render starts, the finished render charges what it actually used, and a failed render is refunded.

The tour's frames are shared equally across up to 5 GPUs and each shot joins back seamlessly, so the number and length of shots don't change the speed. Cut only where the edit calls for a cut.

For a quick check inside an operation, Workbench renders about 1 s a frame on the session's CPU: a 5 s move at 960×540 takes about 2 minutes. Never render EEVEE clips in the session (40–80 s a frame).

## Into a video project

Each clip becomes a shot: `clipUrl` set to the clip, or `add_take { shot_id, url }`, which records that the 3D model made it. To restyle a shot photoreal later, give it `inputs.video_ref` = the clip and `inputs.video_ref_mode: "edit"`, and the restyled first frame as its storyboard; `render_video_shots` then sends a Seedance 2.5 edit.

## Making it photoreal

The clay clip carries the geometry and the camera; the video model carries the look. Ask the user and estimate the whole tour first, once: it costs credits. Do every clip at once, not one after another.

1. Restyle every clip's first frame, all `generate_image` calls together: `render_3d_video` returns each clip's first frame as an image asset (extract one only where none is listed). Give the frame as `image_url` and the architect's render as a style reference in `extras.image_urls`, keeping walls, openings and furniture exactly where they are.
2. Send every clip's edit together: `generate_video` on `video/seedance-2.5` with `video_urls: [<clay clip>]`, `image_urls: [<restyled frame>]`, `extras.omni_reference_task_type: "edit"`, `aspect_ratio: "auto"`, no `duration`; the prompt says to keep the camera move, layout and timing of @Video1 and take the materials and light from @Image1. In a video project, one `render_video_shots` batch does the same with one approval.
3. Label the results "AI visualization from the plans".
