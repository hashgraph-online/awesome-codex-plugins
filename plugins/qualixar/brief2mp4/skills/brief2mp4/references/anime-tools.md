# Anime Mode Optional Tools: Windows, macOS, and Linux Guide

`brief2mp4` never bundles heavy third-party AI models or external apps. Start by running `python3 <this skill's folder>/scripts/anime_probe.py`: it inspects the user's computer, picks the right hardware lane, and prints only what fits.

**Agent rule for laymen:** before downloading or cloning any tool below, tell the user in plain language (1) what it adds to their video, (2) its approximate disk size, (3) whether it runs on their OS and graphics card, (4) its license, and (5) whether any step costs money—then wait for their confirmation. Give every Python ML repo its own isolated `venv` or `conda` environment so dependencies never collide.

## Hardware Lanes (macOS, Windows, Linux)

| Hardware Lane | What Runs Smoothly | What to Skip Locally |
|---|---|---|
| **CPU / No dedicated GPU** (Windows, Linux, Intel Mac) | Built-in `anime/sakuga.js`, Character Kit, 82 art forms, HyperFrames, `three-vrm`, Blender, optional planning skills, `GPT-SoVITS` (CPU), `Video2X` (Win/Linux AVX2 CPU) | Local GPU video generators (`AniSora`, `Wan2.2`, `See-through`) |
| **Apple Silicon Mac** (M1-M5, unified RAM) | Everything above + `ACE-Step 1.5`, `ComfyUI` (Metal/MPS), `ControlNet` in ComfyUI (>=16 GB RAM recommended), `GPT-SoVITS` (CPU) | NVIDIA CUDA-only repos (`AniSora`, `Wan2.2`, `See-through`, `RIFE` CUDA) and Windows/Linux-only `Video2X` / `style2paints` |
| **NVIDIA 6-8 GB VRAM** (Windows / Linux) | Everything CPU + `Video2X`, `RIFE`, `ControlNet` (low-VRAM), `See-through` (4-bit quantized), `ACE-Step 1.5` (compact), `Wan2.2` 5B inside ComfyUI | Official 14B CLI commands (`Wan2.2` 14B, `AniSora` V3.2) |
| **NVIDIA 12-16 GB VRAM** (Windows / Linux) | Everything above + `See-through` full precision, `ACE-Step 1.5` with planner, `AniSora` V3.1 12 GB build | Official 14B `Wan2.2` CLI without ComfyUI offloading |
| **NVIDIA 24 GB VRAM** (Windows / Linux) | Everything above + `Wan2.2` TI2V-5B official CLI | Official 80 GB `Wan2.2` 14B commands without offload |
| **NVIDIA 80 GB VRAM** (Linux / workstation) | Full catalog including `Wan2.2` 14B T2V / I2V / Animate / S2V | Windows-only `style2paints` on Linux |

ComfyUI can run larger models on smaller cards by offloading weights to system RAM, at lower speed—always time a 2-second test before committing to a full scene.

## Department Catalog (Verified 2026-12-25)

Every external tool hands frames, PNG sequences, WAV audio, or MP4 clips back into HyperFrames and `scripts/finish.sh` so the final video still passes `anime_check.py` and `check_delivery.sh`.

### 1. Built-In & Browser / 3D Tools (Zero GPU, macOS / Windows / Linux)

- **`three-vrm`** (`pixiv/three-vrm`, MIT — each `.vrm` file has its own license): cel-shaded 3D anime characters inside Three.js and HyperFrames.
  - Install (all OS, inside project folder): `npm install three @pixiv/three-vrm`
  - Starter: copy `templates/threejs/vrm-stage.html`. Always reset spring bones and call `vrm.update(1 / 24)` sequentially from frame 0 so hair and cloth stay repeatable.
- **Blender + optional `mcp-for-blender`** (`ahujasid/mcp-for-blender`, GPL-3.0 from v2.4.0): 3D sets, camera layouts, and Freestyle/toon passes. See `references/blender.md` and `references/blender-live.md`. Always set `DISABLE_TELEMETRY=true` when enabling the MCP server.
  - macOS: `brew install --cask blender` | Windows: `winget install -e --id BlenderFoundation.Blender` | Linux: download from `blender.org/download`
  - Live add-on setup (optional): `uvx mcp-for-blender setup`

### 2. Optional Planning Skills & 2D Code Kits (No GPU, macOS / Windows / Linux)

