<p align="center">
  <a href="https://getyoutubetranscript.com">
    <img src="public/brand/logo.png" width="140" height="140" alt="GetYouTubeTranscript" />
  </a>
</p>

<h1 align="center">YouTube Transcript MCP Server for Claude, ChatGPT and Cursor</h1>

<p align="center">
  Give Claude, ChatGPT, Cursor or any MCP client the transcript of any YouTube video that has captions, plus YouTube search, channels, playlists, video details and comments. It is a hosted server: nothing to install, and no YouTube API key.<br/>
  API key <b>or</b> OAuth 2.1 sign-in. See <a href="https://getyoutubetranscript.com/pricing?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp">pricing</a> for plans and credits.
</p>

<p align="center">
  <a href="https://cursor.com/en/install-mcp?name=youtube-transcript&config=eyJ1cmwiOiJodHRwczovL2dldHlvdXR1YmV0cmFuc2NyaXB0LmNvbS9hcGkvbWNwIn0="><img alt="Install in Cursor" src="https://img.shields.io/badge/Cursor-Install_MCP-000000?style=for-the-badge&logo=cursor&logoColor=white"/></a>
  <a href="https://insiders.vscode.dev/redirect?url=vscode%3Amcp%2Finstall%3F%7B%22name%22%3A%22youtube-transcript%22%2C%22url%22%3A%22https%3A%2F%2Fgetyoutubetranscript.com%2Fapi%2Fmcp%22%7D"><img alt="Install in VS Code" src="https://img.shields.io/badge/VS_Code-Install_MCP-0098FF?style=for-the-badge&logo=visualstudiocode&logoColor=white"/></a>
  <a href="https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=GetYouTubeTranscript&connectorUrl=https%3A%2F%2Fgetyoutubetranscript.com%2Fapi%2Fmcp%3Fsignin%3D1"><img alt="Add to Claude" src="https://img.shields.io/badge/Claude-Add_connector-D97757?style=for-the-badge&logo=claude&logoColor=white"></a>
  <a href="https://kiro.dev/launch/mcp/add?name=youtube-transcript&amp;config=%7B%22url%22%3A%22https%3A%2F%2Fgetyoutubetranscript.com%2Fapi%2Fmcp%22%2C%22disabled%22%3Afalse%2C%22autoApprove%22%3A%5B%5D%7D"><img alt="Add to Kiro" src="https://kiro.dev/images/add-to-kiro.svg" height="28"/></a>
</p>

<p align="center">
  <a href="https://getyoutubetranscript.com"><img src="https://img.shields.io/badge/Website-getyoutubetranscript.com-FF3B00?style=for-the-badge" alt="Website"/></a>
  <a href="https://getyoutubetranscript.com/docs"><img src="https://img.shields.io/badge/Docs-API_Reference-06B6D4?style=for-the-badge&logo=readthedocs&logoColor=white" alt="Docs"/></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-4CAF50?style=for-the-badge" alt="MIT License"/></a>
  <a href="https://glama.ai/mcp/servers/tubeagentkit/youtube-mcp"><img src="https://glama.ai/mcp/servers/tubeagentkit/youtube-mcp/badges/score.svg" alt="tubeagentkit/youtube-mcp MCP server" height="28"/></a>
  <a href="https://github.com/NipunaRanasinghe/awesome-ai-agents/blob/main/EMERGING.md"><img src="https://img.shields.io/badge/Emerging_in-Awesome_AI_Agents-0969da?style=for-the-badge" alt="Emerging in Awesome AI Agents"/></a>
</p>

Nineteen tools, one hosted endpoint, no local install, for Claude, ChatGPT, Cursor, VS Code, Windsurf, and 15+ other MCP-compatible clients.

```
https://getyoutubetranscript.com/api/mcp
```

