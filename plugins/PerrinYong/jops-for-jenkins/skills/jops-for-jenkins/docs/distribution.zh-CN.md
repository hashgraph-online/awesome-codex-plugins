# 安装 JOps for Jenkins

[English](distribution.md) | 简体中文

JOps 在 Agent 执行命令的机器上运行。在线操作需要已有 Jenkins 账号和可用的网络路径。同一会话只启用一份 Skill。

## GitHub 插件市场

准备 Git 和支持 `plugin` 的 Codex CLI。先注册项目自有市场，再安装插件。此方式独立于 OpenAI 官方市场。从内置 CLI 的本地 ZIP 迁移时，先移除 `jops-for-jenkins@jops-local`。

```sh
codex plugin marketplace add PerrinYong/jops-for-jenkins
codex plugin add jops-for-jenkins@jops
codex plugin list --marketplace jops --json
```

打开新会话，让 JOps 用内置程序离线自检并报告平台和版本。插件内置 Windows、macOS、Linux 的 x64 和 ARM64 程序，无需单独安装 CLI、配置 PATH 或编译。旧版 Codex 的缓存版本可能显示为 `local`。

[配置首次连接](#首次连接)时，把示例中的 `jops` 换成**已加载的 Skill** 目录下的入口。可让 Agent 告知技能目录的绝对路径。按运行命令的机器选择，Controller 和构建节点可以使用其他系统。

| 命令运行环境 | GitHub 插件入口 |
|---|---|
| macOS（Intel 或 Apple 芯片）、Linux（x64 或 ARM64）、WSL | `/bin/sh "$SKILL_DIR/tools/invoke-jops.sh" -- doctor --offline` |
| Windows 命名连接 | `& "$SkillDir/bin/windows-amd64/jops.exe" doctor --offline`（ARM64 设备改用 `windows-arm64`） |
| Windows DPAPI | `& "$SkillDir/tools/invoke-jops.ps1" -- doctor --offline` |

Shell 启动器根据 `uname` 返回的系统和架构，只执行对应的内置程序，保留参数、工作目录和退出码。尚未包含该脚本的旧版插件可以直接运行 `bin/<darwin|linux>-<amd64|arm64>/jops`。各平台都能用[命名连接](authentication.zh-CN.md)。WSL 按 Linux 配置，使用自己的路径和连接。

更新已安装的插件时，刷新市场清单后再次执行 `add`。

```sh
codex plugin marketplace upgrade jops
codex plugin add jops-for-jenkins@jops
```

新开会话并再次离线自检。从旧版升级也会同步安装 Skill 和六个平台的程序。已有 Jenkins 连接和独立 CLI 保持不变。卸载时依次执行 `codex plugin remove jops-for-jenkins@jops`、`codex plugin marketplace remove jops`。

## 其他 Agent

每个 Agent 只选一种方式。执行运维操作需要宿主能运行本地命令。纯聊天环境可以使用文档。

### Claude Code 原生市场

当 GitHub 默认分支包含 `.claude-plugin/marketplace.json` 后，执行以下命令。发布前请将第一条命令中的仓库名换成本地源码仓库的绝对路径。[市场清单](https://code.claude.com/docs/en/plugins/marketplace-reference)与 Codex 固定到同一份公开工具包。

```sh
claude plugin marketplace add PerrinYong/jops-for-jenkins
claude plugin install jops-for-jenkins@jops
claude plugin list --json
```

更新时依次执行 `claude plugin marketplace update jops` 和 `claude plugin update jops-for-jenkins@jops`。重启 Claude Code，确认命令列表包含 `/jops-for-jenkins:jops-for-jenkins`。卸载时依次执行 `claude plugin uninstall jops-for-jenkins@jops` 和 `claude plugin marketplace remove jops`。

### 项目或个人 Skill

| 宿主 | 项目目录 | 个人目录 | 重启后检查 |
|---|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `~/.claude/skills/` | `/jops-for-jenkins` |
| [OpenCode](https://opencode.ai/docs/skills/) | `.agents/skills/` | `~/.config/opencode/skills/` | `opencode debug skill` |
| [GitHub Copilot CLI](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) | `.agents/skills/` | `~/.copilot/skills/` | `copilot skill list --json` |
| [Pi](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md) | `.agents/skills/` | `~/.agents/skills/` | `/skill:jops-for-jenkins` |

已安装 Node 和 npm 时，在可信项目根目录**任选一条** [skills CLI](https://github.com/vercel-labs/skills) 命令。第一条用于 Claude Code，第二条安装到共享项目目录，可仅保留使用的 Agent 名称。确认前检查来源与目标目录。

```sh
npx skills@1.11.0 add https://github.com/PerrinYong/jops-for-jenkins/tree/codex-plugin/skills/jops-for-jenkins -a claude-code
npx skills@1.11.0 add https://github.com/PerrinYong/jops-for-jenkins/tree/codex-plugin/skills/jops-for-jenkins -a opencode github-copilot pi
```

项目级更新使用 `npx skills@1.11.0 update jops-for-jenkins -p`。检查 `skills-lock.json` 中的提交，提交到业务仓库前审查变更和二进制文件。上述命令跟随包含工具的 `codex-plugin` 分支。直接安装 `main` 根目录会拿到依赖 Go 的开发源码。需要固定版本时，可用已核实的完整提交哈希替换分支名，或使用 [Skill ZIP](#选择-zip)。

离线安装时将对应 ZIP 解压到表中一个目录，检查 `jops-for-jenkins/SKILL.md`、配套文档和 `bin/` 是否齐全。更新时先校验新包，再整体替换该 Skill。其他支持 Agent Skills 的宿主按其文档选择搜索目录并验证发现。遵循宿主的项目信任设置。OpenCode 和 Copilot 也可能读取 `.claude/skills/`，添加副本前先核实实际加载路径。

先让 Agent 离线自检并报告版本，再审查本地 Job XML。GitHub 版使用 `bin/<os>-<arch>/jops`，平台 ZIP 使用 `bin/jops`，Windows 文件名加 `.exe`。均以已加载的技能目录为基准。连接配置保存在技能目录外，在线操作见[首次连接](#首次连接)。


## 选择 ZIP

按**运行 Agent 或 CLI 的机器**选择一个 ZIP。安装包无需 Go、Python、常驻服务或额外的 Jenkins 插件。

| 形态 | 安装 | 入口 |
|---|---|---|
| CLI | 解压到独立版本目录，将其中的 `bin` 加入 PATH 或直接使用绝对路径 | `jops` 或 `jops.exe` |
| 独立 Skill | 解压到宿主对应的[项目或个人技能目录](#其他-agent) | `jops-for-jenkins/SKILL.md` 及同级 `bin/` |
| Codex Plugin | 保留隐藏的 `.agents/`，完整解压到稳定的私有目录，按下文注册 | Codex 启用一份技能，使用该技能自带的 `bin/` |

文件名为 `jops-for-jenkins-<版本>-<cli|skill|plugin>-<windows|darwin|linux>-<amd64|arm64>.zip`。x64 选 amd64，原生 Apple 芯片或 ARM Windows 选 arm64。解压前按文件名对照可信来源的 `SHA256SUMS`，用 `Get-FileHash FILE.zip -Algorithm SHA256`、`sha256sum FILE.zip` 或 `shasum -a 256 FILE.zip` 核验。摘要一致本身不能证明发布者身份。Unix 建议用 `unzip` 保留执行权限。同一会话只启用一个技能入口。

## 本地安装 Codex 插件

从可信目录使用支持 `plugin` 命令的 Codex CLI。把路径替换为同时包含 `.agents` 和 `plugins` 的解压根目录绝对路径。

```sh
codex plugin marketplace add "/absolute/path/to/extracted-root"
codex plugin add jops-for-jenkins@jops-local
codex plugin list --marketplace jops-local --json
```

确认版本和启用状态，打开新会话让 JOps 检查本机版本。程序位置以实际加载的 SKILL.md 为准。无需官方市场上架、启动 MCP 服务或修改 Jenkins 控制器。

## 官方市场候选包

尚未发布的桌面 ZIP 与本地包共享完整的运维 Skill、指南和示例。根目录为 `plugin.json`，不带本地市场包装、可执行文件、Hook 或 MCP。参考 [CircleCI CLI Skill](https://github.com/openai/plugins/blob/main/plugins/circleci/skills/cli/SKILL.md)，认证与执行交给本机 CLI。JOps 负责变更计划、漂移拦截、恢复快照、队列对账和制品核验。

**用户准备**　从 [GitHub Releases](https://github.com/PerrinYong/jops-for-jenkins/releases) 获取同版本独立 CLI 和 SHA256SUMS，或按下文从对应版本的源码构建。版本以当前 Skill 指定的版本为准，普通开发构建可能返回不同版本号。先在对话外完成首次连接，告诉 Agent 已授权的连接名、目标 Job 和预期操作。Windows DPAPI 可选用同一次安装中已经配置好的启动器。CLI 负责向指定控制器发送请求，无需在插件内填写凭据。

**本地验收**　先按下文生成各平台发行包，再使用新的输出目录生成并验证桌面候选包。将 VERSION 替换为清单版本。

```sh
python -m pip install jsonschema==4.26.0
python tools/package.py --directory
python tests/distribution.py dist/VERSION --all --directory dist/directory/VERSION
```

追加 `--codex` 可在私有临时 Codex 主目录中使用临时插件目录发现并安装解压的候选包。Windows 上给下方隔离测试追加 `-DirectoryDir dist/directory/VERSION`。候选 ZIP 与摘要独立存放，以上流程不会提交审核。

**提交 OpenAI 前检查**

1. 核实发布者身份、提交权限、公开政策和支持链接、同版 CLI 下载地址。复核[桌面准入](https://developers.openai.com/plugins/deploy/desktop-only)与[提交检查](https://developers.openai.com/plugins/deploy/submission-errors)。
2. 在干净桌面测试缺少 CLI、版本不匹配和连接不存在。使用一次性测试任务执行预检、检查计划、拒绝写入并确认无变更。再批准测试构建、跟踪回执、核验制品摘要，并检查失败诊断。
3. 如实说明 CLI 依赖、数据流、独立工程能力和写入影响。核对[审核规范 3.5 与 4.2](https://developers.openai.com/plugins/plugin-guidelines)对非官方连接器与凭据的限制。CircleCI 仅为技术先例，本项目能否获批及后台扫描结果仍待确认。

## 构建 GitHub 插件

使用 CI 固定的 Go 版本执行 `python tools/package.py --github`。新目录 `dist/github/VERSION` 只包含插件文件。执行 `python tests/distribution.py dist/VERSION --all --github-tree dist/github/VERSION`，逐一对照六个平台的分发包。加 `--codex` 可测试实际安装。

基于 `codex-plugin` 前一次提交创建新提交，文件树与生成目录保持一致。在 Windows 上也要将 Unix 的 `bin/*/jops` 和 `tools/invoke-jops.sh` 记录为 Git 模式 `100755`。先推送该分支，再将 `main` 上 `.agents/plugins/marketplace.json` 和 `.claude-plugin/marketplace.json` 两处的 `plugins[0].source.sha` 固定到完整提交哈希。推送后用 `--codex --github` 替换 `--github-tree ...`，验证公开安装和刷新。无需另发 CLI 版本。

## 首次连接

以下配置由用户或管理员在插件外完成。凭据文件与内容不进入对话。

下文 `jops` 指所选包的程序。将 API Token 单独放在安装目录和工作树之外，限制文件 ACL 或使用 Unix 权限 0600。替换示例中的地址、账号、绝对路径和 Job。仅在允许直连时为创建配置的命令加 `--no-proxy`。

```sh
jops doctor --offline
jops profile add --url https://jenkins.example.com/ --user ci-agent --token-file /private/jenkins-token team
jops profile list
jops doctor --profile team folder/job
jops run preflight --profile team folder/job
```

离线自检无需凭据，在线检查只读。核对身份和 Job 后再决定是否触发构建。已有 Windows 加密凭据可以单独使用 [DPAPI 启动器](authentication.zh-CN.md)，不与命名连接混用。

配置目录下的 `profiles/<名称>.json` 仅记录连接信息和凭据文件路径，同名拒绝覆盖。使用小写字母开头的名称。默认目录分别为 `%APPDATA%\JOps`、`~/Library/Application Support/JOps`、`$XDG_CONFIG_HOME/JOps`（默认 `~/.config/JOps`）。可通过绝对路径 `JOPS_CONFIG_DIR` 指定。每次用 `--profile` 选择，或仅给目标进程设置 `JOPS_PROFILE`。

## 升级与回滚

保留已核验的上一版 ZIP。在新目录准备完整版本，执行 `doctor --offline --expect-version VERSION`，再切换 PATH 或技能目录，重新进行只读检查。本地插件先执行 `codex plugin remove jops-for-jenkins@jops-local` 和 `codex plugin marketplace remove jops-local`，再注册新版目录。回滚时重新注册旧版。移除专用插件目录的注册会影响其中的所有插件。项目回执和用户配置保留在安装目录外，禁止跨版本混用技能与程序。

## 从源码生成和审计

维护者需要 Go 1.24+ 和 Python 3.10+。`packaging/plugin.json` 中的版本统一用于 CLI、插件和技能兼容检查。在仓库根执行，将 VERSION 替换为该版本。输出目录必须是新目录。

```sh
python3 tools/package.py
python3 tests/distribution.py dist/VERSION --all --codex --upgrade
```

只生成当前平台时可给打包命令加 `--target windows-amd64` 等目标，测试去掉 `--all`。Windows 使用 `py -3`。安装测试使用临时目录，`--codex` 通过独立 Codex 环境验收。升级测试使用同源码生成的模拟旧版本。Windows 本机 Jenkins 验收使用 `tests/e2e/test-real-jenkins.ps1 -DistributionDir dist/VERSION -WithCodex -WithPlugins`，仅在临时实例创建任务、触发构建。分发工作流生成制品，显式请求时可在匹配版本标签上创建 GitHub 草稿。公开发布另行操作。
