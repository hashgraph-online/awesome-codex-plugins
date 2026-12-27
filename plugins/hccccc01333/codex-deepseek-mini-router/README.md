<p align="center">
  <img src=".github/readme/hero.svg" alt="DeepSeek Mini-Router for Codex — Pro 一句锚定，Flash 决策与验证。" width="100%">
</p>

<h1 align="center">DeepSeek Mini-Router <sub>for Codex</sub></h1>

<p align="center">
  <strong>Pro 只留官方 Minimal 一句，Flash 自动走 decide &amp; verify。</strong><br>
  <strong>TL;DR</strong> — 给 Codex 里的 DeepSeek 注入两套工作契约：Pro 极简锚定、Flash 决策与验证，钩子为主、技能兜底、全程可审计。
</p>

<p align="center">
  <a href="README.en.md">English</a> | <strong>中文（默认）</strong>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/github/license/hccccc01333/codex-deepseek-mini-router?style=flat-square&amp;label=license&amp;color=22D3EE"></a>
  <img alt="Language: JavaScript" src="https://img.shields.io/badge/language-JavaScript-F7DF1E?style=flat-square&amp;logo=javascript&amp;logoColor=black">
  <a href="plugins/deepseek-minimal-anchor/package.json"><img alt="Tests: 17 passing" src="https://img.shields.io/badge/tests-17%20passing-2EA043?style=flat-square&amp;logo=nodedotjs&amp;logoColor=white"></a>
  <a href="https://github.com/hccccc01333/codex-deepseek-mini-router"><img alt="GitHub stars" src="https://img.shields.io/github/stars/hccccc01333/codex-deepseek-mini-router?style=social"></a>
  <a href="https://github.com/hccccc01333/codex-deepseek-mini-router/forks"><img alt="GitHub forks" src="https://img.shields.io/github/forks/hccccc01333/codex-deepseek-mini-router?style=social"></a>
  <a href="https://github.com/hccccc01333/codex-deepseek-mini-router/issues"><img alt="Issues: welcome" src="https://img.shields.io/badge/issues-welcome-4D6BFE?style=flat-square&amp;logo=github&amp;logoColor=white"></a>
  <a href="https://github.com/hccccc01333/codex-deepseek-mini-router/pulls"><img alt="PRs: welcome" src="https://img.shields.io/badge/PRs-welcome-22D3EE?style=flat-square&amp;logo=github&amp;logoColor=0B1220"></a>
</p>

<p align="center">
  <a href="#why">为什么</a> ·
  <a href="#install">快速开始</a> ·
  <a href="#how-it-works">工作模式</a> ·
  <a href="#architecture">路由架构</a> ·
  <a href="#evidence">实测证据</a> ·
  <a href="#naming">v4 命名</a> ·
  <a href="#development">开发</a> ·
  <a href="#star-history">Star 历史</a> ·
  <a href="#contributing">参与贡献</a>
</p>

<a id="why" name="why"></a>

## 💡 为什么是 Mini-Router

给 Codex 里的 DeepSeek 模型（`deepseek-v4-pro` / `deepseek-v4-flash`）注入「Pro 极简锚定 + Flash 任务感知路由」的插件：Pro 只注入官方 Minimal 的一句系统提示词，Flash 按任务锁定 decide & verify 路由 persona；桌面应用钩子不可用时由内置技能兜底，会话会主动说明当前走哪条通道。

**适用对象**：在 Codex（桌面或 CLI，官方 Responses API）里使用 DeepSeek 的人；希望 Pro 保持官方 Minimal 一句的极简锚定（社区实测的高分条件），希望 Flash 稳定「决策 + 验证」而不是长篇自说自话。

在 6 任务 BigCodeBench 子集（`deepseek-v4-flash`）上的实测：
**基线 8/12 → 路由 v0 10/12 → 路由 v4「decide & verify」16/18**。
完整方法、逐题矩阵与诚实边界见 [docs/evidence.md](docs/evidence.md)；可复现跑批见 [bench/README.md](bench/README.md)。

### 亮点

