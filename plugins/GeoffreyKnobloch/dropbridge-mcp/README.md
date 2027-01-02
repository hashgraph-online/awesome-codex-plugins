<p align="center">
  <img src="./assets/social-preview-1280x640.png" alt="DropBridge MCP by Neant TV: Zero-dependency, sandbox-jailed browser file uploads over official CDP" width="100%" />
</p>

<h1 align="center">DropBridge MCP by <a href="https://neant.tv">Neant TV</a></h1>

<p align="center">
  <strong>Zero-dependency, sandbox-jailed MCP server for reliable AI browser file uploads, native file-chooser interception, and HTML5 drag-and-drop over official Chrome DevTools Protocol (CDP).</strong>
</p>

<p align="center">
  <a href="https://www.npmjs.com/package/dropbridge-mcp"><img src="https://img.shields.io/npm/v/dropbridge-mcp" alt="npm" /></a>
  <a href="https://github.com/GeoffreyKnobloch/dropbridge-mcp/actions/workflows/ci.yml"><img src="https://github.com/GeoffreyKnobloch/dropbridge-mcp/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-FFD700.svg" alt="MIT License" /></a>
  <img src="https://img.shields.io/badge/dependencies-0-10B981.svg" alt="Zero Dependencies" />
  <img src="https://img.shields.io/badge/node-%3E%3D22-339933.svg" alt="Node.js 22+" />
  <a href="https://neant.tv"><img src="https://img.shields.io/badge/built%20by-Neant%20TV-070709.svg" alt="Built by Neant TV" /></a>
  <a href="https://glama.ai/mcp/servers/GeoffreyKnobloch/dropbridge-mcp"><img src="https://glama.ai/mcp/servers/GeoffreyKnobloch/dropbridge-mcp/badges/score.svg" alt="GeoffreyKnobloch/dropbridge-mcp MCP server on Glama" height="20" /></a>
  <a href="https://mcpservers.org/servers/geoffreyknobloch/dropbridge-mcp"><img src="https://mcpservers.org/badge.svg" alt="Listed on mcpservers.org" height="20" /></a>
  <a href="https://www.tensorblock.co/mcp/servers/github-geoffreyknobloch-dropbridge-mcp-a1cdda7e"><img src="https://mcp-index.tensorblock.co/v1/servers/github-geoffreyknobloch-dropbridge-mcp-a1cdda7e/badge.svg" alt="Indexed on TensorBlock MCP Index" /></a>
</p>

<div align="center">