**Connect without an API key:** in ChatGPT, add that address as a custom connector and sign in. In the Claude app, add it with `?signin=1` at the end ([steps](#connect-the-claude-app)), so Claude asks you to sign in. In Claude Code, run the line below, then type `/mcp` and sign in.

```sh
claude mcp add --transport http youtube-transcript https://getyoutubetranscript.com/api/mcp
```

**Or let your coding agent set it up.** Paste this into Claude Code, Codex, Cursor or another agent that can run commands:

```text
Add the GetYouTubeTranscript MCP server to this app, for all my projects.
If you are Claude Code, run:
claude mcp add --scope user --transport http youtube-transcript https://getyoutubetranscript.com/api/mcp
In any other app, follow https://github.com/tubeagentkit/youtube-mcp#quick-install
Then tell me how to sign in through my browser in this app, and whether I need to restart it.
Don't ask me to paste an API key into the chat.
```

Every other client is under [Quick Install](#quick-install).

**Quick taste:**

```txt
Read the transcripts of the last five uploads on @veritasium and tell me which
ones mention Einstein. Quote the line and link to the moment.
```

What came back in Claude Code on January 2, 2027 (shortened):

> Three of the five mention Einstein.
>
> - *I finally saw quantum physics with my own eyes*, [36:29](https://www.youtube.com/watch?v=KfODG5REyss&t=2189s): "And the author of that forgotten paper was none other than Albert Einstein."
> - *Randomness is a lie*, [36:05](https://www.youtube.com/watch?v=uXuQF_PPg5U&t=2165s): "God does not play dice with the universe."
> - *Are Rogue Waves Real?*, [24:23](https://www.youtube.com/watch?v=WbM7GP7QoEM&t=1463s): only names him in "Bose-Einstein condensates".

The agent called `get_channel_latest_videos` once and `get_youtube_transcript` five times on its own: 6 credits, no code on your side.

---

## At a glance

| Question | Answer |
|---|---|
| Where does it run? | On our server. Nothing to install. A [local version](#run-locally-stdio) is in this repo too |
| Do I need a YouTube API key or a Google Cloud project? | No |
| Do I need an account? | Yes, a GetYouTubeTranscript account. Sign in through your AI app, or use an API key |
| What does it cost? | Most calls use 1 credit and failed calls use none. Plans are on the [pricing page](https://getyoutubetranscript.com/pricing?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp) |
| What if a video has no captions? | [`create_ai_transcript`](#2-create_ai_transcript) makes a transcript from the audio, for videos up to 4 hours |
| Can Claude or ChatGPT read YouTube comments with it? | Yes, on any public video with comments turned on: the top comments with likes and reply counts, then more pages, and up to 10 replies under a comment |
| Can it change my YouTube channel? | No. It never asks for access to your channel, and it can't upload, edit or comment |
| What can't it read? | Private videos, and what is shown on screen without being said |
| License | MIT for the code in this repo. The hosted service is a paid product |

---

## Why this MCP

|  | This MCP | Typical single-purpose YouTube MCP |
|---|---|---|
| Hosting | ✅ Remote (no local install, no build step) | ❌ Local stdio process to manage |
| Tools | ✅ 19 (transcripts, AI transcripts, translation, search, channels, channel growth history, playlists, video details, comments, related videos, dislikes, credits) | ❌ Usually 1 (transcript only) |
| YouTube search (video *and* channel) | ✅ Yes | ❌ No |
| Full channel upload history, paginated | ✅ Yes | ❌ No |
| In-channel search | ✅ Yes | ❌ No |
| Auth | ✅ API key **and** OAuth 2.1 (DCR + CIMD) | ❌ Usually neither |
| Agent-friendly errors | ✅ Stable error codes, human-readable messages | ❌ Bare HTTP codes |

### What the official YouTube Data API can't do

Video details, comments, playlists and channel uploads are available from the official API too. This is what is missing there:

| You want | Official YouTube Data API | This MCP |
|---|---|---|
| Transcript of someone else's video | Caption download works only for the video's owner | `get_youtube_transcript`, any public video with captions |
| The speaker's own words, not a dub or a translation | Captions only for the video's owner | `get_youtube_transcript` with `language: "original"`, when YouTube marks the spoken language |
| Transcript in another language | Only the tracks the creator uploaded | `translate`, with timestamps kept aligned |
| Related videos | Endpoint removed in 2023 | `get_related_videos` |
| Dislike count | Hidden since 2021 | `get_video_dislikes` (community estimates) |
| Community posts | No endpoint | `list_channel_posts` |
| Channel growth over time | Current totals only, no history | `get_channel_history` (one point per day from the first lookup) |
| Many searches | 10,000 quota units a day, 100 per search: about 100 searches | 1 credit per search page |

The bundled [`youtube` skill](skills/youtube/SKILL.md) also teaches the agent how to cite moment links, read the transcript header, handle each error code and keep large transcripts out of its answer.

---

## Quick Install

> **Requirements:** a [getyoutubetranscript.com](https://getyoutubetranscript.com/?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp) account ([sign up](https://getyoutubetranscript.com/?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp); see [pricing](https://getyoutubetranscript.com/pricing?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp) for plans and credits) and an API key from your [dashboard](https://getyoutubetranscript.com/dashboard?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp) — **or** just connect via OAuth and skip the key entirely (see [Authentication](#authentication) below).

> **Tip:** clients that support MCP OAuth can skip the `headers` block in the snippets below and sign in through the browser instead.

> **Tip:** to stop repeating "use the transcript tool", add a standing instruction to your client's rules or custom instructions, for example: *"When I share a YouTube link, fetch its transcript with the youtube-transcript MCP before answering."*

**One command for several apps.** [add-mcp](https://github.com/neon-solutions/add-mcp), an open-source installer by Neon, adds this server to the AI apps you pick (Claude Code, Codex, Cursor, VS Code, OpenCode, Gemini CLI and more):

```sh
npx add-mcp 'https://getyoutubetranscript.com/api/mcp?signin=1' -g
```

Then sign in through your browser, once per app. In Claude Code type `/mcp`, in Codex run `codex mcp login getyoutubetranscript`, in OpenCode run `opencode mcp auth getyoutubetranscript`, in Gemini CLI type `/mcp auth getyoutubetranscript`. Without `-g` the server is added to the current project only.

Or set up one app by hand:

<details>
<summary><b>Claude Code (CLI)</b></summary>

Sign in through your browser, no API key:

```sh
claude mcp add --transport http youtube-transcript https://getyoutubetranscript.com/api/mcp
claude mcp login youtube-transcript
```

Or with an API key:

```sh
claude mcp add --transport http youtube-transcript https://getyoutubetranscript.com/api/mcp --header "Authorization: Bearer YOUR_API_KEY"
```

[Claude Code guide, with signing in over SSH and what to ask](https://getyoutubetranscript.com/integrations/claude-code?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)

</details>

<details>
<summary><b>Gemini CLI</b></summary>

Install the extension in your terminal, no API key:

```bash
gemini extensions install https://github.com/tubeagentkit/youtube-mcp
```

Then start `gemini` in a folder you trust and sign in. Your browser opens our sign-in page:

```text
/mcp auth youtube-transcript
```

The sign-in needs a browser on the same computer. Over SSH, add the server with an API key instead: [Gemini CLI guide](https://getyoutubetranscript.com/integrations/gemini-cli?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp).

</details>

<details>
<summary><b>Codex CLI</b></summary>

One command, no API key. Codex opens your browser so you can sign in:

```sh
codex mcp add youtube-transcript --url https://getyoutubetranscript.com/api/mcp
```

`codex mcp list` should then show `OAuth`. If it shows `Not logged in`, run `codex mcp login youtube-transcript`.

On a machine without a browser, set your API key as `GYT_API_KEY` and add the server with it:

```sh
codex mcp add youtube-transcript --url https://getyoutubetranscript.com/api/mcp --bearer-token-env-var GYT_API_KEY
```

[Codex guide, with adding it to one project only](https://getyoutubetranscript.com/integrations/codex?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)

</details>

<a id="connect-the-claude-app"></a>
<details>
<summary><b>Claude Desktop / Claude Web (OAuth)</b></summary>

1. Open **[Add to Claude](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=GetYouTubeTranscript&connectorUrl=https%3A%2F%2Fgetyoutubetranscript.com%2Fapi%2Fmcp%3Fsignin%3D1)**: Claude shows its form with the address filled in. Or open it yourself: **Customize > Connectors** → **+ Add** → **Add custom connector**
2. Check that the address is exactly `https://getyoutubetranscript.com/api/mcp?signin=1` and click **Continue**. The `?signin=1` at the end makes Claude ask you to sign in.
3. Claude shows **OAuth** as the sign-in method. Click **Add**, sign in, and click **Allow**. No API key needed.

[Claude guide, with example questions](https://getyoutubetranscript.com/integrations/claude?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)

</details>

<details>
<summary><b>Cursor (now Grok Build)</b></summary>

Cursor was renamed Grok Build on November 30, 2026. The desktop app still reads `~/.cursor/mcp.json`. Leave out the `headers` line to sign in through your browser instead of using a key:

```json
{
  "mcpServers": {
    "youtube-transcript": {
      "url": "https://getyoutubetranscript.com/api/mcp",
      "headers": { "Authorization": "Bearer YOUR_API_KEY" }
    }
  }
}
```

[Cursor guide, with a one-click install button](https://getyoutubetranscript.com/integrations/cursor?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)

</details>

<details>
<summary><b>Grok Build TUI (terminal)</b></summary>

```sh
grok mcp add --transport http youtube-transcript https://getyoutubetranscript.com/api/mcp
grok mcp login youtube-transcript
```

The second command opens your browser to sign in. `grok mcp doctor` checks the connection.

</details>

<details>
<summary><b>VS Code</b></summary>

Create `.vscode/mcp.json`:

```json
{
  "servers": {
    "youtube-transcript": {
      "type": "http",
      "url": "https://getyoutubetranscript.com/api/mcp",
      "headers": { "Authorization": "Bearer YOUR_API_KEY" }
    }
  }
}
```

Leave out the `headers` line to sign in through your browser instead: VS Code asks the first time a tool runs.

[VS Code guide, with a one-click install button](https://getyoutubetranscript.com/integrations/vscode?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)

</details>

<details>
<summary><b>ChatGPT</b></summary>

`Plugins` → `+` → `Add custom MCP server`, enter the URL `https://getyoutubetranscript.com/api/mcp`, choose OAuth and sign in. No Developer Mode needed. On ChatGPT web. OpenAI's [pricing page](https://chatgpt.com/pricing/) includes creating plugins on Go, Plus and Pro, not on Free (read 30 December 2026); its [help article](https://help.openai.com/en/articles/12584461-developer-mode-and-mcp-apps-in-chatgpt) names Business, Enterprise and Edu, where an admin may have to add it.

[ChatGPT guide, with what to do when the connection stops working](https://getyoutubetranscript.com/integrations/chatgpt?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)

</details>

<details>
<summary><b>Google Antigravity</b></summary>

In the app: `Plugins` → `Installed` → `MCP Servers` → `Add MCP Server` → `+ Custom`, paste `https://getyoutubetranscript.com/api/mcp`, then click **Authenticate**.

In the CLI, run this, then type `/mcp` and choose **Authenticate**. After you click Allow in the browser, copy the code it shows and paste it back into Antigravity:

```sh
agy mcp add youtube-transcript https://getyoutubetranscript.com/api/mcp
```

Or skip the browser and use an API key:

```sh
agy mcp add -H "Authorization: Bearer YOUR_API_KEY" youtube-transcript https://getyoutubetranscript.com/api/mcp
```

[Step-by-step Antigravity guide](https://getyoutubetranscript.com/integrations/antigravity?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)
</details>

<details>
<summary><b>OpenCode</b></summary>

Add the server, then sign in through your browser. No API key needed.

**OpenCode 2:**

```bash
opencode mcp add youtube-transcript --global --url https://getyoutubetranscript.com/api/mcp
opencode mcp auth youtube-transcript
```

**OpenCode 1** (it does not know `--global` and already saves the server for every project):

```bash
opencode mcp add youtube-transcript --url https://getyoutubetranscript.com/api/mcp
opencode mcp auth youtube-transcript
```

**With an API key instead:** set it as `GYT_API_KEY` in the environment OpenCode runs in, then:

```bash
opencode mcp add youtube-transcript --url https://getyoutubetranscript.com/api/mcp --header 'Authorization=Bearer {env:GYT_API_KEY}'
```

[Step-by-step OpenCode guide](https://getyoutubetranscript.com/integrations/opencode?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)
</details>

<details>
<summary><b>Hermes Agent</b></summary>

```sh
hermes mcp add youtube-transcript --url https://getyoutubetranscript.com/api/mcp --auth oauth
```

Open the sign-in link Hermes shows, then start a new session. There is also a [plugin with four skills](https://github.com/tubeagentkit/youtube-transcript-hermes-plugin), which uses an API key.

[Step-by-step Hermes Agent guide](https://getyoutubetranscript.com/integrations/hermes-agent?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)
</details>

<details>
<summary><b>Kiro (IDE and CLI)</b></summary>

Add to `~/.kiro/settings/mcp.json` (both read this file), or to `.kiro/settings/mcp.json` for one project:

```json
{
  "mcpServers": {
    "youtube-transcript": {
      "url": "https://getyoutubetranscript.com/api/mcp",
      "headers": { "Authorization": "Bearer YOUR_API_KEY" }
    }
  }
}
```

[Step-by-step Kiro guide](https://getyoutubetranscript.com/integrations/kiro?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)
</details>

<details>
<summary><b>Open WebUI</b></summary>

As an administrator, open **Settings > Integrations**, click **+** next to **Connectors** under **Tools** and choose **MCP**. Enter:

- **URL:** `https://getyoutubetranscript.com/api/mcp`
- **Auth:** `Bearer`, with your API key as the **Key**
- **Connection ID:** `youtube`

Save, then switch the server on under **+ > Tools** in a chat. Test with a real request such as "use get_credits": **Verify Connection** also passes with a wrong key, because the tool list is public.

[Open WebUI guide, with a separate sign-in for each user](https://getyoutubetranscript.com/integrations/open-webui?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)
</details>

<details>
<summary><b>Goose</b></summary>

Try it in one session. Your browser opens to sign in, and no key is needed:

```bash
goose session --with-streamable-http-extension "https://getyoutubetranscript.com/api/mcp"
```

To keep it, run `goose configure`, choose **Add Extension**, then **Remote Extension (Streamable HTTP)**, and enter the same URL.

[Goose guide, with the API key version for config.yaml](https://getyoutubetranscript.com/integrations/goose?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)

</details>

<details>
<summary><b>Microsoft Copilot Studio</b></summary>

In your agent, go to **Tools**, **Add a tool**, **New tool**, **Model Context Protocol**, and enter:

- Server URL: `https://getyoutubetranscript.com/api/mcp`
- Authentication: API key, type Header, header name `x-api-key`

Then create a connection, paste your key, and select **Add to agent**.

[Copilot Studio guide, with instructions to paste into your agent](https://getyoutubetranscript.com/integrations/copilot-studio?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)

</details>

<details>
<summary><b>LM Studio</b></summary>

LM Studio 0.3.17 or later. In the **Program** tab, click **Install**, then **Edit mcp.json**:

```json
{
  "mcpServers": {
    "youtube-transcript": {
      "url": "https://getyoutubetranscript.com/api/mcp",
      "headers": { "Authorization": "Bearer YOUR_API_KEY" }
    }
  }
}
```

[LM Studio guide, with context sizes for long videos](https://getyoutubetranscript.com/integrations/lm-studio?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)
</details>

<details>
<summary><b>Windsurf</b></summary>

Add to `~/.codeium/windsurf/mcp_config.json`:

```json
{
  "mcpServers": {
    "youtube-transcript": {
      "serverUrl": "https://getyoutubetranscript.com/api/mcp",
      "headers": { "Authorization": "Bearer YOUR_API_KEY" }
    }
  }
}
```

</details>

<details>
<summary><b>Cline</b></summary>

```json
{
  "mcpServers": {
    "youtube-transcript": {
      "url": "https://getyoutubetranscript.com/api/mcp",
      "type": "streamableHttp",
      "headers": { "Authorization": "Bearer YOUR_API_KEY" }
    }
  }
}
```

[Cline guide, with where its MCP settings are](https://getyoutubetranscript.com/integrations/cline?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)

</details>

<details>
<summary><b>Zed</b></summary>

```json
{
  "context_servers": {
    "youtube-transcript": {
      "source": "remote",
      "url": "https://getyoutubetranscript.com/api/mcp",
      "headers": { "Authorization": "Bearer YOUR_API_KEY" }
    }
  }
}
```

</details>

<details>
<summary><b>Roo Code</b></summary>

```json
{
  "mcpServers": {
    "youtube-transcript": {
      "type": "streamable-http",
      "url": "https://getyoutubetranscript.com/api/mcp",
      "headers": { "Authorization": "Bearer YOUR_API_KEY" }
    }
  }
}
```

</details>

<details>
<summary><b>Amp</b></summary>

```sh
amp mcp add youtube-transcript https://getyoutubetranscript.com/api/mcp --header "Authorization: Bearer YOUR_API_KEY"
```

</details>

<details>
<summary><b>Augment Code</b></summary>

```json
"augment.advanced": {
  "mcpServers": [
    {
      "name": "youtube-transcript",
      "url": "https://getyoutubetranscript.com/api/mcp",
      "headers": { "Authorization": "Bearer YOUR_API_KEY" }
    }
  ]
}
```

</details>

<details>
<summary><b>Kilo Code</b></summary>

In `.kilocode/mcp.json`:

```json
{
  "mcpServers": {
    "youtube-transcript": {
      "type": "streamable-http",
      "url": "https://getyoutubetranscript.com/api/mcp",
      "headers": { "Authorization": "Bearer YOUR_API_KEY" }
    }
  }
}
```

</details>

<details>
<summary><b>JetBrains AI Assistant</b></summary>

`Settings` → `Tools` → `AI Assistant` → `MCP`:

```json
{
  "mcpServers": {
    "youtube-transcript": {
      "url": "https://getyoutubetranscript.com/api/mcp",
      "headers": { "Authorization": "Bearer YOUR_API_KEY" }
    }
  }
}
```

</details>

### 30-second example

```txt
Summarize this video for me: https://youtu.be/dQw4w9WgXcQ
```

The agent calls `get_youtube_transcript` and summarizes the result. If you connected via OAuth, there's no key to configure at all — just approve the connection once.

---

## Install as an Agent Plugin

This repo root is also an [Agent Plugins 1.0.0](https://agent-plugins.org/specification) package. It bundles the MCP server with a `youtube` skill that tells the agent which tool to use when, what each one costs, and how to avoid wasting credits.

```text
plugin.json                # plugin manifest
mcp.json                   # hosted MCP server (streamable-http, OAuth, no key in the file)
skills/youtube/SKILL.md    # when and how to use the 19 tools
```

In VS Code, run **Chat: Install Plugin From Source** and paste `https://github.com/tubeagentkit/youtube-mcp`. Other clients that support Agent Plugins can point at this repo or a local clone. For Cursor there is a separate [plugin repo](https://github.com/tubeagentkit/youtube-transcript-cursor-plugin).

The package holds no credentials. Check the manifests against the published schemas yourself:

```sh
curl -sO https://agent-plugins.org/schemas/1.0.0/plugin.schema.json
curl -sO https://agent-plugins.org/schemas/1.0.0/mcp.schema.json
npx ajv-cli@5 validate --spec=draft2020 -s plugin.schema.json -d plugin.json
npx ajv-cli@5 validate --spec=draft2020 -s mcp.schema.json -d mcp.json
```

### ChatGPT and Codex

The same `plugin.json` carries the ChatGPT/Codex plugin directory listing under `extensions.com.openai` (other clients ignore it). `scripts/build-openai-zip.sh` checks it against OpenAI's field limits and builds the upload ZIP in `dist/`, with only `plugin.json`, `mcp.json`, `skills/` and `assets/`.

---

## Run locally (stdio)

Prefer a local process? [`server/`](./server) is an open-source stdio MCP server with the same features in 18 tools (AI transcripts are a `mode` of `get_youtube_transcript` there), built on the official MCP TypeScript SDK. It calls the public [REST API](https://getyoutubetranscript.com/docs?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp) with your API key.

```sh
git clone https://github.com/tubeagentkit/youtube-mcp
npm install --prefix youtube-mcp/server
```

Then point your client at it, e.g. Claude Desktop / Cursor:

```json
{
  "mcpServers": {
    "youtube-transcript": {
      "command": "node",
      "args": ["/absolute/path/to/youtube-mcp/server/index.js"],
      "env": { "GYT_API_KEY": "sk_live_your_key_here" }
    }
  }
}
```

Or run it in Docker, from the cloned folder:

```sh
docker build -t youtube-mcp .
docker run -i --rm -e GYT_API_KEY=sk_live_your_key_here youtube-mcp
```

Live integration test (uses only free tools): `GYT_API_KEY=sk_live_... npm test --prefix server`

---

## Authentication

### API Key

Universal, works with every MCP client. Get one at the [dashboard](https://getyoutubetranscript.com/dashboard?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp) (see [pricing](https://getyoutubetranscript.com/pricing?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp) for plans and credits), then send it as a Bearer token:

```json
"headers": { "Authorization": "Bearer sk_live_your_key_here" }
```

### OAuth 2.1

No manual key management — sign in via browser, the server handles the rest.

- **Dynamic Client Registration (DCR):** supported for clients that self-register at connect time (Claude Desktop/Web, ChatGPT, and most others).
- **Client ID Metadata Documents (CIMD):** supported per the current MCP spec (2026-07-28) for clients that host their own metadata document — the more modern alternative to DCR, no shared secret required.
- First connection opens a consent screen showing exactly what access is being granted; approve once and you're connected.

Both methods issue a token scoped and audience-bound to this specific MCP server — it can't be replayed against any other API.

---

## Available Tools

All nineteen tools are exposed automatically once you connect. **1 credit = 1 successful request**, except AI transcripts (3 credits per minute of video). Failed or rate-limited calls never consume credits.

### 1. `get_youtube_transcript`

Fetch the full transcript for a YouTube video, plus its title/author/thumbnail metadata.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `video_url` | string | **required** | YouTube URL (full or short) or an 11-character video ID |
| `language` | string | optional | Language code, e.g. `en`, `es`. Defaults to `en`. `original` returns the captions in the language spoken, when YouTube marks it |
| `send_metadata` | boolean | optional | Include title/author/thumbnail. Defaults to `true` |
| `timestamps` | boolean | optional | One line per caption, each starting with its `[m:ss]` start time (`[h:mm:ss]` past an hour). Defaults to `false` (one block of text) |
| `translate` | string | optional | Language code to machine-translate the transcript into, e.g. `es`, `zh-CN`. Timestamps stay aligned, and the header gains `## Translated to: es (machine translation)` |

**Cost:** 1 credit, with or without `timestamps` or `translate`. A video without captions returns an error: use `create_ai_transcript` for it.

**Videos that are not in English:** the default returns English when the video has it, which can be a translation or a dub. A Spanish TEDx talk (`NPE7i8wuupk`) comes back in English by default and in Spanish with `language: "original"`. The `## Language:` line in the answer always names the track you got.

### 2. `create_ai_transcript`

Make an AI speech-to-text transcript from a video's audio, for videos without captions.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `video_url` | string | **required** | YouTube URL (full or short) or an 11-character video ID |
| `language` | string | optional | The language spoken. Defaults to the video's own audio language |
| `mode` | string | optional | `auto` (default): captions if the video has any, otherwise an AI transcript. `generate`: always an AI transcript |
| `send_metadata` | boolean | optional | Include title/author. Defaults to `true` |
| `timestamps` | boolean | optional | One line per segment, each starting with its `[m:ss]` start time. Defaults to `false` |

**Cost:** 3 credits per minute of video (rounded up, minimum 3), for videos up to 4 hours; 1 credit when `auto` finds captions. Reading your own AI transcript again within 24 hours costs 0, and credits are refunded automatically if generation fails. Live and upcoming streams are refused.

AI transcripts are labeled `## Source: AI speech-to-text transcript` in the header, with the credits the call took. A long video may answer with a `job_id` instead of text while the transcript is being made: poll it with `get_transcript_job`.

### 3. `get_transcript_job` <sub>· **FREE**</sub>

Status or result of an AI transcript job that `create_ai_transcript` answered with a `job_id`. Returns the transcript when done, says it is still running otherwise (call again in about 5 seconds), or the error if it failed (credits are refunded then). Only jobs started by your account can be read; jobs are kept 7 days.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `job_id` | string | **required** | The `job_id` returned by `create_ai_transcript` |
| `send_metadata` | boolean | optional | Include title/author. Defaults to `true` |
| `timestamps` | boolean | optional | One line per segment, each starting with its `[m:ss]` start time. Defaults to `false` |

**Cost:** Free. The credits were taken when the job started.

### 4. `get_transcript_languages`

List the caption languages a video offers, creator-uploaded or auto-generated, and which one a default request returns.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `video_url` | string | **required** | YouTube URL (full or short) or an 11-character video ID |

An empty list means the video has captions turned off. Not needed for an ordinary transcript request: `get_youtube_transcript` already reports the language it returned.

**Cost:** 1 credit.

### 5. `search_youtube`

Search YouTube for videos or channels, paginated.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `query` | string | required unless `continuation` set | Search query |
| `search_type` | `"video"` \| `"channel"` | optional | Defaults to `"video"` |
| `continuation` | string | optional | Opaque token from a previous response — fetches the next page |

**Cost:** 1 credit/page.

### 6. `get_channel_latest_videos`

Get a channel's metadata plus its most recent uploads.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `channel` | string | **required** | `@handle`, channel URL, or `UC…` channel ID |

**Cost:** 1 credit.

### 7. `search_channel_videos`

Search within one specific channel's videos.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `channel` | string | required unless `continuation` set | `@handle`, channel URL, or `UC…` ID |
| `query` | string | required unless `continuation` set | Query to search within the channel |
| `continuation` | string | optional | Opaque token — fetches the next page |

**Cost:** 1 credit/page.

### 8. `list_channel_videos`

List a channel's uploads beyond its latest videos: older episodes, its most popular videos, its Shorts, or its past live streams.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `channel` | string | required unless `continuation` set | `@handle`, channel URL, or `UC…` ID |
| `tab` | string | optional | `videos` (default), `shorts`, or `streams` (the Live tab). First page only |
| `sort` | string | optional | `latest` (default), `popular`, or `oldest`. First page only |
| `continuation` | string | optional | Opaque token — fetches the next page |

**Cost:** 1 credit/page.

### 9. `list_channel_playlists`

List the playlists a channel has published. Pass a playlist's `id` to `list_playlist_videos` to see its videos.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `channel` | string | required unless `continuation` set | `@handle`, channel URL, or `UC…` ID |
| `continuation` | string | optional | Opaque token — fetches the next page |

**Cost:** 1 credit/page.

### 10. `list_channel_posts`

List a channel's community posts: text, links, likes, comments and any attached image.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `channel` | string | required unless `continuation` set | `@handle`, channel URL, or `UC…` ID |
| `continuation` | string | optional | Opaque token — fetches the next page |

**Cost:** 1 credit/page.

### 11. `get_related_videos`

The videos YouTube suggests next to a video, each with title, video ID, link, channel, views, age and length.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `video_url` | string | **required** | YouTube URL (full or short) or an 11-character video ID |

**Cost:** 1 credit.

### 12. `get_channel_banner`

A channel's uncropped banner, every crop size YouTube serves, and its avatar. `has_banner` is `false` when the channel has none.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `channel` | string | **required** | `@handle`, channel URL, or `UC…` ID |

**Cost:** 1 credit.

### 13. `get_channel_about`

A channel's About panel: exact lifetime views, exact video count, subscribers, join date (`YYYY-MM-DD`, as YouTube shows it in UTC), country and the creator's links. Numbers are `null` when YouTube hides them.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `channel` | string | **required** | `@handle`, channel URL, or `UC…` ID |

**Cost:** 1 credit.

### 14. `get_channel_history`

A channel's daily subscribers, lifetime views and video count, one point per UTC day, oldest first. History starts the first time anyone looks the channel up on getyoutubetranscript.com: for a channel not tracked before, this call records today's numbers as the first point and starts tracking it.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `channel` | string | **required** | `@handle`, channel URL, or `UC…` ID |
| `days` | integer | optional | How many days back to return, 1-3650 (default 365) |

**Cost:** 1 credit.

### 15. `get_video_dislikes`

A video's likes, dislikes, star rating and view count. YouTube no longer publishes dislikes, so these are estimates.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `video_url` | string | **required** | YouTube URL (full or short) or an 11-character video ID |

**Cost:** 1 credit.

### 16. `get_video_details`

A video's title, description, channel and subscriber count, views, likes, upload date, length, thumbnails and tags. `views` is exact; `likes` and `subscribers` are the rounded labels YouTube shows ("19M").

| Parameter | Type | Required | Description |
|---|---|---|---|
| `video_url` | string | **required** | YouTube URL (full or short) or an 11-character video ID |

**Cost:** 1 credit.

### 17. `get_video_comments`

A page of a video's top comments: text, commenter, likes, reply count and age. For the next page, call again with the same `video_url` plus `continuation`. To read the first replies to a comment (up to 10), pass its `replies_next_page_token` as `continuation`. Paging returns most comments, not every single one (260 of 282 in our test on three videos, 30 December 2026).

| Parameter | Type | Required | Description |
|---|---|---|---|
| `video_url` | string | **required** | YouTube URL (full or short) or an 11-character video ID |
| `continuation` | string | optional | Opaque token from the previous page; send it with the same `video_url` |

**Cost:** 1 credit/page.

### 18. `list_playlist_videos`

Get every video in a YouTube playlist.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `playlist` | string | required unless `continuation` set | Playlist URL or ID |
| `continuation` | string | optional | Opaque token — fetches the next page |

**Cost:** 1 credit/page.

### 19. `get_credits` <sub>· **FREE**</sub>

Check the remaining credit balance for your key/account. No parameters.

**Cost:** Free.

---

## Use Cases & Prompts

| Use Case | Example Prompt |
|---|---|
| 📝 **Summarize a video** | "Summarize the key points from this video: [URL]" |
| 🔍 **Research a topic** | "Search YouTube for the 5 most-watched videos on neural radiance fields; summarize each." |
| 🧠 **Study notes** | "Create study notes from this MIT lecture series playlist: [PLAYLIST URL]" |
| 📡 **Monitor a creator** | "Each morning, list new uploads from @hubermanlab and tell me which to watch." |
| 🏛️ **Build a content database** | "Pull every video from @veritasium and store title + transcript." |
| 🎯 **Channel research** | "Search inside @MKBHD for any video about [topic] and summarize the takeaways." |
| ✍️ **Repurpose content** | "Turn this video into a 1,500-word blog post: [URL]" |
| 🎙️ **Video without captions** | "This video has no captions. Make an AI transcript of it: [URL]" |
| 🌍 **Translate a video** | "Give me this talk in Spanish with timestamps: [URL]" |
| 💬 **Audience reaction** | "What do viewers think of this video? Quote the top comments: [URL]" |

### A daily digest of the channels you follow

Claude can run a prompt on a schedule and use this server while it does. In Claude, click **Scheduled** in the left sidebar, then **New** and **Set up manually**. Paste this under **Instructions** with your own channels, keep **Daily**, pick a time and click **Create**:

```text
Use GetYouTubeTranscript. List the newest videos from @TED, @veritasium
and @3blue1brown. For each one published in the past 24 hours, get the
transcript and write three bullet points with timestamps and a link to
the video. If there is nothing new, say so in one line. If a tool says my
credits are low or used up, tell me in the first line.
```

Each run uses one credit per channel checked and one per transcript. Three channels every day come to about 90 credits a month plus one per new video; the smallest paid plan has 1,000 a month.

In Claude Code, type `/schedule every day at 8am:` followed by the same text. These tasks run in the cloud and use the connectors on your Claude account, not a server you added with `claude mcp add`, which is saved on your computer. Add GetYouTubeTranscript as a connector on claude.ai first ([Claude Code docs](https://code.claude.com/docs/en/routines)).

Scheduled tasks use connectors without asking you each time. Only a tool you set to always need approval can pause a run or be left out of it. Scheduled tasks are part of Claude's paid plans and run while your computer is asleep ([Claude Help](https://support.claude.com/en/articles/13854387-schedule-recurring-tasks-in-claude-cowork)). [More on Claude](https://getyoutubetranscript.com/integrations/claude?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp).

---

## Pricing & Rate Limits

Plans, prices and credits are on the [pricing page](https://getyoutubetranscript.com/pricing?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp). Rate limits per plan are in the [API docs](https://getyoutubetranscript.com/docs?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp).

- **1 credit** = 1 successful request. Failed/rate-limited requests don't consume credits.
- **AI transcripts** (`create_ai_transcript`) cost 3 credits per minute of video, rounded up, minimum 3.
- `get_credits` and `get_transcript_job` are free.
- [Manage billing →](https://getyoutubetranscript.com/dashboard?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)

---

## Troubleshooting

<details>
<summary><b>Authentication errors (401)</b></summary>

- If using an API key: confirm it starts with `sk_live_` and has no extra whitespace
- If using OAuth: try disconnecting and reconnecting the connector
- Confirm the key/connection is still active in your [dashboard](https://getyoutubetranscript.com/dashboard?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)
</details>

<details>
<summary><b>No credits (402)</b></summary>

Check your balance and pick a plan at the [dashboard](https://getyoutubetranscript.com/dashboard?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp). Subscribers can also buy top-ups there.
</details>

<details>
<summary><b>Video not available (404)</b></summary>

- The video may not have captions enabled: use `create_ai_transcript` for an AI transcript
- It may be private, age-restricted, or region-locked
- Confirm it plays in a real browser first
</details>

<details>
<summary><b>Rate limiting (429)</b></summary>

Back off and retry after a short delay — don't hammer it in a tight loop.
</details>

<details>
<summary><b>OAuth connection issues</b></summary>

- **Claude never asked you to sign in and every tool call fails:** remove the connector and add it again with `?signin=1` at the end of the address ([steps](#connect-the-claude-app))
- Clear cookies for getyoutubetranscript.com and retry
- Ensure popup/redirect blockers aren't interfering with the consent screen
- If your client supports both DCR and CIMD, try the other registration method
</details>

---

## Verification

This repo contains the MIT-licensed source of the local stdio MCP server in [`server/`](./server)
(tool definitions, input validation, API calls, error mapping), plus the manifests for the
hosted endpoint. The hosted endpoint and the REST API behind both are run by
getyoutubetranscript.com and are not open source. To check either one yourself:

- **Run the local server's live test** — `GYT_API_KEY=sk_live_... npm test --prefix server`
  starts `server/index.js` over stdio, lists all 18 tools, and calls the free ones.
- **Run the offline smoke test** — `npm run smoke --prefix server` starts the same server and
  checks its tool list without an API key. CI runs it on every pull request.
- **Run [`verify.js`](./verify.js) against the hosted endpoint** — zero dependencies, zero auth required:
  ```sh
  node verify.js
  ```
  It performs the real MCP handshake (`initialize` then `tools/list`) against the live
  endpoint and prints the server's actual response and the names of all 19 tools.
  Tool *discovery* is public; only tool *calls* require an API key or OAuth token (see
  [Authentication](#authentication)).
- **Independently verified by four third-party MCP directories**, each of which connected
  to the live endpoint and confirmed the tools themselves (not just took our word for it):
  - [Official MCP Registry](https://registry.modelcontextprotocol.io/v0/servers?search=getyoutubetranscript) — `com.getyoutubetranscript/youtube-transcript-and-youtube-search`, published via domain-ownership-verified HTTP `mcp-publisher`
  - Smithery — its own scanner connected and discovered the tools (Smithery closed its hosted directory listings on 2026-10-31, so there is no page to link to now)
  - [Glama](https://glama.ai/mcp/servers/tubeagentkit/youtube-mcp)
  - [LobeHub](https://market.lobehub.com/s/plugins/tubeagentkit-youtube-transcript)
- **Live since 2026-09-12** — the OAuth 2.1 (DCR + CIMD) flow has also been exercised
  end-to-end by a real third-party client (Smithery) connecting via CIMD, which surfaced
  and got a real interop fix along the way (see commit history).

---

## Also available as a REST API

Building an app instead of an agent? The same backend is a plain JSON REST API — see the [Agent Skill repo](https://github.com/tubeagentkit/youtube-transcript-skills) for the full endpoint reference, or the [dashboard](https://getyoutubetranscript.com/dashboard?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp) to get a key directly.

Base URL: `https://getyoutubetranscript.com/api/v1`

---

## Connect

- 🌐 **Website:** [getyoutubetranscript.com](https://getyoutubetranscript.com/?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)
- 🔑 **Dashboard:** [getyoutubetranscript.com/dashboard](https://getyoutubetranscript.com/dashboard?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp)
- 🧩 **Agent Skill version:** [tubeagentkit/youtube-transcript-skills](https://github.com/tubeagentkit/youtube-transcript-skills)
- 🔒 **Privacy policy:** [getyoutubetranscript.com/privacy-policy](https://getyoutubetranscript.com/privacy-policy)
- 💬 **Support:** [getyoutubetranscript.com/contact](https://getyoutubetranscript.com/contact)

## Disclosure

getyoutubetranscript.com is an independent product and is not affiliated with or endorsed by YouTube or Google.

## Related projects

Other ways to use the [GetYouTubeTranscript API](https://getyoutubetranscript.com/?utm_source=github&utm_medium=readme&utm_campaign=youtube-mcp):

- [youtube-transcript-api](https://github.com/tubeagentkit/youtube-transcript-api): YouTube Transcript API docs, endpoint reference, OpenAPI spec and examples in curl, Python, JavaScript, Go and PHP
- [youtube-transcript-api-python](https://github.com/tubeagentkit/youtube-transcript-api-python): YouTube Transcript API SDK for Python
- [youtube-transcript-api-node](https://github.com/tubeagentkit/youtube-transcript-api-node): YouTube Transcript API SDK for Node.js / TypeScript
- [youtube-transcript-skills](https://github.com/tubeagentkit/youtube-transcript-skills): YouTube transcript Agent Skill for Claude Code, Cursor, Codex and OpenClaw
- [youtube-transcript-cursor-plugin](https://github.com/tubeagentkit/youtube-transcript-cursor-plugin): YouTube Transcript Cursor plugin bundling the MCP server, skills, commands and a research agent
- [n8n-nodes-getyoutubetranscript](https://github.com/tubeagentkit/n8n-nodes-getyoutubetranscript): YouTube transcript n8n community node, also usable as an AI Agent tool

Comparing options, including other tools: [awesome-youtube-transcripts](https://github.com/tubeagentkit/awesome-youtube-transcripts) lists libraries, hosted APIs, MCP servers and speech-to-text tools for YouTube transcripts.

For YouTube MCP servers side by side, hosted and local, see [Best YouTube MCP servers compared](https://getyoutubetranscript.com/best/youtube-mcp-servers).

For your own recordings rather than YouTube videos (meetings, interviews, lectures, podcasts), the separate [GYT Transcript connector](https://getyoutubetranscript.com/gyt-transcript) turns an audio or video file you upload from the chat, or a direct file link, into text you can ask about.

## License

MIT — see [LICENSE](./LICENSE).
