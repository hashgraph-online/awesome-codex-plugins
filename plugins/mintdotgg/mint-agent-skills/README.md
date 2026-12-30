# Mint 3D MCP Server & Agent Skills

**Mint MCP** is a hosted **3D MCP server** (`https://mcp.mint.gg/mcp` and 3D-only `https://mcp.mint.gg/mcp/3d`) over Streamable HTTP with OAuth — no API keys, client secrets, or local GPU required. Connect Claude Desktop, Claude Code, Cursor, Codex CLI, Antigravity, VS Code, Windsurf, or Hermes to generate and revise textured **GLB 3D models**, inspect them in an interactive viewer, and download files for **Blender MCP**, **Unity**, **Unreal Engine**, **Godot**, and **Three.js**.

- **Free with no account:** Browse and download **9,251 free CC0 3D models** (`8,529` Mint originals + `722` external CC0 GLB imports; GLB on every model page, direct FBX, OBJ+MTL, STL & USDZ on eligible Mint originals) plus **6,647 verified live transparent PNG cutouts**, and run local browser 3D tools with zero uploads.
- **Free MCP tools (0 Credits):** Connect `https://mcp.mint.gg/mcp` for `search_free_3d_models`, `show_free_3d_model`, and `make_simple_3d_model` at **0 Credits**, or use the separate no-account **Free 3D Library MCP** (`https://mcp.mint.gg/mcp/library`), no-account **3D Print Maker MCP** (`https://mcp.mint.gg/mcp/print` — `make_3d_print`, `list_3d_prints`), and no-key **Search JSON API** (`https://mint.gg/free-3d-models/search.json`).
- **Paid Credits for custom AI generation:** Text-to-3D, image-to-3D, revisions, PBR materials, asset packs, animation, images, audio, and video require an active Mint account and sufficient **Mint Credits** (non-expiring Credit Packs start at `$5` at [mint.gg/packs](https://mint.gg/packs); [plans & pricing](https://docs.mint.gg/guides/pricing-credits-and-packs)). Read-only MCP calls (`who_am_i`, `get_credits_balance`, `list_my_assets`, `open_model`) use **0 Credits**.

## 2026 3D MCP Capability Matrix

| Capability | Access & Cost | Endpoint / Tool Surface | Formats & Notes |
| --- | --- | --- | --- |
| **CC0 3D Model Library & Simple 3D Maker** (`9,251` models: `8,529` Mint originals + `722` external CC0 GLB imports) | **Free** · Zero Credits · Commercial CC0 1.0 | `https://mcp.mint.gg/mcp` (`search_free_3d_models`, `show_free_3d_model`, `make_simple_3d_model`), no-account `https://mcp.mint.gg/mcp/library` (700+ human-made/scanned), [Search JSON API](https://mint.gg/free-3d-models/search.json?q=pine+tree) ([OpenAPI](https://mint.gg/free-3d-models/openapi.json)), Web ([mint.gg/free-3d-models](https://mint.gg/free-3d-models)) & [Mint Blender add-on](https://docs.mint.gg/integrations/blender-addon) | GLB on every model page; direct FBX, OBJ+MTL, STL & USDZ on eligible Mint originals |
| **3D Print Maker MCP** (200+ parametric printable parts; plain geometry, not AI) | **Free** · No account · Zero Credits | `https://mcp.mint.gg/mcp/print` (`make_3d_print`, `list_3d_prints`) & [Setup](https://mcp.mint.gg/#3d-print) | STL in millimeters (plus colored 3MF under 60k tris) and interactive 3D preview |
| **Verified Live Transparent PNG Cutouts** (`6,647` assets) | **Free** · No account · Commercial CC0 1.0 | Mint CC0 catalog | Ready-to-composite transparent PNG cutouts paired with 3D assets |
| **Local Browser 3D Tools** (zero upload, client-side) | **Free** · No sign-up | [3D Viewer](https://mint.gg/3d-viewer) · [STL Viewer](https://mint.gg/stl-viewer) · [glTF Validator](https://mint.gg/gltf-validator) · [GLB to FBX](https://mint.gg/glb-to-fbx) · [GLB to STL](https://mint.gg/glb-to-stl) · [GLB to OBJ](https://mint.gg/glb-to-obj) · [STL Editor](https://mint.gg/stl-editor) | Also: [Polygon Reducer](https://mint.gg/polygon-reducer), [FBX Viewer](https://mint.gg/fbx-viewer), [3MF Viewer](https://mint.gg/3mf-viewer), [STL Repair](https://mint.gg/stl-repair), [glTF to FBX](https://mint.gg/gltf-to-fbx), [OBJ to GLB](https://mint.gg/obj-to-glb), [Gridfinity](https://mint.gg/gridfinity-generator), [Lithophane](https://mint.gg/lithophane-maker) |
| **Custom AI Text-to-3D & Revisions (Modeler)** | **Paid Credits** · Mint OAuth required | `https://mcp.mint.gg/mcp/3d` or `/mcp` (`start_modeler_generation`, `revise_modeler_model`, `open_model`) | Textured static **GLB**; Low reserves 2,000 Credits, Medium 8,000, High 25,000, Max 100,000, Ultra 625,000 (charged actual usage up to cap) |
| **Full AI Asset Pipeline** (image-to-3D, PBR materials, packs, rigging/animation, images, audio, video) | **Paid Credits** · Mint OAuth required | `https://mcp.mint.gg/mcp` | GLB, PBR maps, rigged/animated outputs (Modeler itself does not rig or animate) |
| **REST Format Conversion API** | Mint account / API access | [3D Model API](https://mint.gg/3d-model-api) (`POST /v1/models/{modelId}:convert`) | Converts finished assets to `glb`, `fbx`, `obj`, `stl`, `usdz` |
| **Local Blender Scene Control** (optional pairing) | **Free** · Local Blender + Python | Community `uvx mcp-for-blender` (unaffiliated with Blender Foundation) or Blender Lab's server | Live mesh edits, modifiers, lighting, materials, and exports on local `.blend` scenes |

## Try a free 3D model first (0 Credits)

Every endpoint below works without spending Credits:

- **Full Mint MCP (`https://mcp.mint.gg/mcp`):** `search_free_3d_models`, `show_free_3d_model`, and `make_simple_3d_model` run at **0 Credits** (even before signing in, and alongside paid Modeler generation once signed in). Try asking:
  - *"Use Mint to find a free treasure chest and show me the preview and GLB download."*
  - *"Build a small Three.js scene with free models from Mint: a cabin, pine trees and a campfire."*
  - *"Use Mint to make a keychain with the name Emma and give me the GLB and STL."*
- **No-account Free 3D Library MCP (`https://mcp.mint.gg/mcp/library`):** Searches and previews 700+ human-made and scanned CC0 GLBs with no Mint account and no OAuth — [Add Free 3D Models to Claude](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=Mint+Free+3D+Models&connectorUrl=https%3A%2F%2Fmcp.mint.gg%2Fmcp%2Flibrary) · [Add to Cursor](https://cursor.com/link/mcp/install?name=mint-library&config=eyJ1cmwiOiJodHRwczovL21jcC5taW50LmdnL21jcC9saWJyYXJ5In0%3D) · [Setup guide](https://mcp.mint.gg/#free-library):

```sh
claude mcp add --transport http mint-library https://mcp.mint.gg/mcp/library
codex mcp add mint-library --url https://mcp.mint.gg/mcp/library
```

- **No-account 3D Print Maker MCP (`https://mcp.mint.gg/mcp/print`):** Builds 200+ kinds of parametric 3D-printable parts (`make_3d_print`, `list_3d_prints`) from plain words as STL and 3MF with interactive 3D preview and no Mint account or OAuth — [Add 3D Print Maker to Claude](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=Mint+3D+Print+Maker&connectorUrl=https%3A%2F%2Fmcp.mint.gg%2Fmcp%2Fprint) · [Add to Cursor](https://cursor.com/link/mcp/install?name=mint-print&config=eyJ1cmwiOiJodHRwczovL21jcC5taW50LmdnL21jcC9wcmludCJ9) · [Setup guide](https://mcp.mint.gg/#3d-print):

```sh
claude mcp add --transport http mint-print https://mcp.mint.gg/mcp/print
codex mcp add mint-print --url https://mcp.mint.gg/mcp/print
```

- **No-API-key Search JSON API:** `curl -fsS 'https://mint.gg/free-3d-models/search.json?q=pine+tree&limit=3'` ([OpenAPI 3.1](https://mint.gg/free-3d-models/openapi.json) · [Full catalog JSON](https://mint.gg/free-3d-models/catalog.json)).

## Copy-Paste Streamable HTTP Configs

Use **`https://mcp.mint.gg/mcp`** for the full catalog (3D models, PBR materials, asset packs, animation, images, audio, and video), or swap in **`https://mcp.mint.gg/mcp/3d`** for the focused 3D-only Modeler toolset. Both endpoints use Streamable HTTP and browser OAuth with Dynamic Client Registration.

### Claude Desktop (and claude.ai)

1. [Add Mint to Claude](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=Mint&connectorUrl=https%3A%2F%2Fmcp.mint.gg%2Fmcp) (confirm `https://mcp.mint.gg/mcp`, or enter `https://mcp.mint.gg/mcp/3d` for 3D-only). Choose **Continue → Register automatically → Connect** and sign in to Mint.
2. Try a **0-Credit** request first — [Open a free 3D treasure chest chat](https://claude.ai/new?q=Use%20Mint%20to%20find%20a%20free%20CC0%20treasure%20chest%20and%20show%20me%20the%203D%20preview%20and%20GLB%20download%20link.) or send:

> Use Mint to find a free CC0 treasure chest and show me the 3D preview and GLB download link.

For a custom paid AI build (uses Mint Credits), ask Claude to check your Credits and confirm the budget first:

> Use Mint to check my Credits. I want a low-poly red desk lamp as a GLB. Tell me the cost and wait for my approval before generating.

[Claude setup guide](https://docs.mint.gg/integrations/claude) · [Install in a coding project](#install-in-your-project)

### Claude Code

```sh
# Full catalog (replace /mcp with /mcp/3d for 3D-only Modeler tools)
claude mcp add --transport http --scope local mint https://mcp.mint.gg/mcp
```

Or commit `.mcp.json` at your project root:

```json
{
  "mcpServers": {
    "mint": {
      "type": "http",
      "url": "https://mcp.mint.gg/mcp"
    }
  }
}
```

### Cursor

One-click install: [Add Mint to Cursor](https://cursor.com/link/mcp/install?name=mint&config=eyJ1cmwiOiJodHRwczovL21jcC5taW50LmdnL21jcCJ9). Or add `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "mint": {
      "url": "https://mcp.mint.gg/mcp"
    }
  }
}
```

*(Use `"url": "https://mcp.mint.gg/mcp/3d"` for the 3D-only Modeler endpoint.)*

### Codex CLI

```sh
# Full catalog (or use https://mcp.mint.gg/mcp/3d for 3D-only)
codex mcp add mint --url https://mcp.mint.gg/mcp
```

For portable Agent Plugins JSON (`mcp.json`):

```json
{
  "$schema": "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json",
  "mcpServers": {
    "mint": {
      "type": "streamable-http",
      "url": "https://mcp.mint.gg/mcp/3d"
    }
  }
}
```

### Antigravity (`agy`)

```sh
# Full catalog (or use https://mcp.mint.gg/mcp/3d for 3D-only)
agy mcp add --type http mint https://mcp.mint.gg/mcp
```

Run `/mcp` → select `mint` → **Authenticate**, then paste the browser auth code. *(For Gemini CLI with Code Assist Standard/Enterprise or paid API keys: `gemini mcp add --transport http mint https://mcp.mint.gg/mcp`.)*

### VS Code & GitHub Copilot

One-click install: [Add Mint to VS Code](https://vscode.dev/redirect?url=vscode%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522mint%2522%252C%2522type%2522%253A%2522http%2522%252C%2522url%2522%253A%2522https%253A%252F%252Fmcp.mint.gg%252Fmcp%2522%257D). Or add `.vscode/mcp.json`:

```json
{
  "servers": {
    "mint": {
      "type": "http",
      "url": "https://mcp.mint.gg/mcp"
    }
  }
}
```

Copilot CLI:

```sh
copilot mcp add --transport http mint https://mcp.mint.gg/mcp
```

### Windsurf

Add to `~/.codeium/windsurf/mcp_config.json` (swap `/mcp` for `/mcp/3d` for 3D-only; restart or click **Refresh** in the MCP panel):

```json
{
  "mcpServers": {
    "mint": {
      "serverUrl": "https://mcp.mint.gg/mcp"
    }
  }
}
```

*(Devin CLI / Desktop users can also run `devin mcp add mint https://mcp.mint.gg/mcp && devin mcp login mint`.)*

## Blender MCP, Unity, Unreal Engine & Godot Workflow

Mint MCP generates and retrieves **textured GLB 3D models** with zero local DCC setup, then hands off cleanly to Blender and every major game engine.

### Pair Mint MCP with Blender MCP (`uvx mcp-for-blender`)

> **Project note:** “Blender MCP” refers to more than one project. Blender Lab publishes its own official server and add-on for Blender’s Python API; the separate community project `ahujasid/mcp-for-blender` (invoked via `uvx mcp-for-blender`) is unaffiliated with the Blender Foundation.

Run Mint MCP and a local Blender MCP server side by side so your agent creates textured meshes on Mint (paid Credits) or fetches free CC0 GLBs, then imports and edits geometry, UVs, rigs, or lighting inside Blender:

```json
{
  "mcpServers": {
    "mint": {
      "type": "http",
      "url": "https://mcp.mint.gg/mcp/3d"
    },
    "blender": {
      "command": "uvx",
      "args": ["mcp-for-blender"]
    }
  }
}
```

1. **Source the mesh:** Generate a custom textured GLB via Mint MCP (agreeing on a Credit cap first), or grab a free CC0 asset from [Free CC0 3D Models for Blender](https://mint.gg/free-3d-models/for/blender) or the [Mint Blender add-on](https://docs.mint.gg/integrations/blender-addon) (Blender 4.2+, no account required for CC0).
2. **Finish in Blender:** Import via `File → Import → glTF 2.0`, inspect polygon count/scale, decimate or rig, and re-export GLB/FBX/OBJ. Full comparison & setup: [Blender MCP vs Hosted 3D MCP Server](https://mint.gg/blender-mcp).

### Engine Import Pipelines

| Engine | Recommended Format | Fast Import Workflow | Free CC0 Starter Library |
| --- | --- | --- | --- |
| **Unity** | FBX or GLB (with glTFast) | Download eligible Mint originals as direct FBX/OBJ+MTL, or convert any GLB locally with [GLB to FBX](https://mint.gg/glb-to-fbx) and drop into `Assets/Models/`. Validate topology first with [Polygon Reducer](https://mint.gg/polygon-reducer). | [Free 3D Models for Unity (CC0)](https://mint.gg/free-3d-models/for/unity) |
| **Unreal Engine** | FBX or GLB (Interchange) | Import direct FBX from eligible Mint originals, convert local GLBs via [GLB to FBX](https://mint.gg/glb-to-fbx), or run `POST /v1/models/{modelId}:convert` via the [3D Model API](https://mint.gg/3d-model-api). | [Free Unreal Engine 3D Models (CC0)](https://mint.gg/free-unreal-engine-3d-models) |
| **Godot** | GLB (native glTF 2.0) | Drop `.glb` straight into `res://assets/` for zero-conversion PBR material import. Check schema hygiene locally with [glTF Validator](https://mint.gg/gltf-validator) before bundling. | [Free Godot 3D Models (CC0)](https://mint.gg/free-godot-3d-models) |
| **Three.js / Web** | GLB (plus SparkJS RAD for worlds) | Load `.glb` directly with `GLTFLoader`; for worlds, load the manifest’s remote `runtimeUrl` with SparkJS. | [Free Three.js 3D Models (CC0)](https://mint.gg/free-3d-models/for/three-js) |

**Key MCP & API hubs:** [3D MCP Server Overview](https://mint.gg/3d-mcp-server) · [Mint MCP Setup Docs](https://docs.mint.gg/integrations/mcp) · [3D Model API](https://mint.gg/3d-model-api)

## What the plugin includes

The Mint MCP server lets AI agents organize work in Projects, read account and asset state, start Modeler/model/asset-pack/material/Image/audio generation, edit generated Images, upload reference images, run preview approval flows, trigger post-processing, fetch downloadable artifacts, and retrieve remote RAD runtime manifests for the worlds an account already has.

This package bundles:

- MCP server metadata and client config for `https://mcp.mint.gg/mcp` (full catalog via `.mcp.json` and `server.json`) and `https://mcp.mint.gg/mcp/3d` (focused 3D endpoint via `mcp.json`)
- Three shared agent skills:
  - `mint-3d` for the focused `/mcp/3d` workflow (text-to-3D generation, revision, 3D viewer, GLB download, and scope limits)
  - `mint-generate` for creation, reference images, revision, approval, derivative actions, artifact download, and chat handoff
  - `mint-read` for account, credits, assets, statuses, artifact listings, and Mint links
- Portable Agent Plugins manifest for ChatGPT and Codex, Mint icons, and five positive / three negative review scenarios
- Compatibility metadata for Codex, Cursor, and Claude Code in the source package

Current Web interface: Modeler chat, Account, subscriptions, and Library. Non-Modeler `chatUrl` links open an owner-scoped results/status page without a Spatial transcript or composer; keep existing chat IDs as machine lifecycle targets (Modeler conversation IDs are separate).

## ChatGPT and Codex

The portable plugin uses `plugin.json` for identity and listing metadata, `mcp.json` for `https://mcp.mint.gg/mcp/3d`, `skills/` for workflows, and `assets/` for icons. Sign in to Mint when the host prompts for OAuth. Modeler requires an active Mint account and sufficient Credits; other generation tools can have additional plan requirements.

For local installation, add the package folder to a repo or personal marketplace, restart the desktop app, choose that marketplace in the Plugins Directory, and install Mint. See OpenAI’s [plugin packaging guide](https://developers.openai.com/plugins/build/plugins) for the supported layout.

- **Mint Home & Explore sidebar (`open_mint`):** Browse owned Projects, asset packs, models, worlds, materials, images, video, and audio, or open **Explore** for the same featured public catalog as mint.gg. Browsing and previewing do not start generation or spend Credits; **Add to chat** and **Use project** remain explicit actions.
- **Interactive 3D & splat viewers (`open_model`, `open_world`):** Orbit/zoom GLB models and inspect streamed Gaussian splats (WASD/arrows, drag look, Space/Shift vertical, Escape to release). Also registers as Codex’s local handler for self-contained `.glb`, `.ply` (splats only), `.spz`, `.splat`, `.ksplat`, `.sog`, and `.rad` files up to 100 MB without uploading to Mint. Sidecar SOG/RAD and polygon-mesh PLY files are not supported.
- **Public submission packaging:** Complete listing details, run the packaged review scenarios on a dedicated reviewer account, host a demo video, and upload the portable ZIP (root manifest, `mcp.json`, `mint-3d` skill, icons; this README is omitted) via the [OpenAI Plugins dashboard](https://platform.openai.com/plugins) following the [submission guide](https://developers.openai.com/plugins/deploy/submission).

## Install in your project

From your project root, run the versioned installer from GitHub Releases (defaults to Codex, Claude Code, and Cursor together; Node.js >= 20, or add `--skip-threejs` to skip Mint Three.js Skills):

```sh
npx https://github.com/mintdotgg/mint-agent-skills/releases/download/v0.2.0/mintgg-setup-0.2.0.tgz
npx https://github.com/mintdotgg/mint-agent-skills/releases/download/v0.2.0/mintgg-setup-0.2.0.tgz --agent codex
npx https://github.com/mintdotgg/mint-agent-skills/releases/download/v0.2.0/mintgg-setup-0.2.0.tgz --agent claude-code
npx https://github.com/mintdotgg/mint-agent-skills/releases/download/v0.2.0/mintgg-setup-0.2.0.tgz --agent cursor
```

Verify the tarball SHA-256 before running:

```sh
curl -fsSLO https://github.com/mintdotgg/mint-agent-skills/releases/download/v0.2.0/mintgg-setup-0.2.0.tgz
echo "fb619ad2d241a341617c4ccdcb7c5c012ce6b014d229128733c2156b89609506  mintgg-setup-0.2.0.tgz" | shasum -a 256 -c
npx --package="$PWD/mintgg-setup-0.2.0.tgz" -- mint-setup
```

Setup installs `mint-generate`, `mint-read`, Mint Three.js Skills (via pinned Skills CLI), and the production `mint` MCP server, stopping cleanly if a conflicting entry exists. To install only the skills:

```sh
npx skills add mintdotgg/mint-agent-skills
```

To test locally before publishing, run `pnpm pack` in this directory and execute `npx --package=/absolute/path/to/mintgg-setup-0.2.0.tgz -- mint-setup` from a test project.

## Skills

- **`mint-3d`** (`/mcp/3d`): generate or revise a textured GLB model from text with an agreed Credit cap, open owned models in the interactive 3D viewer, list models, check Credits, download GLB artifacts, and state `/mcp/3d` scope limits.
- **`mint-generate`** (`/mcp`): start model, asset-pack, material, Image, or audio generation; edit owned finished Images as immutable derivatives; upload local image bytes to Mint CDN; revise/approve previews; regenerate failed final asset-pack items; optimize or animate succeeded models; fetch durable artifact/animation download URLs; continue in a Mint chat.
- **`mint-read`** (`/mcp`): inspect identity, Credits, active/recent Projects, owned assets across types, statuses, preview images, handoff links, and artifact/animation descriptors without direct download URLs.

## Agent Workflow

1. Call `who_am_i` once before the first billable multi-asset workflow; proceed only when `preflight.readyForAssetPipeline` is true.
2. For chat-based generation, select a Project with `list_projects` (or create one) and pass `project_id` whenever `chat_id` is absent. Modeler uses an account-owned Modeler session instead.
3. Prefer discrete models or asset packs for scene composition.
4. Keep start/revision tools on default `auto` mode unless the user asks to review/approve previews first.
5. Follow `nextSteps`: use `wait_for_status` → `get_asset_artifact_manifest` for one asset, or `wait_for_many` → `get_asset_artifact_manifests` for 2–25 handles (preserving per-asset failures).
6. For wait tools, omit `timeout_ms` (`30000` default) or pass `<= 60000`; repeat short waits instead of inventing longer timeouts.
7. Approve or revise previews when review mode is used. After final model generation, call `open_model` with its model ID (keep the Mint chat link as fallback when MCP Apps are unavailable).
8. Regenerate only failed final items after partial asset-pack completion.
9. Run derivative actions (optimize, animate) only on succeeded assets.
10. Poll animations with `get_model_animation` or `wait_for_model_animation`.
11. Fetch manifests for code-project imports (`get_asset_artifact_manifest`, `get_asset_artifact_manifests`, or `get_model_animation_artifact_manifest`). Preserve `artifactId`, semantic `role`, Image dimensions/aspect ratio, and audio duration.
12. For one selected file, list artifacts first (`list_asset_artifacts` + `get_asset_artifact`, or `list_model_animation_artifacts` + `get_model_animation_artifact`).
13. Fetch runtime URLs only via explicit manifest/artifact tools (`mintUrl` handoff, `downloadUrl` files, world `runtimeUrl` + invisible collider GLB for SparkJS).

Use only controls exposed by the live Mint MCP schema; never probe another Mint environment as an auth workaround.

### Modeler

Use `start_modeler_generation` for static GLBs with the chosen `quality_tier`, explicit `max_credits`, and unique `request_id` (reuse the same ID + input after a lost response):

- **Reservations (charged actual usage up to cap):** Low `2,000` (default) · Medium `8,000` · High `25,000` · Max `100,000` · Ultra `625,000` Credits.
- Poll `get_modeler_operation`, then call `get_asset_artifact_manifest` with `asset_type: "model"` and `resource.id`. Keep polling until `modeler.billingState` is `settled` (delivery can finish before billing).
- `revise_modeler_model` creates a new model and preserves the original; `cancel_modeler_operation` stops owned work but may charge incurred usage.
- No API key, Mint chat, Project ID, or Preview approval needed. Does not support rigging, animation, or uploaded-model editing (use `start_model_generation` for the preset/Preview workflow).
- Normal read/status tools omit raw GLB, material, Image, audio, provider, storage, Trigger, and animation URLs. Worlds are never listed via `list_asset_artifacts`; use `get_asset_artifact_manifest` for the remote RAD runtime contract.

## Host Plugins

- **Codex:** Root `plugin.json` (`extensions.com.openai`), `skills/`, and `mcp.json` (`https://mcp.mint.gg/mcp/3d`). Legacy `.codex-plugin/plugin.json` targets the same files.
- **Cursor:** `.cursor-plugin/plugin.json` points to `skills/` and `.mcp.json` (`https://mcp.mint.gg/mcp`) plus the hosted Mint icon.
- **Claude Code:** `.claude-plugin/plugin.json` points to `skills/` and `.mcp.json` (`https://mcp.mint.gg/mcp`).
- **Hermes Agent:** Merged in the Hermes plugin catalog ([NousResearch/hermes-agent#167653](https://github.com/NousResearch/hermes-agent/pull/167653)). Install and authenticate:

```bash
hermes plugins install mint
hermes mcp login mint
```

Hermes loads root `plugin.json`, `mcp.json` (`https://mcp.mint.gg/mcp/3d` — 3D only, no image/video/audio), and `skills/` as config-only (no repo code executes; `bin/mint-setup.mjs` is unused). Generation spends Mint Credits; reads do not. Prompts, uploaded reference images, and generated assets live in your Mint account; tool results enter the session. Hermes manages OAuth refresh and marks `mint` untrusted (confirming write-capable calls and blocking them unattended). The live tool list comes from `mcp.mint.gg` at runtime.

## Endpoint note (`server.json` vs plugin manifests)

- `server.json` publishes `https://mcp.mint.gg/mcp` (full catalog).
- `mcp.json` and `plugin.json` target `https://mcp.mint.gg/mcp/3d` (focused 3D-only Modeler surface).
- AI model generation requires a Mint account and paid Credits.

## Documentation & Resources

- **MCP & API:** [3D MCP Server](https://mint.gg/3d-mcp-server) · [Mint MCP Setup Guides](https://docs.mint.gg/integrations/mcp) · [Blender MCP Guide](https://mint.gg/blender-mcp) · [3D Model API](https://mint.gg/3d-model-api)
- **Client Guides:** [Claude](https://docs.mint.gg/integrations/claude) · [Claude Code](https://docs.mint.gg/integrations/claude-code) · [Codex](https://docs.mint.gg/integrations/codex) · [Cursor](https://docs.mint.gg/integrations/cursor) · [VS Code](https://docs.mint.gg/integrations/vs-code) · [Gemini & Antigravity](https://docs.mint.gg/integrations/gemini) · [Perplexity](https://docs.mint.gg/integrations/perplexity) · [Factory Droid](https://docs.mint.gg/integrations/factory) · [Blender Add-on](https://docs.mint.gg/integrations/blender-addon)
- **Free CC0 3D Models (9,251 models; no account):** [All CC0 Models](https://mint.gg/free-3d-models) · [Blender](https://mint.gg/free-3d-models/for/blender) · [Unity](https://mint.gg/free-3d-models/for/unity) · [Unreal Engine](https://mint.gg/free-unreal-engine-3d-models) · [Godot](https://mint.gg/free-godot-3d-models) · [Three.js](https://mint.gg/free-3d-models/for/three-js) · [STL Models](https://mint.gg/free-3d-models/format/stl) (`8,529` Mint originals + `722` external CC0 GLB imports; plus `6,647` verified live transparent PNG cutouts)
- **Free Local Browser Tools (no upload, no sign-up):** [3D Viewer](https://mint.gg/3d-viewer) · [STL Viewer](https://mint.gg/stl-viewer) · [glTF Validator](https://mint.gg/gltf-validator) · [GLB to FBX](https://mint.gg/glb-to-fbx) · [GLB to STL](https://mint.gg/glb-to-stl) · [GLB to OBJ](https://mint.gg/glb-to-obj) · [STL Editor](https://mint.gg/stl-editor) · [Polygon Reducer](https://mint.gg/polygon-reducer) · [FBX Viewer](https://mint.gg/fbx-viewer) · [3MF Viewer](https://mint.gg/3mf-viewer) · [STL Repair](https://mint.gg/stl-repair) · [glTF to FBX](https://mint.gg/gltf-to-fbx) · [OBJ to GLB](https://mint.gg/obj-to-glb) · [Gridfinity Generator](https://mint.gg/gridfinity-generator) · [Lithophane Maker](https://mint.gg/lithophane-maker)
- **AI 3D Generation & Pricing (Mint account + paid Credits; Packs from $5):** [AI 3D Model Generator](https://mint.gg/ai-3d-model-generator) · [Image to 3D](https://mint.gg/image-to-3d) · [Text to 3D](https://mint.gg/text-to-3d) · [Credit Packs](https://mint.gg/packs) · [Pricing & Credits Guide](https://docs.mint.gg/guides/pricing-credits-and-packs)
- **Guides & Comparisons:** [Game-Ready Assets Checklist](https://mint.gg/game-ready-assets) · [Best AI 3D Model Generators](https://mint.gg/best-ai-3d-model-generators) · [Meshy vs Tripo vs Rodin vs Hunyuan3D](https://mint.gg/compare/meshy-vs-tripo-vs-rodin-vs-hunyuan3d) · [Measured 4-Generator ISS GLB Study](https://mint.gg/compare/mint-vs-meshy-tripo-rodin) · [AI 3D Prompt Library (1,800 prompts)](https://mint.gg/prompts) · [Text-to-3D Prompt Guide](https://mint.gg/guides/3d-model-prompt-guide) · [Prompt Catalog JSON](https://mint.gg/prompts/catalog.json)
- **Privacy, Terms & Support:** [Privacy Policy](https://docs.mint.gg/privacy) · [Terms of Service](https://docs.mint.gg/terms-of-service) · [Support](https://docs.mint.gg/support)
