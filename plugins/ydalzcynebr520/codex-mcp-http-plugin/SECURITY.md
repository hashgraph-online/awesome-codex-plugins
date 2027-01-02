# 安全说明（Security Policy）

## 支持的版本

| 版本 | 是否接收安全修复 |
|---|---|
| 1.2.x | ✅ |
| 1.1.x | ⚠️ 建议升级到 1.2.x（默认监听所有网卡且支持查询参数令牌） |
| 1.0.x | ⚠️ 建议升级到 1.2.x |
| < 1.0 | ❌ |

## 安全模型

`codex-mcp-http-plugin` 的定位是**本机个人自动化工具**（默认只监听回环，可按需显式启用受限局域网 HTTPS），不是面向公网的多租户服务。

- **默认网络边界**：本机 HTTP 只监听 `127.0.0.1:8765`。服务端与安装脚本都会把 `config.json` 中的非回环 `host`（例如旧版的 `0.0.0.0`）强制校正为 `127.0.0.1` 并写回告警；HTTP 端口永远不会绑定到局域网地址。
- **显式局域网访问**：需要其他设备接入时，必须显式运行 `install.ps1 -EnableLan`。此时才会在 `0.0.0.0:<lan.port>`（默认 `8766`）新增 HTTPS 监听，使用当前用户证书存储生成的自签名证书（RSA 2048 / SHA256），导出到 `certs/lan-server.pfx`、`.cer`、`.pem`。未启用时不会监听任何非回环端口。
- **认证**：默认启用单因子 Bearer Token（`requireToken: true`）。令牌在首次安装时由 `crypto.randomBytes(24)` 生成，为 48 位十六进制（192 bit 熵），服务端用 `crypto.timingSafeEqual` 恒定时间比较。**只接受 `Authorization: Bearer <token>` 请求头**；`?token=` 查询参数在 v1.2.0 已移除并返回 401，避免令牌进入 URL、浏览器历史、代理日志。
- **授权**：令牌即全部权限。持有令牌即可调用全部 17 个工具，工具以**运行服务的 Windows 用户身份**执行，无额外的工具白名单或路径沙箱。
- **传输**：本机回环为 HTTP（不出网卡）；局域网为显式启用的 HTTPS 自签名证书。不内置 OAuth 或公网证书管理；跨不可信网段或需要受信任证书时，请在前置反向代理（Caddy / Nginx + 内部 CA / mkcert）上启用 HTTPS，并把上游指向 `http://127.0.0.1:8765`。
- **防火墙**：仅 `-EnableLan` 且管理员权限时，安装脚本只为 HTTPS 端口添加 `-Profile Private -RemoteAddress LocalSubnet` 的入站规则（名称形如 `Codex MCP HTTP Plugin HTTPS (TCP 8766)`），不使用 `Profile Any`；不启用 `-EnableLan` 时会尝试清理旧版规则。非管理员环境会打印需管理员执行的受限规则命令，不会静默放开。
- **会话**：无状态模式，不保存会话、不上传数据到第三方；所有工具操作都发生在运行服务的这台 Windows 电脑上。
- **免鉴权端点**：`GET /` 与 `GET /health` 不校验令牌（`server.mjs` 的 `healthInfo` 输出），返回 `name`、`version`、`pid`、`uptimeSec`、`endpoint`、`authRequired`、`tools` 数量与 `lan` 状态（`enabled` / `httpsPort` / `path`）。这些信息用于自动启动探活和排障，不包含令牌、口令或业务数据。
- **日志**：`logs/server.log` 记录启动信息、`initialize` 客户端信息、`tools/call` 的工具名/耗时/结果状态以及错误文本；**不记录**请求头、令牌与工具参数正文（工具报错文本中可能包含文件路径）。

## 工具风险清单

| 工具 | 风险 | 说明 |
|---|---|---|
| `run_powershell` | **极高** | 可执行任意 PowerShell / pwsh / cmd 命令，等同当前用户权限 |
| `write_file` | **高** | 可覆盖任意可写文件（无自动备份） |
| `read_file` / `list_directory` | **高** | 可读取当前用户可访问的任意文本文件与目录列表 |
| `take_screenshot` | **高** | 截取整个虚拟屏幕（含所有显示器上的窗口内容） |
| `clipboard` | **中** | 可读取/篡改剪贴板文本（可能含密码、验证码） |
| `http_fetch` | **中** | 从本机发起 HTTP(S) 请求，可访问内网服务（类 SSRF 能力）；响应体最多读取 10 MB |
| `open_url` | **中** | 可用默认浏览器打开任意 http/https 网址 |
| `get_system_info` | **低** | 返回主机名、用户名、系统版本、IP、磁盘等环境信息 |
| `codex_run_task` / `codex_start_task` | **极高** | 调用本机 Codex CLI 执行任务，可读写工作目录文件、运行命令；`full_auto: true` 会绕过 Codex 审批与沙箱；后台任务日志与最终回复持久化在 `data/codex-tasks/`（可能含代码与敏感数据） |
| `codex_task_status` / `codex_task_list` / `codex_task_cancel` | **中** | 可读取任务日志与最终回复；`cancel` 可终止对应 Codex 进程树（按 PID，持久化元数据被篡改时存在误杀理论风险，数据目录仅本机用户可写） |
| `codex_session_list` / `codex_session_history` | **高** | 可读取 `~/.codex` 下会话索引、历史消息与工作目录/模型信息 |
| `codex_cli_status` | **低** | 返回 Codex CLI 路径、版本、daemon 状态与脱敏后的模型配置摘要（不含令牌/API Key）；包含 `lan` 是否启用等概要 |

