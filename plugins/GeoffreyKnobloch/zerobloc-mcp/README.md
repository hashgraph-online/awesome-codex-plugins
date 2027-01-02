<p align="center">
  <img src="./assets/social-preview-1280x640.png" alt="ZeroBloc MCP by NEANT TV — Stop shipping graybox AI games" width="100%" />
</p>

<h1 align="center">ZeroBloc MCP — by <a href="https://neant.tv">NEANT TV</a></h1>

<p align="center">
  <strong>The all-in-one, zero-dependency AI game studio MCP &amp; CLI for beginners and pro vibe coders. Works with ANY browser game (Three.js, Babylon, Phaser, PixiJS, Godot HTML5, Unity WebGL) plus 6 playable 3D &amp; offline 2D starters with mobile touch controls, mathematical level reachability proofs, offline PBR/sprite PNG &amp; WAV SFX/music synthesizers, pure-JS GLB inspection, inline vision playtesting, and 1-click itch.io ZIP export.</strong>
</p>

<p align="center">
  <a href="https://www.npmjs.com/package/zerobloc-mcp"><img src="https://img.shields.io/npm/v/zerobloc-mcp?color=f59e0b&label=npm" alt="npm version" /></a>
  <a href="https://github.com/GeoffreyKnobloch/zerobloc-mcp/actions/workflows/ci.yml"><img src="https://github.com/GeoffreyKnobloch/zerobloc-mcp/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://glama.ai/mcp/servers/GeoffreyKnobloch/zerobloc-mcp"><img src="https://glama.ai/mcp/servers/GeoffreyKnobloch/zerobloc-mcp/badges/score.svg" alt="ZeroBloc MCP on Glama" /></a>
  <a href="https://www.tensorblock.co/mcp/servers/github-geoffreyknobloch-zerobloc-mcp-891ddb72"><img src="https://mcp-index.tensorblock.co/v1/servers/github-geoffreyknobloch-zerobloc-mcp-891ddb72/badge.svg" alt="Indexed on TensorBlock MCP Index" /></a>
  <br />
  <a href="https://www.npmjs.com/package/zerobloc-mcp">npm Package</a> ·
  <a href="https://geoffreyknobloch.github.io/zerobloc-mcp/">Interactive Sandbox</a> ·
  <a href="https://neant.tv/tools/zerobloc-mcp">Docs on neant.tv</a> ·
  <a href="https://registry.modelcontextprotocol.io/v0/servers?search=zerobloc-mcp">Official MCP Registry</a> ·
  <a href="https://github.com/GeoffreyKnobloch/zerobloc-mcp/releases/tag/v1.3.0">Release v1.3.0</a> ·
  <a href="./LICENSE">MIT License</a>
</p>

<p align="center">
  <a href="https://cursor.com/en/install-mcp?name=zerobloc&amp;config=eyJjb21tYW5kIjoibnB4IiwiYXJncyI6WyIteSIsInplcm9ibG9jLW1jcCJdfQ%3D%3D"><img src="https://img.shields.io/badge/Install_in-Cursor-FFD700?style=for-the-badge&amp;labelColor=070709" alt="Install ZeroBloc MCP in Cursor" /></a>
  <a href="https://insiders.vscode.dev/redirect/mcp/install?name=zerobloc&amp;config=%7B%22command%22%3A%22npx%22%2C%22args%22%3A%5B%22-y%22%2C%22zerobloc-mcp%22%5D%7D"><img src="https://img.shields.io/badge/Install_in-VS_Code-F59E0B?style=for-the-badge&amp;labelColor=070709" alt="Install ZeroBloc MCP in VS Code" /></a>
  <a href="https://github.com/GeoffreyKnobloch/zerobloc-mcp/releases/latest/download/zerobloc-mcp.mcpb"><img src="https://img.shields.io/badge/Claude_Desktop-.mcpb_1--Click-FFFFFF?style=for-the-badge&amp;labelColor=070709" alt="Download ZeroBloc MCP for Claude Desktop (.mcpb)" /></a>
  <br />
  <sub>Claude Code CLI: <code>claude mcp add zerobloc -- npx -y zerobloc-mcp</code></sub>
</p>

<p align="center">
  <a href="https://www.youtube.com/watch?v=cZIgFg4mwGE"><img src="./assets/zerobloc-demo.gif" alt="ZeroBloc MCP x Car Soccer on NEANT TV demo (watch full 1080p60 showcase on YouTube)" width="800" /></a>
  <br />
  <sub><a href="https://www.youtube.com/watch?v=cZIgFg4mwGE">Watch full 1080p60 showcase on YouTube</a> · <a href="https://neant-tv.itch.io/zerobloc-mcp">Play the 144 FPS ZeroBloc demo on itch.io</a> · <a href="https://neant.tv/game/soccer-pro">Play Car Soccer 3D on neant.tv (0 downloads)</a></sub>
