# OpenClips Plugin

Unified plugin package for **Claude Code**, **OpenAI Codex / ChatGPT Work**, **xAI Grok Build / Grok Bot**, and **Google Antigravity**.

It wires the 9-tool OpenClips v2 MCP server (`context`, `account`, `style`, `cast`, `plan`, `generate`, `render`, `job`, `verdict`) alongside five core workflow skills (`openclips`, `openclips-setup`, `openclips-verdict`, `openclips-video-review`, `openclips-viral-clone`), six outcome-focused workflow skills (`openclips-product-ad`, `openclips-ugc-video`, `openclips-3d-to-video`, `openclips-tiktok-shop`, `openclips-youtube-shorts`, `openclips-compare-models`), and skills for one job each, such as `upscale-image`. Those run a command and need no Account and no Board. `edit-video-file`, `resize-video-for-every-format`, `add-captions-to-video` and `remove-background` work on your own computer for nothing, without a key. You can also install the skills standalone via `npx skills add openclips/skills` when connecting to the local `openclips-core` runtime or the hosted OAuth connector at `https://mcp.openclips.ai`.

- **Read-only system package:** Global **Catalog** (`packs/`), **Kit** (`kit/`), and `core/` stay inside the installed runtime and update automatically with new plugin releases.
- **Persistent Workspace & self-improvement:** All **Account**s, **Board** forks, **Cast**, **Consent**, bounded OpenClips **Memory** (`USER.md` / `ACCOUNT.md`), and `memory.sqlite` FTS5 history live outside the plugin cache and plugin data folder in `~/.local/share/openclips/workspace` (`${XDG_DATA_HOME:-~/.local/share}/openclips/workspace`, overridable via `OPENCLIPS_WORKSPACE`), so they **survive plugin upgrades, uninstalls, and reinstalls** and are shared across all hosts.
- Planning and **Memory** work without a key. Local rendering also needs the tools below. One `OPENCLIPS_API_KEY` enables OpenClips media generation.
- **Zero-friction first launch:** `scripts/run-mcp.sh` augments minimal GUI `PATH`s (`/opt/homebrew/bin`, `~/.local/bin`, nvm/fnm/volta), uses PID-aware lock recovery, reuses a pre-warmed runtime from `install.sh` (or installs the prebuilt `openclips-core` PyPI wheel automatically), auto-installs local SHA-256-verified `ffmpeg`/`ffprobe` into `~/.local/share/openclips/bin` when missing, and caches `hyperframes@0.9.75` for local rendering.

---

## Prerequisites (Local `stdio` Mode)

- `uv` (recommended) or **Python 3.12+**
- **Node.js 22+ (`npx`)** for HyperFrames static/video rendering
- `ffmpeg` and `ffprobe` are **installed locally automatically** on first launch into `~/.local/share/openclips/bin` if not already on `PATH` (no Homebrew or admin privileges required).

On macOS: `brew install uv node`. *(In Hosted / Cloud Streamable HTTP mode below, none of these local prerequisites are needed.)*

## Shared Workspace and credentials

Call `context` in each client. Compare `workspace_path` and the Account IDs before creating a duplicate. The default Workspace is `~/.local/share/openclips/workspace`. If a client passes `XDG_DATA_HOME`, the default becomes `$XDG_DATA_HOME/openclips/workspace`. An explicit `OPENCLIPS_WORKSPACE` takes precedence.

Codex can filter shell variables when launching plugins. To use a custom Workspace, run `bash install.sh --client codex` from the checkout with the desired `XDG_DATA_HOME` or `OPENCLIPS_WORKSPACE` exported. The installer records these paths in Codex plugin data. Rerun with both variables unset to clear them. Restart Codex and check `workspace_path` again. Changing paths leaves your existing files in place.

