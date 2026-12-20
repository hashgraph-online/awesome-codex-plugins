<!-- aipluginindex-verify: aipi-075bc2978ff61277 -->

# 可灵 AI 国内版 Claude 插件（Kling AI CN）

> **🔥 已全面支持可灵 4.5 Preview（会员与非会员均可用）** — 单次直出 **3–45 秒电影级完整叙事视频**，支持 **16,000 tokens 超长提示词精准遵循**、**原生音画同出**（多语种对白与口型同步、立体声配乐与环境音效）、**480p 样片模式一键升 1080p 正片**、**首帧/首尾帧控制**与**多图参考**（以账号实时 `who_am_i` 为准）；同时完整支持 **可灵图片 4.0**、**可灵 4.0 全能参考**、**可灵 Audio 1.0** 与**动作控制**。

在 Claude 里用自然语言生成或编辑图片、生成视频、复用主体，并用可灵 Audio 1.0 生成和编辑音频，查询任务进度和灵感值。本插件使用 `klingai.com` 的国内版账号。若你的账号在 `kling.ai`，请选择 [国际版插件](https://github.com/klingai-tech/claude-plugin)。两区的账号、灵感值和任务各自独立。

[可灵 MCP & CLI 官方使用指南（国内版）](https://klingai.com/app/mcp/guide)

其他 MCP 客户端（Claude、ChatGPT、Codex、Cursor、VS Code、Gemini CLI 等）的分步接入说明，见 [mcp.tc 社区页面](https://mcp.tc/i/kling-ai-china)。

支持 Agent Plugins 的客户端可使用[中国区插件目录页](https://agent-plugins.directory/klingai-tech/kling-ai-cn-plugin)，查看安装方式和清单信息。

[![Kling AI (China) on mcp.tc](https://mcp.tc/i/kling-ai-china/badge.svg)](https://mcp.tc/i/kling-ai-china)
[![可灵 AI 中国区连接器在 Glama 的评分](https://glama.ai/mcp/connectors/io.github.klingai-dev/kling-ai-cn/badges/score.svg)](https://glama.ai/mcp/connectors/io.github.klingai-dev/kling-ai-cn)
[![可灵 AI 中国区连接器在 musedirectory.ai 的状态](https://musedirectory.ai/badge/kling-ai-china.svg)](https://musedirectory.ai/connector/kling-ai-china)
[![EveryAI 上的可灵 AI 国内版插件](https://api.every-ai.com/badge/fha7spw14fsawjk50noakvk4pgcbewd6.svg?style=live)](https://every-ai.com/tool/kling-ai-china-plugin-fha7spw1/)

## 快速开始

### Claude 网页端和桌面端

1. 在 Claude 侧栏打开 **Plugins**（也可能显示为 **Customize → Plugins**），选择 **Add → Add marketplace**。
2. 填入 `https://github.com/klingai-tech/claude-plugin-cn`，安装并启用 **Kling AI CN**。
3. 在插件的 **Connectors** 中点击 **Connect**，在浏览器中登录可灵国内版账号并授权。
4. 新开一个会话，发送下面的连接测试提示词。如果该会话里的可灵连接器处于关闭状态，从 **+** 菜单开启。

### Claude Code

先安装 Claude Code，再在终端运行以下命令。

```bash
claude plugin marketplace add klingai-tech/claude-plugin-cn
claude plugin install kling-ai-cn@klingai-cn
claude
```

在 Claude Code 中输入 `/mcp`，选择插件里的 `kling-ai` 服务并点击 **Authenticate**。在浏览器中登录可灵国内版账号并授权，回到 Claude Code 确认连接状态。

Claude Code 2.1.292 及以上版本也可以用 `claude plugin install kling-ai-cn --marketplace klingai-tech/claude-plugin-cn` 一次完成添加市场和安装。

### Qwen Code

Qwen Code 支持把 Claude Code Marketplace 插件安装为扩展：

```bash
qwen extensions install klingai-tech/claude-plugin-cn:kling-ai-cn
```

安装后重启 Qwen Code，打开 `/mcp`，用可灵中国区账号为 `kling-ai` 服务完成 OAuth 授权。Qwen Code 会转换插件中的 HTTP MCP 配置，并支持远程 MCP 的 OAuth 发现；生成任务消耗中国区可灵灵感值。详见 [Qwen Code 扩展指南](https://qwenlm.github.io/qwen-code-docs/en/users/extension/introduction/)和 [MCP OAuth 指南](https://qwenlm.github.io/qwen-code-docs/en/users/features/mcp/)。

### Gemini CLI

可灵国内版的 Gemini CLI 官方扩展由 [Antigravity 插件仓库](https://github.com/klingai-dev/antigravity-plugin/tree/cn)维护。在终端安装：

```bash
gemini extensions install https://github.com/klingai-dev/antigravity-plugin --ref cn
```

在 Gemini CLI 中运行 `/mcp auth kling-ai-china-plugin`，用可灵国内版账号授权，再运行 `/mcp list` 查看连接状态。生成图片、视频或音频会消耗该账号的灵感值。国际版账号请安装 `main` 分支（`gemini extensions install https://github.com/klingai-dev/antigravity-plugin`）。本仓库暂保留 `gemini-extension.json` 以兼容已有安装与历史链接。

### 第一次使用

- **检查连接** · “帮我查看当前可灵账号、可用模型和灵感值余额。”
- **可灵 4.5 Preview 文生视频** · “使用可灵 4.5 Preview 生成一条写实电影风的古埃及金字塔知识科普视频，同步生成旁白、背景乐和音效。”（会员默认 `1080p` + `30s`，非会员默认 `480p` + `10s`，均以当前账号实时 `who_am_i` 返回为准。）
- **可灵 4.5 Preview 穿搭 UGC 视频** · “使用可灵 4.5 Preview 把我的穿搭图片生成一条自然逼真的电商 UGC 视频，女主在时尚现代的家里展示服装。”
- **可灵 4.0 全能参考（视频复刻）** · “使用可灵 4.0 全能参考，参考我提供的视频复刻爆火的中式天宫美学大片，并保留原视频的 BGM。”
- **可灵 4.0 全能参考（主体库 MV）** · “使用可灵 4.0 全能参考，调用我主体库里的两个角色制作一条日系双女主剧情 MV 视频，保持角色形象一致。”
- **可灵图片 4.0 概念组图** · “使用可灵图片 4.0 生成 3 张爆火中式天宫美学概念组图：云海宫阙、仙雾长阶与金殿日出。”
- **音频创作** · “用可灵 Audio 1.0 专业模式制作一段中文旁白，背景保留雨声和轻钢琴。先给我确认台词和音色。”实际支持的模式、编辑与下载格式以当前账号为准。
- **HDR 视频** · 用可灵 4.0 生成一段 5 秒、1080p 的 HDR 视频。雨后的街道映着霓虹灯，镜头沿路面缓慢向前移动。

查询账号和余额不会消耗灵感值。使用插件创作时，先核对 Claude 给出的模型、参数和参考素材，确认后才会提交生成任务。记下任务 ID，可以在同一会话追问“刚才的可灵任务完成了吗？给我结果链接。”结果链接有效期为 24 小时，拿到后请及时下载。

### 常见问题

- **Claude Code 里找不到 `kling-ai`** · 运行 `/reload-plugins` 或重启 Claude Code，再打开 `/mcp`。
- **授权过期或账号选错** · 在连接器或 `/mcp` 面板断开旧连接，再登录正确账号。切换地区前，先在原地区查完待处理任务，再断开原连接并启用目标地区的插件。
- **可用灵感值不足** · 可灵 MCP 使用个人空间的付费灵感值。给同一个可灵账号充值后，在原会话里让 Claude 继续。

### 手动接入 MCP 或使用 CLI

同一个 AI 助手选择一种可灵接入方式即可。安装插件会自动配置 `https://klingai.com/mcp/plugin`。

- **手动接入 MCP** · 在 Claude 网页端或桌面端打开 **Plugins**（或 **Customize → Connectors**），添加自定义连接器 `https://klingai.com/mcp/plugin`，再点击 **Connect**，登录国内版账号并授权。
- **终端 CLI** · 运行 `npm i -g @klingai/cli-cn --registry=https://registry.npmjs.org`，再运行 `kling login` 登录和 `kling --help` 查看命令。

[其他客户端的 MCP 配置和 CLI 命令](https://klingai.com/app/mcp/guide)

### 单独安装 Skill

如果你使用 `skills` CLI，可以[单独安装 `kling-ai` Skill](https://www.skills.sh/klingai-tech/claude-plugin-cn/kling-ai)：

```bash
npx skills add https://github.com/klingai-tech/claude-plugin-cn --skill kling-ai
```

此命令只安装选中的 Skill 及其 references，不会配置 MCP OAuth 连接，也不会安装完整插件。要安装包含 MCP 连接和内置 Skills 的完整集成，请使用上面的 Claude Code 安装步骤。

也可以在 [Skills Playground 查看可灵中国区插件](https://skillsplayground.com/skills/klingai-tech-claude-plugin-cn-kling-ai/)。

## 插件内容

插件通过 OAuth 连接国内版可灵 MCP `https://klingai.com/mcp/plugin`，生成任务由可灵服务执行。插件内置四个 Skill。

| Skill | 用途 |
| --- | --- |
| `kling-ai` | 请求分流、音色库、主体库、动作库浏览、素材上传、灵感值查询、任务进度和账号切换 |
| `kling-ai-generate-image` | 文生图、图生图、参考图处理、提示词和场景指导 |
| `kling-ai-generate-video` | 文生视频、图生视频、可灵 4.5 Preview 与 480p 草稿转 1080p 正片（`draft_to_final_video`）、全能参考（含视频修改）、关键帧、受支持的音频输入、动作控制和分镜规划 |
| `kling-ai-generate-audio` | 编写音频提示词、绑定音色、生成旁白与音乐、编辑专业作品、按需下载 MP3、WAV 或四轨 ZIP |

创作请求先经过[统一流程路由](skills/kling-ai/references/workflow-routing.md)：明确要求跳过创作时保留原提示词与已确认设置；同一目标续做时沿用已选流程和版本；新目标在当前中国区连接提供创作目录时查询匹配。远端流程成功加载后接管创作规则，完整工具声明确认无目录，或目录成功查询后无匹配时，使用本地流程；搜索未命中、截断或声明不完整时暂停选路。查询或加载失败会保留进度并报告阻塞，不会自动换流程。授权、实时参数校验、额度检查和单次提交规则始终生效。流程来源、阶段和任务状态保存在当前会话中，不提供独立的跨会话存储。

## Install for local review

For persistent installation, use the marketplace instructions in Quick Start
above. The paths below are local placeholders, not download links.

Load the plugin directory for one Claude Code session:

```bash
claude --plugin-dir /absolute/path/to/claude-plugin-cn
```

If you already have a compatible plugin ZIP on your machine and your version of
Claude Code supports ZIP plugin directories, load it from its local path:

```bash
claude --plugin-dir /absolute/path/to/plugin.zip
```

You must supply this archive yourself. The ZIP example does not identify an
official release asset or imply that an archive for the current manifest version
is published.

## Use with Agent Plugins clients

Install the plugin through a client that supports Agent Plugins 1.0. The root
`plugin.json` declares the plugin, and `mcp.json` registers the same China MCP
endpoint as the Claude package. Connect your China account through the client's
native MCP OAuth flow. The client needs to support Streamable HTTP and OAuth.

## 在 Copilot CLI 和 VS Code 中安装

- **GitHub Copilot CLI**：先运行 `copilot plugin marketplace add klingai-tech/claude-plugin-cn` 添加官方市场，再运行 `copilot plugin install kling-ai-cn@klingai-cn` 安装。
- **VS Code with Copilot**：[在 VS Code 中安装可灵中国区插件](https://vscode.dev/redirect?url=vscode%3A%2F%2Fchat-plugin%2Finstall%3Fsource%3Dklingai-tech%252Fclaude-plugin-cn%26plugin%3Dkling-ai-cn-plugin)。VS Code 会先请求确认；首次连接时使用中国区可灵账号完成 OAuth 授权。
- 如果链接无法打开，请在 VS Code 命令面板运行 **Chat: Install Plugin from Source**，输入 `https://github.com/klingai-tech/claude-plugin-cn`。

如果只需要 MCP 连接，可以[在 VS Code 中添加可灵国内版 MCP 服务](https://vscode.dev/redirect?url=vscode%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522kling-ai-china%2522%252C%2522type%2522%253A%2522http%2522%252C%2522url%2522%253A%2522https%253A%252F%252Fklingai.com%252Fmcp%252Fplugin%2522%257D)。在配置预览中核对端点 `https://klingai.com/mcp/plugin` 后安装，首次连接时用国内版账号授权。生成图片、视频或音频会消耗该账号的灵感值。

## Use

Try one of these prompts in Claude.

- Use Kling 4.5 Preview to create a cinematic explainer on the ancient Egyptian pyramids with narration, music, and SFX.
- Use Kling 4.5 Preview to turn my uploaded outfit photo into a natural, realistic UGC video in a modern home.
- Use Kling 4.0 Omni-Ref with my reference video to recreate the viral Chinese Celestial Palace aesthetic and keep its BGM.
- Use Kling 4.0 Omni-Ref with Girl A and Girl B from my Kling Elements to create a cohesive Japanese story music video.
- Use Kling Image 4.0 to create 3 cinematic concept stills for a claymation explainer on Odysseus's journey.

[中文推荐提示词](skills/kling-ai/references/prompt-examples.md#suggested-prompts-in-chinese) · [More examples](skills/kling-ai/references/prompt-examples.md#natural-language-requests)

Element workflows cover creation, listing, details, updates, deletion, and
reuse with compatible models. Motion-library management is read-only; the
Skill does not invent motion creation or deletion tools. Motion control needs
a subject image and exactly one motion source. Available models, arguments,
and resource limits always come from the live MCP tools.

- **Kling Image 4.0** supports Series Mode (up to 10 related images in one generation) at the resolutions declared by `who_am_i`. The plugin checks the current account's MCP for the model and the requested combination of resolution, count, series mode, and references, and asks before changing resolution if a requested value such as `4K` or `8K` is unsupported. When no model is specified, it prefers Kling Image 4.0 for image generation and editing if available and compatible, then a compatible live default or another compatible model.
- **Kling 4.5 Preview (`kling-video-v4_5_preview`)** supports text-to-video, image-to-video with a required first frame (`first_image`, plus optional `tail_image`), and 480p-to-1080p draft upgrades via `draft_to_final_video` (`source_work` `workRef`, where supported). Output defaults and caps follow live `who_am_i`: members default to `1080p` and `30s` (`3`–`45`s in 1-second steps, optional `480p` draft with `sampleInfo` expiration metadata and `canUpscaleFinal`), while non-members default to `480p` and `10s`.
- **Kling 4.0** supports text-to-video, image-to-video with first, last, or intermediate keyframes, and omni reference (including video modification from `works[].url` with short edge `>= 700px` and `3`–`30`s duration) with images, videos, audio, and Elements. Output duration, resolutions (such as 720p and 1080p, plus higher resolutions where declared), and optional HDR (such as 1080p or another live-declared HDR resolution) follow `who_am_i` for the connected account.
- **Kling 4.0 Flash** supports text-to-video, image-to-video with a single first frame, and omni reference with images, videos, and Elements. It supports 3–20 seconds at 720p.
- **Kling Audio 1.0** (rolling out gradually by account) supports fast mixed audio or professional four-track stems when available in live `tools/list` and `who_am_i`. Professional works marked editable can be used as the source for an audio edit. Ask for MP3 or WAV for a completed work.
- Both Kling 4.0 and Kling 4.0 Flash support smart shot splitting in omni reference, with a choice between generating synchronized sound and retaining source-video audio. A separate audio reference requires a declared audio input slot, as offered by Kling 4.0 omni reference.

Video discovery includes `omni_ref_video` and `draft_to_final_video` when available. Visibility and availability of `kling-video-v4_5_preview` and `draft_to_final_video` are determined strictly by live `who_am_i.availableModels` (server authority)—the plugin never locally pre-blocks `kling-video-v4_5_preview` because `query_membership_and_credits` shows a non-member. When no remote `skill_catalog` workflow is active and the user leaves the model open, accounts whose live `who_am_i` includes `kling-video-v4_5_preview` (both members and non-members) default to Kling 4.5 Preview using that account's live `who_am_i` defaults (`1080p` + `30s` for members; `480p` + `10s` for non-members) on pure text-to-video and single-first-frame or first-and-tail-frame image-to-video (`first_image` required), and default to Kling 4.0 (`kling-video-v4_0`) for multi-image, video, audio/voice, or Element references, intermediate keyframes, HDR, or video modification (`480p` drafts upgrade via `draft_to_final_video` first). If `kling-video-v4_5_preview` is absent from live `who_am_i` and the model was left unspecified, the plugin automatically falls back to a compatible model in that account's live `who_am_i` (such as Kling 4.0 or Kling 4.0 Flash) and states the chosen model in the proposed settings. Only when a requested model or higher-tier setting is omitted from `who_am_i` or gated by the server (such as `kling-video-v4_5_preview` absent from `who_am_i`, or a non-member requesting `1080p`, `30s`/`31`–`45`s, or `draft_to_final_video` and hitting a live cap or `AUTH.MembershipNeed`), Claude does not silently switch models/settings—it explains the account-tier limit and presents two options: (1) upgrade to Kling Membership via the official website (preferring any dynamic official URL from MCP metadata, or `https://klingai.com/app/membership/membership-plan?r=26`) and continue in the same session, or (2) use the account's live-supported `kling-video-v4_5_preview` settings (such as `480p`/`10s`) or confirm a compatible model in live `who_am_i` (such as `kling-video-v4_0` up to `30s`/`1080p` or `kling-video-v4_0_flash` up to `20s`/`720p`). Kling 4.0 Flash is preferred when speed or credit savings matter and its capabilities fit.

The Skills require explicit approval of the final settings before a
credit-consuming generation and submit each approved intent at most once.
Library queries and uploads do not authorize generation. They discover the
live tool schemas at runtime and let the host render any MCP App resource
returned by the remote server.

Claude checks the current balance before submitting. If credits are
insufficient, top up the same China account on the Kling AI website and say
“Continue the previous generation” in the same conversation. Claude checks
the original task first if it has a task number. If a new submission is
eligible, Claude rechecks the balance and resumes with the approved settings.

Generation sends the prompt, selected settings, and reference media URLs or
Element IDs to Kling. Local reference files are uploaded only when needed
through the upload flow returned by Kling. Generation and asset storage run
on the remote service; account and task queries also contact Kling.

Quality defaults follow the reference plugin: live-supported `2k` images and
`1080p` video for normal delivery, with higher quality for commercial work and
lower-cost modes when requested. Final settings are shown before submission.

## Validate

```bash
claude plugin validate . --strict
claude plugin validate .claude-plugin/plugin.json --strict
npm test
```

`npm run test:routing` exercises the host against a local MCP fixture, including incomplete tool discovery, remote handoff and continuation. It does not create paid Kling tasks; working host model access is required.

Check the frontmatter and bundled links for all four Skills. Run the
developer portal's directory check for the exact release commit. See the
[official pre-submission checklist](https://claude.com/docs/plugins/pre-submission-checklist).

Keep development scripts, tests, local servers, credentials, and generated
media out of the plugin directory submitted for review.

## Claude Desktop and Cowork

Claude supports plugins in chat, Claude Desktop, and Cowork, with component
support varying by surface; see [Use plugins in Claude](https://support.claude.com/en/articles/13837440-use-plugins-in-claude).
Use the native plugin and connector controls on those surfaces. This
repository's validation covers the Claude Code package.

## Install in Kiro

[![Add to Kiro](https://kiro.dev/images/add-to-kiro.svg)](https://kiro.dev/launch/mcp/add?name=Kling+AI+China&config=%7B%22url%22%3A%22https%3A%2F%2Fklingai.com%2Fmcp%2Fplugin%22%2C%22disabled%22%3Afalse%2C%22autoApprove%22%3A%5B%5D%7D)

This one-click link adds the China remote MCP server. Kiro handles OAuth
for this endpoint. Image, video and audio generation consumes credits in the signed-in
China Kling account.

To install the full Agent Plugin with its bundled Skills, open **Powers** →
**Add Custom Power** → **Import power from GitHub** and enter
`https://github.com/klingai-tech/claude-plugin-cn`. Kiro reads the root
`plugin.json` and `mcp.json`; see the [Kiro install guide](https://kiro.dev/docs/powers/installation/).


### Antigravity CLI

可灵国内版的 Google Antigravity 官方插件由 [Antigravity 插件仓库 `cn` 分支](https://github.com/klingai-dev/antigravity-plugin/tree/cn)维护。推荐使用专用插件：

```bash
git clone --branch cn --single-branch https://github.com/klingai-dev/antigravity-plugin.git antigravity-plugin-cn
cd antigravity-plugin-cn
agy plugin install .
```

Antigravity CLI 也可以直接导入已安装的 Claude Code 插件：

```bash
claude plugin marketplace add klingai-tech/claude-plugin-cn
claude plugin install kling-ai-cn@klingai-cn
agy plugin import claude
agy plugin list
```

If Kling AI CN is already installed in Claude Code, run `agy plugin import claude` and `agy plugin list`. Antigravity imports plugins from your Claude Code profile, so review the imported plugins. Complete OAuth in Antigravity with your China Kling account. Image, video and audio generation uses China Kling credits.

## China service policies and data flow

- [Privacy policy](https://klingai.com/docs/privacy-policy)
- [User service agreement and support contacts](https://klingai.com/docs/user-policy)

The plugin connects to the declared China MCP server at `https://klingai.com/mcp/plugin`. Prompts and reference media are sent to Kling AI for processing. When the server returns an upload ticket, the host sends the selected file and ticket directly to the provider-supplied upload URL; this is an additional HTTP upload step outside the MCP transport. Do not log the ticket or signed URL.

Image, video and audio generation consumes Kling AI credits. The bundled skills do not implement checkout, payment, or credit purchases. Refer to the China service policies for account, content storage, deletion, and paid-service terms. The privacy policy does not specify a fixed retention period for data received from Claude.

## 商标与许可范围

Kling, KLING AI, 可灵 and related marks are trademarks of KLING AI Pte Ltd and
its affiliates. This license covers the plugin source in this repository only,
not the Kling AI service or its generated content.
