<h1 align="center">spec-superflow</h1>

<p align="center"><strong>轻量、可恢复，从明确范围到验证完成的 AI 编程工作流</strong></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT License"></a>
  <a href="https://github.com/MageByte-Zero/spec-superflow/stargazers"><img src="https://img.shields.io/github/stars/MageByte-Zero/spec-superflow" alt="GitHub Stars"></a>
  <a href="https://www.npmjs.com/package/spec-superflow"><img src="https://img.shields.io/npm/v/spec-superflow" alt="npm version"></a>
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> · <a href="#两个执行路径">执行路径</a> · <a href="#9-个-skills">Skills</a> · <a href="#安装">安装</a> · <a href="#命令">命令</a> · <a href="#关注码哥跳动">公众号</a> · <a href="docs/README_en.md">English</a>
</p>

---

spec-superflow 把 OpenSpec 的结构化规划与 Superpowers 的验证纪律组合成一个自包含插件。v2 将新任务收敛为两个入口：明确的小改动直接执行，需要共同确认范围的改动先形成一份短计划再执行。

当前版本：`v2.1.0`

默认行为偏向低成本：当前会话内执行、最终审查一次、最终验证一次、普通调试留在执行阶段。子代理、逐波审查和 worktree 都需要显式选择。

Marketplace 与各平台安装器会把 Skill 和同版本 CLI runtime 一起升级。Skill 只调用当前安装包内的 runtime，不会误用 `PATH` 中另一份旧 `ssf`。

## 为什么是 v2

旧流程把任务分成多个模式，并在规划、契约、执行和审查之间复制状态。复杂任务可以得到约束，但普通任务也会承担固定成本，状态或收据损坏时还可能反复回跳。

v2 删除新任务的模式问卷和手写 `execution-contract.md`，一份执行计划就是唯一的执行依据：

| 旧默认 | v2 默认 |
|---|---|
| 五种路径选择 | `direct` 或 `planned` |
| 四份规划文档 + 手写契约 | proposal/design/tasks + 每个声明能力的 delta spec；不写契约 |
| 逐阶段确认 | planned 只确认一次具体计划 |
| SDD/子代理和逐任务审查 | 当前会话执行 + 最终审查 |
| 自动 worktree | 当前目录特性分支；worktree 显式启用 |
| 调试切换独立状态 | 普通诊断留在 `executing` |
| 多处缓存可阻塞计划 | 已批准的 schema v2 执行计划是唯一判断依据 |

已有变更保留原有文件、执行进度和审查结果，不会被自动迁移或重置；但旧审批在新版路径绑定摘要下已失效，恢复旧任务需按新版流程重新登记并批准。默认 Skill 只保留 v2 流程；识别到旧版收据或执行计划时，才按需读取[旧流程恢复规则](docs/legacy-workflow.md)。

## 快速开始

要求 Node.js 20+。

```bash
npm install -g spec-superflow
mkdir -p changes/fix-login-timeout
```

目标、边界和验证方式已经明确时，直接执行：

```bash
ssf workflow start changes/fix-login-timeout \
  --path direct \
  --scope "修复登录超时，不改变认证协议"

ssf workflow complete changes/fix-login-timeout \
  --verification-command "npm test"
```

范围需要先对齐时，创建完整规划集：

```text
changes/add-session-refresh/
├── proposal.md              # 目标、边界、验收、风险
├── design.md                # 技术决策与「受影响能力」清单
├── specs/add-session/spec.md # design 声明的每个能力一份 delta spec
└── tasks.md                 # 有序 checkbox 任务及每项完成后的检查结果
```

先登记待批准单，把各产物的路径、逐文件 sha256、组合哈希和每份 3–5 行要点展示给用户（不要在对话里粘贴全文，用户要求时再贴）；用户明确批准后再记录回执并进入执行：

```bash
ssf workflow start changes/add-session-refresh --path planned
# 输出逐文件 hash、artifacts hash 与 token；确认用户已看过产物路径与要点后再 approve（全文按需）
ssf workflow approve changes/add-session-refresh \
  --proposal-hash "<proposal sha256>" \
  --artifacts-hash "<artifacts sha256>" \
  --token "<pending token>" \
  --approval-quote "<用户批准原话>"

ssf workflow start changes/add-session-refresh \
  --path planned
# 已覆盖当前产物的批准会直接复用；--reason 只在需要记录具体决定时添加

ssf workflow complete changes/add-session-refresh \
  --verification-command "npm test"
```

