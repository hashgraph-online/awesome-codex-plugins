# Jenkins 生产实践基线

[English](production-practices.md) | 简体中文

本文把一次真实的多平台 CI 迁移与发布实践中反复验证过的方法，整理成与具体公司、产品、仓库和内网环境无关的操作基线。它补充“Jenkins 能做什么”之外更重要的内容：在静态 Windows/macOS 节点、私有 SCM、子模块、原生工具链和有发布副作用的流水线中，怎样得到可复现、可核查、可恢复的结果。

## 1. 最小控制面

控制面按下面顺序选择：

1. 仓库中的 Jenkinsfile、构建脚本和声明式配置；
2. Jenkins Remote API、Job `config.xml`、JCasC 和官方 CLI；
3. 节点上线前，用 SSH/WinRM 或既有主机管理系统安装 Java、工具链和 Agent 服务；
4. 只有稳定接口无法完成一次明确的引导或恢复任务时，才在人工授权、限时和留痕条件下使用 Script Console/Remoting。

Script Console 是 Controller 和 Agent 的远程代码执行入口，不是通用 API。JOps 不提供任意 Groovy 或任意节点命令执行器。生产配置最终必须回到 Jenkinsfile、JCasC、Job XML 或主机配置源，避免留下只有某次会话知道的隐藏状态。

## 2. 连接、认证和代理

### 2.1 认证

- 按 [Jenkins 认证](authentication.zh-CN.md) 复用受保护凭据，每次重新认证。优先使用 API Token，保留兼容的密码入口。
- API token 在现代 Jenkins 中通常免 crumb。只有响应明确指出缺失 crumb 时，才获取 crumb、保留 cookie 并重试一次。
- HTML 登录页、外部 IdP 跳转和 `3xx` 是认证/前置代理信号，不是成功响应。

### 2.2 私网地址被代理

真实故障中，客户端访问私网 Controller 时曾被主机的 `HTTP_PROXY/HTTPS_PROXY` 截获，表现为超时或 `502`；Controller 本身并未故障。先离线检查路由选择：

```sh
jops connection inspect --url http://jenkins.internal.example:8080
```

若私有地址选择了代理，优先为 Jenkins 域名/IP 配置精确的 `NO_PROXY`。一次性诊断可显式直连：

```sh
jops discover --url http://jenkins.internal.example:8080 --no-proxy
```

`--no-proxy` 会关闭该次 `jops` 请求的代理，不能把它当成绕过企业网络策略的永久方案。不要为了修复一个内网目标而全局删除代理配置。输出中的代理 URL 会移除 userinfo，避免泄露代理凭据。

## 3. 插件安装不是一个同步动作

安装插件前先读取 Core 版本和现有插件清单，只安装 Jenkinsfile 确实依赖的最小集合。依赖求解优先使用 Jenkins Plugin Installation Manager，并固定可复现的插件版本。

通过 Update Center 发起安装后，应分别检查：

- 请求是否被接受；
- 依赖是否全部下载并安装；
- 插件是否 enabled/active；
- 是否要求安全重启；
- 重启后 Job 类型和步骤是否真正可用。

下载镜像重定向失败、依赖仍在 pending、安装成功但等待重启，都会造成“HTTP 请求成功、能力仍不可用”。重启会中断构建，必须先确认队列和运行任务，并获得本次授权。不要把生产插件集合照搬成 JOps 测试 fixture 的插件 lock，反之亦然。

## 4. 静态构建节点

### 4.1 Permanent Agent 的含义

公司自管的物理机或长期虚拟机通常建为 Permanent Agent：Jenkins 持久保存节点配置，但机器和工具仍由外部运维。节点的 `Remote root directory` 是 Agent 工作区根目录，不是某个项目的源码目录。项目目录由 Jenkins workspace 或 Pipeline 的 `ws` 管理。

给不同能力配置排他标签，例如 `windows-native`、`macos-signing`、`ohos-native`，并尽量将节点 usage 设为“只运行匹配 label 的任务”。Controller executors 通常设为 0。

### 4.2 executor 不等于可靠并行

executor 数量只是并发槽位。若多个构建共享固定源码目录、输出目录、签名 keychain、设备、端口或本地 working copy，提高 executor 会制造竞争和污染。

静态发布节点先使用 1 个 executor。只有满足下面条件后才提高：

- 每个构建使用独立 workspace 和输出目录；
- 构建工具支持并发；
- 签名、设备和发布目标有互斥锁；
- 缓存写入是并发安全的；
- 已做过同节点并发验证。

跨平台并行首先通过多个节点并行，而不是在一个有固定目录的节点上盲目增加 executor。

### 4.3 Java 与服务身份环境

Agent 所需 Java 版本必须和 Controller/Remoting 基线匹配。实践中常见“交互终端默认 Java 较旧，但 Agent 需要更新 JDK”的情况；可为 Agent launcher 显式配置 Java 路径，而不强行修改整台机器的全局默认。

SSH 登录能看到的 PATH、SDK 和 shell profile，不等于 Jenkins Agent 服务身份的环境。工具链环境应由以下一种可审计方式建立：

- 节点属性中的非机密环境变量；
- Pipeline 显式 `withEnv`；
- 仓库或受管目录中的环境初始化脚本，并由构建显式 `source`；
- Jenkins Credentials Binding 注入机密。

验证时只打印必要的版本和非机密路径，不使用 `set`、`printenv` 等全量环境转储。

## 5. 从本地 Git 命令迁移到 GitSCM