</p>

---

> Built by **[NEANT TV](https://neant.tv)** while shipping our own browser WebGPU 3D games — open-sourced with **0 runtime dependencies** so anyone (even with **zero game-dev experience**) can build, hear, test, and share a real game with AI at **$0 cost**.

---

## Stuck Making a Game With AI? Here Is What ZeroBloc Fixes Instantly

| Common Beginner / AI Game-Dev Headache | How ZeroBloc MCP Solves It in One Tool Call |
| :--- | :--- |
| **"My AI game is just untextured gray cubes!"** | **6 Playable Starters** (5 sculpted 3D + 1 **100% offline animated 2D** starter with Pause/Restart/Best Score & mobile touch controls) + **`zerobloc_generate_textures`** (offline seamless tileable Albedo/Normal/Roughness PNGs) + **`zerobloc_pbr_fetch`** (free CC0 Poly Haven scans/HDRIs/3D models). |
| **"My 3D world has a blank black sky or visible skybox seams!"** | **`zerobloc_generate_skybox`** synthesizes mathematically seamless 2:1 equirectangular skyboxes (`cyber_dusk`, `alpine_day`, `obsidian_void`, `mars_sunset`, `nebula_space`, `overcast_studio`) completely offline using 3D spherical noise and ACES filmic tone mapping, returning a ready-to-paste `EquirectangularReflectionMapping` snippet. |
| **"My AI keeps writing broken GLSL `onBeforeCompile` hacks for Three.js WebGPU!"** | **`zerobloc_generate_tsl_shader`** emits valid, zero-hallucination Three.js WebGPU TSL (`three/tsl` + `three/webgpu`) ES module and TypeScript material factories (`hologram_scan`, `stylized_water`, `triplanar_terrain`, `dissolve_burn`, `forcefield_fresnel`, `neon_grid_floor`) with live uniform controls. |

<p align="center">
  <img src="./assets/v13-skyboxes-sheet.png" alt="ZeroBloc MCP v1.3.0: 6 offline zero-dependency procedural 2:1 equirectangular skyboxes (cyber_dusk, alpine_day, obsidian_void, mars_sunset, nebula_space, overcast_studio)" width="100%" />
  <br />
  <sub><strong>New in v1.3.0:</strong> 6 zero-dependency procedural 2:1 equirectangular skyboxes (3D spherical noise + ACES filmic tone mapping) &amp; 6 Three.js WebGPU TSL shader material factories.</sub>
</p>
| **"I want a 2D game, but I can't draw sprites!"** | **`zerobloc_generate_sprites`** synthesizes 10 shaded, outlined 4-frame animated pixel-art sprite sheets (`.png`) + Phaser/Canvas/Godot JSON atlases completely offline in `< 15 ms`. |
| **"AI put platforms too far apart or walled off the exit!"** | **`zerobloc_design_level`** generates or validates ASCII/procedural 2D & 3D maps (`platformer`, `arena`, `dungeon`, `topdown_rooms`, `racetrack`) and **mathematically proves via BFS & jump-arc physics** that every goal and coin is reachable. |
| **"My game is completely silent!"** | **`zerobloc_generate_sfx`** (12 crisp 44.1 kHz `.wav` SFX) + **`zerobloc_generate_music`** (6 seamless bar-aligned looping `.wav` BGM tracks) — 100% offline, royalty-free, zero external audio links. |
| **"My `.glb` model floats or its animations never play!"** | **`zerobloc_inspect_glb`** parses any `.glb` in `< 3 ms` (no Blender needed) returning exact metric bounds, `minY` floating-pivot alert, triangle counts, and **exact `animationClips` names** — plus optional headless Blender polish (`zerobloc_polish_glb`). |
| **"My AI can't see the screen or catch 404 bugs!"** | **`zerobloc_audit_game`** & **`zerobloc_playtest_session`** boot muted headless Chrome (desktop & mobile), drive real keyboard combos/mouse drags/wheel, catch 404s with exact **`autoFixHints`**, check `framesChanged`, and return **inline MCP vision screenshots**. |
| **"My game works on localhost — how do I send it to friends?"** | **`zerobloc_export_game`** verifies relative paths (preventing itch.io iframe 404s), strips dev junk, and creates a drag-and-drop **`exports/<name>-itch.zip`** ready for itch.io, Cloudflare Pages, or Netlify Drop. |

---

## Quick Start (30 Seconds — Node.js 22+)

```sh
# 1. Scaffold a 100% offline animated 2D game OR any of the 5 3D starters
npx -y zerobloc-mcp init my-game --template arcade_2d

# 2. Synthesize seamless PBR textures, 2:1 skyboxes, WebGPU TSL shaders, sprites, SFX & looping music offline
npx -y zerobloc-mcp textures stone_brick --project ./my-game
npx -y zerobloc-mcp skybox cyber_dusk --width 1024 --project ./my-game
npx -y zerobloc-mcp tsl neon_grid_floor --project ./my-game
npx -y zerobloc-mcp music arcade_hero --project ./my-game

# 3. Play locally (with mobile touch controls, Pause/Restart & live F2 Tweaks!)
npx -y zerobloc-mcp dev ./my-game

# 4. Export a drag-and-drop itch.io / web ZIP bundle to share with friends!
npx -y zerobloc-mcp export ./my-game
```

---

## Building for a Game Jam (itch.io & `#asmongamejam`)

Entering a browser game jam (including **Asmongold's AI Game Jam / `#asmongamejam`** or any itch.io jam) where your game code must be **started fresh from scratch**? Skip the starter templates and point ZeroBloc MCP directly at your brand-new project folder as a generic utility toolbelt:

1. **No graybox cubes**: Call `zerobloc_generate_textures` (seamless Albedo/Normal/Roughness PNGs), `zerobloc_generate_sprites` (4-frame animated 2D sheets), `zerobloc_pbr_fetch` (free CC0 Poly Haven scans), or `zerobloc_inspect_glb` (instant pivot & animation-clip audit).
2. **Instant audio**: Call `zerobloc_generate_sfx` and `zerobloc_generate_music` for royalty-free 44.1 kHz `.wav` SFX and seamless bar-aligned looping BGM offline.
3. **Zero impossible jumps**: Run `zerobloc_design_level` to prove via BFS + jump-arc physics that every goal and pickup is reachable.
4. **AI vision QA before recording your trailer**: Run `zerobloc_audit_game` and `zerobloc_playtest_session` so your AI agent actually *sees* rendered frames, FPS, console errors, and 404 asset hints across desktop & mobile.
5. **1-click jam-compliant itch.io ZIP**: Run `zerobloc_export_game` to produce a Stored/Deflate ZIP with `index.html` at root, nested archives stripped, 404s checked, `<= 512 MiB` compressed / `<= 2 GiB` unpacked size verification, and a copy-paste AI tool disclosure snippet.

---

## Connect to Your AI Coding Agent (MCP)

Works natively with **Claude Code**, **Cursor**, **Antigravity**, **OpenAI Codex**, **Claude Desktop** (`.mcpb` 1-click bundle attached to every release!), and **Windsurf**.

### Google Antigravity Plugin (1-Click CLI Install)

```sh
agy plugin install https://github.com/GeoffreyKnobloch/zerobloc-mcp
```

### Claude Code (1-Line CLI)

```sh
claude mcp add zerobloc -- npx -y zerobloc-mcp serve --workspace "$PWD"
```

### Cursor / Antigravity / Claude Desktop / Windsurf (`mcp.json`)

```json
{
  "mcpServers": {
    "zerobloc": {
      "command": "npx",
      "args": ["-y", "zerobloc-mcp", "serve"]
    }
  }
}
```

### Add the Agent Skill (`skills.sh`)

```sh
npx skills add GeoffreyKnobloch/zerobloc-mcp
```

---

## Full MCP Surface (20 Tools · 5 Prompts · 3 Resources)

| Tool | Purpose |
| :--- | :--- |
| `zerobloc_list_universes` | Lists 6 calibrated Art Universes & free CC0 Poly Haven PBR packs. |
| `zerobloc_init_game` | Scaffolds 5 3D starters (`arena_action`, `cozy_sandbox`, `duel_combat`, `platformer_3d`, `topdown_roguelite`) + 100% offline `arcade_2d`. |
| `zerobloc_inspect_project` | Diagnoses ANY existing game repo (engine, assets, unclamped `dt`, missing resize, graybox slop). |
| `zerobloc_design_level` | Generates/verifies ASCII & procedural 2D/3D levels with mathematical BFS + jump-arc reachability proof. |
| `zerobloc_generate_textures` | Synthesizes seamless tileable `albedo + normal + roughness` PNG PBR packs offline (10 presets). |
| `zerobloc_generate_sprites` | Synthesizes shaded 4-frame animated 2D pixel-art sprite sheets + JSON atlases offline (10 presets). |
| `zerobloc_generate_sfx` | Synthesizes 12 royalty-free 44.1 kHz `.wav` SFX offline into `assets/sfx/`. |
| `zerobloc_generate_music` | Synthesizes 6 click-free, bar-aligned seamless looping `.wav` BGM tracks offline into `assets/music/`. |
| `zerobloc_pbr_search` | Searches free CC0 Poly Haven textures, HDRIs, and 3D models. |
| `zerobloc_pbr_fetch` | Downloads CC0 Poly Haven PBR maps, HDRIs, or 3D glTF bundles into `assets/`. |
| `zerobloc_inspect_glb` | Pure-JS binary `.glb` audit in `< 3 ms`: bounds, pivot `minY`, tris, **animation clip names**, roughness. |
| `zerobloc_validate_spec` | Rejects placeholder/graybox plans and enforces fixed-step + real asset specs. |
| `zerobloc_compile_rules` | Unit-checks (`m`, `ms`, `f`, `hp`, `m/s`, `hz`) and compiles `rules.neant` to JS/TS. |
| `zerobloc_audit_game` | Muted headless Chrome audit (desktop/mobile) + 404 tracking + **`autoFixHints`** + **inline vision screenshot**. |
| `zerobloc_playtest_session` | Scripted playtest (`hold`, `tap`, `combo`, `mouseMove`, `mouseClick`, `mouseDrag`, `wheel`, `eval`, `screenshot`) + **inline vision keyframes**. |
| `zerobloc_export_game` | 404-proof relative path check + pure-JS drag-and-drop **`itch.io` / Cloudflare Pages / Netlify ZIP** builder. |
| `zerobloc_forge_3d` | Smart 3D generator routing + anti-slop prompts offline, or BYOK `FAL_KEY` generation. |
| `zerobloc_polish_glb` | Headless Blender 4.x/5.x studio polisher (`Y=0` pivot, metric scale, `LOD0+LOD1`, preview PNG). |
| `zerobloc_generate_skybox` | Synthesizes mathematically seamless 2:1 equirectangular skybox PNGs offline (6 presets, 3D spherical noise, ACES filmic tone mapping). |
| `zerobloc_generate_tsl_shader` | Generates valid Three.js WebGPU TSL (`three/tsl` + `three/webgpu`) `.mjs`/`.ts` material factories offline (6 studio shader presets). |

**Built-in MCP Prompts:** `build_my_first_3d_game` · `build_2d_game_zero_experience` · `upgrade_graybox_game` · `playtest_and_fix_loop` · `export_and_share_my_game`

**Built-in MCP Resources:** `zerobloc://cheatsheet/neant-grammar` · `zerobloc://cheatsheet/game-feel-recipes` · `zerobloc://cheatsheet/2d-and-level-design`

---

## More Free Zero-Dep Tools by Neant TV

| Project | What It Does |
| :--- | :--- |
| **[ZeroBloc MCP](https://github.com/GeoffreyKnobloch/zerobloc-mcp)** | Zero-dependency AI game studio MCP & CLI: 6 playable 3D/2D starters, level reachability prover, offline PBR/sprite/SFX/music synths, GLB audit & itch.io ZIP export. |
| **[DropBridge MCP](https://github.com/GeoffreyKnobloch/dropbridge-mcp)** | Zero-dependency, sandbox-jailed MCP server for reliable AI browser file uploads, file-chooser interception & HTML5 drag-and-drop over official CDP. |
| **[ConfigSkiff MCP](https://github.com/GeoffreyKnobloch/configskiff-mcp)** | Offline CLI & read-only MCP server that converts Antigravity `mcp_config.json` entries into selective Codex TOML blocks with zero dependencies. |
| **[Neant Boost](https://github.com/GeoffreyKnobloch/neant-boost)** | Free, zero-telemetry MIT Windows 10/11 PC & Developer Optimizer (213 KB): 0-100 score, 1-click Express Boost, EDID Hz unlocker, Standby RAM purge & instant rollback. |
| **[Neant TV MCP](https://github.com/GeoffreyKnobloch/neant-tv-mcp-skill)** | Official Streamable HTTP MCP server & skill for Watch Together rooms (up to 5,000 viewers), hidden-gem live discovery, 8-language Secret Santa & Smart TV casting. |
| **[Play Car Soccer on neant.tv](https://neant.tv/game/soccer-pro)** | Jump straight into zero-download browser 3D Car Soccer and the Game Vault directly on [neant.tv](https://neant.tv). |
---

Built by **[NEANT TV](https://neant.tv/?utm_source=zerobloc&utm_medium=readme&utm_campaign=developer_tools)** — play our live zero-install WebGPU games & Watch Together hub at **[neant.tv](https://neant.tv)** · More open-source MCP tools: [DropBridge MCP](https://github.com/GeoffreyKnobloch/dropbridge-mcp) · [ConfigSkiff MCP](https://github.com/GeoffreyKnobloch/configskiff-mcp).
