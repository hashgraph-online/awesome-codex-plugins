# Frame rendering - engine, the one rule, capture, encoding, checks

This skill ships no program. The agent writes the page and the capture loop on this machine, in the session's temporary area; only the page and its assets go into `source/`.

## Which engine

| Situation | Engine |
| --- | --- |
| Nothing set up, one film wanted | A plain page with one clock function, with or without an animation library such as GSAP held on a paused timeline. The default: nothing to install in the project, and any browser opens the source |
| The project, or the user, already works with HyperFrames | HyperFrames: HTML compositions, its own linter, checker and renderer. Read the installed version's own skills or docs for the format |
| A React codebase, many films from one template, or the user names it | Remotion. Every value derives from the current frame; CSS transitions and animations do not render in it. Check current license terms for this use before committing to it |

What is already installed wins over what is nicer. Read the installed version's documentation before using an API, because all three change between releases. Adding an engine to the user's project is a new dependency and is asked about first; an isolated temporary folder is not.

## Compose the picture inside the engine

The route in `references/directions.md` describes the picture. A plain HTML page, HyperFrames or Remotion can host it. Keep one composition clock whichever host the project uses.

- **3D.** For volume, occlusion, assembly or a moving viewpoint, build actual geometry in Three.js inside HTML. Use the shared 3D guide for construction, lighting and framing. Its studio finish is a starting point for product shots. Let the direction determine projection, surface and setting. Choose orthographic projection for parallel assemblies and perspective for a reveal through depth. A change of camera should reveal a new face, a gap or a connection.
- **Hybrid.** Compose the WebGL scene and a transparent HTML or SVG layer at the same logical size. Reserve a clear reading area per shape. Keep captions in screen space. For a tracked callout, update the camera and world transforms, project its anchor into the page rectangle, then hide or redirect it if occluded, behind the camera or outside the safe area. Check the two layers together at both ends and the midpoint of the move. Capture the whole page.
- **Real screens.** Capture a page at twice the size it will be shown, or more, and scale down. Push in only until one source pixel meets one frame pixel. If text softens, get a larger source before touching the camera. Note the pixel position of the detail the move starts from, so the camera and the drawn overlay share it. Crop away avatars, names, keys and anything the source's owner did not mean to feature.
- **HTML, SVG or Canvas.** Use HTML for flowing text and authentic UI, SVG for paths, anchored diagrams and axes, Canvas for dense marks and drawn frames. Keep type at delivery resolution. Avoid perspective distortion of lengths, areas and values used as evidence.

Before investing in 3D, test a lit object and a real label in the capture browser. Confirm that WebGL draws after a seek and that captions survive encoding. For the first draft simplify geometry, shadow resolution and material passes while preserving the final camera, silhouettes and contact. Reuse meshes and materials between frames. Measure software rendering before committing to a full pass. If 3D is unavailable, disclose the constraint. Offer a labelled flat alternative and wait before substituting it for explicitly requested 3D. Preserve the editable scene and required local assets.

## The one rule

**A frame depends on its time and on nothing else.** The page exposes one function that takes seconds and draws that moment completely, synchronously, from any previous state. Everything follows from it:

- No timers, no wall clock, no animation-frame loop, no CSS transition or CSS animation doing work the function does not control.
- No step that assumes the one before it ran. Text being typed is the first *n* characters of the string, with *n* computed from time; a counter is computed, not incremented.
- Precompute seeded variation or derive it from stable object and drawing indices. Never advance shared random state on seek.
- Layout is measured once, after the fonts are ready, and never during a frame.
- Each property of an element has one owner. Two animations writing the same transform fight, and the winner depends on the order of seeking.
- With an animation library, start and end values are both stated, because a start value read from the page is whatever the last seek left there.
- Embedded video or canvas is sought to the same time and waited for, or it is left out.
- A 3D scene sets every position, turn, size, visibility and label from the time, draws once, and only then returns. The drawing buffer is kept, so the capture does not photograph an empty canvas. No physics engine: falls and bounces are curves of time.

For preview, a small loop may call the same function from a real clock. It is off during capture, and no play button, scrubber or timecode is part of the frame.

## Spend the render budget in stages

