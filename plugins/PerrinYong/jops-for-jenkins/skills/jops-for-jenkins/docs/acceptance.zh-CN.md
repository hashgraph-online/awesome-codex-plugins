# 验收记录

[English](acceptance.md) | 简体中文

## 2026-12-28 · 同一次构建在安装插件前后的诊断

Windows x64 上，纯核心与带插件的 Jenkins 2.568.3 隔离验收均通过。最终两组共 669 条记录通过 Schema 校验，含 Windows PowerShell 5.1 打包验收。CLI、Skill 和插件三种安装方式核验了同一份制品。纯核心实例覆盖 Freestyle（`notApplicable`）、缺少 JUnit 和缺少 JCasC。

`tests/e2e/test-real-jenkins.ps1 -WithPlugins -ExercisePluginInstall` 启动时只加载 62 个锁定插件中的 61 个。失败 Pipeline #1 的 `run diagnose` 返回阶段 `unavailable`、`pipeline-rest-api` 为 `absent`，保留控制台并省略失败步骤。`run report` 回退到控制台。本地更新中心仅提供校验过摘要的 2.41 安装包，官方 CLI 安装后无需重启。预览、安装、再次请求的回执依次为 `planned`、`verified`、`unchanged`。复查同一个 #1 得到 `failedStages` 和步骤证据，成功流水线则返回 `noFailedStages`。并行分支独立日志回归通过。

接口与清单拒绝访问、禁用、未生效、异常响应及阻止写入由模拟 HTTP 测试覆盖。隔离环境已预装依赖，未验证公网更新中心的依赖解析、线上权限调整、重启或任意 Jenkinsfile 的依赖。

## 2026-12-27 · 并行构建失败时提取独立日志

Windows x64 上两套隔离 Jenkins 2.568.3 验收均通过，最终一轮 605 条记录通过 Schema 校验。安装 62 个固定版本插件（含 Pipeline REST API 2.41）后，独立节点上 `compiler` 分支的批处理步骤失败，另一个分支随后输出超过 8 KiB。执行 `run diagnose --max-bytes 8192`，只有步骤日志包含 `MISSING_HEADER_123`，控制台尾部保留了 8,171 字节。另一个构建的 `error` 步骤没有日志，控制台保留全部预算。未装插件的环境验证了 Freestyle 构建失败时的控制台降级路径。

另一次嵌套阶段实测只返回阶段和步骤，缺少分支关联，JOps 省略了分支名。多步骤失败、权限不足和阶段接口超时通过模拟 HTTP 响应验证。

## 2026-12-24 · 命令执行平台