| | 能力 | 落点 |
| :---: | --- | --- |
| 🎯 | **Pro 极简锚定** | 只注入官方 Minimal 一句，不再追加任何引导 |
| ⚡ | **Flash 决策 + 验证** | 一步定任务类型，每个推理块以决策或信息需求收尾，写码后跑具体检查、失败重试一次 |
| 🔒 | **会话内锁定** | 模式不中途翻转；上下文压缩（compact）后自动重新锚定契约 |
| 🛡️ | **双通道交付** | 钩子为主通道（桌面 + CLI），内置技能兜底，并主动说明当前走哪条通道 |
| 🧾 | **每次注入可审计** | 写入 `~/.codex/deepseek-minimal-anchor-reports/hook-log.jsonl` |

<a id="install" name="install"></a>

## 🚀 快速开始

```sh
git clone https://github.com/hccccc01333/codex-deepseek-mini-router
cd codex-deepseek-mini-router
codex plugin marketplace add .
codex plugin add deepseek-minimal-anchor@codex-deepseek-mini-router
```

然后：

1. 信任钩子一次（应用插件设置或 CLI 的 `/hooks`）；信任按哈希绑定，插件更新后需重新信任并开新线程。
2. 新线程 + DeepSeek 模型，契约自动生效。
3. 随时问「mini-router 生效了吗」，助手会读审计日志回答（`~/.codex/deepseek-minimal-anchor-reports/hook-log.jsonl`）。

环境变量：

| 变量 | 取值 | 作用 |
| --- | --- | --- |
| `DEEPSEEK_MINIMAL_ANCHOR` | `always`、`never` | 强制 / 禁用 |
| `DEEPSEEK_MINIMAL_ANCHOR_MODE` | `auto`、`spec`、`react`、`flash` | 手动路由 |

<a id="how-it-works" name="how-it-works"></a>

## 🧭 工作模式

| 模式 | 谁触发 | 契约 |
| --- | --- | --- |
| pro | `deepseek-v4-pro`（自动） | **极简锚定**：只注入官方 Minimal 一句 `You are a helpful software engineer assistant.`，不再追加任何引导 |
| flash | `deepseek-v4-flash`（自动） | **决策 + 验证**：一步定任务类型、每个推理块以决策或信息需求收尾、写码后跑具体检查、失败重试一次 |
| spec / react | 仅环境变量强制（实验） | 保留旧分类 persona，仅作对照 |

模式会话内锁定，绝不中途翻转；Flash 每轮按任务复杂度注入引导（复杂任务附加「决策闭环」深锚），Pro 保持一句极简、不再追加。双通道交付：**钩子**是主通道（桌面 + CLI），把契约作为 developer 上下文注入；**技能**是兜底通道，携带同一份契约并主动说明当前走哪条通道。上下文压缩（compact）后会自动重新锚定契约，防止 persona 中途退化。每次注入都写入审计日志。

<a id="architecture" name="architecture"></a>

## 🗺️ 路由架构

<p align="center">
  <img src=".github/readme/architecture.svg" alt="路由架构：Pro 自动走官方 Minimal 一句；Flash 自动走 decide and verify；spec / react 仅在环境变量强制时启用；钩子主通道、技能兜底、每次注入写审计日志。" width="100%">
</p>

`pro` 与 `flash` 由模型自动选择；`spec` / `react` 只在环境变量强制时启用，用于 A/B 对照。模式在会话开始时锁定，compact 后重新锚定同一契约；钩子不可用时由内置技能接管，并说明当前通道。

<a id="evidence" name="evidence"></a>

## 📊 实测证据（可复现）

![Pass rate by arm](docs/pass-rate-by-arm.png)

![Per-task pass-rate heatmap](docs/per-task-heatmap.png)

![Reasoning-style metrics by persona variant](docs/thinking-metrics.png)

核心数字（BigCodeBench v0.1.4，6 任务子集，本地评分）：

| 臂 | 通过率 |
| --- | --- |
| Flash 基线（无插件，n=2） | 8/12（67%） |
| Flash v0 五锚（n=2） | 10/12（83%） |
| Flash v4 决策+验证（n=3） | **16/18（89%）** |
| Pro 基线（n=1） | 5/6（83%） |
| Pro 强制 spec（n=1） | 4/6（67%） |
| Pro 路由（n=1） | 5/6（83%） |

