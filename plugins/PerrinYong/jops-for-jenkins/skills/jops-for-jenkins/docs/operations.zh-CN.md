# 操作手册

[English](operations.md) | 简体中文

从调用目录使用当前 Skill 指定的 `jops`。Windows DPAPI 用 `tools/invoke-jops.ps1 -- <command>`。详见[认证](authentication.zh-CN.md)。选项放在位置参数前。

## 常用路径

按项目替换非机密输入和节点。只在授权且预检排除重复任务后执行第二条。第三条使用本次回执的实际编号。

```sh
jops run preflight --param BRANCH=main --node windows --node macos team/app
jops run trigger --apply --follow --progress stages --out new-ticket.json --param BRANCH=main team/app
jops run report --match '*manifest*.json' --dir archive-42 team/app 42
```

1. `lookup` 返回可见队列、运行中编号、最近匹配记录及可见 SCM SHA。默认查最近 25 条，`--limit` 最大 100。`config` 提供 SCM、分支表达式、脚本、并发、保留策略和参数。`--param` 可重复，匹配历史并选择同名字符串默认值。另可用 `--show-default`。布尔、选择项默认展示，敏感名称和密码类型不展示值。核对 `parameterMismatches`、`missingNodes`、`unverified`。预检退出码 0 表示完成查询，不保证可写、分支未移动或没有并发。
2. `--node` 可重复指定节点名或精确标签。未给时尝试静态 assignedNode。动态 Jenkinsfile 或标签表达式需按项目核实。`--progress stages` 仅输出变化。优先读取 Pipeline REST API，无法获得时尝试增量控制台。`observed` 仅证明看到入口。`truncated` 或 `unavailable` 表示证据不完整。跟踪中断用原 ticket 续查。
3. 报告含结果、耗时、可见节点、SCM、阶段、归档及未核实项。`--full` 展开构建和归档信息。检查 `summary.result`。额外检出可能属于其他仓库，需按项目核对多节点源码、子模块和外部仓库回执。工具不会按项目格式推断发布成功。

### 按需展开

```sh
jops job inspect --show-default BRANCH team/app
jops job review config.xml
jops job diff before.xml after.xml
jops node inspect --all
jops node doctor --all
jops run watch --progress stages --file new-ticket.json
jops artifact fetch --match '*.json' --sha256 --dir json-42 team/app 42
```

- `job review` 离线检查本地 Pipeline XML，仅输出 SHA-256、定义类型和显式开关，缺失的开关视为未知。`job diff` 离线输出路径和摘要，不显示字段原值。实际修改仍走 export、plan、确认、apply、回读。`node doctor` 仅读取在线状态、标签与执行槽。工具链和工作区权限须另验。身份与路由见[认证](authentication.zh-CN.md)。
- `run report` 仅在指定 `--match` 时下载。`artifact fetch` 必须指定匹配规则。按文件名或带 `/` 的完整相对路径匹配，`*` 不跨目录。扁平保存至新目录，默认临时目录。拒绝空匹配、重名、危险路径、重定向和覆盖。`--max-bytes` 限制合计字节，默认 512 MiB。每个文件始终记录实际字节数和 SHA-256。大包可调高单次请求 `--timeout`（默认 30 秒）及整体 `--wait`（默认 15 分钟）。使用可信 `--expected-sha` 核验单个匹配。多文件下载中途失败返回非零退出码，`partial=true` 时列出已完成的文件，整批不可当作已验收。

## 按已知信息选择入口

已知构建号直接用 `jops run inspect team/app 42` 查看归档，或用 `jops run diagnose --max-bytes 8192 team/app 42` 定位失败。缺失的测试、stage、插件或权限不能当成成功。

### 并行构建失败

如果控制台末尾全是其他分支的输出，先看 `run diagnose` 返回的 `sources.failedSteps.data[]`。例如控制台只剩退出码 7，失败步骤自己的日志里还能看到缺失的头文件。

