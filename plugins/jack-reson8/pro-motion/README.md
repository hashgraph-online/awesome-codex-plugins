# Pro Motion · Motion graphics, interactive web, generative art, AI film and Blender

## Check the installation and try a study

From the plugin folder run `python3 skills/pro-motion/scripts/doctor.py`. Keep the five skill folders beside their shared core and preserve symlinks on manual installs. Checks are read-only. Media QA uses FFmpeg, FFprobe, Pillow, NumPy and SciPy. Explore [one brief across five media](skills/pro-motion/references/studio-method.md), the [scroll lab](skills/pro-motion-web/assets/motion-lab/index.html), [Tidal eye](skills/pro-motion-p5/assets/tide.html) or [Kiln](skills/pro-motion-aigc/assets/kiln.json). Open the downloaded HTML examples locally.

The five routes are pro-motion-web, pro-motion-mg, pro-motion-p5, pro-motion-aigc and pro-motion-3d. Install the complete plugin folder. For source, setup and examples see the [project guide](https://github.com/jack-reson8/pro-motion).

## MG workflow

| Step | What Claude does |
|---|---|
| 1 · Brief | Fixes product, audience, markets, music, ratios, film type — decides defaults instead of interrogating |
| 1b · Campaign + audio | A `campaign.md` worksheet: six stunt ideas from 12 unconventional-marketing levers (the medium malfunctions, neighbour billboards, the restriction becomes the joke, absurd mascot, personal replies at scale, UGC army, FOOH…), scored and picked. Then the campaign brain (truth · tension · mechanic · channel), an audio plan with a sonic logo and hooks, one precise Suno/Udio prompt, then `audio_post.py` for exact-beat SFX, stutters, loops and loudness |
| 2 · Music | `analyze_music.py` → tempo, beat grid, onsets, low/high hits, a spectrogram with the grid drawn on. The spectrogram is the edit |
| 3 · Research | Finds official uploads, pulls 24-frame **contact sheets** with yt-dlp (no browser), writes a **technique sheet** per reference |
| 4 · Direction | **Three clearly different style frames** from named techniques — you pick before anything is animated |
| 5 · Story | One **protagonist** that transforms through every scene; every feature performs itself on a music event; every transition designed; text is animation; the ending grows into the logo |
| 6 · Build | `motion-lib.js`: easing & springs, squash & stretch, a beat camera driven by onsets, 12-fps doodle line boil, pen-written text, metaballs, halftone, stripes, 3D card ring, sticker outlines, subject cutouts (macOS Vision), multi-language switch — plus 40+ deterministic canvas equivalents of AE / Blender / anime devices: curl-noise particles, particles that assemble into a logo, Saber glow, shine, whip pan, iris, ink bleed, shatter, zoom-through, paper tear, morph, manga panels, infinite zoom, RGB split, glitch, dither, ASCII, riso, cut paper, toon shading, hatching, watercolour, slit-scan, echo, speed ramp. `fx-demo.html` shows each for one second |
| 7 · Render | `render-fast.js`: parallel headless tabs → JPEG frames → one ffmpeg mux. ~30 s for 20 s @ 60 fps. Contact-sheet check, audio-length check |
| 8 · Iterate | Feedback by timestamp; taste feedback goes back to research and direction, not to patching |

<p align="center"><img src="https://raw.githubusercontent.com/jack-reson8/pro-motion/main/docs/spectrogram-example.png" width="720" alt="Music analysis: spectrogram, envelope and beat grid"></p>

## Install and update

See the [repository guide](../../README.md) for Codex and Claude Code commands. For manual installations keep the entire `skills/` tree, including the shared core and symbolic links. Updating a plugin does not refresh files already copied into a film project.

For GPT-6.3 Astra, Claude Opus 5.6 and Gemini 4 Krypton workflows, see the [session handoff and sample edit](skills/pro-motion/references/handoff.md).

## Licence

[MIT](../../LICENSE) · [Font licences](skills/pro-motion/assets/template/assets/fonts/LICENSES.md)