因此：

- **不要把访问令牌提交到 Git、粘贴到公开渠道、或发给不可信设备**。`config.json` 含明文令牌与 PFX 密码，已被 `.gitignore` 忽略。
- **不要公开或提交 `certs/` 目录**：`lan-server.pfx` / `.pem` 含局域网 HTTPS 私钥，可解密或伪造局域网流量。`certs/`、`*.pfx`、`*.pem`、`*.key` 已在 `.gitignore` / `.codexignore` 忽略。
- **不要把 HTTP 8765 或 HTTPS 8766 端口映射到公网**；不要在不可信 Wi-Fi/公共网络上启用 `-EnableLan`。不需要局域网访问时保持默认关闭。
- 怀疑令牌或证书私钥泄露时，立即轮换令牌并重新生成证书（删除 `certs/` 后重新运行 `install.ps1 -EnableLan`）。

## 加固建议

1. **保持默认仅回环**：不运行 `-EnableLan` 时，服务只监听 `127.0.0.1:8765`；Codex 等本机客户端不受影响。手动改 `config.json` 的 `host` 为非回环值会被服务端强制改回 `127.0.0.1`。
2. **按需启用局域网 HTTPS**：确实需要局域网设备接入时运行 `install.ps1 -EnableLan`（可加 `-LanPort`）。只在可信私有网络启用，并妥善保护 `config.json` 与 `certs/`。
3. **限制防火墙范围**：管理员 PowerShell 执行（端口按实际 `lan.port` 调整）：

   ```powershell
   New-NetFirewallRule -DisplayName "Codex MCP HTTP Plugin HTTPS (TCP 8766)" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8766 -Profile Private -RemoteAddress LocalSubnet
   ```

   不要使用 `-Profile Any`；如果旧版规则仍存在，先清理：`Get-NetFirewallRule -DisplayName "Codex MCP HTTP Plugin*" | Remove-NetFirewallRule`。
4. **客户端信任自签名证书**：只在可信设备导入 `certs/lan-server.cer`，或为 Node.js 设置 `NODE_EXTRA_CA_CERTS` 指向 `certs/lan-server.pem`；不要长期用 `-k` / 禁用证书校验连接。证书 SAN 默认不含自定义域名，自定义域名 HTTPS 建议用反向代理 + 内部 CA / mkcert 签发匹配证书。
5. **HTTPS 反代（公网/受信证书场景）**：用 Caddy / Nginx 在 443 终止 TLS，反代到 `http://127.0.0.1:8765`，并在反代层限制来源 IP。
6. **令牌轮换**：

   ```powershell
   # 1) 编辑 config.json，把 token 改成新的 48 位随机十六进制（可用密码管理器生成）
   # 2) 重跑安装脚本：保留新 token 并同步写入 ~/.codex/config.toml 的 Authorization 头，然后重启服务
   pwsh -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
   # 3) 重启 Codex 使新 header 生效
   ```

7. **令牌传递方式**：只使用 `Authorization: Bearer <token>` 请求头。不要尝试把令牌放进 URL（`?token=` 会被拒绝并返回 401），也不要通过命令行参数或日志记录明文令牌。
8. **CORS 说明**：服务端默认返回 `Access-Control-Allow-Origin: *`，以便浏览器类 MCP 客户端使用；跨域请求仍必须携带有效令牌。如果只给 Codex 本机使用，可以在反向代理层移除/收紧 CORS 头。
9. **`requireToken: false`**：关闭鉴权等同于把整台电脑交给能访问端点的人，仅限断开网络的临时调试。
10. **`config.json` 与证书权限**：建议确认两者仅当前用户可读；不要将 `config.json`、`certs/`、`logs/`、`data/`、`screenshots/` 提交或分享。
11. **Codex 任务隔离**：运行 `codex_run_task` / `codex_start_task` 时显式指定 `cwd` 与较保守的 `sandbox`（如 `read-only` / `workspace-write`）；除非明确需要，不要使用 `full_auto: true`。
12. **任务数据清理**：`data/codex-tasks/` 保存后台任务日志与最终回复，分享目录或备份前请清理；不要将 `data/` 提交到公开仓库。

## 已知安全取舍

- `/health` 免鉴权，会暴露 pid/版本与 `lan` 开关概要信息（见上）。
- 自签名 HTTPS 证书需要客户端手动信任；默认证书 SAN 不含自定义域名。这是为“零配置、零外部依赖”做的取舍，公网/正式环境应使用受信任证书或反向代理。
- 无速率限制 / 登录失败锁定：依赖 192 bit 随机令牌的不可猜测性。
- 无工具级白名单/路径限制：令牌泄露即全部失守，请按上面的建议保护令牌。
- 未提供 OAuth / 多用户鉴权 / 公网暴露支持；本项目不面向公网多租户场景。

## 报告安全问题

请勿在公开 Issue 中粘贴访问令牌、证书私钥、内网 IP 或利用细节。优先通过 GitHub 仓库的 **Security → Report a vulnerability**（私密漏洞报告）提交；如无法使用该渠道，可开一个不含敏感信息与复现细节的 Issue，说明希望私下联系。