[![HOL Guard](https://hol.org/api/registry/badges/plugin?slug=io.github.geoffreyknobloch%2Fdropbridge-mcp&metric=release&format=svg)](https://hol.org/registry/plugins/io.github.geoffreyknobloch%2Fdropbridge-mcp?utm_source=hol_marketplace&utm_medium=plugins_badge&utm_campaign=plugins&utm_content=io.github.geoffreyknobloch%2Fdropbridge-mcp)

</div>

---

> Built by **[Neant TV](https://neant.tv)** · **[Official Docs & Setup](https://neant.tv/tools/dropbridge-mcp)** · **[npm Package](https://www.npmjs.com/package/dropbridge-mcp)** · **[All Neant Corp Open-Source Tools](https://neant.tv/tools)** while automating real-world cover, header, thumbnail, and screenshot uploads across **YouTube Studio** (Shadow DOM), **Note.com** (native file chooser), **GameJolt** (Vue cropper), **GX.games** (React), **Y8**, and **IndieDB** (Dropzone.js), with zero OS file-picker popups and zero re-logins.

---

## Why DropBridge MCP Exists

AI coding agents (Antigravity, Claude Code, Cursor, Codex, Windsurf) routinely hit two walls the moment a workflow needs to upload covers, screenshots, thumbnails, videos, or release archives to real web portals:

1. **Workspace-root upload blocks & signed-out browser sessions:** Built-in browser tools often reject Windows local asset paths or launch isolated signed-out profiles instead of working inside your signed-in Chrome.
2. **Modern upload UIs break naive `<input type="file">` automation:** Custom buttons pop blocking OS file dialogs, hide inputs inside open Shadow DOM, or rely purely on JS `DataTransfer` dropzones.

**DropBridge MCP** solves both with **stricter** security than unrestricted filesystem access:

| Security & Craft Layer | How DropBridge Enforces It |
| :--- | :--- |
| **Canonical Realpath Jail** | Hard-jailed to explicitly configured directories (`DROPBRIDGE_ALLOWED_ROOTS`). Uses `fs.realpathSync` + boundary checks to block `..` traversal, UNC paths, symlink/junction escapes, and Windows drive-casing mismatches. |
| **Magic-Byte Anti-Spoofing** | Sniffs actual binary headers (`PNG`, `JPEG`, `WebP`, `GIF`, `SVG`, `AVIF`, `ICO`, `MP4`, `WebM`, `MOV`, `PDF`, `ZIP/AAB/APK`). Fake extensions are denied before touching Chrome. |
| **Pre-Flight Pixel Spec Guard** | Pure-JS header parser validates `exactWidth`, `exactHeight`, `minWidth`/`maxWidth`, `aspectRatio` (`16:9`, `4:1`, `1:1`), and `maxBytes` *before* uploading so cropped or wrong-ratio covers fail fast. |
| **Single-Socket Chrome 144+ CDP** | Connects natively via `chrome://inspect/#remote-debugging` (`DevToolsActivePort`) or `--remote-debugging-port=9222` over **one persistent multiplexed WebSocket** (`Target.attachToTarget` flatten), so Chrome only prompts once per session. |
| **Origin Allowlist & SHA-256 Audit** | Optionally restrict destination domains (`*.gamejolt.com,studio.youtube.com`) and log every upload to an append-only JSONL file with UTC timestamp, origin, pixel dimensions, byte size, and **SHA-256** hash. |

---

## 1-Minute Chrome Setup (Zero Repeated Popups!)

DropBridge connects strictly through Chrome's **official** remote debugging interface (never reads browser cookies from disk) and **works alongside Chrome DevTools MCP & Playwright**. Pick either mode:

### Option A: Zero-Prompt Dedicated Publishing Chrome (Recommended for Heavy Workflows)
Launch an isolated, persistent **DropBridge Publishing Profile** with one command, with **zero `"Allow remote debugging?"` popups ever**. It keeps your publishing logins across restarts and leaves your personal Chrome profile completely isolated:
```bash
npx -y dropbridge-mcp --launch-chrome
```
*(Supports `--port 9222`, `--profile-dir <dir>`, `--chrome-path <exe>`.)*

### Option B: Existing Signed-In Chrome 144+ (1 Allow Click Per Session)
1. Open **`chrome://inspect/#remote-debugging`** in Chrome.
2. Check **"Allow remote debugging for this browser instance"**.
3. Click **Allow** once when Chrome prompts on first connection. DropBridge holds **one persistent multiplexed WebSocket** with an automatic **25-second keepalive heartbeat**, so Chrome stays connected cleanly across your entire session without re-prompting.

---

## Quick Start (MCP Clients)

Run DropBridge directly from npm (Node.js 22+, zero runtime dependencies):

```bash
npx -y dropbridge-mcp --roots /absolute/path/to/your/brand-assets
```

### Google Antigravity Plugin (1-Command Install)

```bash
agy plugin install https://github.com/GeoffreyKnobloch/dropbridge-mcp
```

### Antigravity / Claude Code / Cursor / Codex (`mcp_config.json`)

```json
{
  "mcpServers": {
    "dropbridge": {
      "command": "npx",
      "args": ["-y", "dropbridge-mcp"],
      "env": {
        "DROPBRIDGE_ALLOWED_ROOTS": "/absolute/path/to/your/brand-assets",
        "DROPBRIDGE_AUDIT_LOG": "/absolute/path/to/dropbridge-audit.jsonl"
      }
    }
  }
}
```

### Other Install Options (`.mcpb`, GitHub, Docker)

- **Desktop MCP Bundle (`.mcpb`)**: Download [`dropbridge-mcp.mcpb`](https://github.com/GeoffreyKnobloch/dropbridge-mcp/releases/latest/download/dropbridge-mcp.mcpb) from the [latest GitHub release](https://github.com/GeoffreyKnobloch/dropbridge-mcp/releases/latest) for 1-click installation in compatible desktop clients.
- **GitHub / Direct Tarball**: `npx -y github:GeoffreyKnobloch/dropbridge-mcp` or `https://github.com/GeoffreyKnobloch/dropbridge-mcp/releases/latest/download/dropbridge-mcp.tgz`.
- **Docker / OCI**: `ghcr.io/geoffreyknobloch/dropbridge-mcp:latest`.
- **Official Docs**: [neant.tv/tools/dropbridge-mcp](https://neant.tv/tools/dropbridge-mcp).

### Add the Agent Skill (`skills.sh`)

```bash
npx skills add GeoffreyKnobloch/dropbridge-mcp
```

### Try & Inspect on Glama

View the [DropBridge MCP listing on Glama](https://glama.ai/mcp/servers/GeoffreyKnobloch/dropbridge-mcp) to:

- browse the server's 8 tools and check its quality score
- test the server online using [MCP Inspector](https://glama.ai/mcp/inspector)

---

## Tool Reference (8 Focused Tools)

| Tool | Mode | What It Does |
| :--- | :--- | :--- |
| `dropbridge_status` | Read-only | Lists connected Chrome tabs, active security policy, and setup steps if disconnected. |
| `dropbridge_list_assets` | Read-only | Browses allowlisted folders with exact `width × height`, aspect ratio, byte size, and verified MIME type. |
| `dropbridge_verify_asset` | Read-only | Pre-flights an asset against portal specs (`exactWidth`, `exactHeight`, `aspectRatio`, `maxBytes`) + SHA-256. |
| `dropbridge_inspect_page` | Read-only | Scans a Chrome tab (including open Shadow DOM) for `<input type="file">`, upload triggers, and Save/Publish buttons. |
| `dropbridge_upload_input` | Upload | Sets allowlisted files directly onto `<input type="file">` via official CDP `DOM.setFileInputFiles`. |
| `dropbridge_click_and_upload` | Upload | Intercepts native OS file chooser (`Page.setInterceptFileChooserDialog`), performs a trusted click on custom buttons, injects files cleanly, and always resets interception in `finally`. |
| `dropbridge_drag_drop` | Upload | Dispatches genuine HTML5 `DataTransfer` `dragenter` → `dragover` → `drop` events for pure JS dropzones. |
| `dropbridge_page_action` | Companion | Opens tabs (`open_tab`), clicks Save/Crop/Publish (`click`), verifies visible `<img>` previews (`verify_images`), or captures a JPEG verification `screenshot`. |

---

## Configuration (Env Vars & CLI Flags)

| Variable | CLI Flag | Default | Description |
| :--- | :--- | :--- | :--- |
| `DROPBRIDGE_ALLOWED_ROOTS` | `--roots` | *(required)* | Comma/semicolon-separated allowlisted asset directories. |
| `DROPBRIDGE_ALLOWED_EXTS` | `--extensions` | `.png,.jpg,.jpeg,.webp,.gif,.svg,.avif,.ico,.mp4,.webm,.mov,.pdf,.zip,.aab,.apk` | Allowed upload file extensions. |
| `DROPBRIDGE_ALLOWED_ORIGINS` | `--origins` | *(any open tab)* | Optional comma-separated destination origins / `*.domain.com` rules. |
| `DROPBRIDGE_CDP_URL` | `--cdp-url` | `http://127.0.0.1:9222` | Explicit CDP HTTP or Browser WebSocket URL. |
| `DROPBRIDGE_ACTIVE_PORT_FILE` | `--active-port-file` | *(auto-discovered)* | Override Chrome `DevToolsActivePort` path. |
| `DROPBRIDGE_AUTO_DISCOVER` | `--no-auto-discover` | `true` | Auto-discover Chrome/Edge/Brave `DevToolsActivePort`. |
| `DROPBRIDGE_MAX_FILE_BYTES` | `--max-mb` | `104857600` (100 MiB) | Max single file size for CDP `DOM.setFileInputFiles`. |
| `DROPBRIDGE_DRAG_DROP_MAX_BYTES` | *(env only)* | `26214400` (25 MiB) | Max total in-memory payload for HTML5 `DataTransfer` drop. |
| `DROPBRIDGE_VERIFY_MAGIC_BYTES` | *(env only)* | `true` | Enforce binary header signature matching against extension. |
| `DROPBRIDGE_AUDIT_LOG` | `--audit-log` | *(disabled)* | File path for append-only JSONL SHA-256 upload audit records. |

---

## Pro & Team Roadmap

Need multi-portal auto-crop spec packs (Google Play, App Store Connect, YouTube Studio, Shopify, game portals), a 1-click Chrome human-approval overlay, or centralized team upload policies? Reach out at **contact@neant.tv** to join the **DropBridge Pro by Neant TV** early-access list.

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

## Built By

**[Neant TV](https://neant.tv)**: *One Application. Everything. Everywhere.* Cross-device PC ↔ Smartphone ↔ Smart TV media bridge, Watch Together, and instant zero-install browser 3D games ([Car Soccer 3D](https://neant.tv/game/soccer-pro)).

## License

MIT © 2026 [Neant TV](https://neant.tv) (Neant Corp)