源码 checkout 应由 Jenkins GitSCM 管理，凭据保存在 Jenkins Credentials 中。这样能获得统一的 checkout 日志、凭据绑定、revision 记录和子模块行为，并减少对某个用户目录下 Git 配置的依赖。

新建 Pipeline-from-SCM Job：

```sh
jops job render-scm \
  --scm-url ssh://git@git.example.com/team/repository.git \
  --credentials-id team-git-ssh \
  --branch '*/main' \
  --script-path ci/Jenkinsfile \
  --recursive-submodules \
  --parent-credentials \
  --out desired.xml

jops job plan --create --file desired.xml --out plan.json team/build
# 审阅并获得外部写入确认后：
jops job apply --apply --file plan.json
```

`render-scm` 只生成一个受限、确定性的 GitSCM Job XML，不联网、不安装插件、不测试仓库凭据。已有 SCM Job 应编辑其配置源或导出后最小修改，不能用新模板覆盖 triggers/properties 等未知字段。

私有子模块通常需要 `recursiveSubmodules=true` 和 `parentCredentials=true`；前提是父仓库凭据对这些子模块也有权限。正式构建必须记录最终 commit SHA，不能只记录会移动的 branch 名。

Windows checkout 遇到路径长度问题时，先减少 Jenkins remote root、Job 名和 workspace 路径长度，再根据组织策略配置 Git long paths。不要把固定的共享源码目录作为默认 checkout 目标来换取短路径。

## 6. 多平台流水线的职责

同一版本的多平台发布优先使用一个顶层 Pipeline 编排多个节点，而不是让多个彼此独立的 Job 各自决定版本、发布时间和发布状态。顶层 Jenkinsfile 只负责编排：

- 固定一次构建批次和不可变 revision；
- 将平台任务分发到对应 label；
- 设置超时、失败传播和并发关系；
- 汇总测试、产物和发布证据；
- 在显式参数/审批后进入有副作用的发布阶段。

编译、签名、打包、上传的业务逻辑仍放在项目仓库脚本中。这样本地和 Jenkins 调用的是同一入口，流水线不会演化成第二套构建系统。

建议默认设置：禁止同一发布 Job 并发、限制总超时、保留有限构建记录、`PUBLISH=false`。预构建和正式构建由一个明确参数控制，但二者应调用相同的编译打包入口；差异只在发布副作用。正式发布前先确认 SCM revision、版本号、节点、凭据和目标仓库。

## 7. 跨节点产物与发布所有权

`stash/unstash` 适合单次 Pipeline 内临时传递小到中等产物；它依赖 Jenkins build 生命周期，不是长期发布仓库。若项目已经以版本库、制品库或对象存储为发布事实源，就让各平台沿用同一发布协议，避免额外回传某台汇总机器。

必须定义：

- 每种产物只有一个 producer；
- 临时 workspace、最终制品目录和发布目录互不覆盖；
- 每次构建具有唯一 batch identity；
- manifest 记录版本、统一时区的时间戳、commit SHA、文件大小、SHA-256 和最终 URL；
- SDK、符号表、manifest 等发布对象在一次批次内关联明确。

对象存储签名必须在真实 Agent 的实际运行时上验证。不同 PowerShell/.NET 版本对 URI 转义的行为可能不同；签名算法应显式实现协议规定的 RFC 3986 编码，并用固定测试向量覆盖 `!'()*`、空格、斜杠和非 ASCII 字符，不能依赖运行时默认转义函数。

## 8. 失败、重试和恢复

### 8.1 触发结果未知

触发写请求后的 timeout/502 不能证明请求未到达 Jenkins。先用预留 ticket、queueId、Job 构建历史和参数做 reconciliation；无法确认时报告 unknown，禁止盲目再次触发可能有发布副作用的任务。

### 8.2 发布部分成功

一个正式构建可能已经上传部分文件、提交版本库或更新外部状态，然后在后续步骤失败。重跑不是回滚。再次执行前：

1. 列出已经完成的外部副作用；
2. 判断目标是否幂等、可覆盖或必须新建批次；
3. 保留失败批次证据；
4. 对不可安全重放的阶段做人工确认；
5. 通常生成新的 batch identity，而不是假装原批次从未发生。

配置变更使用 `export/plan/apply/verify`，更新前保存受保护快照；修复本身作为一项新变更执行，不做无证据的自动回滚。

## 9. 最小验收矩阵

| 层次 | 必须验证的事实 |
|---|---|
| Controller | Core/JDK、身份、权限、插件 active/restart 状态 |
| 连接 | 目标 URL、子路径、TLS CA、代理/直连选择、认证响应类型 |
| Node | online、label、executor、Remote root、Agent Java、服务身份环境 |
| SCM | 凭据、branch/ref、最终 commit SHA、递归子模块、Windows 路径长度 |
| Pipeline | 并行与失败传播、timeout、禁止冲突并发、默认不发布 |
| Build | 同一仓库脚本入口、平台工具版本、测试结果、可复现输入 |
| Artifact | producer、文件清单、大小、SHA-256、符号/签名/包的关联 |
| Publish | 目标 URL/仓库、manifest、批次身份、部分失败后的处置 |
| Diagnose | ticket、queue/build 关联、有限日志、JUnit/stage/artifact 证据 |

完成的定义不是“脚本退出 0”或“Jenkins 页面变绿”，而是目标 revision 在目标节点上构建，必要测试通过，产物身份和发布副作用都能由证据复核。
