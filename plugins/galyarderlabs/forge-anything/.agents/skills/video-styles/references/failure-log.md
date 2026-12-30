# Failure log

Format: **symptom → cause → fix**. Add an entry every time something bites you.

## Rendering
- **Video comes out 1920 × 1080.** → The tool default is landscape. → Set portrait/1080 × 1920 when creating the project, not at the end.
- **Text renders in a fallback font in the capture.** → Font not loaded when the frame was captured. → Await `document.fonts.ready` and decode images before the first frame.
- **Two renders of the same project differ.** → Unseeded `Math.random`, wall-clock time, or a physics sim with a variable step. → Seed everything, fixed timestep, derive state from `t`.
- **WebGL scene is black or missing in headless capture.** → No GPU context in headless mode. → Use software GL (for Chrome: `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader`), keep the scene light.
- **Textures from local files do not load.** → Canvas/WebGL taint rules on `file://`. → Serve over a local http server or inline the images as data URLs.
- **Animation starts at the wrong place.** → A tween library clamps or rejects negative positions. → Clamp positions to 0 and shift the whole timeline instead.

- **Video looks washed out or too dark in some players.** → Frames from a canvas are full range, players expect limited range. → Convert in ffmpeg: `scale=out_range=tv:out_color_matrix=bt709,format=yuv420p` and tag the file as BT.709.
- **Render is ten times slower than it should be.** → A screenshot per frame. → If the page is one canvas, read it with `toDataURL` instead.
- **Two renders differ by a few pixels although everything is seeded.** → The graphics card rounds blends differently. → Use the software renderer when you need identical files; otherwise ignore it.

## Pixel and retro styles
- **Pixel art looks soft.** → Non-integer scale or smoothing on. → Integer scale only, `imageSmoothingEnabled = false`, `image-rendering: pixelated`.
- **PS1 look has jagged crawling edges that look cheap.** → Anti-aliasing left on, or real-time shadows. → Turn AA off, bake shadows, use fog.
- **A PS1 scene looks like a broken modern scene.** → Untextured grey boxes, fog and noise. → Cheap geometry needs careful paint: small hand-painted textures, light per vertex, affine mapping.
- **Dither looks like noise.** → Dither runs after the upscale. → Quantise and dither at the low resolution, then upscale.

## Motion
- **Everything feels stiff.** → All eases are linear or the same. → Use ease-out on entrances, ease-in on exits, and stagger 3 to 5 frames.
- **Long still shots feel dead.** → Nothing moves for more than 1.5 s. → Add a slow drift, a number count, a blink, a particle.
- **Smooth motion in a stop-motion style.** → Whole scene runs at 30 fps. → Quantise the animated layer to 8 to 12 fps.

- **The first frame is an empty page.** → Everything animates in from nothing, and frame 0 becomes the cover. → Start the first scene part-way through its entrance.
- **A finished scene stands still until the cut.** → The entrance ends after two seconds. → Let something keep moving, or push the camera in by 2 %.
- **65 styles look like one poster in different colours.** → The style changed, the idea did not. → Ask what only this style can do, and stage the scene around that.

## Characters and lip sync
- **Mouth flaps against the voice.** → Mouth shape picked per word, not per time slice. → Derive one mouth shape per frame from per-letter or per-viseme timing, and run a check that no frame shows two.
- **Arm detaches at the shoulder.** → Pivot is off, or the upper arm draws in front of the body. → Check pivots, draw the upper arm behind the body, the lower arm in front.
- **Character slides off screen.** → Unbounded tween values. → Clamp every position to the frame.

## Audio
- **Voice peaks above -1 dBTP after mixing.** → Music added after loudness was set. → Mix first, then normalise once.
- **Pauses are too long.** → TTS leaves 0.6 s+ gaps. → Trim silence longer than 0.4 s, keep the original.

- **True peak is above 0 although a limiter is on.** → AAC overshoots on noisy sound. → Limit at four times the sample rate, measure the finished file, turn it down if needed.

## Process
- **A style looks good in the first scene and drifts later.** → Rules were applied by memory. → Re-read the pack's rules before every scene.
- **A number was wrong after posting.** → It was never checked. → Source and date in the notes, always.

## Add yours

```
- **Symptom.** → Cause. → Fix.
```

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills). See `../LICENSE-reel-skills`.
