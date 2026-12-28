# Jenkins 操作速查

[English](agent-playbook.md) | 简体中文

先查清本次任务在哪执行。若涉及新建 CI、本地试包或多个平台，见[项目接入](project-integration.zh-CN.md)。确认属于 Jenkins 后再用下表。默认只读。写入前确认目标和副作用。下表省略 `jops` 前缀，示例值换成项目实参。

按当前 Skill 指引选择 CLI。使用命名连接时，每条在线命令都带 `--profile NAME`。首次连接用 `doctor --profile NAME JOB`，Windows DPAPI 用 `tools/invoke-jops.ps1 -- <command>`。参数只传非机密值。

## “帮我看看昨天为什么打包失败了”

1. **先认准任务**。已有链接或编号就直查。否则从项目 CI 说明、流水线和已有回执确认平台、Job、分支和目标包。本地脚本失败就看对应日志。缺少关键线索时只问能区分候选的问题，例如“Windows 客户端还是 Android 包？”
2. **按自然日查**。用项目时区，未指定时注明采用的本地时区。分别计算昨天和今天零点，按开始时间取左闭右开区间，另查跨午夜结束的构建。若用户指失败发生时间，核对结束时间或阶段时间。不要把最近 24 小时或最新一次失败当作昨天。
3. **先列候选，再取细节**。`run find` 只给匹配摘要。需要逐条核对时，按下例读小页元数据，按时间、分支和包类型筛选。时间戳和时长单位为毫秒。只在需要时继续取下一页，如 `{24,49}`，核对重叠编号。权限、保留期限、缺失时间或翻页变化影响覆盖时要说明。没有记录不能证明没运行。

   ```sh
   jops api --profile NAME 'job/team/job/app/api/json?tree=allBuilds[number,timestamp,duration,building,result]{0,25}'
   ```

4. **找原因**。上面的列表只含时间和状态。对少量候选用 `run inspect team/app 42` 核对可见的 SCM 和制品线索，必要时查项目清单。多次失败先列编号、时间和差异，避免混用日志。固定编号后用 `run diagnose --max-bytes 8192 team/app 42`，从最早有证据的失败步骤查起。区分测试失败、进程退出、节点中断和后续跳过。对照同分支、同平台、相近参数的成功构建，检查实际提交、依赖、工具链和输入变化。日志被截断时补取相关段落。
5. **回答用户**。列出构建链接、失败步骤、脱敏证据、判断及置信依据、最小修复和验证方式。把推测与已证实的直接原因分开。只问原因时到此为止。获准修复后，再核对部分上传、签名和发布状态，单独确认复跑。

示例答复（假设场景）：“昨天的 Windows 包 #42 在归档时报找不到 `dist/app.zip`。打包日志写的是 `out/app.zip`，上一成功版本写入 `dist/`。先核对路径修改是否有意，再统一脚本和归档规则。尚未验证包内容，也没有重跑。”

## 查构建

| 已知 | 直接执行 | 看什么 |
|---|---|---|
| 只知 Folder | `job search --folder team --depth 1` | 逐级缩小范围，检查 `truncated` |
| 最近成功 | `run find --since 7d --result SUCCESS team/app` | 无匹配且有 `nextCursor` 时，按需带相同过滤条件和 `--cursor` 续查 |
| 最新执行 | `run report team/app` | 后续核验使用返回的编号，自动构建可能并发 |
| Job、分支、版本 | `run find --param BRANCH=main --param VERSION=1.2 team/app` | `latest` 看最新匹配，`previousSuccess` 仅供追溯 |
| 构建号 | `run report team/app 42` | 终态、SCM、阶段证据、归档链接 |
| 失败编号 | `run diagnose --max-bytes 8192 team/app 42` | 先看[失败步骤](operations.zh-CN.md#并行构建失败)及其独立日志，再核对 JUnit 和控制台尾部。另查外部回执 |
| 卡在队列 | `queue list` → `node doctor worker-1` | 排队原因、标签、离线、执行槽 |
| 客户端中断 | `run watch --changes-only --file ticket.json` | 追原 queueId，禁止重发 |

## 构建与交付

1. 查目标提交的 Jenkinsfile。确认只编译、出包或发布，列清仓库写入、上传、标签。
2. 核对 Jenkinsfile 来源分支、目标 SHA 和子模块指针。多节点锁同一 SHA。
3. `run preflight --node worker --param BRANCH=main --param VERSION=1.2 team/app` → 查 Job 排队状态 `inQueue` 和可见窗口内的 `running`。复用前核对范围、参数、SHA。空结果不能证明未触发。
4. 已授权且需新建时执行 `run trigger --apply --follow --progress stages --out new-ticket.json --param BRANCH=main --param VERSION=1.2 team/app`。显式补齐项目范围和发布开关。
5. `run report --match '*manifest*.json' team/app 42` → 核实各节点实际检出。交付时按项目契约回读清单、包和符号，核对批次、大小、SHA-256、下载地址、仓库 revision、上传回执和标签。

**交付**　构建链接 · 结果 · 实际 SHA · 版本/批次 · 制品 URL/大小/哈希 · 外部写入 · 未验证项

## 配置与维护

| 场景 | 最短处理路径 |
|---|---|
| 私网超时或 502 | `connection inspect` → `connection test` 查代理。允许直连时加 `--no-proxy`。POST 超时先查写入结果 |
| 登录失败 | `auth check team/app`。优先复用受保护的 API Token。401 核对身份，403 查权限及 crumb 提示。无需为每个 Agent 新建 Token |
| 参数未出现 | `job inspect team/app` 看 `parameters` → 查 SCM 分支及参数注册位置。禁止为刷新参数误发生产包 |
| 新建或修改 Job | 新建用 `job render-scm`，更新用 `job export` 私存 XML 并改副本。执行 `job plan` → 授权后 `job apply` → 回读差异。更新须留快照 |
| 节点在线，构建缺工具 | 在实际执行节点核对服务账号、PATH、工具版本和目录权限。跨节点分别验证 Git、SVN 连通性 |
| 找不到节点或 CLI 握手失败 | 见[节点登记](node-registration.zh-CN.md)，区分 Controller 配置、主机准备和 Agent 连接 |
| 配置归属 | 工具链归节点，项目路径归流水线，可选输入归参数，秘密归 Credentials，仅在使用阶段绑定 |
| 调整流水线 | 按检出、环境、平台编译、组装、校验、交付拆 stage。保留依赖顺序和产物身份 |
| 多节点构建慢 | 独立任务并行，共享工作副本串行。全量重编时保留 Git 对象，仅清理专用工作区的旧输出，复核依赖哈希，比较冷、热检出耗时 |
| 成功却无包 | 查实际参数 → 跳过的组包阶段 → 归档规则 → 外部 manifest。仅编译成功不能交付 |
| 发布中断 | 先查提交、上传、标签各自结果。只续缺失步骤，身份或哈希不符即停 |
| 发布已验收批次 | 项目支持时固定原批次和仓库 revision，校验原包后发布。禁止静默重编、覆盖旧包或移动标签 |

[命令与恢复](operations.zh-CN.md) · [认证](authentication.zh-CN.md) · [节点与多平台](production-practices.zh-CN.md) · [配置维护](maintenance.zh-CN.md) · [深入 API](http-api.zh-CN.md)