[提交 d4bf8af 的六项原生测试](https://github.com/PerrinYong/jops-for-jenkins/actions/runs/51392067747) 全部通过，覆盖 Windows、macOS 和 Linux 各自的 x64 与 ARM64。每台机器都通过启动器运行了本次打包的程序，验证了安装、升级和 5 条模拟 HTTP 任务记录。CLI、Skill、插件 ZIP 返回的架构均符合预期。另行运行了市场固定版本（`bf4e6a4`）的二进制，六个平台均通过 `doctor --offline`。该市场版本尚未包含新的 Shell 启动器。

以上验证覆盖运行 JOps 的机器。Linux 和 macOS 作为 Jenkins 构建节点仍需单独验收。

[此前的 CI](https://github.com/PerrinYong/jops-for-jenkins/actions/runs/51377589865) 已在 Windows x64、macOS ARM64 和 Linux x64 上运行固定版本 0.2.0-rc.6 的内置程序。当时尚未加入 Shell 启动器。

本地改动通过 Windows x64 和 Linux x64（WSL2）的 Go 测试与 vet、18 个压缩包校验、Windows 隔离 Codex 安装与升级，以及 Linux 源码、CLI、Skill、插件 ZIP 和 GitHub 插件目录检查。Linux 验证了空 PATH、命名连接路由、版本和平台不匹配、程序缺失，以及从其他目录生成 Windows 节点路径。两端的模拟 HTTP 任务共 10 条记录通过 Schema 校验。本次未在 macOS 上运行新启动器，未测试真实 Jenkins 构建节点。

## 2026-12-23 · 入站节点登记

Windows x64 上用 `tests/e2e/test-real-jenkins.ps1` 启动隔离的回环 Jenkins 2.568.3（未启用可选插件），验证 `node render`、官方 CLI 经 WebSocket 创建、HTTP 回读及 `job diff` 比对。回读含 XML 1.1 声明，结构差异为零。未启动新节点或验证生产反向代理。Windows CLI、Skill、Plugin、升级及桌面目录包均通过本地检查，未发布新版本。

## 2026-12-18 · Windows x64 多宿主 Skill 发现

使用公开工具包 `fae4cf37`（0.2.0-rc.6）、独立测试项目及临时配置。Claude Code 2.1.352 严格校验市场清单，通过本地市场从 GitHub 安装固定版本，初始化时列出带命名空间的技能命令，刷新后报告已是最新版。通过 `skills` CLI 1.11.0 也能从 GitHub 直接安装项目 Skill。Claude Code 列出独立技能命令。OpenCode 1.17.9、GitHub Copilot CLI 1.0.128 和 Pi 1.10.0 均找到共享的项目 Skill。插件与共享 Skill 的 Windows 工具一致，均通过离线自检、XML 生成和审查。

两个项目技能目录均有副本时，OpenCode 选中了 Claude 目录中的版本。建议同一会话只启用一份。验收覆盖技能发现和内置工具执行，未评估各模型的自动选择率或生产 Jenkins 连接。

针对本机平台构建的包，运行 `python tests/distribution.py dist/VERSION --harness claude opencode copilot pi` 可复验独立技能发现，仅列出已安装的宿主。加 `--codex` 可同时执行 Codex 安装测试。详见[安装指南](distribution.zh-CN.md#其他-agent)。


## 2026-12-17 · 第一阶段离线基线

Windows x64，Go 1.26.4。同一份 `tests/agent_tasks.py` 使用合成的本地 HTTP 响应。对照为 `79d2b78` 编译的 CLI 加 `--baseline`，新版使用工作区源码。每项独立运行。标准输出包含回环端口，端口位数可使字节数略有变化。

| 任务 | CLI 调用（旧 → 新） | HTTP 请求（旧 → 新） | stdout 字节（旧 → 新） |
|---|---|---|---|
| T01 从 30 项中定位一个名称 | 1 → 1 | 1 → 1 | 1051 → 202 |
| T03 按分支核对唯一的成功构建 | 1 → 1 | 1 → 1 | 307 → 307 |
| T16 最新报告 | 2 → 1 | 4 → 3 | 708 → 401 |

旧路径分别为 API 列出后本地过滤、`run find`、先 find 再 report。新路径为 `job search`、`run find`、直接 report。5 条输出通过工作流 Schema。脚本还检查参数来源和续页游标。Go 模拟测试覆盖分页漂移、无权访问子目录、重复输入、列表编码、最新构建证据绑定和无效选项请求前拒绝。未使用在线模型或业务 Jenkins，不能由字节数推算 Token 成本。新增真实 Jenkins 用例仅做编译检查。

使用本机编译的程序替换 BINARY，选择新的输出路径。更新索引时去掉 `--check`。索引检查会对照双语 Skill 行内示例的命令与选项名称，不执行示例。

```sh
python tools/command_reference.py BINARY --check
python tests/agent_tasks.py BINARY --records tasks.jsonl
python tests/validate_contracts.py tasks.jsonl
```

## 2026-12-17 · GitHub 插件内置工具

Windows x64 上，Codex 在隔离目录安装了待发布的 `0.2.0-rc.5` 插件。六个平台的程序均与对应 ZIP 一致。清空 PATH 后，安装目录中的 Windows 程序在本机隔离 Jenkins 2.568.3 上检查连接、触发并跟踪构建、核验制品。包内 DPAPI 启动器也通过了认证。62 插件验收通过，430 条记录通过契约校验。本轮只执行了 Windows x64 程序。

## 2026-12-17 · 发布前回归

Windows x64 的 `0.2.0-rc.3` 通过本机 62 插件隔离验收，414 条记录通过契约校验。[远端 CI](https://github.com/PerrinYong/jops-for-jenkins/actions/runs/49900431459) 通过三平台原生包及核心版验收，插件组未通过预期 FAILURE 的断言。原日志缺少实际结果，本地记录出现过先 UNSTABLE 再 FAILURE 的过程，远端原因尚未证实。回归测试覆盖短暂的中间状态和真实的零耗时 UNSTABLE。

## 2026-12-17 · 桌面市场包和独立 CLI

`0.2.0-rc.2` 取代了离线限定原型。Windows x64，Go 1.26.4。在临时 Codex 目录中，CLI 0.146.0 和 0.178.0-alpha.5 通过临时本地插件目录安装了解压的桌面市场包，识别出唯一 Skill，并通过内置 CLI 的本地插件升级测试。旧版 Codex 把本地缓存标为 `local`，因此同时核对安装清单与程序版本。已检查本地 XML 生成、审查、差异比较、缺少连接、版本不匹配和未带 `--apply` 时拒绝触发。

隔离 Jenkins 2.568.3 加载 62 个锁定插件。独立 CLI 使用临时连接完成预检并成功触发一次测试构建，三个安装入口均核对了归档内容。Windows DPAPI 拒绝覆盖连接的参数，正常测试身份通过认证。完整套件验证了 Job 漂移拦截与恢复、独立节点、JCasC、失败分析、修复、下游编排、阶段、JUnit 和制品。含分发测试在内共 419 条 JSON 记录通过契约校验。

测试直接执行 CLI 命令，未调用在线模型、访问生产环境、实测其他系统的原生程序或提交市场审核。参见[分发流程](distribution.zh-CN.md)。

## 2026-12-16 · 本地分发候选版

在 Windows amd64 使用 Codex CLI 0.178.0-alpha.5 和 Jenkins 2.568.3。独立技能和本地安装的插件分别通过 Codex skills/list 发现验证。临时用户目录隔离现有 Codex 安装。三种安装使用相同的 CLI 字节，共用一个连接配置。模拟升级保留了配置，版本不一致时在联网前停止。

插件内程序在本机临时实例触发一次构建。CLI、独立 Skill 和插件分别下载归档制品并验证内容。独占节点需要显式指定标签。62 插件回归覆盖 JCasC、下游编排、失败诊断与配置恢复。未使用生产凭据或公开发布。打包覆盖六个平台目标，本轮实际运行限 Windows x64。

## 2026-12-16 · API Token 与构建交付

- 隔离 Windows Jenkins 2.568.3，62 个锁定插件，独立节点。DPAPI 同时配置有效 Token 和不可用密码路径，身份核验成功。实际触发、跟踪、失败诊断、配置修复、下游编排、Pipeline REST 阶段、归档下载和 JCasC 检查通过。一次受控失败的完整检查点 62 个事件、17,405 字节，标准输出 5 个事件、1,722 字节。轮询次数随时序变化。无插件环境也通过。带插件 400 条、无插件 116 条记录通过 Schema 校验。
- 私有历史构建只读回放。13 个参数、两个节点、两次检出同一 SHA。缺少 Stage API 时看到 33 个阶段入口，逐阶段结果保持未知。回放 11 条记录通过 Schema 校验。报告和单独下载均核对同一份 12,238 字节的清单。未重触发、发布或修改线上配置。
- 隔离副本验证首次编译、重复命中、修改源码及 Go 选项后失效。跨 Windows PowerShell 与 PowerShell 7 复用。

## 2026-12-15 · 按参数查询与紧凑跟踪

Windows 上使用一次性本机 Jenkins 2.568.3、62 个锁定插件及独立执行节点。仅使用临时身份和测试 Job。执行 `tests/e2e/test-real-jenkins.ps1 -WithPlugins` 通过，两个 JSONL 文件共 386 条记录通过 `tests/validate_contracts.py`。事件数量随轮询时序浮动。

- 在相同参数下先成功再失败。用 `run find` 找到最新失败和较早成功，实际下载较早成功的归档并核对内容。另验证 Pipeline 查询、JCasC、节点执行、故障修复和下游编排。
- 同一次受控失败中，`run trigger --follow` 返回退出码 3。150 ms 轮询下，完整 checkpoint 为 63 条、17,839 字节，标准输出为 5 条、1,685 字节。后者少约 90.6%。这个比例只描述该次 JSONL 的字节数，不能换算为固定的模型 token 节省比例。
- 模拟接口验证参数值不回显、无匹配与无可见历史的区别、链接编码、排队倒计时去重、触发前文件预留、恢复不重复触发。另用本机模拟 HTTP 服务和临时 DPAPI 身份分别验证 Windows PowerShell 与 PowerShell 7 启动器传递退出码 2、3、4。
- Go 单元测试、vet 和 build 通过。未使用生产 Controller，未验证真实项目外部分发、Linux 或 macOS 节点。

## 2026-09-05 · 初次验收

本记录区分真实 Jenkins 验收、协议模拟、交叉编译和未验证场景。当前交付为候选版本，不等于普遍生产成熟度。

## 真实 Controller

Windows x64、Temurin JRE 21.0.12.1、Jenkins LTS 2.568.3、`/jenkins/` 子路径、随机 loopback 端口、每次独立 JENKINS_HOME。测试身份和 API Token 每次随机生成，只存在被 gitignore 排除的 fixture 目录；没有使用用户 Jenkins 或真实凭据。

已通过 Core Freestyle 测试：创建、更新、拒绝过期计划、快照恢复、触发、Queue→Build、SUCCESS、FAILURE、有界日志和可选插件缺失。认证版本执行耗时 16.53 秒，留下 61 条通过 JSON Schema 校验的记录。

真实测试揭示并修复了两项模拟测试未覆盖的约束：

- Jenkins XStream 返回 XML 1.1 声明；解析器兼容其中 XML 1.0 的字符子集。
- `createItem` 会补默认配置。首次创建返回 `verification-required` 和 2 个差异；从服务器导出后更新得到 `verified`，没有把归一化差异掩盖成成功。

本机证据：`.local/e2e-9030f02a0aad495e98a67a39b5988465/contracts.jsonl`。目录还含原始配置和测试身份，不应提交或公开整目录。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tests/e2e/test-real-jenkins.ps1
# 可选插件组合测试，联网下载并核验官方插件及其依赖。
powershell -NoProfile -ExecutionPolicy Bypass -File tests/e2e/test-real-jenkins.ps1 -WithPlugins
# 开发验证依赖，不是 jops 运行时依赖。
python -m pip install jsonschema==4.26.0
python tests/validate_contracts.py <evidence-directory>/contracts.jsonl
```

## 按需维护闭环：真实插件组合

最新一次在 `.local/e2e-c3fa8865c3704fb7981b8165b117e8cf` 完成验收，Go E2E 总耗时 78.140 秒（不含下载/启动），其中维护用例 60.17 秒；两个 JSONL 文件共 375 条记录通过 workflow schema 校验。

- 官方 Plugin Installation Manager 2.15.0 解析兼容依赖，62 个插件的版本、GAV 和 SHA256 固定于 `tests/e2e/plugins.lock.json`，其中包含 SCM renderer 验收所需的 Git/Git Client 及其依赖。不重复实现依赖求解器。
- 下载采用官方 Jenkins artifact repository，保留 archive 源选项，支持受保护的代理环境、已验证缓存和断点续传；完整文件 SHA256 不匹配时绝不安装。此前 archive 限速导致的反复超时已不再阻塞本次验收。
- 直接使用 `examples/controller-node.yaml`：Controller executors=0，JCasC 创建独立 Windows inbound Node，WebSocket 接入；Node Secret 从文件读取，不出现在进程参数。
- 直接使用 `examples/maintenance.Jenkinsfile`：实际 Node 上验证全局 `CI_SITE`、节点 `JAVA_HOME`/`TOOLCHAIN_CHANNEL`、Job `withEnv`，运行 Java，生成 JUnit 和 artifact。
- 实际创建 inline Pipeline 和 Pipeline-from-SCM Job；真实 Jenkins 保留 GitSCM、Jenkinsfile 路径和递归子模块配置。inline Pipeline 执行成功；修改源码制造受控 FAILURE；收集测试/日志/stage 证据；通过 plan/apply 修改修复后重新执行 SUCCESS。SCM Job 使用不可访问的保留示例域名，仅验证配置契约，不执行外部 checkout。
- 使用 `orchestrate.Jenkinsfile` 在仅一个 worker executor 的情况下编排两个检查再打包，上游不占用 executor 等待下游。逻辑 windows/macos 分支都调用 Windows fixture Job，**不代表已经验证 macOS**。
- 实际 CLI 验证 discover、Node 查询、插件清单、JCasC schema/check；合法 YAML 返回成功，非法 YAML 返回退出码 1 和 JSON diagnostics；check 没有应用目标 systemMessage。

JCasC 接口仍标注 experimental：只验证上述版本和配置，没有实现通用 JCasC 语义 diff/事务。测试 Controller 和 Node 进程均由启动脚本停止；缓存/原始配置/合成身份留在 gitignore 排除的 `.local` 中，不公开整目录。

## 协议与 CLI 回归

`go test ./...`、`go vet ./...`、`go build -o .local/build/jops ./tools/jops` 已通过，修改的 Go 文件已执行 `gofmt`。重点覆盖：

- Queue 404 后按 queueId 找到正确 build，不能误选较新的另一次构建。
- 395 MiB **虚拟**日志的末尾错误、有界读取和截断游标；不冒称真实 395 MiB Jenkins 压测。
- 非 2xx / HTML 登录响应、重定向、编码路径逃逸、敏感头及 JSON 脱敏。
- POST 遇到普通 403 / 500 / 503 不重放；只对明确 crumb 拒绝进行一次握手重试。
- 触发前输出文件不可创建时不发请求；checkpoint 断行恢复；失败结果退出码 3；监听超时不取消服务器构建。
- config.xml 漂移、原始快照、写后差异和不支持的 XML 输入。

历史版本的 capability registry 与 workflow schema 曾通过 Draft 2020-12 校验；当前由根 `SKILL.md` 和命令帮助描述能力，不再维护重复 registry。workflow schema 继续校验机器输出。测试覆盖离线 Jenkinsfile render 的源码保真/sandbox/拒绝覆盖、int64 身份保真，以及 Build 查询失败前持久化已恢复的关联。CI 配置覆盖三平台 Go 验证、Linux race 和 Windows Core/插件组合；本机没有执行远端 CI，也没有声称本机运行了 race 检查。

历史 Skill 包曾通过结构校验，并由独立 Agent 在“追加 Windows Node、配置 JDK、创建/编排任务、分析既有失败”的只读场景中使用。检查促使手册明确保留现有 Node/TCP 配置、固定同一源码 revision、UNSTABLE 不等于通过。这不是实际用户效率试验。当前改为仓库根部唯一的 `SKILL.md`。

## 架构收敛与剩余门槛

当前矩阵见[分发指南](distribution.zh-CN.md)。交叉编译只能证明可编译。

未验证：真实 Multibranch、Linux/macOS 节点、企业 SSO 和代理组合、生产并发写入、Controller 重启、真实用户定位耗时。SHA 检查不是服务端原子锁，快照恢复不是事务回滚，脱敏不保证识别任意插件产生的 Secret。

正式发布还需要确定 LICENSE、完成目标环境试用并收集耗时/恢复率/证据遗漏率。社区参与仅有草稿，未对外发布、未宣称已获得市场验证。

## 生产实践回灌 · 2026-09-08

本轮依据一次真实多平台 Jenkins 迁移与发布维护过程做匿名化回灌，新增：

- `connection inspect` 离线识别主机代理对私网 Controller 的错误接管，全部 HTTP 工作流支持本次调用显式 `--no-proxy`；
- `job render-scm` 生成 Pipeline-from-SCM GitSCM XML，覆盖 Jenkins credential ID、branch、Jenkinsfile 路径、递归子模块和父仓库凭据复用；
- 静态 Windows/macOS 节点、Remote root、executor 隔离、Agent Java、服务身份环境、GitSCM、产物所有权、发布部分成功和跨运行时 URI 签名的实践手册。

当时能力注册表表现为 22 项。已执行本地 Go 单元/CLI 测试；它们验证离线代理检查、直连 transport、SCM XML 结构、字段约束、敏感 URL 拒绝和文件不覆盖。新增 SCM 配置已通过上述 `-WithPlugins` 隔离真实 Jenkins 验收。生产过程证明这些问题与决策真实存在，但不等于新 `jops` 命令已经对原生产 Controller 执行；此次没有接触生产地址、凭据或配置，也没有将任何具体项目、仓库、节点路径和构建实现写入仓库。

## 单一能力系统重构 · 2026-09-08

目录按用途收敛为根 `SKILL.md`、`docs/`、`tools/`、`examples/` 和 `tests/`。移除旧的 Skill 分发包、独立 capability registry、打包脚本以及 `cmd/internal` 顶层产品结构；`jops` 行为代码归入 `tools/jops/`，通过 `go run ./tools/jops` 直接使用源码。

重构后重新验证：

- `gofmt -w ./tools/jops`、`go test ./...`、`go vet ./...`、`go build -o .local/build/jops ./tools/jops` 通过；
- `go run ./tools/jops help` 与离线 `connection inspect` 通过；
- Core 隔离验收 21.966 秒，通过配置、漂移、恢复、Queue/Build、SUCCESS/FAILURE 和诊断闭环；
- 62 插件验收 80.671 秒，通过 JCasC、独立 Windows Agent、inline/SCM Pipeline、失败修复、JUnit/artifacts/stages 和单 executor 编排；
- 两次验收产生的 3 个 JSONL 文件共 516 条记录，通过 Draft 2020-12 workflow schema；
- 当前 Markdown 相对链接、PowerShell fixture 语法和 Git diff whitespace 检查通过。

此次是结构收敛和路径迁移，没有扩大功能支持范围；真实私有 SCM checkout、Linux/macOS Agent、企业 SSO 和生产负载仍未验证。
