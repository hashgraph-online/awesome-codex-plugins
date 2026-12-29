<h1 align="center">spec-superflow</h1>

<p align="center"><strong>按需使用的工程技能与复杂任务交接工具</strong></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT License"></a>
  <a href="https://github.com/MageByte-Zero/spec-superflow/stargazers"><img src="https://img.shields.io/github/stars/MageByte-Zero/spec-superflow" alt="GitHub Stars"></a>
  <a href="https://www.npmjs.com/package/spec-superflow"><img src="https://img.shields.io/npm/v/spec-superflow" alt="npm version"></a>
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> · <a href="#任务材料">任务材料</a> · <a href="#skills">Skills</a> · <a href="#安装">安装</a> · <a href="#命令">命令</a> · <a href="#关注码哥跳动">公众号</a> · <a href="docs/README_en.md">English</a>
</p>

---

当前版本：`v3.0.0`

显式启用 spec-superflow 后，简单工作在当前会话内完成，复杂工作留下可恢复的任务和证据。插件沿用 OpenSpec 的结构化 Delta 和 Superpowers 的验证方法，零运行时依赖。

## 快速开始

- “用 spec-superflow 把阈值从 5 改到 6，验证边界。” 检查现有规则，验证 5、6、7，不强制建文件、跑流程命令或切分支。
- “用 spec-writer 只设计新增独立风控规则的架构。” 检查现有注册机制、计数边界、超时和回滚，写清未决取舍，停在设计。
- “继续 changes/limit，先查迁移是否已执行。” 根据恢复摘要补查缺失证据，核实副作用后继续，避免重放。

## 任务材料

单独设计或评审可以直接使用项目文档。已有可交接的项目清单时复用它，避免并行维护两份进度。需要 CLI 恢复、正式审批或同步规范时，在新目录运行一次 `ssf init changes/<name>`。CLI 创建 `.ssf.json`，其余材料使用普通 Markdown。详见[随包指南](templates/v3.md)。

| 材料 | 何时需要 |
|---|---|
| `spec.md` | 行为、范围、禁止事项和验收需要长期可查 |
| `design.md` | 架构方案或重要技术取舍，记录职责、数据流、备选、失败与回退 |
| `tasks.md` | 复杂实施、跨会话或交接。每个交付结果一行，保留验收引用和证据位置 |
| `specs/<能力>/spec.md` | 更新项目长期规范时使用结构化 Delta |

初始化时按需组合选项。复杂工作用 `--tasks` 防止清单丢失。正式审批用 `--approval spec,design` 指定受批材料，进度更新不影响批准。同步规范前用 `--base limit` 记录起始版本，每个能力指定一次。重复的 `--approval` 参数会合并。

## Skills

六个入口独立可用。点名专业技能时直接进入，无需先读通用入口。普通实现、验证、交付由同一个入口处理。只有当前问题需要额外专业判断时才加载对应技能。

| 当前需求 | 选择哪个入口 |
|---|---|
| 直接实施、核对交付、恢复任务或通用请求 | `workflow-start` |
| 现有约定无法确定业务行为 | `need-explorer` 用具体输入澄清差异 |
| 规格或架构设计 | `spec-writer` 根据项目约束选择做法，按需记录取舍 |
| 间歇性故障、根因未知或修复反复失败 | `bug-investigator` 对比成功与失败样本 |
| 独立审查设计或变更 | `code-reviewer` 核对真实调用、风险及证据，纯评审不改代码 |
| 明确要求同步长期规范 | `spec-merger` 核对基线和差异，另获写入授权才应用 |

专业指导留在相关技能里。例如设计可靠通知时，检查提交与发送之间的故障窗口。已有可靠投递机制时直接复用。架构与测试指南只在需要补充判断时读取。

## 命令

本地运行 `npm install` 和 `npm run build` 后，用 `node scripts/spec-superflow.mjs` 替换下文 `ssf`。安装后的 Skill 只使用随包 CLI。

```bash
# 需要交接的示例
ssf init changes/limit --tasks
# 在 changes/limit/tasks.md 中记录待办和证据
# 仅在上下文缺失或换会话时恢复
ssf resume changes/limit --json
# 材料就绪后检查一次，已包含 validate
ssf workflow check changes/limit --json
```

工作中途需要交接或审批，可以用 `ssf init changes/limit --extend --tasks --approval spec` 增补要求，已登记的保护不会被移除。新增待同步的能力应在编写对应 Delta 前用 `--extend --base <能力>` 记录起点。无法确认起点时只预览。

