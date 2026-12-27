# 按需维护 Jenkins CI/CD

[English](maintenance.md) | 简体中文

核心是完成一次可验证的维护变更，不是接管日常监控。任务已经结束就停止观察；后续发现问题时再收集证据、分析和迭代。

## 先定位配置所有者

| 需求 | 修改对象 | 验证对象 |
|---|---|---|
| 安装/升级 Controller | 已有 Docker/Helm/systemd/Windows 服务定义、插件清单 | Core/JDK/插件版本、认证、备份可恢复性 |
| 创建节点 | JCasC `nodes`；未采用 JCasC 时用官方 CLI | Node 配置、连接、实际 executor |
| 安装节点工具 | 该主机的 SSH/WinRM/软件管理定义 | 以 Jenkins 服务身份运行的工具版本 |
| 全局/节点环境 | JCasC `globalNodeProperties` / Node properties | 在指定节点构建中读取指定非机密变量 |
| Job 环境 | Jenkinsfile `environment` / `withEnv` / parameters | 实际构建中的值与作用范围 |
| 新建/修改流水线 | SCM 中的 Jenkinsfile，或 inline Job XML | 配置回读、一次受控执行、测试/产物 |
| 任务编排 | Jenkinsfile `stage` / `parallel` / `build` | 上下游结果传播、超时、executor 占用 |
| 分析失败 | 已知 Job/build 的证据包 | 可定位的错误和修复后的复跑 |

记录目标实例、实际部署方式、配置源、插件和授权范围。读不到现状就报告未知；不要另建一套配置源与现有系统争夺所有权。

## 安装与升级