1. **Preflight.** Check local fonts and glyphs, images, available renderer, encoder, decoder and writable space. Decode a short test with an actual label and the most demanding material. Fix missing assets before timing. Use the final logical canvas and breakpoints throughout. Scale the raster output so line wraps and camera framing stay fixed.
2. **Motion test.** Render just the hardest interval with a short lead and tail at final fps. Include the frame before contact, contact itself and the first settled frame. Keep effects that decide the look. Inspect a native-size detail if thin lines, small type, shadows or particles carry meaning.
3. **Timing draft.** Start at 640 × 360 or 360 × 640 and 15 fps for a 30 fps master. Use a divisor of the master rate and sample its absolute times. Keep the real duration, easing, text, cue positions and requested audio if available. Disable expensive supersampling, blur and secondary reflections first. Identify any placeholders. Never infer single-frame accuracy from this pass. For rapid action keep full fps and reduce pixels instead.
4. **Review.** Open the draft sheet and inspect joins at full cadence using the motion tests or additional short ranges. Mark a fault by time, visible symptom and the one change to try. Compare the corrected range at the same times and recheck adjacent holds. Share the draft when requested. Stop polishing when the intended action reads, checks pass and remaining changes are matters of taste.
5. **Finish.** Restore final sampling, materials and raster size. Compare a fully finished frame to the approved composition and test the busiest move again. Render from the scene. Never enlarge a draft into a master.

## Reuse work safely

Keep fonts, decoded assets and static layers resident across seeks. Measure layout in a batch before writing transforms. Cache a layer only while its inputs stay fixed. A static object under a moving light is dynamic.

For a local change render the affected range with both joins and any shadow, blur, sound tail or transition that crosses the boundary. Keep the original global frame numbers. A duration change shifts later cues. Recompute those ranges and remix. A font, layout, seed, camera or grade change can invalidate the entire film. Reuse final segments only with matching inputs, resolution, rate, color, encoder settings and independently decodable starts. Otherwise render afresh. Verify the assembled movie across every splice.

## Capture

- For page capture the window matches the logical frame at device scale 1 before output scaling. Both shapes come from one page with a switch for the layout, so the beats and the clock stay shared.
- Wait for fonts and images, draw time zero, and only then start.
- For frame *i*, draw time *i* divided by the frame rate, and take the picture after the drawing is done. The index is the source of the time; adding a rounded step drifts.
- 30 frames a second is enough for type and diagrams. Use 60 only for fast travel across the whole frame.
- When the entire picture lives in one opaque canvas, compare direct canvas export with a browser screenshot on the same short range. For a small draft draw the finished canvas into a smaller buffer before transfer. Inspect a matching pair for missing text, compositing, sharpness and color. Use the faster faithful path. Keep page capture for DOM overlays, CSS effects or inaccessible pixels.
- Stream frames to the encoder with bounded buffering. Compare high-quality JPEG against PNG on thin text and saturated edges. Use lossless frames where compression changes the design.
- Time a representative range including the expensive beat through encoding at final settings. Separate startup from sustained frames per second. Estimate remaining frames per shape at that throughput plus setup and assembly. Report a range if shots differ. Never project master time from draft speed.
- For long jobs with headroom compare one page with two on the same range. Increase concurrency only while total throughput improves, memory stays within budget and the same frames match. Partition by disjoint frame ranges, assemble in index order and mix once against the full timeline.

## Encoding

H.264 in MP4, 4:2:0 chroma with 8-bit color, constant frame rate, quality-based rate control around CRF 16 to 18, the index moved to the front of the file so playback starts before the download ends. Width and height are even. The color range and matrix are converted and tagged as BT.709; skipping that, or letting a fast low-precision converter do it, shifts the accent color. Read one flat-color pixel back from the MP4 and compare it with the value in the page: a difference above two steps out of 255 per channel warrants a check. Compare the patch interior before and after encoding with the same range and matrix to isolate capture, conversion or compression. Thin colored lines on a saturated ground lose sharpness in 4:2:0, so make them thicker or closer to neutral.

With no sound, the file has no audio stream, unless a target platform is known to refuse such a file; then the stream is silent, and the report says so.

## Checks on the page

- Draw a time, draw a much later one, return to the first: both pictures of the first are identical. A graphics card may differ from itself in scattered pixels: draw the same second twice in a row to learn its noise, and accept no more than that. On a flat page the two match byte for byte. Do this for one moment in every beat. It catches nearly every broken film before the render.
- At the fullest moment of each beat, measure as for a still: boxes inside the frame, no overlapping texts, type above the floor, every glyph present.
- For each line, the time between landing and leaving is at least its reading time.

## Checks on the file

- Read size, rate, frame count, duration, codec, pixel format and streams from the MP4.
- Decode the full file through the last frame. Check presentation timestamps for gaps, duplicates and drift against the planned cadence. Inspect the first and last decoded frames.
- Make a contact sheet of evenly spaced frames from the MP4, and open it.
- Open the frames just before, at and after each join. A flash, an empty stage or a jump lives in one or two frames, and the contact sheet misses it.
- Run a detector for frozen and for black stretches. Each one found is either in the storyboard or a fault.
- Look at the beat frames at 360 pixels wide, and at the first frame by itself, as the poster.
- In the tall film, lay the covered zones over the beat frames and confirm nothing to read is under them.

What was looked at is stills. Say that the motion was judged from frames, and that nobody has watched the film at speed, unless somebody has.