```json
{"stageId":"6","stage":"Build","branch":"compiler","stepId":"11","step":"Windows Batch Script","log":{"status":"available","data":"MISSING_HEADER_123 \r\n"}}
```

JOps 通过 [Pipeline REST API](https://github.com/jenkinsci/pipeline-stage-view-plugin/blob/master/rest-api/README.md) 每次最多检查 4 个 `FAILED` 阶段，返回最多 4 个不同的失败步骤。沿单一父节点链查找分支名，按步骤 ID 读取 `wfapi/log`。嵌套阶段可能缺少父节点关联，此时省略 `branch`。多个步骤失败时要逐一核实原因，不能仅凭某分支被中止就判定它是故障源。

查看 `failedSteps.status` 和各步骤的 `log.status`，确认数据是否缺失或截断。独立日志合计最多使用 `--max-bytes` 的一半（默认总计 64 KiB），余量用于合并日志尾部。缺少插件、权限或步骤输出时，仍可查已有的 `sources.stages`、`sources.tests` 和 `sources.log`。需要查看更早的控制台输出时，按服务端字节偏移调整 `jops run log --start 0 --max-bytes 8192 team/app 42` 的起点。

### 缺少 Jenkins 插件时

先执行用户需要的查询。例如 `run diagnose` 的 `sources.stages` 包含以下字段，表示 Controller 的插件清单里没有 Pipeline REST API。此时仍可查看 `sources.log.status` 和 `sources.tests`，说明现有证据能支持哪些判断。

```json
{"status":"unavailable","httpStatus":404,"plugin":{"id":"pipeline-rest-api","state":"absent"},"fallback":"sources.log"}
```

- `status` 表示接口是否可读。401/403 对应 `inaccessible`。仅凭 404 无法判定缺插件。需要查证时，同次诊断的多个缺口共用一次限时、只取必要字段的插件清单查询。普通诊断无须管理员权限。
- `plugin.state` 表示依赖状态。`absent` 表示在可读清单里未找到 ID。`disabled` 或 `inactive` 时先查启用开关、依赖、加载错误及待重启状态。`inaccessible` 或 `unknown` 时请管理员核对权限和安装清单。`active` 但仍缺数据时查接口路由、兼容性及构建是否发布了相应报告。
- `finding` 表示阶段查询结果。`failedStages` 表示有标记为 `FAILED` 的阶段。`noFailedStages` 表示返回的阶段里没有标记失败的阶段。`noStages` 表示返回了空列表。后两者都不能证明构建成功。明确属于非 Pipeline 的构建返回 `notApplicable`。`run report` 和 `--progress stages` 回退时看 `progress.stageEvidence`。
- 缺 JUnit 报告看 `sources.tests.plugin`，JCasC 接口错误看 `source.plugin`，Pipeline 配置计划看 `plugins[]`。应用前重查可识别的依赖，确认缺失、禁用或未生效时阻止写入。清单不可读时依赖仍待核实。`discover` 还会展示 `workflow-multibranch` 状态，仅供盘点。

#### 获批后安装

使用镜像或插件清单管理的 Controller，优先变更部署源。其他实例可先预览单个插件。支持 `pipeline-rest-api`、`junit`、`configuration-as-code`、`workflow-job`、`workflow-cps`、`git` 和 `git-client`。预览只核对目标和现状。具体版本及间接依赖变更需在获批的更新中心核对。需要锁定版本时交给管理员按部署流程处理。

```sh
jops plugin install --profile ci pipeline-rest-api
jops node tools --profile ci
```

仅在状态为 `planned` 且用户明确批准 Controller、插件和依赖变更后，使用有管理权限的连接和[已校验的 Java 与官方 CLI](node-registration.zh-CN.md) 执行。Jenkins 从更新中心选择版本，可能同时安装或更新依赖。JOps 只调用一次 `install-plugin ID -deploy`，不请求重启。

```sh
jops plugin install --profile ci --apply pipeline-rest-api
```

若返回 `verified` 或 `unchanged`，对**原构建**执行 `jops run diagnose --profile ci team/app 42`，确认阶段可读，再查各步骤日志。其他场景只重复读取或重新生成计划。若返回 `blocked` 或 `verification-required`，先核实实际状态，不重复写入。

若缺权限、可信工具、Java TLS 信任或部署策略不允许，向管理员提供目标 Controller、插件 ID 和缺少的证据。请管理员先查 **Manage Jenkins → Plugins → Installed plugins**。确实缺少时，在 **Available plugins** 搜索 **Pipeline: REST API** 或其他对应插件 ID，核对兼容性与依赖，再按审批安装。需要重启时另行协调。生效后用 `jops plugin inventory --profile ci` 和原查询复验。

### 找到任务并核对输入

用 `jops job search --folder team android` 在可见子项名称中做不区分大小写的包含匹配。省略片段可列出指定 Folder，省略 Folder 则从根搜索。默认深度 2、最多 20 个结果，`--depth` 可选 1 至 5，`--limit` 可选 1 至 100。最多访问 20 个目录，每个只扫描前 500 项。边界外还有数据或子目录返回 403/404 时标记 `truncated`，后者另计 `skipped`。Jenkins 可能隐藏无权限的项目。仅用完整路径执行写入。

`jops run params team/app` 优先返回配置中的名称与类型。无定义或读取配置返回 403/404 时才改查历史，后者标记 `configUnavailable`。可指定 `--source config` 或 `--source history --limit 25`。历史仅统计出现次数，不取值，不能据此推断当前允许的值。

`run find`、`run preflight` 和 `run trigger` 每个非机密参数只指定一次。普通字符串用 `--param X=a,b` 保留逗号。确认插件接受重复表单字段后才使用 `--param-list 'P=["a","b"]'`。查询按顺序比较数组，不能确认的拼接值标为未知。预检不授予触发权限。触发的 `--interval`、`--checkpoint` 和 `--progress` 必须配合 `--follow`。触发不支持 `--expected-sha`，源码需另行核验。

`run inspect`、`run diagnose` 和 `run report` 省略编号时读取 `lastBuild`，再用返回的编号获取证据。它可能仍在运行。报告下载选项需搭配 `--match`。跟踪或单独下载仍需明确身份。可查[命令选项](commands.zh-CN.md)。

### 查找构建

用 `--result SUCCESS` 等筛选已结束的结果，用 `--since 7d`、`--since 24h` 或带时区的 RFC3339 时间设置含边界的起点。每次只汇总本页。扫描满页时返回 `nextCursor`，有可能下一页为空。保留原过滤条件并加 `--cursor VALUE`。跨页需要固定时间界限时用绝对时间。游标绑定实例、Job 和上一页末条记录。检测到边界变化时从头重查，分页没有事务快照保证。

```sh
jops run find --param BRANCH=main --param CHANNEL=candidate team/app
```

一次只读查询，默认最近 25 次，可指定 `--limit 1..100`。不加过滤时不请求历史参数值。过滤按非机密参数名及值逐项精确匹配，布尔值用 `true` 或 `false`。不回显历史参数值。

- `latest` 给出匹配条件的最高构建号，即使失败或尚未完成。若本次尚未成功，`previousSuccess` 单列窗口内较早的匹配成功记录。每条摘要最多列 5 个归档链接，`moreArtifacts` 提示用 `run inspect` 查看完整列表。
- `buildable`、`inQueue`、`queueId`、`parameterNames` 属于整个 Job，`running` 列出查询窗口内该 Job 全部运行编号。参数名来自在线定义，可能落后于目标 Jenkinsfile。无法读取的状态用 null 表示。
- `latest=null` 表示可见窗口内未找到确定匹配。缺少参数或复杂值无法比较时计入 `unverified`。查询结果不能用作并发锁。发生中断或超时时按 ticket 核对，禁止根据空结果重发。源码 SHA、产物校验值和外部发布状态仍须按项目契约验证。

### 授权后执行

```sh
jops run trigger --apply --follow --out ticket.json --checkpoint events.jsonl --wait 20m --param BRANCH=main team/app
```

先核对目标源码、节点、参数和外部写入授权。仅传非机密参数，秘密由 Job 内 Credentials Binding 提供。提前预留新文件，触发成功后先落盘 ticket，再跟踪同一 queueId。省略 `--follow` 和 `--checkpoint` 只触发并保存 ticket。

`--follow` 和 `run watch --changes-only` 仅在状态变化时输出。排队阶段只显示首次原因，后续倒计时和原因变化可从 checkpoint 查看，构建信息在 `summary`。需要逐次事件及完整 `build` 时使用原有 `run watch` 或提供新 `--checkpoint` 文件，后者会同步保存每次事件。

- JUnit 可能在流水线结束前报告 `UNSTABLE`。若 Jenkins 首次报告已结束、状态为 `UNSTABLE` 且耗时为零，跟踪器会在 250 毫秒后只读复查同一构建一次。仍为 `UNSTABLE` 时按非成功处理，不重新触发。
- 客户端中断后用 `jops run watch --changes-only --file ticket.json` 或 `jops run watch --changes-only --resume events.jsonl`。Queue 404 仅按同一 Job 最近 100 条记录的 queueId 恢复。
- 退出码 3 表示构建终态非 SUCCESS，4 表示客户端等待超时或中断，服务端可能仍在执行。Windows 启动器和直接运行的二进制保留退出码。自动化需区分失败原因时避免使用 `go run`，它将非零退出码统一返回为 1。
- 提交时断网、Location 异常或 ticket 落盘失败，先查队列和运行记录，保留已知 queueId，不能自动再次触发。

### 深入排查

已知问题时只取缺少的证据。节点离线用 `jops node inspect worker-1`，需要定位阻塞队列时用 `jops queue list`。标准查询缺少某个字段时可以直接选择 Remote API 的字段，例如查询最近完成的构建耗时。

```sh
jops api 'job/team/job/app/lastCompletedBuild/api/json?tree=number,result,duration'
```

大结果可落到受保护的本地文件再按需读取。深入配置时参考 [HTTP API](http-api.zh-CN.md) 和[安全边界](safety.zh-CN.md)，保留 Jenkinsfile、JCasC、官方 CLI 及插件的原有能力。

## Job 配置

`job export --sensitive-output --out <private.xml> <job>` 将原始 XML 保存在私密文件。对副本做最小编辑，保留未知插件字段；也可把 Jenkins Job Builder 的 `test` 输出 XML 作为输入，避免再开发一套 Job DSL。

`job plan --file desired.xml --out plan.json <job>` 只读当前配置。新建加 `--create`，父 Folder 需已经存在。计划提供字段路径、增删改和摘要，不回显敏感值。

审阅后 `job apply --apply --file plan.json --snapshot <private-before.xml>`。变更前发生漂移会被拒绝，GET 与 POST 之间的并发窗口仍存在，需单写者。Jenkins 补默认值等变化会返回 verification-required；检查差异、读取真实结果后，才可用 `job verify --expected-sha <reviewed-actualSha> <job>` 确认。

恢复用 before.xml 重新生成计划，再 apply。不要直接盲目上传旧快照，也不要对创建操作自动 delete 作为“回滚”。

安装、节点接入和环境变量的配置所有权与操作流程只在[维护生命周期](maintenance.zh-CN.md)维护；静态多平台节点、SCM 和发布约束见[生产实践](production-practices.zh-CN.md)。本页只定义 `jops` 已实现的 Job 与 Build 闭环，避免形成第二套手册。
