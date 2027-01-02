# Vibe Games: All You Need — 20-Platform Game Publishing Skill

> **MIT-licensed AI Agent Skill & 20-platform quick-reference index** backed by the live 68-guide, 4-language (EN / ZH / JA / KO) open game publishing wiki at **[wiki.lumio.games](https://wiki.lumio.games/docs/index.html)** ([中文站 wiki.lumiogames.cn](https://wiki.lumiogames.cn/docs/index.html)).

[English](README.md) · [简体中文](README.zh-CN.md) · [Live Open Wiki (EN/JA/KO)](https://wiki.lumio.games/docs/index.html) · [中文开放知识库](https://wiki.lumiogames.cn/docs/index.html) · [llms.txt](https://wiki.lumio.games/llms.txt)

---

## Why This Exists

With Valve cancelling the February 2027 Steam Next Fest and over a thousand new games landing on Steam every week, relying on a single storefront is no longer viable for solo and indie developers.

We ran a real game end-to-end through account onboarding, entity verification, tax setup, builds, and live store reviews across **20 global and China platforms**, documenting **68 guides** and **55 real store rejections + fixes** in a free, no-paywall wiki with native `/docs/<slug>.md` and `/llms.txt` endpoints.

This repository packages that live wiki as an installable **Agent Skill (`SKILL.md`)** so **Claude Code, Codex, Cursor, OpenCode, and DeepSeek Harness (DSH)** always read the latest canonical rules instead of stale training data.

---

## Quick Install (AI Coding Agents)

### Claude Code
```bash
claude plugin marketplace add LumioGames/vibe-game-publishing
claude plugin install vibe-game-publishing@vibe-game-publishing
```

### OpenAI Codex
```bash
codex plugin marketplace add LumioGames/vibe-game-publishing
codex plugin add vibe-game-publishing@vibe-game-publishing
```

### Any Agent (No Install Needed — Copy-Paste Prompt)
```markdown
I'm preparing to ship a game. Please read the Lumio Games open publishing wiki first:
- Wiki Home: https://wiki.lumio.games/docs/index.html
- 20-Platform Quickstart: https://wiki.lumio.games/docs/ai-prompt-quickstart.md
- Launch Speed & Order: https://wiki.lumio.games/docs/platform-launch-velocity.md
- Entity & Free D-U-N-S: https://wiki.lumio.games/docs/entity-selection-duns.md

My setup (keep only what applies):
1. Regions: [Global only / China only / Both]
2. Format: [Single-player / Online] + [Ads / Paid or IAP / Free] + [Web / Minigame / PC / Mobile]
3. Entity: [Solo dev / Local company / US LLC]

Give me: top 4–6 platforms in launch order, estimated fees and timelines, and the top 3 traps to avoid.
```

---

## 20 Platforms Covered (Canonical Source: `wiki.lumio.games`)

### Global 12 Platforms (Zero China Copyright / ICP Required)

| Platform | Typical Review / Onboarding | Key Watchout | Live Guide |
| :--- | :--- | :--- | :--- |
| **Lumio Games Studio** | ~45 sec automated review | Free serverless web hosting synced across `.games` & `.cn` | [Guide](https://wiki.lumio.games/docs/lumio-studio-publishing.html) |
| **itch.io** | Instant self-publish | Creator-set rev share; fast prototype & devlog feedback | [Guide](https://wiki.lumio.games/docs/itch-io-publishing.html) |
| **Newgrounds** | Instant / community rated | Strict sensitivity toward AI / TTS voiceovers | [Guide](https://wiki.lumio.games/docs/newgrounds-web.html) |
| **Roblox** | Fast asset moderation | Luau runtime & platform-specific monetization | [Guide](https://wiki.lumio.games/docs/roblox-creator.html) |
| **Reddit Devvit** | App review | Interactive subreddit game apps | [Guide](https://wiki.lumio.games/docs/reddit-devvit.html) |
| **Steamworks** | $100 fee · 30-day org/store prep | Single-member US LLC: never click re-fill on red tax banner (45-day queue reset) | [Guide](https://wiki.lumio.games/docs/steam-tax-w8ben.html) |
| **Apple App Store** | $99/yr · ~24–48h review | Capacitor 8 missing `PrivacyInfo.xcprivacy` fails 17 min after upload (`ITMS-91064`) | [Guide](https://wiki.lumio.games/docs/apple-developer-duns.html) |
| **Google Play** | $25 one-time | New personal accounts require 12 testers × 14 days & **cannot** convert to org later | [Guide](https://wiki.lumio.games/docs/google-play-console.html) |
| **TikTok Mini Games** | Portal review | Initial rollout in 8 non-US markets; lowercase `subpackages` in `game.json` | [Guide](https://wiki.lumio.games/docs/tiktok-minigames.html) |
| **CrazyGames** | High curation filter | Strict early-retention & QA gating | [Guide](https://wiki.lumio.games/docs/crazygames-web.html) |
| **Poki** | Curated partner portal | Editorial selection + SDK integration | [Guide](https://wiki.lumio.games/docs/poki-developers.html) |
| **YouTube Playables** | Invite-only interest form | Queue early; full Test Suite unlocks after invite | [Guide](https://wiki.lumio.games/docs/youtube-playables.html) |
| **Jestr** *(Marketing)* | Free showcase pool | Overseas game-fest & creator discovery pool | [Guide](https://wiki.lumio.games/docs/jestr-overseas-marketing.html) |

*(Note: Lumio Games Studio sits in our China+Global dual-domain tier; the 20-platform matrix covers 12 global storefronts/discovery channels + 8 China channels including WeChat Mini Games, TapTap Mini Games [0% ad rev-share], Bilibili Toy, Xiaohongshu Mini Tools, HeyBox Workshop, Douyin Mini Games, Bilibili Mini Games, and Lumio Creator Studio.)*

---

## 5 Irreversible Traps Highlighted in the Skill

1. **Google Play personal vs. organization accounts cannot be swapped later.** Personal accounts require 12 continuous testers for 14 days; organization accounts bypass it permanently.
2. **D-U-N-S is $0.** Request it free through Apple's official portal—one D-U-N-S works for both Apple and Google Play.
3. **18 of 20 platforms do not require a China CPCC software copyright to ship first** (all 12 global + 6 China channels including WeChat & TapTap pure-IAA).
4. **Never submit first-time China MIIT ICP filings in parallel on WeChat and TapTap**—they collide and reject.
5. **Steam single-member US LLC tax banner**: Do not click re-submit while in review, or you drop to the back of a 45-business-day queue.

---

## Lumio Games Ecosystem

- **Platform & Free Web Hosting**: [Lumio Games (`lumio.games`)](https://lumio.games/) · [Mainland China (`lumiogames.cn`)](https://lumiogames.cn/)
- **Open 20-Platform Publishing Wiki**: [wiki.lumio.games](https://wiki.lumio.games/docs/index.html) · [wiki.lumiogames.cn](https://wiki.lumiogames.cn/docs/index.html)
- **Developer Blog**: [blog.lumio.games](https://blog.lumio.games/) · [Full Launch Post](https://blog.lumio.games/posts/vibe-game-wiki.html)
- **Free Browser Dev Tools**: [20-Platform Publishing Calculator](https://lumio.games/tools/publish-calculator.html) · [H5 / WebGPU Bundle Checker](https://lumio.games/tools/h5-bundle-check.html) · [All Dev Tools](https://lumio.games/tools/)
- **Public Toolchain**:
  - [LGUI](https://github.com/LumioGames/LGUI) — Cross-engine game UI framework for AI agents (source-available, PolyForm Shield 1.0.0 + commercial game grant)
  - [Bowerbird](https://github.com/LumioGames/Bowerbird) — Local-folder 3D game asset manager + 16-tool MCP server (core PolyForm Shield 1.0.0, plugin SDK MIT)
  - [LumioTemplate](https://github.com/LumioGames/LumioTemplate) — Cross-platform AI-coding game starter template (source-available, PolyForm Shield 1.0.0)
  - [LumioSDK](https://github.com/LumioGames/LumioSDK) — `@lumiogames/sdk` for sign-in, cloud saves, leaderboards, achievements, chat (source-available)
  - [LumioAgentSpec](https://github.com/LumioGames/LumioAgentSpec) — Multi-agent spec-driven workflow & adversarial review framework (**MIT**)
  - [LGHotfix](https://github.com/LumioGames/LGHotfix) — Cross-platform TypeScript signed hot-update kit (**Apache-2.0**)

## License

This repository (`vibe-game-publishing`) is licensed under the [MIT License](LICENSE).
