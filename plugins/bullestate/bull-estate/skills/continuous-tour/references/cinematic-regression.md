# Cinematography and opening regression audit

Date: 2026-12-01. Scope: read-only hosted Blender audits of three pilot models: the fast-shell pilot (R7), an earlier furnished pilot (R8) and the first continuity pilot (R14). This is evidence of a workflow regression, not a defect in Blender itself. No new paid generation or full render; no model revisions were modified by the audit. The user reported a weak opening, insufficient wide-angle feeling and unconvincing windows/terrace exit on the fast-shell pilot.

## Measured comparison

| Model | Main tour camera | Lens (36 mm sensor) | Horizontal FOV | Opening parts named OPEN_ (glass / jamb / mullion / door leaf) |
|---|---|---:|---:|---:|
| Fast-shell pilot R7 | CAM_tour_01_continuous | 20 mm | 84° | 0 / 0 / 0 / 0 |
| Earlier furnished pilot R8 | CAM_tour_01_continuous | 18 mm | 90° | 13 / 48 / 13 / 0 |
| Continuity pilot R14 | CAM_tour_continuity | 15 mm | 100.4° | 11 / 36 / 5 / 8 |

Counts are name-filtered mesh components, not counts of individual openings or a complete mesh certification. The fast-shell pilot had `OPEN_window_*` blue horizontal sill markers, about 0.05 m high, with no glass/frames; the fast-shell construction explicitly used a marker rather than glazing. Its main living-to-terrace clear rough opening measured about 1.93 m wide × 2.15 m tall, with lintel but no sliding door assembly. The adjacent terrace door rough opening was 1.64 m wide × 2.15 m tall, also unassembled. The earlier furnished pilot's living slider has jambs, head, sill, mullion and a glazed panel (nominal assembly 4.43 m span, 2.35 m high, property-specific); the continuity pilot has stacked panel glazing and other physical door leaves. Recheck aperture spans against each property's own native PDF, not older properties: the fast-shell pilot's living-to-terrace glazing was visibly a longer run on the plan and needed dimension re-verification; a plan alone does not establish exact height or sash/track configuration. Do not reuse older apartment dimensions.

## First-frame evidence

A read-only Workbench operation rendered the first frame of all three models. The fast-shell pilot opened already in the kitchen aimed at the island/counter and a wall, rather than the apartment entrance or a hero reveal. The earlier furnished pilot opened toward its furnished living room with recognizable glazed frames. The continuity pilot opened outside the threshold looking into the apartment through a modeled door assembly.

A second read-only operation confirmed focal settings, initial evaluated camera positions/directions, and named opening dimensions. Coordinates are model-local and not comparable across properties. The fast-shell pilot used the same 20 mm lens for all room cameras and the continuous route. Both older models contain off-property SITE assets, but their presence is not necessary to make frames or door assemblies. Do not restore those assets as a default optimization fix.

## Why the regression passed

The fast shell's intentional simplification remained in the final R7 source. Later work focused on furniture, decor, roof, lights and collision QA, without promoting the apertures to physical assemblies. The sampled/evaluated camera-clearance gate passed but does not test composition, verticals, opening construction or dramatic sequencing. The full source render completed in 500 s, 61 credits (105.07 s footage at 480p); this cost is sunk and does not indicate acceptable cinematography. The skill already required real apertures and camera framing (main production checklist and floor-plan-to-cloud-blender reference); V1.52 makes them explicit hard gates after early preview and before paid production. The R7 model was still schematic and not dimension-certified.

## Proposed correction at the time of the R7 audit (historical)

1. Build opening registry directly from the original plan; trace exact wall cuts and build reusable parametric window, door and slider assemblies. Distinguish real on-property geometry from illustrative exterior background, which remains unmodeled by default.
2. Compare 15–16 mm wide candidate framing from actual entrance and the terrace/living hero approach; choose the strongest coherent opening with balanced verticals. Use 18 mm where necessary to avoid stretch. Plan continuous path, believable pacing and clear threshold reveals; retest physically clear openings and actual evaluated camera path.
3. Inspect free Workbench images and a short preview or sampled frames of the opening, room reveals and both balcony thresholds. Check against the source plan, and show the revised model/preview to the user before any new paid GPU render. Do not imply all motion or geometry is validated from sample frames. Refresh design references if the opening or source camera changes; never recycle mismatched geometry as a source reference. Record actual time and costs for the corrected test.

