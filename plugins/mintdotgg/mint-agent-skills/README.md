# Mint Plugin

Use Mint MCP to describe a model or share a reference image, revise the result and download a GLB for your scene. Generation uses Mint Credits.

## Try Mint in Claude

1. [Add Mint to Claude](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=Mint&connectorUrl=https%3A%2F%2Fmcp.mint.gg%2Fmcp). Check that the server is `https://mcp.mint.gg/mcp` and confirm.
2. [Open an example chat](https://claude.ai/new?q=Use%20Mint%20to%20check%20my%20Credits.%20I%20want%20a%20low-poly%20red%20desk%20lamp%20as%20a%20GLB.%20Tell%20me%20the%20cost%20and%20wait%20for%20my%20approval%20before%20generating.). Review the prompt below and send it. Choose **Connect** and sign in to Mint when prompted.
3. Review the cost before approving the build. When the model is ready, ask for the GLB download link.

> Use Mint to check my Credits. I want a low-poly red desk lamp as a GLB. Tell me the cost and wait for my approval before generating.

[Claude setup help](https://mint.gg/guides/connect-mint-to-claude#claude-desktop-and-web) · [Install in a coding project](#install-in-your-project)

## What the plugin includes

The Mint MCP server lets AI agents use Mint as an asset pipeline layer: organize work in Projects, read account and asset state, start Modeler/world/model/asset-pack/material/Image/audio generation, edit generated Images, upload reference images, continue preview approval flows, run post-processing, fetch downloadable artifacts, and retrieve remote RAD runtime manifests for worlds.

This package bundles:

- MCP server metadata and client config for `https://mcp.mint.gg/mcp`
- Two shared agent skills:
  - `mint-generate` for creation, reference images, revision, approval, derivative actions, artifact download, and chat handoff
  - `mint-read` for account, credits, assets, statuses, artifact listings, and Mint links
- A portable Agent Plugins manifest for ChatGPT and Codex
- Mint icons and five positive / three negative review scenarios
- Compatibility metadata for Codex, Cursor, and Claude Code in the source package

Current Web interface: Modeler chat, Account, subscriptions, and Library. Non-Modeler `chatUrl` links open an owner-scoped results/status page without a Spatial transcript or composer. Keep existing chat IDs as machine lifecycle targets; Modeler conversation IDs are separate.

## ChatGPT and Codex

The portable plugin uses `plugin.json` for identity and listing metadata,
`mcp.json` for the production remote MCP connection, `skills/` for workflows,
and `assets/` for icons. Sign in to Mint when the host prompts for OAuth.
Modeler requires an active Mint account and sufficient Credits. Other
generation tools can have additional plan requirements.

For local installation, add the package folder to a repo or personal
marketplace, restart the desktop app, choose that marketplace in the Plugins
Directory, and install Mint. Start a new chat to use its skills and tools.
See OpenAI's [plugin packaging guide](https://developers.openai.com/plugins/build/plugins)
for the supported marketplace layout.

The MCP server also registers Mint Home as a sidebar app. Browse owned Projects
in a thumbnail grid, filter active or archived Projects, and use category tabs
for models, worlds, asset packs, materials, material packs, images, video, and
audio. Creating or opening a Project shows its models and editable prompt
starters. Opening an Asset Pack shows its individual models, including items
still being generated. Choose a ready model to inspect it. Browsing does not
attach chat context; choose **Add to chat** in a collection or viewer to do that.
A completed Project starter sends to chat only when you choose **Send to chat**.
Account and credits stay in the Home header.

Choose **Explore** beside Home to browse the same featured 3D models, worlds,
asset packs, materials, and starter Projects as mint.gg. Public assets open in
Mint's native viewers; asset packs show their public models. **Add to chat**
attaches a public reference separately. **Use project** copies a featured
starter into your connected account and opens your copy when ready. Progress,
Check again, and Retry copy keep the same copy request. Browsing and previewing
do not start generation or spend credits.

Video and audio cards open players with playback controls. Image cards open a
full-size preview with zoom and pan. Materials open a tiled PBR sphere with
individual map inspection, and Material Packs open their member materials.
These previews keep ownership and download permissions; **Add to chat** remains
a separate action.

Click a model card to open the interactive 3D viewer inside Codex. Drag to orbit,
scroll to zoom, reset the view, enable rotation, or switch inspection modes.
After final model generation, the agent calls `open_model` to show the same
viewer. Click a ready world to inspect its streamed Gaussian splat with
`open_world`. In a world or local splat viewer, click the canvas and use WASD or
arrow keys to fly, drag to look, Space to move up, and Shift to move down.
Scroll moves forward/backward while focused; Escape releases keyboard controls.
Viewing does not start generation or spend credits. Owned models
retain their artifact access checks, including Asset Pack membership checks.

The viewer also registers as Codex's handler for self-contained `.glb`, `.ply`
(Gaussian splats), `.spz`, `.splat`, `.ksplat`, `.sog`, and `.rad` files up to
100 MB. It reads local files through the host resource bridge without uploading
them to Mint. SOG/RAD files requiring sidecars and polygon-mesh PLY files are
not supported. GLB inspection modes apply to models; splats use their own
renderer. The info panel shows file details and viewer controls.

Sidebar discovery comes from the server's `open_mint` tool and MCP App resource.
Asking to open Mint in chat prefers an inline view; use Expand to open the full
view. Sidebar and file entrypoints open in the host's full view.
The server must include that registration for Mint to appear in the sidebar's
pin menu; installing or copying this package alone does not add a navigation
entry. Refresh the host's tool discovery after the server is updated.

For public distribution, first complete listing and publication details, run
the packaged review scenarios with a dedicated reviewer account, and record
and host a reviewer-accessible demo. The packaged scenarios describe expected
behaviors; they are not completed test results. Once those materials are ready,
upload the portable ZIP to the
[OpenAI Plugins dashboard](https://platform.openai.com/plugins), connect
`https://mcp.mint.gg/mcp` using OAuth, complete domain verification, and test the
saved version. Supply reviewer access through the secure dashboard fields before
submitting. See the
[submission guide](https://developers.openai.com/plugins/deploy/submission).

The portable ZIP contains the root manifest, portable MCP configuration,
README, shared skills, and icons. The source package additionally retains the
host compatibility manifests and `.mcp.json`.

## Install in your project

From your project root, run the versioned installer from GitHub Releases. The
first command sets up Codex, Claude Code, and Cursor; the others set up one
client:

```sh
npx https://github.com/mintdotgg/mint-agent-skills/releases/download/v0.2.0/mintgg-setup-0.2.0.tgz
npx https://github.com/mintdotgg/mint-agent-skills/releases/download/v0.2.0/mintgg-setup-0.2.0.tgz --agent codex
npx https://github.com/mintdotgg/mint-agent-skills/releases/download/v0.2.0/mintgg-setup-0.2.0.tgz --agent claude-code
npx https://github.com/mintdotgg/mint-agent-skills/releases/download/v0.2.0/mintgg-setup-0.2.0.tgz --agent cursor
```

To check the download before running it, compare its SHA-256 with the digest GitHub shows for the release asset:

```sh
curl -fsSLO https://github.com/mintdotgg/mint-agent-skills/releases/download/v0.2.0/mintgg-setup-0.2.0.tgz
echo "fb619ad2d241a341617c4ccdcb7c5c012ce6b014d229128733c2156b89609506  mintgg-setup-0.2.0.tgz" | shasum -a 256 -c
npx --package="$PWD/mintgg-setup-0.2.0.tgz" -- mint-setup
```

Without `--agent`, setup configures Codex, Claude Code, and Cursor together.
Add `--agent codex`, `--agent claude-code`, or `--agent cursor` (repeat or
comma-separate for several) to target specific clients. Setup installs
mint-generate and mint-read, installs Mint Three.js Skills through the pinned
Skills CLI, and adds the production `mint` MCP server to each client's project
configuration. Add `--skip-threejs` to skip Mint Three.js Skills.
You can rerun setup safely. If a Mint skill or server entry conflicts with the
bundled version, setup stops and tells you which file to review.

Open or restart the client in the project, approve the project or server if
prompted, and sign in to Mint when the client opens the authorization screen.

To install just the skills, use the Skills CLI:

```sh
npx skills add mintdotgg/mint-agent-skills
```

To test the installer before publishing, run `pnpm pack` in this package
directory and then run the packed installer from a test project:

```sh
npx --package=/absolute/path/to/mintgg-setup-0.2.0.tgz -- mint-setup
```

## MCP Server

```json
{
  "$schema": "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json",
  "mcpServers": {
    "mint": {
      "type": "streamable-http",
      "url": "https://mcp.mint.gg/mcp"
    }
  }
}
```

## Skills

Use `mint-generate` when the user wants to create or change Mint output:

- start model, world, asset-pack, material, Image, or audio generation
- edit an owned finished Image as an immutable derivative
- upload local image bytes to Mint CDN
- revise a preview
- approve final generation
- regenerate failed final asset-pack items after partial completion
- optimize, retopologize, or animate existing generated models
- retrieve durable artifact download URLs
- wait on animation batches/clips and retrieve animation artifacts
- continue generation through a Mint chat

Use `mint-read` when the user wants to inspect Mint state:

- identity and credits
- active and recent Project context
- Project listing and Project-scoped asset browsing
- owned worlds, models, asset packs, materials, Images, and audio assets
- asset status, preview images, and Mint chat handoff links
- artifact descriptors without direct download URLs
- animation batch/clip status and animation artifact descriptors

## Agent Workflow

The default coding-agent flow is:

1. Before the first billable multi-asset workflow, call `who_am_i` once. Proceed
   only when `preflight.readyForAssetPipeline` is true; otherwise follow its
   reconnect guidance for the connected Mint MCP server and stop before spend.
2. For chat-based generation, select an existing Project with `list_projects`, or create one when the user asks. Pass `project_id` to a start tool whenever `chat_id` is absent. Modeler uses an account-owned Modeler session instead.
3. Start or find an asset.
   Prefer discrete models or asset packs for scene composition. Start a world
   only when the user explicitly requests a Mint-generated environment or
   approves that environment-level choice.
4. Let start and revision tools use their default `auto` mode unless the user explicitly asks to inspect, revise, select, or approve previews first.
5. Use returned `nextSteps` when present; for one code-project asset, that means `wait_for_status`, then `get_asset_artifact_manifest`. For 2-25 existing asset handles, use `wait_for_many`, then `get_asset_artifact_manifests`, preserving per-asset failures instead of restarting successful work. Use `list_asset_artifacts` plus `get_asset_artifact` for one selected file.
6. For `wait_for_status` or `wait_for_many`, omit `timeout_ms` to use the
   `30000` default. When supplied, it must be `<= 60000`; use repeated short
   waits instead of inventing a longer timeout.
7. Approve or revise previews when review mode is explicitly used.
   Once a model reaches final output, call `open_model` with its model ID to
   present it inside Codex. Keep the Mint chat link as the fallback when the host
   cannot display MCP Apps.
8. If an asset pack partially succeeds, inspect item status and regenerate failed final items.
9. Run derivative actions such as optimize, retopologize, or animate only on succeeded assets.
10. For animation, call `get_model_animation` or `wait_for_model_animation` with the returned batch/clip target.
11. For code-project imports, fetch manifests: `get_asset_artifact_manifest` for one world/model/asset-pack/material/Image/audio output, `get_asset_artifact_manifests` for 2-25 existing assets, or `get_model_animation_artifact_manifest` for rigged/animation files. World manifests are remote SparkJS RAD runtime contracts rather than downloads.
    Use each stable `artifactId` and semantic `role` when recording project assets. Preserve actual Image dimensions/aspect ratio and audio duration when present; do not infer omitted metadata.
12. For one selected file, list artifacts before downloading: `list_asset_artifacts` plus `get_asset_artifact`, or `list_model_animation_artifacts` plus `get_model_animation_artifact`.
13. Fetch runtime URLs only through explicit manifest/artifact tools, using
    `mintUrl` for the Mint handoff, `downloadUrl` for files, and the world
    `runtimeUrl` directly with SparkJS. World manifests also include a
    stabilized collider GLB that stays invisible and supplies physics.

Use only generation controls exposed by the live Mint MCP schema. Do not infer
resolution, aspect-ratio, transparency, or other controls from the underlying
provider, and do not probe another Mint environment as an auth workaround.

### Modeler

Use `start_modeler_generation` for Modeler's static GLB workflow. Supply the
user's chosen `quality_tier`, explicit `max_credits`, and a unique `request_id`.
Reuse that ID with identical input after a lost response. Low (the default)
reserves 2,000 Credits, Medium 8,000, High 25,000, Max 100,000, and Ultra 625,000; the cap must
cover the tier price. Actual usage is charged up to that price.

Poll `get_modeler_operation`, then use `get_asset_artifact_manifest` with
`asset_type: "model"` and `resource.id` after success. Continue polling until
`modeler.billingState` is `settled`; delivery can finish before billing.
`revise_modeler_model` creates a new model and preserves the original.
`cancel_modeler_operation` stops owned work but may charge incurred usage.
Modeler needs no API key, Mint chat, or Project ID and has no Preview approval.
Use an active Mint account and sufficient Credits.
It does not support rigging, animation, or uploaded-model editing. Use
`start_model_generation` for the separate preset/Preview workflow.

Normal read/status tools intentionally omit final GLB, material map, Image, audio,
provider, storage, Trigger, and raw animation GLB/FBX URLs.

Worlds are not listed or downloaded through `list_asset_artifacts`. After RAD
post-processing succeeds, `get_asset_artifact_manifest` returns the remote
Mint CDN URL and SparkJS loader contract.

## Host Plugins

The portable `plugin.json` and `mcp.json` are the primary ChatGPT and Codex
entry points. The source package also retains compatibility metadata pointing
at the same shared `skills/` directory and `.mcp.json` config:

- `.codex-plugin/plugin.json`
- `.cursor-plugin/plugin.json`
- `.claude-plugin/plugin.json`

Each host has different installation mechanics, but the behavioral contract should stay the same: use the native Mint MCP provider, use the Mint skills for generation guidance, render returned `previewImageUrl` values inline when useful, show returned `chatUrl` values as the Mint handoff link, follow `nextSteps` when present, and use explicit artifact tools when files need to be fetched into a code project.

### Codex

Codex uses the root `plugin.json` and its `extensions.com.openai` listing
metadata, discovers `skills/`, and loads the production server from `mcp.json`.
The `.codex-plugin/plugin.json` compatibility manifest points older clients at:

- `skills/` for `mint-generate` and `mint-read`
- `.mcp.json` for the Mint remote MCP server

Codex-specific guidance belongs in the skills only when it is stable host behavior. Do not include local debugging workarounds in public skill text.

### Cursor

The Cursor plugin manifest is `.cursor-plugin/plugin.json`. It points Cursor at:

- `skills/` for shared generation instructions
- `.mcp.json` for the Mint remote MCP server

It also carries the hosted Mint icon URL. Cursor may still show a generic icon
for manually configured workspace/user MCP servers; official entries in Cursor's
curated MCP server list can carry provider branding independently of local
`mcp.json` entries.

### Claude Code

The Claude Code plugin manifest is `.claude-plugin/plugin.json`. The package root also contains:

- `skills/` for shared generation instructions
- `.mcp.json` for the Mint remote MCP server

### Hermes Agent

Hermes loads the root `plugin.json`, `mcp.json` and `skills/` as an Agent Plugins v1 package. Mint's entry in the Hermes plugin catalog is pending review. Once the catalog lists it, install it and sign in once with your Mint account:

```bash
hermes plugins install mint
hermes mcp login mint
```

What the package does in Hermes:

- It is configuration and skills only. Hermes runs no code from this repository; `bin/mint-setup.mjs` is the setup helper for Codex, Claude Code and Cursor and is not used by Hermes.
- Every Mint tool call goes to Mint's hosted MCP server at `https://mcp.mint.gg/mcp`, operated by Mint, and acts on the signed-in Mint account. A Mint account is required.
- Generation tools spend that account's Mint Credits. Read tools (account, Credits balance, assets, artifact links) do not.
- Prompts, reference images you upload and generated assets are stored in your Mint account. Tool results enter the Hermes session and reach your model provider.
- Hermes stores and refreshes the OAuth tokens. The package stores no credentials and sends no telemetry.
- The package marks the `mint` server untrusted, so Hermes asks before each write-capable call and refuses those calls in unattended runs.
- The tool list is served by `mcp.mint.gg` at run time, so a pinned commit of this repository does not cover it.

## Documentation & Resources

- [Mint MCP setup guides](https://docs.mint.gg/integrations/mcp) (`https://mcp.mint.gg/mcp` full catalog & `https://mcp.mint.gg/mcp/3d` 3D-only Modeler endpoint)
- Client guides: [Claude](https://docs.mint.gg/integrations/claude) · [Claude Code](https://docs.mint.gg/integrations/claude-code) · [Codex](https://docs.mint.gg/integrations/codex) · [Cursor](https://docs.mint.gg/integrations/cursor) · [Factory Droid](https://docs.mint.gg/integrations/factory) · [Perplexity](https://docs.mint.gg/integrations/perplexity) · [VS Code](https://docs.mint.gg/integrations/vs-code) · [Gemini & Antigravity](https://docs.mint.gg/integrations/gemini)
- [Best AI 3D Model Generator Right Now (Dec 2026)](https://mint.gg/best-ai-3d-model-generators) · [Meshy vs Tripo vs Rodin vs Hunyuan3D Comparison](https://mint.gg/compare/meshy-vs-tripo-vs-rodin-vs-hunyuan3d) · [Measured 4-Generator ISS GLB Study](https://mint.gg/compare/mint-vs-meshy-tripo-rodin)
- [AI 3D Prompt Library (1,800 prompts)](https://mint.gg/prompts) · [Text-to-3D Prompt Guide](https://mint.gg/guides/3d-model-prompt-guide) · [Prompt Catalog JSON](https://mint.gg/prompts/catalog.json)
- [No-subscription Credit Packs from $5](https://mint.gg/packs) (never expire) · [Pricing & Credits guide](https://docs.mint.gg/guides/pricing-credits-and-packs) · [8,500+ Free CC0 3D models](https://mint.gg/free-3d-models)