纯文档、配置或工具改动没有行为变化时，可用 `--minimal-plan "<一句话改动描述>"` 豁免 design/spec；描述会写入待批准单和回执并展示给用户，不会静默豁免。

批准后修改 `proposal.md`、`tasks.md`、specs 或 design 会使回执失效，必须重新展示变更后的路径、哈希与要点并重新批准。批准过期、无效或缺失时，`workflow complete`（`verified` 与 `--accept-risk` 都适用）会在重新批准前拒绝收尾，变更保持 executing。

`planned` 默认生成 `inline + final` 执行计划。只有明确需要委派时才增加 `--mode sdd`；只有确实需要独立目录时才运行 `ssf isolate <dir> --worktree`。

## 两个执行路径

### Direct

适合意图清楚、影响面可判断、验证可复现的改动。它不生成规划包、推荐收据或执行契约，只记录用户请求的范围和最终验证结果。

如果执行中发现范围扩大，补齐 `proposal.md` 和 `tasks.md`，再以一次明确批准升级到 `planned`，无需重开状态机。

### Planned

适合跨模块、公共接口、数据语义、安装器或状态机等需要先对齐的改动。

- `proposal.md`：目标、非目标、验收条件、主要风险。
- `design.md`：技术取舍，以及 `## 受影响能力（Affected Capabilities）` 清单。
- `specs/<capability>/spec.md`：design 声明的每个受影响能力都必须有一份，且与清单一一对应。
- `tasks.md`：唯一编号的 checkbox 任务，每项写清完成条件和检查结果。
- `design.md`/`specs/` 缺一不可；只有纯文档、配置或工具改动才用 `--minimal-plan "<描述>"` 显式豁免。

实现默认在当前会话串行完成，最后审查完整 Git range。失败审查必须使用稳定 issue ID；同一问题连续三次仍未解决时才进入人工裁决，不把无关问题累计成死循环。

## 9 个 Skills

Skill 是按需加载的职责模块，不是每次都要走完的九个阶段。新任务只调用当前工作需要的 skill；旧状态机和契约规则仅用于恢复已有变更。

| Skill | 作用 | v2 中何时使用 |
|---|---|---|
| `workflow-start` | 识别新任务或恢复已有 change，选择 `direct` / `planned` 并建立执行上下文 | 显式启用 spec-superflow 时的入口；普通编码会话不自动激活 |
| `need-explorer` | 澄清问题、范围、非目标和成功标准，比较可选方案 | 需求模糊或需要先做取舍时按需使用 |
| `spec-writer` | 按 `templates/` 编写 proposal/design/specs/tasks；禁止参照历史 change 格式 | `planned` 路径需要形成可批准计划时使用 |
| `build-executor` | 按已授权范围实现、运行相关验证并记录必要进度 | `direct` 和已批准的 `planned` 都进入这里；默认当前会话连续执行 |
| `bug-investigator` | 复现问题、追踪根因、验证最小修复，避免试错循环 | 执行中遇到缺陷或测试失败时调用；新任务仍停留在 `executing` |
| `code-reviewer` | 审查完整 Git range，验证范围、正确性和实现质量 | Native 默认只做一次最终审查；逐波审查仅在显式选择时使用 |
| `spec-merger` | 将 change 中的 delta specs 原子同步到主规格库并检测冲突 | 只有实际存在 delta specs 时，在完成前使用 |
| `release-archivist` | 运行最终验证，记录验证通过或用户明确接受风险，并处理已授权的合并与归档 | 实现完成时使用；失败保留实际结果并返回执行阶段修复 |
| `contract-builder` | 维护旧变更的 `execution-contract.md` 和既有审批义务 | 仅兼容 legacy change；新 `direct` / `planned` 不调用 |

典型调用链保持短小：

```text
Direct:  workflow-start → build-executor → release-archivist
Planned: need-explorer? → spec-writer → workflow-start → build-executor
         → code-reviewer → spec-merger? → release-archivist
Bug:     build-executor → bug-investigator → build-executor
Legacy:  按已有状态恢复；必要时才进入 contract-builder
```

其中 `?` 表示只有满足条件才调用。默认链路不创建子代理、不逐任务审查，也不自动创建 worktree。

## 完成任务、处理失败与恢复