## Implemented correction — R8 through R10, 2026-12-01

Same hosted model ID, no off-property buildings added. The original PDF native raster was reinspected; the long living-facing terrace opening was traced approximately from the drawing (2.80 m rough width, provisional 2.35 m height; originally 1.93 × 2.15 m). Window and door heights, frame types and panel mechanics remain illustrative, not certified.

- R8 (architectural openings): built 9 real window assemblies, 2 open stacked-panel terrace sliders, physical entrance leaf, slim interior jambs and clear balcony glass infill. Named component counts: 19 glass (including balcony infill), 46 jamb, 5 mullion, 1 door leaf, 23 head, 13 sill, 20 panel-related pieces, 2 tracks. Counts are parts, not separate apertures. Workbench compared entrance, terrace, living, slider approach/crossing and kitchen at 15.5 mm. 16.6 s server operation.
- R9 (cinematic route): selected actual inside entrance reveal, continuous 15.5 mm full-frame camera at 1.56 m with eased rotations and bounded Hermite travel. 119 s route, 1786 frames; collision with open entry leaf, peak pan 111.1°/s and peak movement 1.72 m/s. Failed QA despite successful save. 14.8 s server operation.
- R10 (clearance): moved leaf against adjacent wall, retimed turns/travel; 132.8 s continuous route, 1993 evaluated frames, no detected floor/AABB clearance collisions (75 mm approximate radius); 33/34 curved segments. Peak 49.9°/s and 1.19 m/s, 98.5° HFOV. Eight actual evaluated camera frames inspected. 15.7 s server operation. The added duration is an intentional pacing tradeoff; do not impose it on other properties. Plan and frame review still required for architectural marketing accuracy.
- R10 read-only Workbench proof clips: slider source 36–44 s and entry source 0–8 s, both 480×270 at 5 fps, about 13–17 s server operation each. Both generated and surfaced in the gallery for user motion review, not a full-rate playback QA certificate. Representative stills were inspected, not full video playback by the agent. No replacement GPU render or paid image/video generation performed in this correction round. The earlier R7 source render remains historical, and old design references without frames must not override current geometry. User approval, current geometry-matched design refs, fresh quote and full-rate playback remained pending.

### Reusable free motion proof pattern (Blender 5.2 runner tested)

Use commit=false, exact existing animated camera, no temporary persistent model changes. Keep source seconds by mapping source frames before changing fps. For 15 fps source, step 3 and export 5 fps. For other rates use matching frame step/output fps or derive a suitable rate. Example:

```python
import bpy, os, glob
s = bpy.context.scene
s.camera = bpy.data.objects['CAM_tour_01_continuous']
s.render.engine = 'BLENDER_WORKBENCH'
s.display.shading.light = 'STUDIO'
s.display.shading.color_type = 'MATERIAL'
s.render.resolution_x, s.render.resolution_y = 480, 270
s.render.resolution_percentage = 100
s.frame_start, s.frame_end, s.frame_step = 1, 121, 3
s.render.fps, s.render.fps_base = 5, 1
s.render.image_settings.media_type = 'VIDEO'
s.render.image_settings.file_format = 'FFMPEG'
s.render.ffmpeg.format = 'MPEG4'
s.render.ffmpeg.codec = 'H264'
t = artifacts.file(name='entry-motion-preview.mp4', media_type='video/mp4')
s.render.filepath = t.path
s.render.use_file_extension = False
bpy.ops.render.render(animation=True)
if not os.path.exists(t.path):
    matches = glob.glob(t.path+'*') or glob.glob(os.path.splitext(t.path)[0]+'*.mp4')
    if matches: os.replace(matches[0], t.path)
t.publish()
result = {'preview_fps': 5, 'source_seconds': [0, 8]}
```

Use only short diagnostic clips; never market these as photoreal or interpret their low-frame-rate stepping as actual full-rate stutter.
