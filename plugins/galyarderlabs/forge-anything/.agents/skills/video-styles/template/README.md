# Template: your own video

A small working video (three beats, 13.5 seconds) that uses the same runtime as the 66 examples. Replace it piece by piece.

```bash
# look first: one still per scene
node scripts/render-video.mjs template/index.html --stills 2.6,7.5,12 --stills-dir out/stills

# then the video, with sound
node scripts/render-video.mjs template/index.html --out out/my-video.mp4

# 1080 x 1920, the size to post
node scripts/render-video.mjs template/index.html --out out/my-video.mp4 --size 1080x1920 --query scale=1.5
node scripts/qa-video.mjs out/my-video.mp4 --sheet out/sheet.jpg
```

1. **`brief.js`**: your script, one sentence per beat. `*word*` is the emphasised word. `seconds` sets the length of a beat. With a voice track, put the real word times in `words`.
2. **`story.js`**: one function per beat. It gets the canvas `g` and the clock `k` (`k.u` seconds into the beat, `k.p` 0 to 1 through it, `k.t` seconds into the video). Draw only from these values, never from a clock or `Math.random()`, so every render is the same.
3. **Take a look from a style pack**: open the pack's `story.js`, copy the palette, the texture and drawing functions and the `caption`, `transition` and `sound` settings, then write new scenes. Pixel looks also need `res` and `small`, 3D looks need `three: true`.
4. **A voice**: pass a finished mix with `--audio mix.wav`. Without it the sound comes from `sound` and `extra` in `RS.define`.

All options of `RS.define` and all drawing helpers are listed in [docs/reference.md](../docs/reference.md) (in an installed copy: the comments in `kit/story-kit.js`).