1. 按 [官方安装路径](https://www.jenkins.io/doc/book/installing/) 选择现有部署方式。安装属于主机部署，不可能只靠尚未运行的 Jenkins HTTP API。
2. 固定 Jenkins LTS、其支持的 JDK 和插件版本；用官方 checksum 校验。插件依赖用 [官方安装器](https://github.com/jenkinsci/plugin-installation-manager-tool) 求解，不自行实现求解器。
3. 新实例先仅绑定 loopback，完成身份/权限、TLS 入口、受保护 JENKINS_HOME、备份和恢复演练，再开放网络。不要把免认证测试 fixture 当生产部署模板。
4. Controller executors 设置为 0；实际构建放在独立节点。首次使用 JCasC 前保存原配置和安全配置的恢复方法。
5. 升级前对照 [LTS 升级说明](https://www.jenkins.io/doc/upgrade-guide/)，在隔离实例加载配置并运行代表性 Pipeline。固定版本便于复现，不意味着永远不做安全更新。
6. 经确认发布部署变更后，执行 `jops discover`、`plugin inventory` 和一次明确无发布副作用的烟测。

仓库 `tests/e2e/test-real-jenkins.ps1 -WithPlugins` 是此流程的隔离验收驱动，不是生产服务安装器；其插件 lock 只代表测试组合，不是每个用户都应该安装的插件清单。

## 节点创建、连接与环境配置

参考 [controller-node.yaml](../examples/controller-node.yaml)。它只覆盖 Controller executor、全局变量和一个 inbound Node，**不设置身份和授权**，不能直接作为完整新实例配置使用。

在 Controller 的部署环境/Secret Source 中提供 `CI_SITE`、`BUILD_NODE_NAME`、`BUILD_NODE_ROOT`、`BUILD_NODE_LABELS`、`BUILD_JAVA_HOME`。其中 Node 路径必须属于目标 Node 主机，不是 Controller 主机；模板中的 JAVA_HOME 只引用已安装的 Java，不负责安装 Java。

把所需字段合入当前 JCasC 源。保留已有 `nodes` 和属性集合的其他成员；不要盲目覆盖列表，不要新增一份与原文件冲突的 YAML。`jcasc check --file desired.yaml` 是实例相关的检查，不保证所有插件都无副作用，也不能代替备份或上线验证。

确认变更后把文件交给原部署系统；若当前实例已由 JCasC 管理，可使用其 [官方 reload CLI](https://github.com/jenkinsci/configuration-as-code-plugin/blob/master/docs/features/configurationReload.md)：

```sh
# auth-file 由用户在私密目录提供，内容为 username:API-token；不要输出它。
java -jar jenkins-cli.jar -s "$JENKINS_URL" -auth @/private/auth-file help reload-jcasc-configuration
# 下一条有真实写入副作用，必须获得本次确认。
java -jar jenkins-cli.jar -s "$JENKINS_URL" -auth @/private/auth-file reload-jcasc-configuration
```

未采用 JCasC 的实例，使用本实例官方 CLI `help get-node` / `help create-node` / `help update-node`，以私密 XML 文件/stdin 处理配置。先导出、审阅、确认，再更新、回读；不要凭空猜 `computer/.../config.xml` 是稳定写接口。官方 CLI 不会提供 JOps 的 SHA 漂移检查，必须避免并发写入。

在 Node 上从同一 Controller 获取 `jnlpJars/agent.jar`，用服务账户启动；[Remoting 官方说明](https://github.com/jenkinsci/remoting/blob/master/docs/inbound-agent.md) 支持从文件读取连接 Secret：

```sh
java -jar agent.jar -url "$JENKINS_URL" -name build-01 \
  -secret @/private/agent-secret -webSocket -workDir /srv/jenkins-agent
```

Windows 使用相应路径和 PowerShell 变量写法。Secret 由已有授权流程提供，不自动从 Script Console 提取；文档示例不授权读取真实凭据。WebSocket 通常不需额外开放 inbound TCP 端口，但需验证反向代理支持。

随后 `jops node inspect build-01` 确认在线、标签和 executor，再在该节点执行烟测。修改 PATH/工具链后，检查 Jenkins 服务身份和进程环境；交互式终端能运行不等于 Node 服务能运行。只检查所需变量，禁止 `printenv`/`set` 全量转储或探测凭据。

## 创建任务与维护流水线

优先修改项目现有 SCM Jenkinsfile；不要将 SCM-backed Job 重建成 inline Job。需要新建小型 inline Pipeline 时：

```sh
jops job render --file Jenkinsfile --out desired.xml
jops job plan --create --file desired.xml --out plan.json team/app
# 审阅计划并确认后执行；父 Folder 必须已经存在。
jops job apply --apply --file plan.json
```

`render` 只负责 UTF-8/XML 转义和 sandbox 包装，不验证 Groovy 或自动审批脚本，也不安装步骤所需插件。XML 可能含源码中的敏感信息，仅保存在私密目录。Jenkins 写后归一化产生 `verification-required` 时必须审阅差异，不应只因 HTTP 201 就宣称创建完成。

需要新建 Pipeline-from-SCM Job 时，使用受限 renderer 生成 GitSCM 配置，再进入相同的 plan/apply/verify 闭环：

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
```

`render-scm` 不连接 Jenkins、不测试凭据、不安装 Git/Pipeline 插件，也不创建父 Folder。正式构建记录最终 commit SHA；私有子模块使用父凭据前先确认权限范围。已有 SCM Job 必须保留其未知字段，不能用最小模板覆盖。

更新既有 Job：导出私密 XML，保留未知插件字段，修改副本后 `job plan` → 确认 → `job apply --snapshot` → 回读验证。不要用新建模板覆盖已有 SCM、triggers、properties 等设置。

[maintenance.Jenkinsfile](../examples/maintenance.Jenkinsfile) 是可改造的烟测：指定 Node、检查选定的全局/节点环境、设置 Job 级 `withEnv`、运行 Java、产出 JUnit 和 artifact。改成真实标签和项目测试命令；它不执行源码 checkout、工具安装、签名或部署。首次验收可在副本中把 `failCheck` 改为 true，确认故障证据链，再修回 false。

## 任务编排

参考 [orchestrate.Jenkinsfile](../examples/orchestrate.Jenkinsfile)：并行检查通过后再打包，`propagate: true` 传播失败，用总超时约束。先核实 `pipeline-build-step` 及各下游 Job 的参数和副作用。

两个检查和打包必须针对同一份不可变源码 revision 或同一组已验证产物。不要分别 checkout 会移动的分支头却声称“检查的就是发布的版本”；按项目实际参数传递 commit SHA/artifact identity，模板不假设下游已经支持某个参数名。检查只接受 SUCCESS，UNSTABLE 不能当通过。

等待下游 Job 时不要占用上游 `node` executor，避免单节点/单 executor 下的资源饥饿。脚本中的 Job 名仅为示例，未经确认不能触发。生产部署、签名和发布仍需现有审批与权限边界。

## 按需执行、分析、修复

已知失败构建时直接 `jops run diagnose team/app 128`；无需先启动 watch。先区分排队、节点离线、配置错误、工具缺失、测试失败和发布失败，再决定应修改哪一层。

触发、跟踪、续跑与交付见 [Agent 操作速查](agent-playbook.zh-CN.md)。

修复应回到拥有该配置的源：源码/测试 → 项目仓库；环境/节点 → JCasC 或主机部署；Job 行为 → Jenkinsfile/Job XML。保存修复前后证据；只有新的目标执行通过，且环境和产物符合预期，才关闭维护任务。