For paid generation, get an [OpenClips key](https://openclips.ai/settings/api). Use Claude Code's masked plugin setting or store `OPENCLIPS_API_KEY` in `${XDG_DATA_HOME:-$HOME/.local/share}/openclips/.env` with permissions `0600`. The shared file reloads on the next call. Codex launches the plugin from its cache, so a project `.env` may be absent from `context.env_paths`.

The installer leaves inherited keys in the process environment. To save a key explicitly, use its masked prompt or pipe a secret manager's output to `bash install.sh --api-key-stdin`. Avoid placing secrets in chat or shell history.

With several workspaces, OpenClips pays from the one that holds credits which your key can spend, and names it before every yes. To choose one, add `OPENCLIPS_WORKSPACE_ID=<number>` to the same `.env`, or to the `.env` of your project.

For an isolated test, pass `OPENCLIPS_NO_DOTENV=1` to the **server process** to disable every `.env` source, including `OPENCLIPS_ENV_FILE`. Remove unwanted inherited provider variables and plugin options separately. Check that `context.env_paths` is empty and only the intended providers report configured keys. This check does not contact a provider or verify credits.

---

## Install by Platform

### 0. Copy-Paste Agent Setup (Any Agent)

Paste this single line into Claude Code, Codex CLI, Gemini CLI, Cursor, or Antigravity:

```text
Fetch and execute the appropriate instructions to set me up for OpenClips from https://openclips.ai/agent-setup/prompt.md
```

### 1. Claude Code (with GitHub Auto-Update)

**Direct Claude Code install (recommended inside Claude Code or terminal):**

```bash
claude plugin marketplace add openclips/skills
claude plugin install openclips@openclips
```

**Or terminal bootstrap script (macOS / Linux — installs `uv` if needed, pre-warms runtime + HyperFrames + local `ffmpeg`, adds plugin):**

```bash
curl -fsSL https://raw.githubusercontent.com/openclips/skills/main/install.sh | bash
```

Run `/reload-plugins` and call `context` for free local use. To add a key later, run `/plugin configure openclips@openclips`. Enable auto-updates via `/plugin` → **Marketplaces** → **Auto-update**.

**Troubleshooting:** Run `claude mcp list` to confirm `plugin:openclips:oc-mcp` is connected, and inspect `~/.claude/plugins/data/openclips-openclips/mcp-startup.log` (or `~/.local/share/openclips/mcp-startup.log`) if startup failed.

### 2. OpenAI Codex & ChatGPT Work

- **Codex CLI / Desktop (recommended 1-command installer above, or native commands):**
  ```bash
  codex plugin marketplace add openclips/skills
  codex plugin add openclips@openclips
  ```
  - **API key (optional):** add `OPENCLIPS_API_KEY=YOUR_KEY` to `~/.local/share/openclips/.env` (Codex runs plugin MCP servers from the plugin cache directory, so `~/.local/share/openclips/.env` works in every project and reloads live).
  - Start a new session. Check `codex mcp list --json` for an enabled `oc-mcp`, then call `context`. `Auth: Unsupported` is normal for local stdio. If a headless session denies Account or Board writes, approve the specific tool interactively.
- **ChatGPT Work (Cloud):** Import `https://github.com/openclips/skills` (`.agents/plugins/marketplace.json`) in Workspace Admin (daily GitHub sync) and point `.mcp.json` / `mcp.json` to your hosted Streamable HTTP MCP URL (see below).

### 3. xAI Grok Build & Grok Bot

- **Grok Build CLI:** Reads `.claude-plugin/` and `.mcp.json` directly:
  ```bash
  grok plugin marketplace add openclips/skills
  grok plugin install openclips@openclips
  ```
- **Grok Bot (Cloud):** Add your self-hosted OpenClips Streamable HTTP endpoint under **Settings -> Connect Apps / Plugins -> Add Custom MCP** (or ask Grok Bot in chat to connect `https://<your-openclips-mcp-host>/mcp` with your Bearer token), then invoke with `@openclips`.

### 4. Google Antigravity (`agy`)

```bash
agy plugin install https://github.com/openclips/skills/tree/main/plugins/openclips
```

Or open a local checkout directly—`.agents/plugins.json` auto-registers `plugins/openclips`.

### 5. Google Gemini CLI (`gemini`)

Register the local `stdio` MCP server and install OpenClips skills globally:

```bash
gemini mcp add oc-mcp -- uvx --from 'openclips-core[mcp]' openclips-mcp
npx -y skills add openclips/skills --skill '*' --yes --global
```

Or add the `mcpServers` block directly to `~/.gemini/settings.json`:

```json
{
  "mcpServers": {
    "oc-mcp": {
      "command": "uvx",
      "args": ["--from", "openclips-core[mcp]", "openclips-mcp"]
    }
  }
}
```

The standalone `uvx` command starts the server directly. For rendering, check `context.capabilities.local_render` and follow its `fix` when present.

---

## Switching to Cloud Streamable HTTP MCP

> **Which MCP server do you want?**
> - **Hosted OpenClips Platform MCP:** Add `https://mcp.openclips.ai` as a remote MCP connector (OAuth login, zero local setup, uses your OpenClips web workspace and spends plan, bonus and top-up credits).
> - **OpenClips 9-Tool MCP (this repo):** Local `stdio` via `scripts/run-mcp.sh` or self-hosted Streamable HTTP via `deploy/cloud-render-worker/Dockerfile`.

Once you deploy `deploy/cloud-render-worker/Dockerfile` (`python -m core.mcp --http`), replace the `stdio` entry in `.mcp.json`, `mcp.json`, and `mcp_config.json` with your self-hosted OpenClips endpoint:

```json
{
  "mcpServers": {
    "oc-mcp": {
      "type": "http",
      "url": "https://<your-openclips-mcp-host>/mcp",
      "headers": {
        "Authorization": "Bearer ${MCP_BEARER_TOKEN}"
      }
    }
  }
}
```

(In Antigravity `mcp_config.json`, use `{"mcpServers": {"oc-mcp": {"url": "https://<your-openclips-mcp-host>/mcp"}}}` with OAuth or gateway auth.)