| Tool | Repo & License | What It Adds | Install Notes |
|---|---|---|---|
| **DirectorSKILL** | `wuwangzhang1216/DirectorSKILL` (MIT) | Shot lists, camera blocking, repair notes | Clone into `~/.claude/skills/cinematic-director` (folder name must be `cinematic-director`; skip overlays named after real directors) |
| **Shuohao Skills** | `eternityspring/shuohao-skills` (Apache-2.0) | 7 skills: character bible, reference sheets, screenplay, storyboard (Chinese-first) | Clone and run `./scripts/install.sh` (Git Bash on Windows, or copy `skills/*` to `$HOME\.claude\skills\`) |
| **AI Anime Series** | `10291124jcjc-dotcom/ai-anime-series` (scripts MIT; prompts/assets **CC BY-NC 4.0 non-commercial**) | One-line pitch to panel grid & timed prompts; offline preview free, `--submit` invokes a **paid** video API | Clone into `~/.claude/skills/ai-anime-series`; warn user about non-commercial license and never run `--submit` without explicit cost approval |
| **Claude Animation Base** | `JohnHeibel/ClaudeAnimationBase` (MIT) | Painted 24 fps 2D code animation kit (`onTwos`, film strip preview) | `git clone ... && npm install`; add `--soft-gl` without a GPU; replace starter mascot with original hero |
| **Sakuga VFX** | `finktheartist/sakuga-vfx` (MIT) | External JS impact/smear/debris library (optional alternative to built-in `anime/sakuga.js`) | `npx skills add finktheartist/sakuga-vfx`; pause its clock (`SakugaFX.paused = true`), seed RNG, step `advance(1/24)` |

### 3. Optional Voice & Anime Music Models (MIT, Cross-Platform)

- **GPT-SoVITS** (`bilibili/GPT-SoVITS`, MIT): multilingual voice synthesis and consented voice cloning (English, Japanese, Korean, Cantonese, Chinese) from a dry 3-10 s reference clip with exact transcript.
  - macOS (CPU): `git clone https://github.com/bilibili/GPT-SoVITS.git && cd GPT-SoVITS && conda create -n gptsovits python=3.10 -y && conda activate gptsovits && bash install.sh --device CPU --source HF`
  - Windows PowerShell: `git clone https://github.com/bilibili/GPT-SoVITS.git; cd GPT-SoVITS; pwsh -F install.ps1 -Device CU128 -Source HF` (use `-Device CPU` without NVIDIA)
  - Linux: `bash install.sh --device CU128 --source HF` (or `--device CPU`)
  - Batch API: `python api_v2.py -a 127.0.0.1 -p 9880 -c GPT_SoVITS/configs/tts_infer.yaml`. Feed rendered WAV lines to `scripts/lipsync.py` and `scripts/mix.py`.
- **ACE-Step 1.5** (`ACE-Music/ACE-Step-1.5`, MIT): generates 10 s to 10 min anime openings and BGM with explicit `bpm` and `audio_duration` so edits snap cleanly to the frame grid (for stings under 10 s, generate 10 s and trim in `finish.sh`).
  - macOS / Linux / Windows (Python 3.11 or 3.12 + `uv`):
    ```bash
    git clone https://github.com/ACE-Music/ACE-Step-1.5.git && cd ACE-Step-1.5
    uv sync && uv run acestep        # web UI on :7860, or: uv run acestep-api on :8001
    ```

### 4. Optional Local AI Image, Layer, and Video Models

- **ComfyUI** (`Comfy-Org/ComfyUI`, GPL-3.0): node canvas connecting ControlNet, Wan2.2, and upscalers. Works on Windows/Linux (NVIDIA >=4 GB) and macOS Apple Silicon (Metal/MPS).
  - Desktop installer (macOS & Windows): `https://www.comfy.org/download`
  - CLI (all OS): `git clone https://github.com/Comfy-Org/ComfyUI.git && cd ComfyUI && pip install -r requirements.txt && python main.py --disable-partner-nodes` (`--disable-partner-nodes` guarantees zero accidental paid cloud calls). Save workflow JSON beside each shot.
- **ControlNet** (`lllyasviel/ControlNet`, Apache-2.0; base SD1.5 model carries its own license): pose-locked (`control_v11p_sd15_openpose`), anime line-art (`control_v11p_sd15s2_lineart_anime`), and scribble keyframe generation. Easiest inside ComfyUI (8 GB VRAM low-memory mode, or Apple Silicon >=16 GB unified RAM).
- **See-through** (`shitagaki-lab/see-through`, Apache-2.0): splits one character drawing into a PSD of up to 23 layers (hair, eyes, limbs, clothes) for 2D rigging. Windows/Linux NVIDIA CUDA only (no macOS install documented).
  - 10+ GB VRAM: `python inference/scripts/inference_psd.py --srcp hero.png --save_to_psd --group_offload`
  - ~8 GB VRAM (4-bit): `pip install -r requirements-inference-bnb.txt && python inference/scripts/inference_psd_quantized.py --srcp hero.png --save_to_psd`
- **Wan2.2** (`Wan-Video/Wan2.2`, Apache-2.0): anime image-to-video (`TI2V-5B`), phone-video acting transfer (`Animate-14B`), and speech-to-video (`S2V-14B`). Windows/Linux NVIDIA CUDA only (no macOS install documented).
  - 8-16 GB VRAM: use the official ComfyUI Wan2.2 template with weight offloading.
  - >=24 GB VRAM (TI2V-5B CLI): download `Wan-AI/Wan2.2-TI2V-5B` and run `python generate.py --task ti2v-5B --size 1280*704 --ckpt_dir ./Wan2.2-TI2V-5B --offload_model True --convert_model_dtype --t5_cpu --image key.png --prompt "..."`.
- **AniSora** (`bilibili/Index-anisora`, Apache-2.0): animates an anime key still into ~5 s action clips (`81` frames at 16 fps). Windows/Linux NVIDIA CUDA only (no macOS install documented).
  - 12 GB VRAM: use the V3.1 12 GB build listed in the repo README.
  - Large CUDA card (V3.2, 14B): `cd Index-anisora/anisoraV3.2` in a Python 3.10 env; format each prompt line as `<description>. aesthetic score: 5.5. motion score: 3.0. There is no text in the video.@@path/to/still.png&&0` (prompt first, `&&0` start / `&&0.5` mid / `&&1` end, motion score 2-4).

### 5. Optional Line Upscaling, Selective Smoothing, and Colouring

- **Video2X** (`k4yt3x/video2x`, AGPL-3.0): anime line upscaling on Windows (installer) and Linux (release/AppImage) using any Vulkan GPU or AVX2 CPU. Not packaged for macOS (on macOS use ffmpeg `zscale`/lanczos or a ComfyUI Real-ESRGAN node).
  - Always extract unique drawings first (`anime_prep.py extract-drawings`), then run:
    `video2x -i drawings.mp4 -o drawings_4x.mp4 -p realesrgan -s 4 --realesrgan-model realesr-animevideov3`
- **RIFE / Practical-RIFE** (`hzwer/ECCV2022-RIFE` & `hzwer/Practical-RIFE`, MIT): frame interpolation for machines, pans, smoke, and water ONLY—never across cuts, faces, or impact frames. Needs Python <=3.11; NVIDIA CUDA advised; manual model download into `train_log/`.
  - `python3 inference_video.py --multi=5 --video=drawings_12fps.mp4` (Practical-RIFE) or `--exp=3` (ECCV2022-RIFE), then conform to target fps with `ffmpeg`.
- **style2paints** (`lllyasviel/style2paints`, Apache-2.0 code; desktop app and models all rights reserved): Windows-only click GUI (v4.5 final release) for interactive hint-dot line-art colouring. Cannot be driven by an agent CLI; user exports layered PNGs and hands them back into the project folder.

## License Quick Reference (Verified 2026-12-25)

Code licenses below are from each GitHub repository; downloaded model weights and `.vrm` avatars can carry separate terms—check the model card before commercial work. This is operational guidance, not legal advice.

| License | Tools | Practical Meaning |
|---|---|---|
| **MIT** | `brief2mp4`, `three-vrm`, `GPT-SoVITS`, `ACE-Step 1.5`, `RIFE`, `Practical-RIFE`, `DirectorSKILL`, `Claude Animation Base`, `Sakuga VFX` | Commercial use allowed; keep notice if redistributing code |
| **Apache-2.0** | `HyperFrames`, `Shuohao Skills`, `See-through`, `Wan2.2`, `AniSora`, `ControlNet` | Commercial use allowed; check base model / weight licenses |
| **GPL-3.0** | `Blender`, `ComfyUI`, `mcp-for-blender` (from v2.4.0) | Free to run and sell your rendered videos; GPL applies if redistributing their code |
| **AGPL-3.0** | `Video2X` | Free to run locally for your videos; AGPL applies if redistributing or hosting Video2X as a service |
| **Mixed / Non-Commercial** | `AI Anime Series` (CC BY-NC 4.0 prompts/assets), `style2paints` (all-rights-reserved app/models) | Do not use CC BY-NC assets in paid work without author permission; your own coloured drawings from `style2paints` remain yours |
