# Jenkins 认证

[English](authentication.md) | 简体中文

由用户或管理员在插件外完成配置。Agent 仅使用已有的授权连接或已配置的 DPAPI 启动器。不要覆盖环境凭据关联的控制器、账号或 CA。启动器会拒绝转发的连接覆盖参数。

优先使用 HTTPS、Jenkins 用户名和 [API Token](https://www.jenkins.io/doc/book/system-administration/authenticating-scripted-clients/)。权限由用户身份决定。凭据文件负责保存秘密，文件名无法说明里面保存的是密码还是 Token。复用已授权且具备所需权限的身份。新建、轮换或撤销 Token 需明确授权。

## 多个 Jenkins 连接

按[首次配置](distribution.zh-CN.md)创建连接。每个私有 JSON 文件只记录 URL、用户名、Token 文件路径、可选 CA 路径和直连选项。用 `--profile NAME` 或 `JOPS_PROFILE` 选择，命令行优先。选定后忽略环境中的 Jenkins 凭据，拒绝用其他连接参数覆盖地址、身份、凭据、CA 或代理设置。切换服务请换配置，轮换 Token 时可保留受保护文件路径。`connection inspect` 仅读取路由设置，不打开 Token 文件。`doctor` 验证身份、控制器 API 和指定 Job 的读取权限，写权限仍为未知。

## Windows DPAPI

登记节点时，使用已核验的 Java 和与 Controller 匹配的官方 CLI，通过[官方 CLI 适配入口](node-registration.zh-CN.md#windows复用-jops-认证)复用本连接，无需第二个 Token 或明文认证文件。日常 Remote API 操作不需要 Java。

使用保存 Jenkins 用户名和 API Token 的 `PSCredential`。获准后在用户 Security 页准备 Token，在 `Get-Credential` 的安全提示框中输入，再通过管道用 `Export-Clixml` 保存到新的私有路径。DPAPI 通常只允许同一 Windows 用户在原机解密。换机或换账号须重新配置。私有文件不入库。

将地址和路径放入 `%APPDATA%\JOps\jenkins-connection.psd1`，设置 `JOPS_CONFIG_DIR` 时使用该目录下的同名文件。源码检出保留原 `.local/jenkins-connection.psd1` 回退。命名连接直接用 CLI，勿与 DPAPI 启动器混用。

```powershell
@{
    JenkinsUrl = 'https://jenkins.example.com/'
    TokenCredentialPath = 'C:\private\jenkins-token.credential.xml'
}
```

```powershell
tools/invoke-jops.ps1 -- auth check team/app
tools/invoke-jops.ps1 -- connection test
```

- 优先级依次为显式 `-TokenCredentialPath` 或 `-CredentialPath`、环境变量 `JENKINS_TOKEN_CREDENTIAL_PATH` 或 `JENKINS_CREDENTIAL_PATH`、连接文件。同级优先 Token。两个显式路径互斥。源码模式未指定配置目录和路径时沿用 `.local/jenkins-admin.credential.xml`。已指定 Token 文件缺失或认证失败时，禁止自动退回密码重试。
- 启动器通过 `JENKINS_TOKEN` 或兼容变量 `JENKINS_AUTH_SECRET` 临时传递秘密，每次调用结束后恢复环境，不保留会话或 crumb。`pwsh -File` 和 `powershell -File` 调用时省略独立的 `--`。相对输出路径以调用方工作目录为准。
- DPAPI 启动器在 GitHub 插件中选择 `bin/windows-<arch>/jops.exe`，在本地 ZIP 中使用 `bin/jops.exe`。源码启动器按源码、模块文件、Go 工具链和构建选项在 `%LOCALAPPDATA%\JOps\cache\build` 缓存程序，串行编译，复用前重验 SHA-256。摘要仅用于检查损坏，目录必须可信。加 `-Verbose` 可查看命中情况。离线 `job diff` 无需凭据。

## 直接调用

```sh
jops auth check --url https://jenkins.example.com/ --user ci-agent --token-file /private/jenkins-token team/app
```

设置 `JENKINS_URL` 和 `JENKINS_USER` 可省略对应参数。可用受保护环境中的 `JENKINS_TOKEN` 代替文件。保留 `--auth-secret-file` 和 `JENKINS_AUTH_SECRET`，兼容 Token 及 Controller 允许用于 Remote API 的密码。只选一种来源。文件优先于环境变量。两个文件参数同时指定或两个秘密变量内容冲突会报错。禁止输出、比对秘密或把秘密写入 URL、命令、计划、日志、测试样例。避免自动化网页登录。

## 核验权限

`auth check [JOB]` 验证实际身份，可同时检查 Job 和配置可读性。`connection test` 另查 Controller API、可见版本、TLS 和代理路径。`writeAccess` 保持未知。离线排查代理用 `connection inspect`，仅在允许直连的环境加 `--no-proxy`。

私有 CA 用 `--ca-file` 或 `JENKINS_CA_FILE` 指定可信 PEM，保持 TLS 校验开启。

首次请求即发送 Basic 认证。API Token 通常免 [CSRF crumb](https://www.jenkins.io/doc/book/security/csrf-protection/)。仅在明确返回 `No valid crumb was included in the request` 时获取 cookie 和 crumb，重试一次。其他 403 先查明原因，不重发写请求。
