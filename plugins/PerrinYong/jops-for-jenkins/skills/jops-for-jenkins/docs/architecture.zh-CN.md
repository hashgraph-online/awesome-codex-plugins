# 系统架构

[English](architecture.md) | 简体中文

**JOps for Jenkins** 为 AI Agent 和工程师提供 Jenkins 工程与运维工具。Agent 结合项目约定设计流水线并维护构建脚本，JOps 负责可重复的操作和证据收集，Jenkins 负责调度与插件执行。

JOps 使用 Go 标准库处理网络请求和本地状态，通过 Jenkinsfile、JCasC、官方 CLI 和已有部署工具支持配置维护。工具包不内嵌大模型，也不运行后台监控服务。

## 设计原则

以 Agent 完成一项真实工程任务为单位。优先保证结果正确、授权明确、流水线可复现和可维护，再减少人工介入、调用次数、请求量、等待和 Token。已知 Job 或构建号时直达目标。默认只取下一步需要的字段，按需展开，保留原始查询入口。把证据缺失、截断和部分成功明确告知调用方。

新增能力须说明原先需要哪些步骤、可以省去哪次调用或决策、避免哪种错误，以及验证收益的方法。对照 jk 时优先补齐相同任务中的实际短板。已有命令能简单解决的问题沿用原路径。通用后台监控、管理界面和全量资源管理不作为目标。

Agent 根据用户目标、项目约束和已有证据，自主判断是否使用 JOps 以及如何使用。Skill 说明能力、取舍和验收条件。示例用于展示判断思路，用户可以用任何语言表达需求。CLI 执行可重复的协议操作、过滤、关联和验证。项目仓库定义交付要求。搜索可以模糊匹配，写入必须绑定明确目标，保留审批、漂移检查、恢复和回读验证。缩短路径不能跳过必要的核验。

## 一个系统，四类内容

- 根 `SKILL.md` 是唯一能力入口，根据安装、配置、编排、执行或修复场景定位知识与工具。
- `docs/` 是唯一知识源；README 只导航，不复制完整操作手册。
- `tools/jops/` 包含一个可从源码运行的确定性工具。其 `cli` 只处理输入输出，`jenkins` 只处理 Jenkins 协议与维护状态，二者属于同一工具而非两个产品。
- `examples/` 是输入模板，`tests/` 是契约与验证证据；它们不作为另一套可分发 Skill。

`job render` 只把 Jenkinsfile 转成 sandboxed inline Job XML，`job render-scm` 只生成受限的单分支 GitSCM Pipeline XML，二者都不重做 Groovy 编译器、SCM provider 或 Job DSL。`connection inspect` 只计算 Go HTTP transport 的代理选择，不访问网络。`run watch` 只在维护者需要同步确认本次执行时使用。

## 边界

- 配置了 username 和认证秘密时，首请求即发送 Basic Auth；优先使用 API Token，兼容 Controller 支持的账号密码。任何重定向都返回给调用者，凭据不会随服务端 Location 转移到其他 origin。
- Endpoint 必须在配置的 Jenkins base path 内；拒绝 userinfo、父路径、反斜杠与重复编码的路径遍历。
- 默认 8 MiB 响应上限；日志可单独设置较小预算。429/502/503/504 只对只读请求有限重试；写请求仅在 Jenkins 明确返回无效 crumb 信息后获取 cookie/crumb 重试一次。
- 对外 HTTP 错误不回显响应正文和登录跳转参数；只输出白名单响应头。模型可见 JSON 对敏感字段及已知认证字面量脱敏。
- 脱敏是防御措施，不是任意日志 Secret 检测保证。插件自定义字段、编码或拆分的 Secret 不能保证识别；应在 Jenkins Credentials Binding 和日志源头控制。
- Raw XML export/recovery 需要私密文件，不进入 stdout。Windows 还需管理父目录 ACL。
- `--no-proxy` 只改变当前客户端 transport，不修改系统代理；代理检查输出移除 proxy userinfo。对私网目标配置 `NO_PROXY` 仍是长期配置的首选。

## 异步构建

触发前创建独占 ticket 文件，201 后保存 queueId。网络异常、无效 Location 或写文件失败均不能被解释为“没有构建”；禁止盲目重触发。

Watch 仅观察。每个 JSONL 事件含 Controller、Job、queueId、build；checkpoint 每条 Sync。首个网络请求前保存 watching，解析 Queue 后先保存 resolved，再请求 Build；中断/取消输出结构化事件。恢复从最后完整 ticket 继续。Queue 404 时查询最近 100 个 build 的 queueId；找不到即未知，不使用 lastBuild 猜测。跨 Controller 的 ticket 被拒绝。

日志接口区分消费游标 next 与服务端末尾 serverEnd。完整响应才推进 next；预算截断后保持 start，防止跳过未读取内容。Tail 用一字节探测定位末尾，然后请求后缀；返回数量有界，但 Jenkins 自身渲染日志的服务端成本不由客户端保证。诊断包包含选定元数据与来源状态，不推断根因。

## 配置变更

plan 绑定原始字节 SHA 和目标文件 SHA，保存字段路径级 diff 及不可逆内容摘要。XML parser 保留未知插件字段和顺序，仅忽略空白缩进；兼容 XStream XML 1.1 声明中的 XML 1.0 字符子集。DTD、命名空间和 XML 1.1 专有控制字符暂不支持。

apply 重新读源文件、检查 live SHA、写新快照、POST、重新 GET。结构差异不会被忽略；Jenkins 补默认值时返回 verification-required。恢复通过快照重新 plan/apply，不自动覆盖并发修改。客户端 GET+POST 没有原子 compare-and-swap 保证。

SCM renderer 只表达新建 Pipeline 所需的 repository URL、Jenkins credential ID、branch spec、Jenkinsfile 路径和可选递归子模块。它拒绝 URL password 和仓库路径逃逸；不测试凭据、不创建 Folder、不安装插件。已有 Job 的插件字段必须通过 export 后最小修改保留。

## 复用与实验边界

jk 提供日常管理与 keychain；JJB 可产出 XML 后输入 plan；JCasC 原生 schema/check 作为实验入口，尚无 JCasC 事务/plan/reload 引擎。内部 endpoint 即使广泛使用也按插件版本相关接口记录，不宣称为长期稳定 API。

工作流契约覆盖身份检查、连接配置、查询、构建事件及证据。[分发流程](distribution.zh-CN.md)让同一份 Skill 使用匹配版本的 CLI。GitHub 插件内置六个平台的程序，本地 ZIP 包含单一平台，OpenAI 官方目录候选包使用外部 CLI。认证和 Jenkins 请求统一由 CLI 处理。

## 面向 Agent 的工具边界

调用者表达目标并决定授权，工具完成可重复的协议处理，Jenkins 负责执行和保存运行状态。判断一个步骤是否值得做成通用工具，先问它能否脱离仓库名、节点名、制品格式和发布策略独立验证。

- 高频步骤优先减少往返和上下文。已知 Job 就直接查询，已知构建号就定位该次运行。按需选择字段、限制历史和输出长度，重复轮询留在本地。返回继续操作所需的编号、链接和不确定性。
- 保留深入操作路径。摘要有界，完整证据按需获取。Job XML 的未知字段、Jenkinsfile 的执行能力、JCasC 和官方接口均保留。新增快捷入口复用同一套认证、授权、脱敏、恢复和错误处理。
- 查询、触发、交付有独立证据。Job 在线参数不能证明目标源码已检出。成功记录不能证明制品仍可下载。制品是否允许发布、发往何处以及是否打标签由项目决定。
