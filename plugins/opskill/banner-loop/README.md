<p align="center"><img src=".github/opskill-logo.svg" width="96" alt="opskill"></p>

# banner-loop · Hero banner motion design with Blender, OpenAI Codex and Claude Code

**English** · [한국어](README.ko.md)

Hero banner motion design for websites: try your headline over **10 seamless looping backgrounds** made in Blender. Download a free five-second 32:9 MP4 (CC0, no credit needed)
and ask **ChatGPT** for the HTML, or use **OpenAI Codex** or **Claude Code** to render a new scene.
The text stays in your HTML so you can edit it without rendering again.

**[Preview with your own headline](https://opskill.github.io/banner-loop/)** · [Download MP4s](https://github.com/opskill/banner-loop/releases/tag/v0.2.0) · [ChatGPT](#chatgpt) · [OpenAI Codex](#openai-codex) · [Claude Code](#install-as-a-claude-code-plugin) · [Compare resolutions](https://banner-loop-demo.vercel.app)

Start with [CDN planet, 422 KB](https://github.com/opskill/banner-loop/releases/download/v0.2.0/03_cdn_planet_1920x540.mp4).
The pipeline measures the loop seam, changes in frame brightness and highlights behind your headline.
Six scenes passed all three checks at both resolutions in the [published MP4 tests](docs/measurements.md).

![Cable trays loop](docs/examples/10_cable_trays.gif)

| | |
|---|---|
| ![Cable trays](docs/examples/10_cable_trays.jpg) Cable trays | ![GPU macro](docs/examples/06_gpu_macro.jpg) GPU macro |
| ![Cloud blocks](docs/examples/05_cloud_blocks.jpg) Cloud blocks | ![IX hub](docs/examples/01_ix_hub.jpg) IX hub |
| ![CDN planet](docs/examples/03_cdn_planet.jpg) CDN planet | ![Fiber patch panel](docs/examples/02_fiber_macro.jpg) Fiber patch panel |
| ![City data flow](docs/examples/04_city_dataflow.jpg) City data flow | ![Security lattice](docs/examples/07_security_lattice.jpg) Security lattice |
| ![Domain grid](docs/examples/08_domain_grid.jpg) Domain grid | ![Rack close-up](docs/examples/09_rack_closeup.jpg) Rack close-up |

| | |
|---|---|
| Scenes | 10 procedural concept loops (`scenes/concept_*.py`) — fibre patch panel, cable trays, GPU macro, IX hub, CDN planet, city data flow, cloud blocks, security lattice, domain grid, rack close-up |
| Output | `<key>_5s_1920x540.mp4`, `<key>_5s_3840x1080_sr.mp4`, contact sheet, QC stats |
| Speed (M2 Pro) | render 7–23 s/frame (17–57 min per loop), upscale ≈ 5 min 20 s per loop |
| Why upscale | rendering 3840×1080 directly costs ~4× the GPU time; render → AI 4× is ~3–3.5× faster end to end |

## Requirements

- macOS 26+ on Apple silicon (the upscaler uses `VTSuperResolutionScalerConfiguration`; the model downloads on first use)
- [Blender](https://www.blender.org/download/) 5.x (tested 5.2 LTS), Node.js 20+, ffmpeg, Python 3 with `numpy` + `Pillow`
- Xcode command line tools (`clang`) — `tools/loop.sh` builds the upscaler on first run

Rendering works on any Blender platform; only the 4K upscale step is macOS-only (`--upscale none` elsewhere).

## Quick start

```bash
git clone https://github.com/opskill/banner-loop && cd banner-loop
npm run assets                       # two CC0 textures from Poly Haven (cable trays, rack close-up)
export BLENDER_BIN=/Applications/Blender.app/Contents/MacOS/Blender

tools/loop.sh --scene concept_cable_trays --still 1 --spp 16    # one test frame
tools/loop.sh --scene concept_cable_trays --key 10_cable_trays  # full loop + 4K + QC
```

Results land in `out/concepts/video/` (gitignored).

## `tools/loop.sh` options

| option | default | |
|---|---|---|
| `--scene NAME` | required | `scenes/NAME.py` |
| `--key KEY` | required | output name, e.g. `10_cable_trays` |
| `--size WxH` | `1920x540` | frame size the scene renders; names and the 2× upscale follow it. For other formats (Shorts `1080x1920 --upscale none`, feed `1080x1350`) the scene must support it — see *Writing a new scene* |
| `--frames A-B` | `1-150` | 5 s @ 30 fps. A partial range (e.g. `40-60`) re-renders only those frames, then encodes/upscales/QCs the whole sequence (frames 1..N must all exist); only a full range without `--resume` clears the frames folder |
| `--spp N` | `64` | Cycles samples (96 for fine-detail macro scenes, 32 for drafts) |
| `--chunk N` | `50` | frames per Blender run |
| `--still F` | – | render a single frame and stop (on failure the end of the Blender log is printed) |
| `--resume` | off | continue after a crash; keeps finished frames, re-renders empty placeholders |
| `--upscale 4k\|none` | `4k` (`none` off macOS) | AI 4× → 3840×1080 (macOS 26+, `clang`), or 1920 only |
| `--no-encode` / `--no-stats` | off | frames only / skip QC |
| `--no-lock` | off | skip the shared GPU lock (see below) |
| `--env K=V` | – | scene knobs read from the environment (e.g. `FIBER_CENTER_FILL=0.6`) |

Scene scripts can also be run directly: `node bin/blender.mjs concept_ix_hub --engine cycles --spp 64 --start 1 --end 50 --out out/x`.

## How it works

**Seamless loops.** Every scene is periodic in 150 frames: the camera travels exactly an integer number of repeating
tiles (Array modifiers), pulses use integer periods, the Cycles seed is fixed. Animation uses **drivers** on `frame`
rather than keyframes (Blender 5.2 keyframes ease even with linear defaults). QC checks that the seam diff (last → first
frame) matches the normal frame-to-frame diff.

**4× then half.** Apple's quality super-resolution scaler only supports 4× (input ≤ 1920×1080); the low-latency variant
does 2× but only up to 960×960. So `tools/vtsr` upscales 1920×540 → 7680×2160 and down-samples to 3840×1080 with
`VTPixelTransferSession`, which also averages away AI edge artefacts. It pre-rolls the last 8 frames so the temporal
model is warmed up at frame 1 and the loop seam stays clean. The SR model shifts colour slightly (blue about −1.8 levels
on cable trays), so each output frame gets a low-frequency colour fix back to the 1920 source (mean difference < 0.05
levels; detail is kept). Both mp4s are tagged BT.709 (limited range).

**Banner QC** (`tools/loopstats.py [--check] <frames_dir>`; `loop.sh` writes the 1920 and the "4K (SR)" numbers to
`<key>_stats.txt`; `--check` exits 1 if the seam is > 1.5× adjacent diff + 0.5, pumping exceeds ±10 % or the centre
p99.9 luma is > 160):

| metric | target |
|---|---|
| seam diff vs adjacent diff | about equal |
| mean adjacent diff (0–255) | ≲ 2–3 (gentle motion) |
| frame-mean pumping | within ~±8 % |
| centre 30 % max luma | ideally < ~120 (headline zone stays calm) |

**Render queue.** By default, `tools/loop.sh` serializes Blender renders for the current user and pauses
25 seconds between chunks. Each Blender process holds an OS lock on `~/.cache/banner-loop/gpu.lock`
while running the scene. Exit or a crash releases the lock automatically. The empty file stays in place.
Use separate output keys for concurrent jobs. Frame preparation and encoding happen outside the queue.

Before upgrading from 0.3.0, let older jobs finish. If you set `BANNER_LOOP_LOCK`, use the same absolute
path to a regular file in a trusted, existing directory for all jobs sharing a GPU. The previous directory
format is unsupported. A lock error stops the render. Run `python3 -m unittest discover -s tests` to test the queue.

## ChatGPT

Choose a scene and type a headline in the [preview](https://opskill.github.io/banner-loop/).
Download the 1920×540 MP4, select **Copy ChatGPT prompt** and paste it into ChatGPT.
The prompt asks for a responsive HTML hero with editable text, a pause button and a reduced-motion fallback.
Save the video beside the generated HTML with its original filename. This workflow works without Blender.

## OpenAI Codex

Use [Codex CLI](https://developers.openai.com/codex/cli/) to install the skill, 10 scenes and render tools from this repository.
The [rendering requirements](#requirements) are separate.

```bash
codex plugin marketplace add opskill/banner-loop
codex plugin add banner-loop@opskill
```

Start a new Codex session in your project and ask:

> Use banner-loop to render frame 1 of the CDN planet. Show me the PNG before rendering the five-second loop.

Look in `./out/concepts/video/stills/` for the preview. For custom scenes, work in a clone of this repository.
To check the installation, run `codex plugin list --marketplace opskill`.

## Install as a Claude Code plugin

The repo is also a Claude Code plugin marketplace with one plugin (`banner-loop`) that ships the
`banner-loop` skill: the pipeline, the banner rules, a review → fix loop and the asset license rules.

```bash
claude plugin marketplace add opskill/banner-loop
claude plugin install banner-loop@banner-loop
```

or inside a session: `/plugin marketplace add opskill/banner-loop` then `/plugin install banner-loop@banner-loop`.
Then ask in plain words ("render the cable trays loop in 4K", "make the CDN arcs calmer and re-render") or call
`/banner-loop:banner-loop`. From a plugin install, outputs go to `./out` of the project you are in
(`BANNER_LOOP_OUT`), not into the plugin cache.

For just the instructions, install from [skills.sh](https://skills.sh/opskill/banner-loop/banner-loop).
This command copies the skill only. Clone this repository separately and tell the agent its path for access to the scenes and tools.

```bash
npx skills add opskill/banner-loop --skill banner-loop -a claude-code --copy
```

Other ways to get the skill:
- **Clone and open** the repo in Claude Code if Git checks out symlinks. On Windows, if `.claude/skills/banner-loop` is a text file, use the plugin commands above.
- **Manual copy**: `cp -r skills/banner-loop ~/.claude/skills/` (the skill then expects a clone of this repo).
- **One session only**: `claude --plugin-dir /path/to/banner-loop`.

Update: `claude plugin marketplace update banner-loop`. Remove: `claude plugin uninstall banner-loop@banner-loop`.

## Writing a new scene

Copy a scene (`concept_cable_trays.py` is the cleanest reference) and use the helpers in `scenes/lib.py`:
`parse_args`, `reset_scene`, `setup_render`, `make_pbr`, `make_tiled_pbr`, `add_area_light`, `look_at`, and for the look `set_view` (AgX Punchy), `add_glare` (bloom), `set_denoise`. Keep Blender-version differences inside `lib.py`.
Rules: no text/logos, calm dark centre, integer periods over the loop, fixed seed.

Other formats: read the size with `lib.loop_size()` (set by `loop.sh --size`), set `scene.render.resolution_x/y` from it and
reframe the camera for that aspect. `loop.sh` checks frame 1 and stops if the scene rendered a different size. The AI
upscaler takes at most 1920×1080 input, so render portrait sizes with `--upscale none`:

```bash
tools/loop.sh --scene my_scene --key my_scene_shorts --size 1080x1920 --upscale none
```

## FAQ

**Is this a banner design tool like Canva?** No. It makes moving hero backgrounds, not static image banners.
The headline stays as HTML text over the video, so you can edit or translate it without rendering again,
and search engines and screen readers can read it.

**How do I add a looping video background to my website?** Download a 1920×540 MP4 from the
[release](https://github.com/opskill/banner-loop/releases/tag/v0.2.0) and copy the ChatGPT prompt on the
[preview page](https://opskill.github.io/banner-loop/). Use `<video muted autoplay loop playsinline poster="…">`,
add a pause button and show only the poster when `prefers-reduced-motion` is set.

**Do I need Blender?** Not for the published MP4s. You need it (plus Node.js, FFmpeg and Python) only to render new scenes.

**What sizes are the videos?** Five seconds, 150 frames at 30 fps, H.264 MP4 at 1920×540 and 3840×1080
(0.4–2.4 MB at 1920×540). Render other sizes, such as 1080×1920 for Shorts, with `--size`.

**Can I use them commercially?** Yes. The published MP4s are CC0: no credit required, a link back is appreciated.
Code is MIT, textures are CC0 and the videos you render are yours.

## Assets and licenses

- Code: MIT (see `LICENSE`).
- Textures: [Poly Haven](https://polyhaven.com/license) **CC0**, downloaded by `npm run assets` from
  `assets/manifest.json`; not stored in the repo. Everything else in the scenes is procedural.
- Published videos (the MP4s in [releases](https://github.com/opskill/banner-loop/releases)): [**CC0 1.0**](https://creativecommons.org/publicdomain/zero/1.0/).
  Use them anywhere, commercial included, with no credit required. A link to https://opskill.github.io/banner-loop/ is appreciated.
- Videos you render are yours. Blender's GPL covers the program, not its output.
- If you add assets: use CC0 or licenses that allow commercial use, record source/license/author in `manifest.json`,
  credit CC-BY works where the video is published, and never use paid-marketplace, "personal use only", NC/ND,
  or unclear-provenance assets, or real company logos.
