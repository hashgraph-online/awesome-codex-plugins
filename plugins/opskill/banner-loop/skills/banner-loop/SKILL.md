---
name: banner-loop
description: Hero banner motion design — make or fix a 32:9 hero-banner loop video (5 s seamless website background video, dark calm centre for an HTML headline) from the bundled Blender scenes or your own — render 1920x540, AI-upscale to 3840x1080, QC the loop, optionally review and fix. Also the asset/tool license rules for anything that ends up in these videos. Use for animated or video hero banners, banner design with motion, website/landing-page background videos and seamless loops: "render the X loop", "make a hero banner video", "animated banner background", "4K upscale", "make the loop calmer", "new banner scene", "asset license", and Korean requests like "배너 루프 렌더", "히어로 배너 영상", "움직이는 배너", "홈페이지 배경 영상", "4K 업스케일", "루프 다시 뽑아", "에셋 라이선스". Not for static image banners or ad-size display banners.
---

# banner-loop

Pipeline: `scenes/<scene>.py` → Cycles 1920x540 PNG frames → 1920 mp4 → Apple VideoToolbox AI 4x (7680x2160) →
down to 3840x1080 → `_sr.mp4` → QC numbers + contact sheet.

Ask the user only for what changes the result (which scene, what to fix, ship or not). Everything else has defaults.

## Find the render tools

- **OpenAI Codex**: from this file at `skills/banner-loop/SKILL.md`, go up two directories from its
  containing folder to the plugin root. **Claude Code**: use `${CLAUDE_PLUGIN_ROOT}` when available.
- Verify the root contains `tools/loop.sh` and `scenes/`. If only the instructions were installed, locate
  a working copy of https://github.com/opskill/banner-loop or ask where to put one.
- Set the Bash variable `R` to that absolute root. Run from the user's project and keep output in its
  `out/` directory. To edit a scene, work in a writable project clone and set `R` to that clone.
  For cable trays or rack close-up, fetch the CC0 textures in that clone with `node "$R/bin/fetch-assets.mjs"`.
- When local execution is unavailable, give the user a render command or HTML using a released MP4.
  Report a render as complete only after checking the output. For a preview request, stop after the still.

## Options (one command)

```bash
BANNER_LOOP_OUT="$PWD/out" bash "$R/tools/loop.sh" --scene concept_cdn_planet --key 03_cdn_planet
```

| option | default | when |
|---|---|---|
| `--scene NAME` | required | `scenes/NAME.py` |
| `--key KEY` | required | output name `<nn>_<name>` |
| `--size WxH` | `1920x540` | other formats (Shorts 1080x1920, feed 1080x1350) — scene must read `lib.loop_size()`; >1920x1080 needs `--upscale none` |
| `--frames A-B` | `1-150` | 5 s @ 30 fps; partial re-render of a range |
| `--spp N` | `64` | 96 for noisy macro scenes (fiber, ix_hub); 32 for drafts |
| `--chunk N` | `50` | frames per Blender run |
| `--still F` | – | one test frame (do 1, 75, 150 before a full run) |
| `--resume` | off | continue after a crash |
| `--upscale 4k\|none` | `4k` | `none` = 1920 only (non-macOS) |
| `--no-encode` / `--no-stats` | off | frames only / skip QC |
| `--no-lock` | off | only if nothing else uses the GPU |
| `--env K=V` | – | scene knobs read from env |

`BLENDER_BIN` defaults to `/Applications/Blender.app/Contents/MacOS/Blender`. Outputs (gitignored) in
`out/concepts/video/`: frames in `full/<key>_5s_1920x540_frames/`, both mp4s, `<key>_sheet.jpg`, `<key>_stats.txt`.

Long runs: start in the background, give the user an ETA, don't poll. M2 Pro: 7–23 s/frame (17–57 min per loop),
upscale ≈ 5 min 20 s. Never render 3840x1080 directly — ~4x the render time; render 1920 and upscale.

## Concurrent renders

Use a distinct output key for each job. The default queue runs one Blender render at a time per user.
Let waiting jobs proceed automatically. If a render is interrupted, run the same command with `--resume`
after the previous run ends.

## Banner rules for scenes

- 32:9, no text / logos / brand names.
- Centre ~30 % width stays dark and calm (headline). QC: centre max luma ideally < ~120.
- Gentle motion: mean adjacent diff ≲ 2–3 (0–255); fine-detail pans can read higher — check the sheet. No pumping
  (frame mean within ~±8 %).
- Seamless: frame 151 == frame 1. Integer number of periods for camera travel and pulses; fixed seed,
  `use_animated_seed=False`. QC: seam diff ≈ adjacent diff.
- Mobile pages crop to ~16:10; the crop must not be an empty gradient.
- Blender 5.x: animate with **drivers** on `frame`; keyframes ease even after `lib.set_default_interpolation`.
- Blender-version differences only in `scenes/lib.py`.

## Review → fix loop (optional)

1. A separate reviewer agent (not the author) looks at sheets, a 16:10 centre crop, 4K crops and stats, and returns
   per-scene fixes plus ship/drop.
2. One fixer per 2–3 scenes, brief = the review + these rules; at most one fix round after the first full render.
3. Re-render with `loop.sh`, report stats before → after.

## Licenses — check before anything goes into a video

Allowed, commercial OK, no attribution: Poly Haven (CC0) assets in `assets/manifest.json`; procedural geometry written
in scene code; renders from Blender (GPL covers the program, not output); macOS VideoToolbox SR output; ffmpeg as a tool.
Fonts for any overlay text: OFL fonts (e.g. Pretendard, Noto) bundled or installed — don't bake proprietary system fonts
into published video.

Needs attribution: CC-BY assets — record author/license/URL next to the asset and credit where the video is published.

Not allowed: paid/marketplace assets, unclear licenses, "personal use only", NC or ND licenses, ripped game/film assets,
real company logos/trademarks, other people's footage, AI images of unclear provenance. New source: verify the license
on the source page, record it in `manifest.json`, keep API tokens only in the shell env (never in code, commits, chat).

Not legal advice: have the publisher's legal team confirm before public use.

## Done means

For a still, show the requested PNG. For a standard loop, verify 150 frames, review the sheet, report seam,
centre brightness and pumping metrics, and check the requested MP4 files. The upscale is optional.