复杂需求可以复用验收编号或短名称。例如，在 `spec.md` 中写 `- [R1] 第六次请求必须拒绝`，在 `tasks.md` 中写 `- [ ] [R1] 验证第五、六、七次的边界`。一项任务可以引用多个验收项。删除最后一条引用会在 `uncovered` 中列出缺口。未标注的自然语言需求仍需人工或模型逐项核对。

清单保留已完成项和容易漏掉的交付物。用一个 `## Handoff` 就地更新无法从现场推断的决定、限制、失败、操作回执和下一步。日志只留引用。换会话前确认对方能读到这些文件。`resume` 返回待办、交接说明和缺口，报错也要核对可读事实。先查实际效果，禁止重放结果不明的操作。

仅在需要草稿反馈时用 `validate`。暂停时只更新进度。受管任务交付就绪后，用 `workflow check` 一次核对材料、Delta 内容、待办、批准和同步状态，不回显交接正文。基线冲突另由 `sync --preview` 检查。输入未变就复用已有结果。

模型仍需独立核对原始行为和评审范围。关键测试预期、夹具或调用方式改变并可能丢失覆盖时，在隔离副本中用原断言复验新实现，保留必要的测试准备。未获授权的语义变化按回归报告，无法安全复验时明确缺口。CLI 不自动运行项目测试。

需要正式审批时，用 `workflow request` 展示范围和版本，取得同意后用 `workflow approve` 记录，撤回用 `workflow revoke`。会话记录不能证明身份或授予发布权限。同步前运行 `sync <dir> --preview`，核实起点、差异、行为和写权限后才可运行 `sync <dir> --apply <digest>`。

规范写入时使用短期项目锁，依赖本地文件系统支持同目录硬链接。已有文件保留 POSIX 访问模式，新文件默认 `0600`。遇到异常中断，先核实没有活动写入者，再对照 `changes/.ssf-publish.lock`、任务中的 `.ssf-write.lock`、目标目录下 `.ssf-*/original` 和当前规范恢复现场。切勿直接删除锁或备份。详见[发布核对清单](docs/release-checklist.md)。

## 安装

需要 Node.js 20 或更高版本。安装渠道尚未提供 v3 时，请按[本地使用说明](INSTALL.md#本地使用)运行源码，使用前核对随包 CLI 版本。

**从 v2 升级**时请保留旧任务，在新目录开始工作。v3 不迁移或恢复旧任务。技能与 CLI 一起更新，确认客户端只加载上表中的六个入口。

### Claude Code

```bash
/plugin marketplace add MageByte-Zero/spec-superflow
/plugin install spec-superflow@spec-superflow
```

### OpenAI Codex CLI / App

```bash
codex plugin marketplace add MageByte-Zero/spec-superflow --ref v3.0.0
codex plugin add spec-superflow@spec-superflow
```

Codex 不启用 SessionStart 自动注入。可直接调用专业技能，实施、交付和恢复使用 `workflow-start`。

### Cursor

```bash
npx spec-superflow@latest install-cursor
```

### GitHub Copilot CLI

```bash
copilot plugin marketplace add MageByte-Zero/spec-superflow
copilot plugin install spec-superflow@spec-superflow
```

### Gemini CLI

```bash
gemini extensions install https://github.com/MageByte-Zero/spec-superflow
```

### CatPaw（妙手，导入包预览）

```bash
node scripts/spec-superflow.mjs package-catpaw ./catpaw-spec-superflow
```

在妙手「技能」中导入生成的文件夹。包内包含同版本 CLI 和六个独立技能，升级时一起重新导入。目前已验证包结构与本地 CLI，尚未完成妙手客户端验收。

项目另支持 19 个 AI 编程平台。其他平台的安装器、目录和卸载方式见 [INSTALL.md](INSTALL.md)，能力差异见 [平台矩阵](docs/platform-matrix.md)。

## 关注「码哥跳动」

<p align="center">
  <img src="assets/magebyte-wechat.jpg" alt="码哥跳动微信公众号二维码" width="220">
</p>

<p align="center">扫码关注公众号「码哥跳动」，获取 AI 编程工作流、工程实践和 spec-superflow 项目更新。</p>

## 开发

```bash
npm install
npm run build
npm test
npm run validate
npm run check-versions
```

贡献说明见 [CONTRIBUTING.md](CONTRIBUTING.md)，版本历史见 [CHANGELOG.md](CHANGELOG.md)。

## License

[MIT](LICENSE)
