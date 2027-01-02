---
name: zerobloc-mcp
description: Help beginners with zero experience and AI coding agents build, design reachable levels for, generate offline seamless PBR textures, 2D animated pixel-art sprite sheets, WAV SFX and looping music for, inspect GLBs for, visually playtest in headless Chrome, and export itch.io ZIP bundles for ANY 3D or 2D browser game (Three.js, Babylon, Phaser, PixiJS, Godot HTML5, Unity WebGL, or 6 ZeroBloc starters) using ZeroBloc MCP by NEANT TV.
---

# ZeroBloc MCP — All-in-One Zero-Experience AI Game Studio Skill

Use this skill whenever a user says they want to make a 3D or 2D game with AI (even with zero coding experience), their AI-made game looks like untextured gray cubes, their level has unreachable platforms, their `.glb` animations won't play, they need free SFX/music/sprites/PBR textures, they want automated headless playtesting with screenshots, or they want to export their game to **itch.io** / Cloudflare Pages.

## Golden Workflows (20 Tools · 0 Dependencies · $0 Cost)

### A. Build a Brand-New 3D or 2D Game From Scratch
1. Call `zerobloc_list_universes` and `zerobloc_init_game` picking from 6 playable starters (all include Pause `Esc`, Restart `R`, Best Score, `[F2]` Studio Tweak Drawer, and responsive mobile touch controls):
   - **3D Starters**: `arena_action`, `cozy_sandbox`, `duel_combat`, `platformer_3d`, `topdown_roguelite`
   - **100% Offline 2D Starter**: `arcade_2d` (pre-populated with animated pixel-art sprites, WAV SFX, and a reachability-proven level!)
2. Never guess level coordinates by hand — call `zerobloc_design_level` (`platformer`, `arena`, `dungeon`, `topdown_rooms`, `racetrack` or custom ASCII map) to get a **mathematically reachability-proven** `level.json`.
3. Add crisp zero-cost assets completely offline or from CC0 Poly Haven:
   - Seamless tileable PBR PNG packs (`albedo + normal + roughness`): `zerobloc_generate_textures`
   - Seamless 2:1 equirectangular skyboxes (`cyber_dusk`, `alpine_day`, `obsidian_void`, `mars_sunset`, `nebula_space`, `overcast_studio`): `zerobloc_generate_skybox`
   - Valid Three.js WebGPU TSL (`three/tsl`) shader material modules (`hologram_scan`, `stylized_water`, `triplanar_terrain`, `dissolve_burn`, `forcefield_fresnel`, `neon_grid_floor`): `zerobloc_generate_tsl_shader`
   - Animated 4-frame 2D pixel-art sprite sheets + JSON atlases: `zerobloc_generate_sprites`
   - 12 offline `.wav` SFX presets + 6 seamless looping `.wav` music tracks: `zerobloc_generate_sfx` & `zerobloc_generate_music`
   - Real-world CC0 photogrammetry PBR, HDRIs & 3D models: `zerobloc_pbr_search` + `zerobloc_pbr_fetch`
4. Keep balance numbers with explicit physical units (`m`, `ms`, `f`, `hp`, `m/s`, `hz`) in `src/game/rules.neant` and compile via `zerobloc_compile_rules`.
5. Inspect any `.glb` before loading it in code with `zerobloc_inspect_glb` (exact metric size, `minY` floating pivot check, **exact `animationClips` names**).
6. Run `zerobloc_audit_game` (desktop + mobile) and `zerobloc_playtest_session` — view the **inline vision screenshots** and fix any errors using `autoFixHints` until `ok: true` and `framesChanged: true`.
7. Finish with `zerobloc_export_game` to produce a 404-proof drag-and-drop **`itch.io` / web `.zip`** bundle so the user can share a playable link with friends!

### B. Rescue or Upgrade Any Existing Browser Game (Three.js / Babylon / Phaser / Godot / Unity)
1. Call `zerobloc_inspect_project` + `zerobloc_audit_game` to catch console errors, 404s (with exact `autoFixHints`), unclamped `dt`, `setInterval` loops, missing resize handlers, and graybox cubes.
2. Replace graybox surfaces/audio using `zerobloc_generate_textures`, `zerobloc_pbr_fetch`, `zerobloc_generate_sprites`, `zerobloc_generate_sfx`, and `zerobloc_generate_music`.
3. Re-verify with `zerobloc_playtest_session` and package with `zerobloc_export_game`.