`workflow complete` 会执行一次最终验证。planned 路径还会检查任务、最终审查、已有 delta spec 的同步状态以及覆盖当前规划产物的有效批准；过期、无效或缺失批准会在重新批准前同时阻止 verified 与 accepted-risk 收尾。失败保持在执行阶段，修复后重试；不会把失败写成通过。

这里的“完成”不是让 AI 写一句“已经修好”，而是保存可以核对的结果：执行了什么验证命令、退出码是多少、审查覆盖了哪段 Git 变更，以及检查是否通过。验证通过后状态记为 `verified`；只有用户明确同意带着已知问题交付时，才记为 `accepted-risk`。验证失败、Git 审查范围为空或记录损坏，都不能算完成。

用户决定带着已知问题结束时，可以显式记录风险：

```bash
ssf workflow complete changes/example \
  --accept-risk \
  --confirm \
  --reason "接受已记录的兼容性限制，后续单独处理"
```

结果是 `accepted-risk`，原来的失败结果仍会保留，并且不会自动合并分支。

恢复已有任务：

```bash
ssf resume changes/example
ssf checkpoint list changes/example
```

缺失或损坏的授权记录、审查结果或 Git 范围信息会明确报错；工具不会用默认值伪造通过。完整状态与兼容规则见 [状态机文档](docs/state-machine.md)。

## Git 隔离

默认在当前 checkout 创建特性分支，减少目录切换和路径漂移：

```bash
ssf isolate changes/example
```

只有需要同时维护多个 checkout 时才使用 worktree：

```bash
ssf isolate changes/example --worktree
```

隔离信息会记录目标仓库、分支和路径；恢复时必须匹配这份记录。`ssf finish` 只处理已验证的隔离分支，验证失败会保留分支和工作目录供修复。

## 安装

### Claude Code

```bash
/plugin marketplace add MageByte-Zero/spec-superflow
/plugin install spec-superflow@spec-superflow
```

### OpenAI Codex CLI / App

```bash
codex plugin marketplace add MageByte-Zero/spec-superflow --ref v2.1.0
codex plugin add spec-superflow@spec-superflow
```

Codex 不启用 SessionStart 自动注入；请按需调用 `workflow-start`，或进入已有 spec-superflow change 后恢复。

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

在妙手「技能」中导入生成的文件夹。包内包含同版本 CLI 和九个流程技能，升级时一起重新导入。此命令随下一版本发布；目前已验证包结构与本地 CLI，尚未完成妙手客户端验收。

项目另支持 19 个 AI 编程平台。其他平台的安装器、目录和卸载方式见 [INSTALL.md](INSTALL.md)，能力差异见 [平台矩阵](docs/platform-matrix.md)。

## 命令

| 命令 | 用途 |
|---|---|
| `ssf workflow start <dir> --path direct|planned` | 启动新任务 |
| `ssf workflow complete <dir> ...` | 验证并记录交付结果 |
| `ssf isolate <dir> [--worktree]` | 创建特性分支或显式 worktree |
| `ssf resume [dir]` | 读取恢复上下文 |
| `ssf checkpoint save|list|show` | 保存或读取任务级恢复点 |
| `ssf validate <dir>` | 验证规划和 delta spec |
| `ssf sync <dir>` | 原子同步 delta spec 到发布基线 |
| `ssf doctor` | 检查安装、版本和资源一致性 |
| `ssf finish <dir>` | 验证并合并已记录的隔离分支 |
| `ssf package-catpaw <new-dir>` | 生成妙手可导入的完整技能文件夹 |

运行 `ssf --help` 查看完整命令。`workflow recommend/select/accept`、旧 execution plan 和八状态路由只用于恢复 v1 变更。

## 设计边界

- **按需规划**：小改动不承担完整 SDD 的固定成本。
- **一次批准即可执行**：新 planned 任务把批准范围和执行模式写入 schema v2 执行计划，后续不重复确认。
- **结果必须可核对**：空 Git range、截断范围、损坏 hash 或过期审查不能通过。
- **人类决策可见**：可接受风险，但必须留下理由，且不能伪造验证成功。
- **零运行时依赖**：CLI 使用 Node.js 标准库；TypeScript 仅用于构建。
- **按需加载**：普通会话不应被 SessionStart 或全局规则强制注入完整工作流。

项目借鉴 [OpenSpec](https://github.com/Fission-AI/OpenSpec) 的规格组织与 [Superpowers](https://github.com/obra/superpowers) 的 TDD、调试和审查纪律，但运行时不依赖二者。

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