7 个 persona 变体筛选中，v4（决策 + 验证）是唯一超过 v0 的；思考链内容可从会话 transcript 的 `reasoning_text` 提取并打分。

> Pro 现在默认走极简一句锚定（路由不再用于 Pro）；上表中的 Pro static/router 是历史对照：路由对 Pro 没有带来超过基线的提升，所以 Pro 只保留 Minimal 条件。

诚实边界：样本小（n=1–3）、只测了「按规格实现」的 react 侧（spec 维护侧尚未在 Codex 里测）；措辞（I need vs let me）只换失败题不换总分；本项目不背书「超过 Opus 4.8」类第三方说法。完整方法见 [docs/evidence.md](docs/evidence.md)，跑批见 [bench/README.md](bench/README.md)。

<a id="naming" name="naming"></a>

## 🏷️ 「v4」到底是什么（命名对照）

README 里有两个容易混淆的编号：

- **插件版本**：v1 = 静态 minimal 锚定 → **v2 = 迷你路由（当前）**，这是插件代际；
- **Persona 变体**：v0–v6 是 Flash 工作契约的内部筛选编号，**不是插件版本**。

| Persona 变体 | Flash 契约 | 成绩（BigCodeBench 6 任务） |
| --- | --- | --- |
| v0 | 五锚（社区 w7 一脉） | 10/12（n=2） |
| v1 | 先复现 | 5/6（n=1） |
| v2 | 规格转代码 | 4/6（n=1） |
| v3 | 快速收敛 | 3/6（n=1） |
| **v4** | **决策 + 验证（当前默认）** | **16/18（n=3）** |
| v5 | 验证优先 | 4/6（n=1） |
| v6 | 决断第一人称（I need / I will） | 10/12（n=2） |

所以「router v4」= **persona 变体 4（决策 + 验证）**，不是插件 4.0。v4 是唯一超过 v0 的变体；v6 与 v0 持平，但优势在小样本上是任务级噪声（详见 [docs/evidence.md](docs/evidence.md)）。

<a id="development" name="development"></a>

## 🛠️ 开发 / 授权

```sh
cd plugins/deepseek-minimal-anchor
npm test            # 17 个自动化测试（路由 + 钩子）
```

跑批复现：见 [bench/README.md](bench/README.md)；图表：`python bench/make-charts.py`。MIT 许可（[LICENSE](LICENSE)），设计参考 dsh-router-standard、dsh-anchored-standard、modeltest（详见 [NOTICE.md](plugins/deepseek-minimal-anchor/NOTICE.md)）。社区项目，与 DeepSeek、OpenAI 无隶属关系。

官方 Plugins Directory 提交素材与自检清单：[docs/publish-checklist.md](docs/publish-checklist.md)。

<a id="star-history" name="star-history"></a>

## ⭐ Star History

<p align="center">
  <a href="https://star-history.com/#hccccc01333/codex-deepseek-mini-router&amp;Date">
    <img src="https://api.star-history.com/svg?repos=hccccc01333/codex-deepseek-mini-router&amp;type=Date" alt="Star History Chart for hccccc01333/codex-deepseek-mini-router" width="100%">
  </a>
</p>

<a id="contributing" name="contributing"></a>

## 🤝 参与贡献与反馈

- 🐛 **报告问题 / 提功能建议**：请到 [GitHub Issues](https://github.com/hccccc01333/codex-deepseek-mini-router/issues)。附上 DeepSeek 模型名、运行通道（桌面 / CLI）、钩子信任状态和最小复现步骤；涉及日志时请先脱敏。
- 🔧 **提交代码或文档**：欢迎 [Pull Request](https://github.com/hccccc01333/codex-deepseek-mini-router/pulls)。请说明改动目的与已执行的验证，并保持改动聚焦。
- 💬 **查看已有讨论**：[Issues](https://github.com/hccccc01333/codex-deepseek-mini-router/issues) · [Pull requests](https://github.com/hccccc01333/codex-deepseek-mini-router/pulls)。
- ⭐ **点个 Star**：[hccccc01333/codex-deepseek-mini-router](https://github.com/hccccc01333/codex-deepseek-mini-router)。如果它帮到了你，这颗 Star 就是最直接的支持。
