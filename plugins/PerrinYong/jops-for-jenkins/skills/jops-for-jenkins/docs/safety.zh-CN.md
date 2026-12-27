# Jenkins 操作安全

[English](safety.md) | 简体中文

任何外部写入或 Build 触发前读取。

| 风险 | 示例 | 要求 |
|---|---|---|
| R0 只读 | 状态、配置查询、日志、元数据 | 范围内可自动执行 |
| R1 新增 | 已知测试构建、非敏感制品上传 | 核对任务策略，记录关联信息 |
| R2 变更 | 更新任务、节点或环境，暂停调度 | 生成计划，核实当前 revision |
| R3 破坏性 | 删除、覆盖、取消、重启、触发生产部署 | 明确确认目标和预期 revision |
| R4 管理代码 | Script Console、节点或 Controller 任意执行 | 默认禁用，单次明确授权，全程审计 |

HTTP method alone不能决定风险。`POST /job/deploy-production/build` 可能触发发布或销毁基础设施；先读取 Job metadata、参数和项目策略。无法验证副作用时按更高等级处理。

## 秘密保护

- Secret 只能通过环境变量、stdin 或受保护文件进入工具。
- Windows 本机 Agent 的默认凭据路径见 [Jenkins 认证](authentication.zh-CN.md)。
- 不得在模型可见的命令中进行任何密码或 Token 字面量赋值；即使进程环境本身是受支持的输入方式，命令文本仍会进入执行历史。
- 已有受保护的共享凭据可满足需求时，不为每个 Agent 或任务重复创建 API Token。Token 创建、轮换和撤销均属于凭据变更，需要明确授权。
- 输出 Credential ID/type/scope/description 等 metadata，不读取或返回 secret value。
- Plan、diff、日志、fixture 和错误中不得出现 token、cookie、crumb、password、private key 或 secret file 内容。
- JCasC export 交给模型前必须脱敏；无法证明脱敏完整时不要输出。
- `job export --sensitive-output` 和配置恢复快照保留原始 XML，可能含敏感配置。只写入用户指定的私密目录，不送入模型或提交仓库；Windows 必须检查父目录 ACL。通用文本脱敏不能识别所有应用 Secret。

## 脚本控制台

`/script` 与 `/scriptText` 可以读取 Controller 文件、解密 credentials、修改安全配置并在节点执行任意代码。只有正式 API、声明式配置、官方 CLI 和受控 diagnostic pipeline 都无法满足需求时，才考虑带 manifest、固定参数和 JSON 输出的 curated script。任意 Groovy 必须归入 R4。

参阅 [Jenkins Script Console 文档](https://www.jenkins.io/doc/book/managing/script-console/)。
