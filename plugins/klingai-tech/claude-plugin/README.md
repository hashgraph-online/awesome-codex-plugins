<!-- aipluginindex-verify: aipi-bc3083fb9360b0d3 -->

# Kling AI for Claude · Global

> **🔥 Now Supporting Kling 4.5 Preview (Members & Non-Members)** — Single-shot **3–45s cinematic video** with **16K-token prompt adherence**, **native multilingual dialogue, lip-sync, stereo music & SFX**, **480p Draft Mode → 1080p Final upgrade**, **first/last-frame I2V**, and **multi-image reference** (where enabled in live `who_am_i`). Also includes **Kling Image 4.0**, **Kling 4.0 Omni-Ref**, **Kling Audio 1.0**, and **Motion Control**.

Create and edit images, generate videos, generate and edit audio, manage voices
and reusable Elements, and check your Kling tasks and credits in Claude. This
plugin uses your Global Kling account at `kling.ai`. If your account is on
`klingai.com`, use the [China plugin](https://github.com/klingai-tech/claude-plugin-cn).
Accounts, credits, and tasks are separate between regions.

[Official Kling MCP and CLI guide](https://kling.ai/app/mcp/guide)

[![Kling AI Global Plugin on Glama](https://glama.ai/mcp/connectors/io.github.klingai-dev/kling-ai/badges/score.svg)](https://glama.ai/mcp/connectors/io.github.klingai-dev/kling-ai)

For client-specific MCP setup steps across Claude, ChatGPT, Codex, Cursor, VS Code, Gemini CLI and other clients, see the [mcp.tc community listing](https://mcp.tc/i/kling-ai).

For Agent Plugins-compatible clients, see the [Global plugin listing](https://agent-plugins.directory/klingai-tech/kling-ai-global-plugin) for install options and manifest details.

[![Kling AI on mcp.tc](https://mcp.tc/i/kling-ai/badge.svg)](https://mcp.tc/i/kling-ai)
[![Kling AI Global connector status on musedirectory.ai](https://musedirectory.ai/badge/kling-ai.svg)](https://musedirectory.ai/connector/kling-ai)
[![Kling AI Global MCP Plugin on EveryAI](https://api.every-ai.com/badge/iog2ofk44nwv97meyc65ban5mqn8an4b.svg?style=live)](https://every-ai.com/tool/kling-ai-mcp-plugin-iog2ofk4/)

## Quick start

Choose the instructions for the Claude interface you use.

### Claude web and desktop

1. Open the [Kling AI listing in Claude](https://claude.ai/customize/plugins/id/d9941d90-877f-4972-ab4d-00ffe5b57c4e%40anthropic-plugin-directory) and select **Add to Claude**.
2. Select **Connect** under the plugin's **Connectors**, then sign in with your Global Kling account to authorize it in your browser.
3. Start a new chat and [check your connection](#try-it). If the Kling connector is off in that chat, turn it on from the **+** menu.

For marketplace installation, open **Plugins** in the sidebar (or
**Customize → Plugins**), choose **Add → Add marketplace**, add
`https://github.com/klingai-tech/claude-plugin`, and install **Kling AI**.

### Claude Code

With Claude Code installed, run these commands in your terminal.

```bash
claude plugin marketplace add klingai-tech/claude-plugin
claude plugin install kling-ai@klingai
claude
```

In Claude Code, enter `/mcp`, select the plugin's `kling-ai` server, and
choose **Authenticate**. Sign in with your Global Kling account in the browser,
then return to Claude Code and check that the server is connected.

On Claude Code 2.1.292 or later, `claude plugin install kling-ai --marketplace klingai-tech/claude-plugin`
adds the marketplace and installs the plugin in one command.

### Qwen Code

Qwen Code can install this Claude Code Marketplace plugin as an extension:

```bash
qwen extensions install klingai-tech/claude-plugin:kling-ai
```

Restart Qwen Code, open `/mcp`, and authenticate the `kling-ai` server with your Global Kling account. Qwen Code converts the plugin's HTTP MCP configuration and supports OAuth discovery for remote MCP servers. Generation uses Global Kling credits. See the [Qwen Code extension guide](https://qwenlm.github.io/qwen-code-docs/en/users/extension/introduction/) and [MCP OAuth guide](https://qwenlm.github.io/qwen-code-docs/en/users/features/mcp/).

### GitHub Copilot CLI and VS Code

- **GitHub Copilot CLI** — Add this official marketplace with `copilot plugin marketplace add klingai-tech/claude-plugin`, then install with `copilot plugin install kling-ai@klingai`.
- **VS Code with Copilot** — [Install the Global plugin in VS Code](https://vscode.dev/redirect?url=vscode%3A%2F%2Fchat-plugin%2Finstall%3Fsource%3Dklingai-tech%252Fclaude-plugin%26plugin%3Dkling-ai-global-plugin). VS Code asks you to confirm before installing. The first connection uses OAuth with your Global Kling account.
- If the link does not open, run **Chat: Install Plugin from Source** in VS Code and enter `https://github.com/klingai-tech/claude-plugin`.

### Antigravity CLI

Kling AI is already available in the [Antigravity Partner Marketplace](https://antigravity.google/docs/marketplace/?plugin=kling-ai#browse-marketplace-plugins). In the Antigravity CLI, install the published plugin with `agy plugin install kling-ai@antigravity-plugins-partners`. Marketplace installation requires an active `agy` sign-in session; authenticate with your Global Kling account when prompted.

You can also import plugins from an existing Claude Code installation. Install Kling AI for Claude Code, then import it into Antigravity:

```bash
claude plugin marketplace add klingai-tech/claude-plugin
claude plugin install kling-ai@klingai
agy plugin import claude
agy plugin list
```

If Kling AI is already installed in Claude Code, run `agy plugin import claude` and `agy plugin list`. Antigravity imports the plugins in your Claude Code profile. Complete OAuth in Antigravity with your Global Kling account. Image and video generation uses Global Kling credits. For China accounts, install the [China plugin](https://github.com/klingai-tech/claude-plugin-cn) in Claude Code before importing.

### Try it

- **Check the connection** — “Show my Kling account, available models, and credit balance.”
- **Generate an image** — “Use Kling to create a portrait of a Shiba Inu sitting by a café window in afternoon light.”
- **Animate an image** — Attach an image and ask “Use Kling to turn this image into a 5-second video with a slow camera push-in.”
- **Generate an HDR video** — “Use Kling 4.0 to generate a 5-second, 1080p HDR video. Neon signs reflect off a rain-soaked street as the camera slowly moves forward.”
- **Generate multi-track audio** — “Show my Kling voice library, then use Kling Audio 1.0 in pro mode to generate a warm radio intro with gentle piano music and give me the four-track stem ZIP.”

The connection check uses no credits. When you generate with the plugin,
review the model, settings, and references in chat and confirm to submit the
task. Save the task ID and ask “Is my Kling task ready? Give me the result
link.” in the same chat. Result links expire after 24 hours.

### Connection help

- **`kling-ai` is missing in Claude Code.** Run `/reload-plugins` or restart Claude Code, then open `/mcp` again.
- **Authorization expired or you selected the wrong account.** Disconnect the current authorization in the MCP or connector panel and sign in again. Before switching regions, check any pending tasks in the original region, disconnect that connection, and enable the plugin for the new region.
- **Your usable balance is too low.** Kling MCP uses paid credits in your Personal workspace. Top up the same Kling account and ask Claude to continue in the same chat.

### Gemini CLI

The official Gemini CLI extension for Kling AI Global is maintained in the [Antigravity plugin repository](https://github.com/klingai-dev/antigravity-plugin). Install it from there:

```bash
gemini extensions install https://github.com/klingai-dev/antigravity-plugin
```

Start Gemini CLI, then run `/mcp auth kling-ai-global-plugin` to authorize your Global account. Run `/mcp` to check the connection. Generation uses credits from the Global account. For China accounts, install from the `cn` branch (`gemini extensions install https://github.com/klingai-dev/antigravity-plugin --ref cn`). A compatibility `gemini-extension.json` is temporarily kept in this repository for existing installations.

### Connect MCP manually or use the CLI

Use one Kling integration per assistant. The plugin already registers
`https://kling.ai/mcp/plugin` for you.

- **Manual MCP in Claude** — For the manual setup shown in the Global guide, open **Plugins** (or **Customize → Connectors**) in Claude web or desktop. Add `https://kling.ai/mcp` as a custom connector, select **Connect**, and authorize your Global Kling account.
- **ChatGPT** — For the desktop plugin in Work mode or a custom MCP connection on the web, follow the [Kling AI for ChatGPT installation instructions](https://github.com/klingai-dev/chatgpt-plugin#choose-how-to-connect).
- **Standalone CLI** — To use Kling from the terminal, run `npm i -g @klingai/cli-global --registry=https://registry.npmjs.org`, then `kling login` and `kling --help`.

[Official instructions for other MCP clients and CLI commands](https://kling.ai/app/mcp/guide)

### Connect in VS Code and GitHub Copilot

[Add the official Global MCP to VS Code](https://vscode.dev/redirect?url=vscode%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522kling-ai-global%2522%252C%2522type%2522%253A%2522http%2522%252C%2522url%2522%253A%2522https%253A%252F%252Fkling.ai%252Fmcp%252Fplugin%2522%257D)

The link opens a configuration preview. Review the endpoint, install it, and complete OAuth with your Global Kling account. Image and video generation uses Global Kling credits.

### Install a standalone Skill

If you use the `skills` CLI, you can [install the `kling-ai` Skill separately](https://www.skills.sh/klingai-tech/claude-plugin/kling-ai):

```bash
npx skills add https://github.com/klingai-tech/claude-plugin --skill kling-ai
```

This installs the selected Skill and its references only; it does not register the OAuth MCP connection or install the complete plugin. For the full integration, including the MCP connection and bundled Skills, use the Claude Code steps above.

You can also browse the [Kling AI plugin listing on Skills Playground](https://skillsplayground.com/skills/klingai-tech-claude-plugin-kling-ai/).

## What the plugin includes

This plugin contains:

- a remote OAuth MCP connection to the Global endpoint `https://kling.ai/mcp/plugin`;
- four Claude Code Skills with shared connection and billing rules:

| Skill | Purpose |
| --- | --- |
| `kling-ai` | Official workflow discovery and routing, Elements, voice-library management, motion-library browsing, uploads, credits, task status, audio stem downloads, and account switching |
| `kling-ai-generate-image` | Text-to-image, image-to-image, reference handling, prompt construction, and image scene guidance |
| `kling-ai-generate-video` | Text-to-video, image-to-video, Kling 4.5 Preview (`kling-video-v4_5_preview`) and 480p-to-1080p draft upgrades (`draft_to_final_video`), omni reference (including video modification), keyframes, supported audio URL and `VOICE_ID` inputs, motion control, and single-shot or multi-shot planning |
| `kling-ai-generate-audio` | Text-to-audio (`fast` and `pro`), professional audio editing (`audio_edit`), voice slot binding (`<<<audio_N>>>` / `<<<voice_N>>>`), and single-file or four-track stem ZIP downloads |

It does not bundle a local MCP server, MCP App, command, hook, agent, or API
key. Generation runs on the remote Kling service.

## Install for local review

Load a checkout for one Claude Code session.

```bash
git clone https://github.com/klingai-tech/claude-plugin.git
cd claude-plugin
claude --plugin-dir "$PWD"
```

If you have a plugin ZIP and your Claude Code version supports ZIP plugin
directories, pass the archive path to `claude --plugin-dir`.

## Use

Ask Claude in natural language. You can name the model you want to use.

### Official creative workflow Skills

Ask “What official Kling Skills are available?” or “Use an official Kling Skill
to make a product brand film.” When the connected MCP exposes `skill_catalog`,
Claude lists the current workflows, selects a matching Skill, reads its entry
and required package files, and follows that workflow. The catalog supplies the
current names, descriptions, and versions; availability can vary by connection.
The local Skill first routes each new creative objective, including prompt-only
writing and standalone images/videos with complete prompts. If you explicitly ask
to preserve a completed prompt/plan and skip creative workflows, it instead uses
direct execution: it keeps your prompt and confirmed settings, checks only what
execution requires, and submits the approved intent at most once. A complete prompt
or “directly generate” alone does not skip routing. Otherwise it checks the remote
catalog before applying bundled creative rules: a match hands off to the remote
package; an absent catalog tool or no match uses the bundled workflow. An exact
user-supplied ID is read directly when supported; other new objectives use a fresh
catalog. Text-only requests still end with text, without preparing or submitting
generation just because a workflow was selected.
If you explicitly ask to execute a completed plan and skip creative workflows,
the assistant preserves the original prompt and settings, skips both creative
routes, and performs only necessary execution and authorization checks.
Skill names, IDs, counts, and categories
are not fixed in the plugin, so newly added Skills can be used without a plugin
update.

Selecting an official Skill hands the task over to that package. The four
bundled Skills stop supplying workflow instructions for that task, including
their image/video/audio prompt rules and generation defaults. References inside the
official package are read from that same package, even when their filenames
match a bundled Skill. Follow-ups continue with the selected official workflow.
User inputs, generated artifacts, and review evidence remain readable after handoff.

For the same objective, follow-ups retain the selected `direct`, `bundled`, or
`remote` route. A remote route retains its exact package ID/version and required
file load progress. A newly available catalog does not switch an existing local
route. Conversation and handoff summaries preserve the current step, decisions,
confirmed settings, completed stages, task IDs and submission state. A failed
required read or unexpected package version blocks execution with progress kept.

If the catalog tool is absent or has no matching workflow, Claude uses the bundled route unless
you explicitly requested an official Skill. A failed catalog request or missing
file during an official workflow is reported without silently switching routes.
Catalog discovery does not submit a generation; user authorization and live
MCP requirements still apply.

### Suggested prompts

**English**

- Use Kling 4.5 Preview to create a cinematic explainer on the ancient Egyptian pyramids with narration, music, and SFX.
- Use Kling 4.5 Preview to turn my uploaded outfit photo into a natural, realistic UGC video in a modern home.
- Use Kling 4.0 Omni-Ref with my reference video to recreate the viral Chinese Celestial Palace aesthetic and keep its BGM.
- Use Kling 4.0 Omni-Ref with Girl A and Girl B from my Kling Elements to create a cohesive Japanese story music video.
- Use Kling Image 4.0 to create 3 cinematic concept stills for a claymation explainer on Odysseus's journey.

**简体中文**

- 使用可灵 4.5 Preview 生成一条写实电影风的古埃及金字塔知识科普视频，同步生成旁白、背景乐和音效。
- 使用可灵 4.5 Preview 把我的穿搭图片生成一条自然逼真的电商 UGC 视频，女主在时尚现代的家里展示服装。
- 使用可灵 4.0 全能参考，参考我提供的视频复刻爆火的中式天宫美学大片，并保留原视频的 BGM。
- 使用可灵 4.0 全能参考，调用我主体库里的两个角色制作一条日系双女主剧情 MV 视频，保持角色形象一致。
- 使用可灵图片 4.0 生成 3 张爆火中式天宫美学概念组图：云海宫阙、仙雾长阶与金殿日出。

Kling 4.5 Preview availability and per-tier defaults/caps (such as `1080p` + `30s` for members and `480p` + `10s` for non-members) are governed strictly by live `who_am_i`. Only when a requested model or higher-tier setting (such as `kling-video-v4_5_preview` omitted from `who_am_i`, or a non-member requesting `1080p`, `30s`/`31`–`45`s, or `draft_to_final_video` and hitting a live cap or `AUTH.MembershipNeed`) is unavailable on the account, do not silently swap models/settings—present two options: (1) subscribe or upgrade membership at `https://kling.ai/app/membership/membership-plan?r=26`, or (2) use the account's live-supported `kling-video-v4_5_preview` settings (such as `480p`/`10s`) or confirm a compatible model in live `who_am_i` such as Kling 4.0 (`kling-video-v4_0`, up to 30s/1080p) or Kling 4.0 Flash (`kling-video-v4_0_flash`, up to 20s/720p).

### Image and video models

When you leave the model choice open, the plugin prefers Kling Image 4.0 for
image generation and reference-guided editing when it is available and meets
your requirements. Otherwise, it prefers the selected tool's compatible default
model. A continuous image series requires support for the requested image count
and resolution in one task, as declared by `who_am_i`. If a requested resolution
such as `4K` or `8K` is not declared for your account, the Skill explains the
limit and asks before changing resolution rather than silently downgrading.

| Video model | Generation modes | Output |
| --- | --- | --- |
| Kling 4.5 Preview (`kling-video-v4_5_preview`) | Text-to-video, image-to-video with a required first frame (`first_image`, plus optional `tail_image`), and 480p-to-1080p draft upgrades (`draft_to_final_video` where supported) | Live `who_am_i` defaults and caps: members default to `1080p` + `30s` (`3`–`45`s in 1s steps, optional `480p` draft with `sampleInfo` TTL and `canUpscaleFinal`); non-members default to `480p` + `10s` |
| Kling 4.0 (`kling-video-v4_0`) | Text-to-video, image-to-video with first, last, and intermediate keyframes, and Omni Reference (including video modification from `works[].url`) with images, videos, audio, and Elements | 3–30 seconds at live-declared resolutions (such as 720p and 1080p, plus higher resolutions and optional HDR where declared by `who_am_i`) |
| Kling 4.0 Flash (`kling-video-v4_0_flash`) | Text-to-video, image-to-video from a single first-frame image, and Omni Reference with images, videos, and Elements | 3–20 seconds at 720p |

For HDR output, the plugin checks whether the connected account's live `who_am_i`
declaration supports HDR at `1080p` or another live-declared HDR resolution on
the selected generation mode.

Both Omni Reference models support smart shot splitting. Where the selected
model exposes the audio controls, choose either synchronized sound generation
or retention of the reference video's original sound. A separate audio
reference requires a declared audio input, such as on Kling 4.0 Omni Reference
(accepting uploaded audio URLs or `VOICE_ID` references where declared by `who_am_i`).

Kling Audio 1.0 (`kling-audio-v1_0`, rolling out gradually by account) supports
`text_to_audio` in `fast` mode (up to 3 voices, single full-mix output) and
`pro` mode (up to 10 voices, editable output with `canEdit=true`, and
four-track `mix`/`voice`/`sfx`/`music` stem ZIP downloads), plus `audio_edit`
from an editable `source_work` (`workRef`) with up to 10 replacement or added
voices (`voice_2`–`voice_11`). Voice-library workflows cover listing personal
(`userVoices`) and official (`ttsVoices`) voices, plus creating, renaming, and
deleting personal voices on explicit user request. Availability is determined
live from `tools/list` and `who_am_i`.

Element workflows cover creation, listing, details, updates, deletion, and
reuse with compatible models. Motion-library management is read-only; the
Skill does not invent motion creation or deletion tools. Motion control needs
a subject image and exactly one motion source. Available models, arguments,
and resource limits always come from the live MCP tools.

Video discovery includes `omni_ref_video` and `draft_to_final_video` when
available. Visibility and availability of `kling-video-v4_5_preview` and
`draft_to_final_video` are determined strictly by live `who_am_i.availableModels`
(server authority)—the plugin never locally pre-blocks `kling-video-v4_5_preview`
because `query_membership_and_credits` shows a non-member. When no remote
`skill_catalog` workflow is active and the user leaves model selection open,
any account whose live `who_am_i` includes `kling-video-v4_5_preview` (both
members and non-members) defaults to Kling 4.5 Preview with its live `who_am_i`
defaults (`1080p` + `30s` for members; `480p` + `10s` for non-members) on pure
text-to-video and single-first-frame or first-and-tail-frame image-to-video
(`first_image` required), and defaults to Kling 4.0 (`kling-video-v4_0`) on
`omni_ref_video` (or keyframe `image_to_video`) for multi-image, video,
audio/voice, or Element references, intermediate keyframes, HDR, or video
modification (`<= 30s`, short edge `>= 700px`; `480p` drafts upgrade via
`draft_to_final_video` first). If `kling-video-v4_5_preview` is absent from live
`who_am_i` and the model was left unspecified, the plugin automatically falls
back to a compatible model in that account's live `who_am_i` (such as Kling 4.0
or Kling 4.0 Flash) and states the chosen model in the proposed settings. Only
when a requested model or higher-tier setting is omitted from `who_am_i` or
gated by the server (e.g., `kling-video-v4_5_preview` absent from `who_am_i`, or
a non-member requesting `1080p`, `30s`/`31`–`45`s, or `draft_to_final_video` and
hitting a live cap or `AUTH.MembershipNeed`), the plugin does not silently
switch models/settings—it explains the account-tier limit and offers two options:
(1) upgrade to Kling Membership via the official membership page (preferring any
dynamic official URL from MCP metadata, or
`https://kling.ai/app/membership/membership-plan?r=26`) and continue in the same
session, or (2) use the account's live-supported `kling-video-v4_5_preview`
settings (such as `480p`/`10s`) or confirm a compatible model in live `who_am_i`
(such as `kling-video-v4_0` up to `30s`/`1080p` or `kling-video-v4_0_flash` up
to `20s`/`720p`). Kling 4.0 Flash is preferred when it fits the request and the
user prioritizes speed or credit savings.

The Skills require explicit approval of the final settings before a
credit-consuming generation and submit each approved intent at most once.
They check the connected account's balance immediately before submission.

Library queries and uploads do not authorize generation. They discover the
live tool schemas at runtime and let the host render any MCP App resource
returned by the remote server.

The [skills.sh Snyk audit](https://www.skills.sh/klingai-tech/claude-plugin/kling-ai/security/snyk)
flags credit-consuming generation as W009. Balance lookup and approved
generation run through Kling's OAuth MCP. Manage credit purchases directly on
the [Global Kling website](https://kling.ai/).

If credits are insufficient, recharge the same account through
the official Kling site, then ask Claude to continue in the same conversation.
Claude checks any known task number first and rechecks the balance before a
new submission. If a status refresh fails, Claude reports the task number
and the last confirmed status when available.

Generation sends the prompt, selected settings, and reference media URLs or
Element IDs to Kling. Local reference files are uploaded only when needed
through the upload flow returned by Kling. Generation and asset storage run
on the remote service; account and task queries also contact Kling.

Quality defaults follow the reference plugin: live-supported `2k` images and
up to `1080p` video for normal delivery (respecting lower live `who_am_i`
defaults such as `480p` for non-members on Kling 4.5 Preview), with higher
quality only when explicitly requested and lower-cost modes when requested.
Final settings are shown before submission.

## Validate

```bash
claude plugin validate . --strict
claude plugin validate .claude-plugin/plugin.json --strict
npm run check
npm test
```

The repository-local check validates metadata, the remote connection, Skill
identities and bundled links, including support for V4 names in public
documentation. It does not submit paid generation tasks or prove account
access to a model; live routing and generation still require an authorized
Claude Code connection.

`npm run test:routing` runs the agent against an isolated stdio MCP fixture.
It checks actual tool-call order, successful workflow and reference reads,
complete handoff, continuation, and failure handling. The fixture has no
provider client and creates no media or paid Kling jobs. The host needs working
model access. Use `npm run test:routing -- --host codex` for additional Codex
evidence; this does not replace Claude Code host acceptance. Pass
`--case complete-prompt` for one case or `--help` for source and output options.

For Claude's component validation, inspect the per-file `contents` in
`claude plugin validate skills --strict --json`. An empty `contents` array
does not establish that the Skills were checked. Local validation also does
not replace the developer portal's directory checks or security review; see
the [official pre-submission checklist](https://claude.com/docs/plugins/pre-submission-checklist).

The public ZIP must contain only the plugin manifest, remote MCP declaration,
Skill files, README, and LICENSE. It must not contain `mcp-app`, a local server,
credentials, or generated media.

## Claude Desktop and Cowork

Claude supports plugins in chat, Claude Desktop, and Cowork, with component
support varying by surface; see [Use plugins in Claude](https://support.claude.com/en/articles/13837440-use-plugins-in-claude).
Use the native plugin and connector controls on those surfaces. This
repository's validation covers the Claude Code package.

## Install in Kiro

[![Add to Kiro](https://kiro.dev/images/add-to-kiro.svg)](https://kiro.dev/launch/mcp/add?name=Kling+AI+Global&config=%7B%22url%22%3A%22https%3A%2F%2Fkling.ai%2Fmcp%2Fplugin%22%2C%22disabled%22%3Afalse%2C%22autoApprove%22%3A%5B%5D%7D)

This one-click link adds the Global remote MCP server. Kiro handles OAuth
for this endpoint. Image and video generation consumes credits in the signed-in
Global Kling account.

To install the full Agent Plugin with its bundled Skills, open **Powers** →
**Add Custom Power** → **Import power from GitHub** and enter
`https://github.com/klingai-tech/claude-plugin`. Kiro reads the root
`plugin.json` and `mcp.json`; see the [Kiro install guide](https://kiro.dev/docs/powers/installation/).


## Partner recipes and ecosystem examples

- **GetYouTubeTranscript × Kling AI** — Multi-MCP tutorial-to-visual workflow: [youtube-tutorial-to-kling-visual](https://github.com/tubeagentkit/youtube-transcript-skills/blob/main/README.md#joint-skill-with-kling-ai)
- **MockCard × Kling AI** — E-commerce demo store and checkout-test blueprint using Kling-generated product media: [mockcard-agent-store-demo](https://github.com/arixevalabs/mockcard-agent-store-demo) ([MockCard docs](https://www.mockcard.io/docs/ci#examples))
- **Agent Flights × Kling AI** — Travel-preview visual generation joint recipe (`who_am_i` → `query_membership_and_credits` → `query_tasks` flow): [kling-ai-travel-preview.md](https://github.com/lomiafrica/agent-flights-mcp/blob/main/docs/recipes/kling-ai-travel-preview.md)

## Privacy and support

- [Privacy policy](https://kling.ai/docs/privacy-policy)
- [User service agreement and support contacts](https://kling.ai/docs/user-policy)
- [Support email](mailto:support@kling.ai)

## Trademark & License Scope

Kling, KLING AI, 可灵 and related marks are trademarks of KLING AI Pte Ltd and
its affiliates. This license covers the plugin source in this repository only,
not the Kling AI service or its generated content.
