# 入站节点登记与官方 CLI 故障排查

[English](node-registration.md) | 简体中文

**先选入口。** 日常任务、队列、构建、日志和制品走 [JOps Remote API 工作流](agent-playbook.zh-CN.md)。官方 `jenkins-cli.jar` 管理 Controller，不是远程 Shell。两者都不等于主机上的 `agent.jar`。

1. 已有节点：`jops node doctor worker-1`，必要时 `node inspect worker-1`。核对准确名称、可见范围、标签和离线原因。缺失也可能是权限不足；离线节点不要重复创建。
2. 新节点：已由 JCasC 管理就合入[原配置](maintenance.zh-CN.md)。无 JCasC 时可由管理员在 **Manage Jenkins → Nodes** 登记，无需开公网 CLI。只有需要可重复 CLI 登记时才读下节。
3. 主机准备：确认操作从哪台机器发起。已有部署节点能传包，不代表开发机也有密钥，或部署用户能安装服务。优先从已批准的运维入口检查权限、资源、Git 访问和主机密钥。准备独立低权限账号、专属目录和工具链。标签不隔离凭据。

## 按目的选择节点操作

| 需要什么 | 优先使用 | 何时停止 |
|---|---|---|
| 队列、标签、执行器状态 | `jops queue list`、`jops node doctor worker-1` | 不需要 Shell；这些结果不能证明操作系统容量或工具版本。 |
| 重复执行系统或工具链诊断 | 复用已批准、固定到目标节点的诊断任务。预检、确认副作用、只触发一次、核对[运行回执](agent-playbook.zh-CN.md)。 | 无此任务就走已批准的主机管理入口。不要编造 `node exec` 命令或擅自创建任务。 |
| 不建任务的一次性命令、交互终端、首次安装、离线恢复 | 经组织批准的 SSH、WinRM 或堡垒机，核对主机身份。 | 无入口时报告缺少的链路或权限，不索取密码，不从其他节点导出凭据。 |
| 特殊 Jenkins 管理 | [Script Console](https://www.jenkins.io/doc/book/managing/script-console/) 是高权限 Groovy，不是终端。遵循[安全规则](safety.zh-CN.md)。 | 不用它绕开访问限制，不为常规检查开启 SSH 服务或安装终端插件。 |

主机检查前记录发起方、目标、执行身份、已批准操作和超时。优先使用版本化的白名单检查，不接收自由命令参数。仅保留有长度上限的脱敏结果、退出码和耗时。变更前后对照服务健康状态。通过 SSH 连接 Jenkins CLI 连接的是 Controller，不是节点 Shell。已有部署链路可优先用于获批的主机检查，但不能据此认定具备管理员权限。

## 仅新建：离线草稿 → 人工审批 → 回读

```sh
jops node render --remote-fs /srv/ci/worker-1 --out desired.xml worker-1
```

只生成新文件与 SHA-256，不联网、不启动 Java、不含密钥。固定为永久入站节点、WebSocket、同名标签、EXCLUSIVE、单执行器；预先创建工作目录。名称限 ASCII 字母数字开头，后接字母数字、下划线或连字符，总长不超过 128。使用独立绝对路径（支持 Windows 盘符），不用变量、根目录或尾部分隔符。不要用模板覆盖已有配置。

### 复用连接，按需准备工具

`node list`、`inspect` 和 `doctor` 使用 Remote API，渲染和预览离线完成。只有确认创建、导出和核验配置才需要与 Controller 匹配的官方 CLI。复用当前 profile 或 Windows 连接，不另建凭据、不安装主机服务、不提供终端、不自动切换传输方式。

`jops node tools` 离线检查两份摘要。缺少配置时，管理员可用独立核验过的本地文件和 SHA-256 生成清单。不搜索 PATH，不下载、执行或自动信任程序。JAR 来自该 Controller 的 `jnlpJars/jenkins-cli.jar`。保护 Java 及运行目录、JAR 和配置文件，升级后重新核验。使用 HTTPS，HTTP 仅用于本机回环测试。

已有 profile 或 DPAPI 连接时不必重填地址。准备清单时默认检查 `JAVA_HOME` 下的 Java 和输出文件同目录的 `jenkins-cli.jar`，也可用 `--java` 和 `--jar` 显式指定。两份可信摘要仍为必填。

```sh
jops node tools --profile ci --java-sha256 "$JAVA_SHA256" --jar-sha256 "$CLI_SHA256" --out jenkins-cli-tools.json
```

新文件放在与 `profiles/` 同级的受保护 JOps 配置根目录（可用 `JOPS_CONFIG_DIR` 指定），不放项目内。默认 WebSocket，仅在双工 HTTP 已确认可用时指定 `--transport http`。Java 直连，使用自己的信任库；API 自定义 CA 不会被静默忽略，命令会拒绝执行。其他 Controller 使用独立受保护配置根目录。

```sh
jops node create --file desired.xml worker-1
# 仅在明确批准该新节点后执行创建：
jops node create --file desired.xml worker-1 --apply
jops node verify --remote-fs /srv/ci/worker-1 worker-1
jops node doctor worker-1
```

`--file` 只接受未改动的渲染模板（兼容 LF/CRLF），程序重新生成 XML，不透传文件。也可直接指定 `--remote-fs PATH`。创建后自动回读，一致才返回 `verified`。结果不明时先对照批准的草稿核验，不重发。单独 `node verify NAME` 以实际返回的根目录检查模板，不证明路径符合预期或节点在线。获准私存时用 `node export --out NEW.xml --sensitive-output NAME`，回执只含元数据和摘要，勿将导出当作覆盖模板。

### Windows：复用 JOps 认证

DPAPI 启动器也支持连接文件旁的同名 JSON 清单，已有 PSD1 时优先使用后者。由管理员在批准的 `jenkins-connection.psd1` 同目录放置 **不含凭据** 的 `jenkins-cli-tools.psd1`。固定可信 Java 安装、来自同一 Controller 的官方 JAR、各自校验值和完全相同的 HTTPS 地址。工具目录和配置只允许可信管理员维护，不能放在不受信的工作区。升级后重新核验并更新摘要。示例：

```powershell
@{
    JenkinsUrl = 'https://jenkins.example.com/jenkins/'
    Java = 'C:\Trusted\jdk-21\bin\java.exe'
    JavaSHA256 = '<verified java.exe SHA-256>'
    Jar = 'C:\Trusted\jenkins-cli.jar'
    JarSHA256 = '<verified jenkins-cli.jar SHA-256>'
    Transport = 'webSocket'
}
```

`tools/invoke-jops.ps1 -- node verify worker-1` 等使用相同命令。旧 `official who-am-i`、`official create-node`、`official get-node` 仅供兼容；旧 `get-node` 是核验而非导出，旧 `create-node` 仍返回 `accepted`。禁止任意 XML 或额外 Java 参数。

### 独立官方 CLI

以下是**管理员**在受保护的新目录使用的 POSIX 示例。使用同一 Controller 的 `jnlpJars/jenkins-cli.jar`、兼容 Java、含上下文路径的批准 URL 及管理员预置的受限认证文件。不要从 JOps 提取凭据。先检查本实例帮助及目标不存在；未核实身份、写权限、配置归属和审批前不得执行创建。

```sh
jcli() { java -jar jenkins-cli.jar -s "$JENKINS_URL" -auth "@$AUTH_FILE" -webSocket "$@"; }
jcli help create-node
jcli help get-node
```

串行操作，独立核对每步。写入结果不明时只回读，禁止直接重试。

```sh
jcli create-node worker-1 < desired.xml
```

```sh
umask 077
set -C
jcli get-node worker-1 > actual.xml && jops job diff desired.xml actual.xml
```

`job diff` 是离线 XML 结构比较，兼容 XStream 的 XML 1.1 声明。检查差异列表，不能只看退出码或字节摘要。已有节点变更须保留原始私密导出，最小修改，写前再次核对漂移，另行授权并查看 `help update-node`。不要把 UI 内部路径当写 API。

按[维护指南](maintenance.zh-CN.md)启动 Agent，回读在线状态。执行经批准、无发布副作用的定向烟测，核对实际节点、工具链和工作区。**登记成功不等于上线。**

## 只在传输失败时读

| 证据 | 下一步 |
|---|---|
| API 正常，CLI WebSocket 400 | 区分 CLI 的 `cli/ws` 和 Agent 的 `wsagents/`。若后端提示只接受 WS，查该路径 HTTP/1.1、Upgrade、Connection 转发及代理日志。仅凭 400 不能定因。 |
| CLI `-http` 空响应 | 用只读 `help get-node` 和 `-logger FINE`，私下对齐下载、上传和关闭时间。两条 POST 必须并存。核对请求/响应缓冲与服务端双工超时；约 15 秒仅是线索。写请求不能自动换通道重试。 |
| 401/403 或 HTML 登录页 | 核对身份、权限、上下文路径和 Origin。不要降低 TLS、认证或代理安全要求。 |

优先使用已有管理入口；不要为一次登记开放新端口。参考 [CLI](https://www.jenkins.io/doc/book/managing/cli/)、[Nginx](https://www.jenkins.io/doc/book/system-administration/reverse-proxy-configuration-with-jenkins/reverse-proxy-configuration-nginx/)。
