# codex-mcp-http-plugin

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](./LICENSE)
[![Node.js](https://img.shields.io/badge/node-%3E%3D18-339933?logo=node.js&logoColor=white)](https://nodejs.org/)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6?logo=windows&logoColor=white)](#)
[![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)](#)
[![Version](https://img.shields.io/badge/version-1.2.0-blue)](./CHANGELOG.md)

> 零依赖的 Windows 本地 MCP HTTP 服务与 Codex 插件：面向 [Codex](https://github.com/openai/codex) 及任何支持 Streamable HTTP 的 MCP 客户端（Claude、Cursor、Windsurf、豆包本地技能等），把运行它的 Windows 电脑变成可通过 `/mcp` 调用的工具集，并可通过 Codex CLI 执行任务、创建后台会话任务、查看/续接会话；随 Windows 登录静默自启动（不显示任何界面）。

## 项目介绍

**codex-mcp-http-plugin** 是一个用 Node.js 内置模块实现的 **MCP（Model Context Protocol）Streamable HTTP 服务器与 Codex 插件**，面向 Windows；它不只服务豆包或某一个客户端——任何支持 Streamable HTTP 的 MCP 客户端只要配置 URL 与 `Authorization: Bearer` 请求头即可接入：

- **Codex 自动加载**：`install.ps1` 一键完成配置生成、服务注册（`~/.codex/config.toml`）、静默自启动与健康检查；Codex 启动后自动连接 `http://127.0.0.1:8765/mcp` 并加载 17 个工具，无需手工配置。
- **操作 Codex 执行任务**：通过 `codex_run_task` / `codex_start_task` 调用本机 Codex CLI 执行任务、创建后台会话任务，支持续接已有会话；配合 `codex_task_status` / `codex_task_list` / `codex_task_cancel` 管理任务，`codex_session_list` / `codex_session_history` 查看历史会话。
- **内置命令行 CLI**：新增 `cli.mjs`，可在终端直接查询/调用全部 MCP 工具，也可用 `node cli.mjs codex run|start|status|tasks|sessions|history|resume` 操作 Codex 任务（零依赖）。
- **默认仅本机回环监听**：HTTP 只监听 `127.0.0.1:8765`，不会默认暴露到局域网。需要让局域网其他设备或其他 MCP 客户端通过 `IP/mcp` 调用时，显式运行 `install.ps1 -EnableLan` 开启独立的 HTTPS 端点（默认 `https://<本机IP>:8766/mcp`，自签名证书）；服务端不校验 `Host`，可配合路由器本地 DNS、hosts 或自有域名 A 记录使用自定义域名。
- **静默自启动、无窗口**：登录 Windows 时由启动文件夹中的 VBS 以隐藏窗口方式拉起 `runtime\node.exe server.mjs`，全程无控制台窗口、无任何界面。
- **零 npm 依赖**：只用 Node.js 内置模块（`node:http`、`node:https`、`node:child_process`、`fetch` 等），不需要 `npm install`。
- **可控的安全边界**：访问令牌只接受 `Authorization: Bearer <token>` 请求头（拒绝 URL 查询参数，恒定时间比较）；局域网访问必须显式启用 HTTPS，且防火墙规则仅限 `Private` 配置文件的 `LocalSubnet` 来源；提供 `service.ps1` 管理服务、`test-client.mjs` 自检、`query-tools.mjs` 远程查询工具清单。

> ⚠️ 本插件暴露的能力（执行 PowerShell、读写文件、屏幕截图、剪贴板，以及操作 Codex 执行任务等）等同于**运行服务的 Windows 用户的完整权限**。请妥善保管访问令牌，不要把端点暴露到公网；详见 [SECURITY.md](./SECURITY.md)。

**适用环境**：Windows 10 / 11；Node.js 18+（推荐 20 / 22）；支持 Streamable HTTP MCP 的 Codex（如 `codex-cli 0.180+`）或任意支持 Streamable HTTP 的 MCP 客户端。管理脚本同时支持 Windows PowerShell 5.1 与 PowerShell 7。豆包本地技能模板只是可选的客户端适配之一，不是项目前提。

- 代码审查记录：[CODE_REVIEW.md](./CODE_REVIEW.md)
- 变更日志：[CHANGELOG.md](./CHANGELOG.md)
- 安全说明：[SECURITY.md](./SECURITY.md)

---

## 目录结构

```
codex-mcp-http-plugin/
├─ server.mjs          MCP Streamable HTTP 服务器（零依赖，17 个内置工具，含 Codex 任务/会话）
├─ cli.mjs             插件命令行客户端（health/tools/call/codex 系列命令，零依赖）
├─ install.ps1         一键安装：注册 Codex 配置 + 自启动 + 启动服务 + 可选局域网 HTTPS/受限防火墙
├─ uninstall.ps1       卸载：停服务、删自启动、移除 Codex 配置段、可选删目录
├─ service.ps1         服务管理：status / start / stop / restart
├─ test-client.mjs     MCP 自检客户端（含 Codex 集成只读/校验测试，插件目录内或 --url/--token 远程运行）
├─ query-tools.mjs     远程查询工具清单 / 调用工具（可拷到其他局域网设备，零依赖）
├─ config.example.json 配置文件示例（实际 config.json 由 install.ps1 生成，不提交到仓库）
├─ doubao/SKILL.md     豆包本地技能模板（可选适配，通过 CLI 调用本机 MCP 与 Codex 任务）
├─ .codex-plugin/plugin.json  Codex 插件元数据
├─ skills/codex-mcp-http/SKILL.md  Codex 使用说明技能
├─ package.json
├─ SECURITY.md         安全模型、风险说明与加固建议
├─ CODE_REVIEW.md      代码审查报告（含 file:line 证据与修复记录）
├─ CHANGELOG.md        变更日志
├─ LICENSE             MIT
└─ README.md
```

安装后会生成（已在 `.gitignore` 中忽略，不会被提交）：

- `config.json`：运行时配置（含访问令牌，**不要提交/公开**）
- `runtime/node.exe`：Node.js 运行时副本（系统没有 Node 时由 `install.ps1` 复制）
- `certs/`：仅在 `-EnableLan` 时生成的局域网 HTTPS 自签名证书与私钥（`*.pfx` / `*.pem` / `*.cer`），已在 `.gitignore` 中忽略，**不要提交/公开**
- `data/server.pid`、`logs/server.log`、`screenshots/`

---

## 安装

```powershell
git clone https://github.com/ydalzcynebr520/codex-mcp-http-plugin.git
cd codex-mcp-http-plugin
# PowerShell 7 或 Windows PowerShell 5.1 均可
pwsh -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
# 或：powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1

# 需要局域网其他设备访问时，显式启用 HTTPS 局域网监听（默认端口 8766）
pwsh -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -EnableLan
```

`install.ps1` 会依次完成：

1. 准备 Node.js 运行时：优先用系统 Node.js；没有则把当前可用的 `node.exe` 复制到 `runtime\`
2. 生成 / 更新 `config.json`（默认端口 `8765`、**只监听 `127.0.0.1`**、路径 `/mcp`、随机访问令牌；无效或损坏的旧配置会先备份为 `config.json.broken-<时间>`）。旧配置里的 `host: 0.0.0.0` 会被强制校正为 `127.0.0.1` 并写回，HTTP 端口永远不会绑定到非回环地址。显式传入 `-EnableLan` 时还会生成自签名 HTTPS 证书（SAN 含 `localhost`、计算机名、`127.0.0.1` 与当前局域网 IPv4），写入 `config.json` 的 `lan` 配置块
3. 停止旧的服务实例
4. 写入 Codex 配置 `~/.codex/config.toml`（修改前自动备份为 `config.toml.bak-codex-mcp-<时间>`）：

   ```toml
   [mcp_servers.codex_http_tools]
   url = "http://127.0.0.1:8765/mcp"
   http_headers = { "Authorization" = "Bearer <访问令牌>" }
   startup_timeout_sec = 20
   tool_timeout_sec = 300
   ```

5. 在启动文件夹写入 `CodexMcpPlugin.vbs`：登录 Windows 时由 `wscript` 以隐藏窗口方式启动服务（静默、无界面）
6. 后台隐藏启动服务并等待 `/health` 就绪；仅当显式启用 `-EnableLan` 且当前为管理员时，添加仅放行 HTTPS 私有端口的受限防火墙规则（`Profile Private`、`RemoteAddress LocalSubnet`）；未启用时会清理旧版宽泛规则。非管理员会在结尾给出管理员命令提示

常用参数：

| 参数 | 说明 |
|---|---|
| `-Port 9630` | 修改本机 HTTP 监听端口（同时同步 Codex 配置里的 url） |
| `-EnableLan` | 显式启用局域网 HTTPS 访问（默认端口 8766）；默认关闭，仅监听回环 |
| `-LanPort 8800` | 配合 `-EnableLan` 修改局域网 HTTPS 端口 |
| `-ServerName my_tools` | 修改 Codex 配置中的 MCP 服务器名（默认 `codex_http_tools`） |
| `-NoAutoStart` | 不写入登录自启动 |
| `-NoCodexConfig` | 不修改 `~/.codex/config.toml` |
| `-NoStart` | 安装后不启动服务 |

> 安装或修改配置后，**重启 Codex（桌面版或 CLI）** 即会自动加载本插件。
> 若在 `config.json` 中自定义了 `path`（例如 `/my-mcp`），重新运行 `install.ps1` 会把 Codex 配置里的 url 同步为 `http://127.0.0.1:<端口><path>`。

---

## 调用方式

### 1）Codex 自动加载（默认）

Codex 启动时读取 `~/.codex/config.toml`，看到 `[mcp_servers.codex_http_tools]` 的 `url` 后，通过 Streamable HTTP 自动连接本插件并加载全部工具，无需手动操作。

验证 Codex 是否识别到配置：

```powershell
codex mcp get codex_http_tools
# 应显示 enabled: true / transport: streamable_http / url: http://127.0.0.1:8765/mcp
```

在 Codex 对话中直接说「调用 get_system_info 看看本机信息」即可触发本插件的工具。

### 2）通过 `IP/mcp` 地址调用（局域网其他设备 / 任意 Streamable HTTP MCP 客户端）

默认安装只监听 `http://127.0.0.1:8765/mcp`（仅本机）。要让局域网其他设备或其他 MCP 客户端访问，先在服务端显式启用局域网 HTTPS：

```powershell
# 在运行服务的电脑上执行（建议管理员 PowerShell，以便自动添加受限防火墙规则）
pwsh -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -EnableLan
```

启用后的端点：

- 局域网 HTTPS MCP：`https://<本机IP>:8766/mcp`（端口可用 `-LanPort` 调整）
- 局域网 HTTPS 健康检查（免令牌）：`https://<本机IP>:8766/health`
- 本机回环 HTTP 仍为 `http://127.0.0.1:8765/mcp`；**HTTP 端口绝不对局域网开放**
- 证书文件：`certs\lan-server.pem`（公钥证书）、`certs\lan-server.cer`、`certs\lan-server.pfx`（含私钥，**不要外传或提交**）

**让客户端信任自签名证书**（任选其一）：

- Node.js 客户端：设置 `NODE_EXTRA_CA_CERTS=C:\path\to\plugin\certs\lan-server.pem` 后再启动客户端
- Windows 系统级：在可信设备上把 `certs\lan-server.cer` 导入「受信任的根证书颁发机构」
- curl：使用 `--cacert certs/lan-server.pem`；测试阶段可临时 `-k`，但不建议长期关闭校验
- 其他 MCP 客户端：信任证书后填写 URL，并添加请求头 `Authorization: Bearer <访问令牌>`

访问令牌：安装完成后终端会打印；也可运行 `.\service.ps1 status` 查看（或看 `config.json` 的 `token`）。

请求要求：

| 请求头 | 值 |
|---|---|
| `Content-Type` | `application/json` |
| `Accept` | `application/json, text/event-stream` |
| `Authorization` | `Bearer <访问令牌>`（**仅接受请求头；`?token=` 查询参数已被移除，会返回 401**） |

**curl 示例**（局域网 HTTPS，带证书校验）

```bash
curl -s https://<本机IP>:8766/mcp \
  --cacert certs/lan-server.pem \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -H "Authorization: Bearer <访问令牌>" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

**PowerShell 示例**（自签证书未导入系统时可用 `-SkipCertificateCheck` 测试，正式使用建议先信任 `.cer`）

```powershell
$u = 'https://<本机IP>:8766/mcp'
$h = @{ Authorization = 'Bearer <访问令牌>'; Accept = 'application/json, text/event-stream' }
$body = @{ jsonrpc = '2.0'; id = 1; method = 'tools/list' } | ConvertTo-Json
(Invoke-RestMethod -Method Post -Uri $u -Headers $h -ContentType 'application/json' -Body $body -SkipCertificateCheck).result.tools |
  Select-Object name, description
```

**其他 MCP 客户端（通用接入）**：任何支持 Streamable HTTP 的 MCP 客户端（Claude Desktop、Cursor、Windsurf、自研 MCP 客户端等）都可以接入：

- 本机调用：URL 填 `http://127.0.0.1:8765/mcp`
- 局域网调用：URL 填 `https://<本机IP>:8766/mcp`，并让客户端信任 `certs\lan-server.cer`（或 `lan-server.pem`）
- 请求头统一添加 `Authorization: Bearer <访问令牌>`
- 豆包只是可选的本地技能适配之一（见第 6 节），项目本身不依赖豆包

请求体上限 10 MB（超限返回 HTTP `413` 与 `{"error":"payload_too_large"}`）。

> ⚠️ **防火墙**：仅在显式 `-EnableLan` 且为管理员时，`install.ps1` 才会添加受限入站规则（名称形如 `Codex MCP HTTP Plugin HTTPS (TCP 8766)`）：**只针对 HTTPS 端口**，参数为 `-Profile Private -RemoteAddress LocalSubnet`。当前不是管理员时，请用**管理员 PowerShell** 执行：
>
> ```powershell
> New-NetFirewallRule -DisplayName "Codex MCP HTTP Plugin HTTPS (TCP 8766)" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8766 -Profile Private -RemoteAddress LocalSubnet
> ```
>
> 若装过旧版宽泛规则，可先清理：`Get-NetFirewallRule -DisplayName "Codex MCP HTTP Plugin*" | Remove-NetFirewallRule`（不启用 `-EnableLan` 时安装脚本也会尝试清理旧规则）。

### 3）自定义域名

服务端不校验 `Host` 请求头，只要客户端能把自定义域名解析到这台电脑，就能用自定义域名调用。启用局域网后 URL 为 `https://<你的域名>:8766/mcp`（本机仍可用 `http://127.0.0.1:8765/mcp`）；未启用 `-EnableLan` 时没有对局域网开放的 HTTP 端口。常用做法：

- **路由器本地 DNS**：在路由器的「静态 DNS / 主机名映射」里加一条 `mcp.lan → <本机IP>`（同一局域网所有设备生效）
- **单台设备 hosts**：在 `C:\Windows\System32\drivers\etc\hosts` 加 `<本机IP> mcp.lan`（需管理员）
- **自有域名的 A 记录**：把 `mcp.example.com` 的 A 记录指向 `<本机IP>`（不要开 CDN 代理；仅内网有效）

自签名证书的 SAN 默认包含 `localhost`、计算机名、`127.0.0.1` 与当前局域网 IPv4，**不包含自定义域名**；客户端需继续信任 `certs\lan-server.cer`（忽略主机名不匹配），或者在内网用反向代理（Caddy / Nginx + mkcert / 内部 CA）终止 TLS 并转发到 `http://127.0.0.1:8765/mcp`。改完域名后，把 Codex 配置的 `url`（或调用方的 URL）换成域名地址即可，令牌与请求头不变。

### 4）查询已暴露的工具清单（其他局域网设备）

**方式 A：`query-tools.mjs`（推荐，零依赖，Node.js 18+）** — 把该文件拷到任意设备后：

```powershell
# 如使用自签名证书，先让 Node 信任证书（或改用已导入系统信任的证书）
$env:NODE_EXTRA_CA_CERTS = 'C:\path\to\certs\lan-server.pem'
node query-tools.mjs --url https://<本机IP>:8766/mcp --token <访问令牌>
# 输出每个工具的名称、说明、全部参数（类型/必填/说明）
node query-tools.mjs --url https://<本机IP>:8766/mcp --token <访问令牌> --json    # 原始 tools/list JSON
node query-tools.mjs --url https://<本机IP>:8766/mcp --token <访问令牌> --call get_system_info
node query-tools.mjs --url https://<本机IP>:8766/mcp --token <访问令牌> --call run_powershell --args '{"command":"hostname"}'
```

**方式 B：PowerShell 直接发 JSON-RPC**（见上文 PowerShell 示例，方法名 `tools/list`；本机调试可把 URL 换成 `http://127.0.0.1:8765/mcp` 并去掉 `-SkipCertificateCheck`）。

**方式 C：健康检查** — 本机浏览器打开 `http://127.0.0.1:8765/health`，或局域网访问 `https://<本机IP>:8766/health`（需信任证书；免令牌），返回 `{"status":"ok","tools":17,...,"lan":{"enabled":true,...}}`。

> 本插件为无状态模式，`tools/list` 可以不经过 `initialize` 直接调用；标准 MCP 客户端仍会先 `initialize` → `notifications/initialized` 再 `tools/list`（两种都支持）。

### 5）命令行 CLI（`cli.mjs`）

`cli.mjs` 是插件自带的零依赖命令行客户端，默认读取同目录 `config.json`（也可用 `--url` / `--token` 远程操作）：

```powershell
.\runtime\node.exe .\cli.mjs health
.\runtime\node.exe .\cli.mjs tools
.\runtime\node.exe .\cli.mjs call get_system_info
.\runtime\node.exe .\cli.mjs call run_powershell --args '{"command":"hostname"}'
.\runtime\node.exe .\cli.mjs call codex_run_task --args '{"prompt":"列出当前目录文件并总结","cwd":"D:\\project\\demo"}'
```

Codex 任务/会话快捷命令：

```powershell
# 同步执行任务，等待完成并输出最终回复
.\runtime\node.exe .\cli.mjs codex run "检查项目结构并给出优化建议" --cwd D:\project\demo

# 创建后台会话任务，立即返回 task_id / session_id；加 --wait 可等待完成
.\runtime\node.exe .\cli.mjs codex start "后台审查代码并生成报告" --cwd D:\project\demo
.\runtime\node.exe .\cli.mjs codex start "后台任务" --cwd D:\project\demo --wait

# 管理后台任务
.\runtime\node.exe .\cli.mjs codex status <task_id> --tail 4000
.\runtime\node.exe .\cli.mjs codex tasks --limit 20
.\runtime\node.exe .\cli.mjs codex cancel <task_id>

# 查看历史会话并续接
.\runtime\node.exe .\cli.mjs codex sessions --limit 10 --query 关键词
.\runtime\node.exe .\cli.mjs codex history <session_id> --limit 20
.\runtime\node.exe .\cli.mjs codex resume <session_id> "继续刚才的任务"
.\runtime\node.exe .\cli.mjs codex resume <session_id> "继续后台任务" --background

# 检查 Codex CLI 安装、版本、模型配置摘要（脱敏）与任务统计
.\runtime\node.exe .\cli.mjs codex doctor
```

所有命令都支持 `--json` 输出原始 JSON；远程调用时加 `--url https://<本机IP>:8766/mcp --token <访问令牌>`（需先在服务端运行 `install.ps1 -EnableLan`；自签证书需设置 `NODE_EXTRA_CA_CERTS` 指向 `certs\lan-server.pem` 或信任 `.cer`）。

### 6）可选客户端适配：豆包本地技能模板（非项目前提）

本项目面向 Codex 及任意支持 Streamable HTTP 的 MCP 客户端，**不是豆包专属插件**；Claude、Cursor、Windsurf 等客户端直接按第 2 节配置 URL 与 `Authorization` 请求头即可，无需本节的技能模板。

豆包云端插件协议要求公网 HTTPS MCP 地址，本机 `127.0.0.1` / 局域网地址无法直接注册为云端插件；如果使用豆包，可在本机把插件以「豆包用户技能 + 本地 CLI」方式接入（`doubao/SKILL.md` 只是可选适配模板）：

1. 把仓库中的 `doubao/SKILL.md` 复制到豆包用户技能目录，并把其中的 `$dir` 改为本机插件安装目录（`%LOCALAPPDATA%\Doubao\User Data\Default\.doubao\agent_mode\workspace\.user_skills\codex-mcp-http\SKILL.md`）。
2. 确认本地服务在线：`.\runtime\node.exe .\cli.mjs health --json`。
3. 之后可在豆包对话中直接要求查看系统信息、执行 PowerShell、读写文件、让 Codex 执行任务/创建会话等，技能会通过 `cli.mjs` 调用同一套 17 个 MCP 工具。

该接入不改变服务端与令牌，也不依赖公网，所有请求仍走本机 `http://127.0.0.1:8765/mcp`。

### 7）自检脚本

```powershell
.\runtime\node.exe .\test-client.mjs                  # 插件目录内运行（读取同目录 config.json）
# 远程自检（自签证书需先设置 NODE_EXTRA_CA_CERTS，或已信任 .cer）
.\runtime\node.exe .\test-client.mjs --url https://<本机IP>:8766/mcp --token <访问令牌>
```

覆盖 46 项检查：`/health`、401 鉴权（无令牌 / 错误令牌）、`initialize` 握手、`notifications/initialized`（202）、`ping`、`tools/list`（17 个工具及新增工具定义）、`tools/call`（`get_system_info`、`run_powershell` 中文编码、`write_file` / `read_file` / `list_directory` 临时探针、`codex_cli_status`、`codex_session_list`、`codex_task_list`，以及新增工具的缺参/不存在校验）、未知方法/工具错误码、`isError`、`?token=` 查询参数被拒绝（返回 401，仅接受 `Authorization` 请求头）。临时探针目录会在测试结束时自动清理。

---

## 提供的工具（17 个）

| 工具 | 说明 | 主要参数 |
|---|---|---|
| `get_system_info` | 主机名、用户、系统版本、CPU、内存、磁盘、IPv4、时间 | — |
| `run_powershell` | 执行 PowerShell 命令（可选 pwsh / cmd），返回退出码/stdout/stderr；单路输出超过 4 MB 会截断并标注 | `command`、`cwd`、`timeout_sec`(默认60，最大600)、`shell` |
| `read_file` | 按行读取文本文件（≤ 30 MB，前 8 KB 含 NUL 视为二进制） | `path`、`offset`、`limit`(默认400，最大2000) |
| `write_file` | 写入/追加文本文件，自动建父目录 | `path`、`content`、`mode`(overwrite/append) |
| `list_directory` | 列出目录（目录/文件、大小、修改时间） | `path`、`max_entries` |
| `take_screenshot` | 截取整块虚拟屏幕保存 PNG，并返回图片内容（≤ 15 MB 时内联 base64） | `save_path`(可选) |
| `clipboard` | 读取/设置 Windows 剪贴板文本 | `action`(get/set)、`text` |
| `http_fetch` | 发起 HTTP(S) 请求并返回状态码/响应头/正文；响应体最多读取 10 MB | `url`、`method`、`headers`、`body`、`timeout_sec`、`max_chars`(默认50000，范围100-500000) |
| `open_url` | 在默认浏览器打开 http/https 网址 | `url` |
| `codex_run_task` | 同步调用 `codex exec --json` 执行任务，返回 `session_id`、最终回复、用量、退出码 | `prompt`(必填)、`cwd`、`model`、`sandbox`、`effort`、`timeout_sec`(默认180，最大600)、`session_id`、`skip_git_repo_check`、`full_auto` |
| `codex_start_task` | 创建后台 Codex 会话任务，独立进程运行，持久化元数据与 JSONL 日志，服务重启后仍可查询/取消 | 同 `codex_run_task`；`timeout_sec` 默认1800，最大86400 |
| `codex_task_status` | 查询后台任务状态、`session_id`、最终消息、用量与日志尾部 | `task_id`、`tail_chars`(默认4000) |
| `codex_task_list` | 列出后台任务与状态统计 | `limit`、`status` |
| `codex_task_cancel` | 终止后台任务进程树并标记为 cancelled | `task_id` |
| `codex_session_list` | 列出本机 Codex 会话（id、标题、时间、cwd、模型），支持关键词与 cwd 过滤 | `limit`、`query`、`cwd` |
| `codex_session_history` | 读取指定会话近期 user/assistant 消息记录（支持 UUID 或会话名） | `session_id`、`limit` |
| `codex_cli_status` | 检测 Codex CLI 可执行文件、版本、daemon 状态、脱敏模型配置摘要与任务统计 | — |

所有本机工具操作的都是**运行本服务的那台 Windows 电脑**，子进程均以隐藏窗口方式启动（`windowsHide`），不会闪黑框。

### Codex 任务与会话说明

- 任务通过 `codex exec --json` 调用本机 Codex CLI；新建任务会生成标准 Codex 会话（`~/.codex/sessions/...`），可被 `codex_session_list` 查看并用 `session_id` 续接（底层为 `codex exec resume <session_id>`）。
- Codex 可执行文件查找顺序：环境变量 `CODEX_EXE` / `CODEX_CLI_PATH` → `config.json` 的 `codexExe` → `PATH` 中的 `codex` → WindowsApps `OpenAI.Codex` 包 → 常见安装路径。找不到时可在 `config.json` 中设置 `"codexExe": "C:\\path\\to\\codex.exe"`。
- 后台任务元数据与 JSONL 日志保存在 `data/codex-tasks/`；`codex_start_task` 使用独立进程（Windows `.exe` 场景为 detached），插件服务重启后可通过 PID 与日志继续查询状态和取消。
- `full_auto: true` 会映射为 `--dangerously-bypass-approvals-and-sandbox`，请谨慎使用；`codex exec resume` 不支持 `sandbox` 参数，续接任务会沿用原会话设置。
- 若任务返回模型提供方错误（如 `404`、网络连接失败），说明 Codex 自身的 `~/.codex/config.toml` 模型/接口配置需要检查，与 MCP 服务无关。

---

## 自启动与静默运行

- 自启动脚本：`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\CodexMcpPlugin.vbs`
- 原理：登录 Windows 后由 `wscript.exe` 执行该 VBS，`WScript.Shell.Run(..., 0, False)` 以**窗口样式 0（隐藏）** 启动 `runtime\node.exe server.mjs`，全程不出现任何窗口或界面
- 服务进程无窗口（`MainWindowHandle = 0`），日志写入 `logs\server.log`
- 单实例保护：启动时检查 PID 与 `/health`（并校验返回的 `name` 与本实例一致），已在运行则直接退出；端口被占用时自动退出
- 服务管理（全部隐藏窗口运行）：

```powershell
.\service.ps1 status     # 状态、端点、令牌、自启动/Codex 配置情况
.\service.ps1 start      # 启动
.\service.ps1 stop       # 停止
.\service.ps1 restart    # 重启（修改 server.mjs / config.json 后使用）
```

- 也可手动运行：`.\runtime\node.exe .\server.mjs`

### config.json 字段

| 字段 | 默认值 | 说明 |
|---|---|---|
| `name` | `codex-http-tools` | 服务器名（`serverInfo.name`） |
| `host` | `127.0.0.1` | 本机 HTTP 监听地址。仅允许回环地址（`127.0.0.1` / `localhost` / `::1`）；旧配置中的 `0.0.0.0` 等非回环值会在启动/安装时被强制校正为 `127.0.0.1` 并写回告警。局域网访问请使用 `lan` / `-EnableLan` |
| `port` | `8765` | TCP 端口（1–65535，非法值会记录警告并回退 8765） |
| `path` | `/mcp` | MCP 端点路径（必须以 `/` 开头；根路径 `/` 会被规范化回 `/mcp`） |
| `requireToken` | `true` | 是否开启 Bearer 令牌鉴权（仅通过 `Authorization` 请求头） |
| `token` | 随机 48 位十六进制 | 访问令牌（修改后需重启服务并同步 Codex 配置里的 header，重跑 `install.ps1` 可自动同步） |
| `maxOutputChars` | `200000` | 单个工具返回文本的最大字符数（超出截断） |
| `lan.enabled` | `false` | 必须显式启用（安装脚本用 `-EnableLan`）才监听局域网 HTTPS；禁用时不开放任何非回环端口 |
| `lan.port` | `8766` | 局域网 HTTPS 端口（不得与 HTTP `port` 冲突） |
| `lan.pfxPath` | `certs/lan-server.pfx` | 相对插件目录的 PFX 证书路径（含私钥，已在 `.gitignore` 忽略） |
| `lan.pfxPassphrase` | 安装时随机生成 | PFX 密码；不要公开 |
| `codexExe` | 自动探测 | 可选：显式指定 Codex CLI 可执行文件路径；不填则按环境变量 → PATH → WindowsApps 自动查找 |

---

## 安全说明

- **默认仅监听回环**：HTTP 只绑定 `127.0.0.1:8765`；旧配置里的非回环 `host`（如 `0.0.0.0`）会被强制改回 `127.0.0.1`。局域网访问必须显式 `-EnableLan` 启用独立的 HTTPS 端口（默认 8766），HTTP 端口永远不会对局域网开放
- **令牌仅通过请求头**：除 `/health` 外所有请求都要带 `Authorization: Bearer <token>`；`?token=` 查询参数已移除并返回 401，避免令牌出现在 URL、浏览器历史或代理日志中
- **局域网加密与受限防火墙**：`-EnableLan` 会生成 RSA 2048/SHA256 自签名证书（`certs/lan-server.pfx/.cer/.pem`）；管理员安装时只对 HTTPS 端口添加 `Profile Private` + `RemoteAddress LocalSubnet` 的入站规则，不使用 `Profile Any`；不启用时会清理旧规则
- `run_powershell`、`write_file` 以及 `codex_run_task` / `codex_start_task` 等工具拥有当前用户权限，Codex 任务还能修改工作目录文件；**不要把令牌或证书私钥泄露给不可信设备**
- 如确实需要免密调用（例如仅本机调试），把 `config.json` 的 `"requireToken"` 改为 `false` 后 `.\service.ps1 restart`
- 每次 `install.ps1` / `uninstall.ps1` 修改 `config.toml` 前都会生成 `config.toml.bak-codex-mcp-*` 备份
- `config.json`、`logs/`、`data/`、`screenshots/`、`runtime/`、`certs/` 及 `*.pfx` / `*.pem` / `*.key` 已在 `.gitignore` 中忽略，不会进入 git 仓库（`data/codex-tasks/` 包含后台任务日志与最终回复，证书私钥可解密局域网流量，同样不要公开）
- `take_screenshot` 生成的 PNG 保存在 `screenshots\`；`logs\server.log` 超过 5 MB 自动轮转为 `server.log.1`

更完整的安全模型、工具风险与加固建议（防火墙限定子网、HTTPS 证书信任、令牌轮换、`/health` 信息暴露等）见 [SECURITY.md](./SECURITY.md)。

---

## 已知限制

- 仅支持 Windows 10 / 11（依赖 PowerShell、Windows Forms、剪贴板等系统组件）
- 默认只提供本机回环 HTTP；局域网访问需显式 `-EnableLan` 使用内置自签名 HTTPS，不内置 OAuth 或公网证书管理。公网/受信证书场景请在前置反向代理（Caddy / Nginx + 内部 CA 或 mkcert）终止 TLS
- 自签名证书 SAN 默认含 `localhost`、计算机名、`127.0.0.1` 与当前局域网 IPv4，不自动包含自定义域名；使用自定义域名 HTTPS 时需客户端信任证书并忽略主机名不匹配，或用反向代理/内部 CA 签发匹配证书
- 无状态模式：不提供 GET SSE 流，也不支持服务端主动推送；`capabilities` 仅声明 `tools`（`resources/list`、`prompts/list` 返回空列表作为兜底）
- `take_screenshot` 需要交互式桌面会话；在锁屏、远程断开或 Session 0 下可能失败或截到黑屏
- `get_system_info` 的磁盘列表依赖 `fs.statfsSync`（Node.js ≥ 18.15）；Node 18.0–18.14 下磁盘列表为空，其余功能正常
- `path` 端点路径不支持根路径 `/`（会被规范化回 `/mcp`）
- 没有内置请求限流；请保持默认仅回环监听，或只在可信局域网显式启用 `-EnableLan` 并把防火墙范围限制在 `Private` + `LocalSubnet`
- 旧版 `?token=` 查询参数鉴权已在 v1.2.0 移除（Breaking Change），客户端必须改用 `Authorization: Bearer` 请求头
- Codex 任务/会话工具依赖本机已安装且配置可用的 Codex CLI；模型提供方报错、网络失败、额度不足等会原样返回在任务结果/日志中
- 后台任务在 Windows `.exe` 场景使用 detached 进程，可跨 MCP 服务重启存活；若 Codex 是 `.cmd` 包装器安装，后台任务会退化为普通子进程，不保证跨服务重启存活
- `codex exec resume` 不支持 `sandbox` 参数，续接任务会沿用原会话的沙箱/审批设置；需要切换沙箱请新建会话
- 同步 `codex_run_task` 最长 600 秒且受 MCP 客户端工具超时限制；更长的任务请用 `codex_start_task` 创建后台任务后轮询

---

## 常见问题

**Q：修改了端口怎么办？**
重新运行 `.\install.ps1 -Port 9630`（会同步更新 `config.json`、Codex 配置 url、重启服务；自启动 VBS 不需要变，它只启动 `server.mjs`，端口从 `config.json` 读取）。

**Q：重启 Codex 后没看到工具？**
1. 确认服务在跑：`.\service.ps1 status`，或访问 `http://127.0.0.1:8765/health`
2. 确认 Codex 识别到配置：`codex mcp get codex_http_tools` 应为 `enabled: true`、`transport: streamable_http`
3. 完全退出并重新打开 Codex（桌面版与 CLI 读取同一份 `~/.codex/config.toml`）

**Q：局域网其他设备访问不了？**
先在本机访问 `http://127.0.0.1:8765/health` 确认服务正常；确认安装/重启时显式带了 `-EnableLan`，并访问 `https://<本机IP>:8766/health`（需信任 `certs\lan-server.cer`）。若仍不通，检查是否放行了防火墙规则（`Profile Private` + `RemoteAddress LocalSubnet`），并用管理员 PowerShell 按上文「2）」中的命令添加。

**Q：如何临时关闭登录自启动？**
运行 `.\uninstall.ps1 -KeepCodexConfig`（只删自启动 VBS 并停服务，保留 Codex 配置），或直接删除启动文件夹中的 `CodexMcpPlugin.vbs`。

**Q：如何卸载？**
```powershell
.\uninstall.ps1                 # 停服务 + 删自启动 + 移除 Codex 配置段，保留插件文件
.\uninstall.ps1 -RemoveFiles    # 再额外删除整个插件目录
```

**Q：把插件目录整个移动到别处还能用吗？**
需要在新位置重新运行一次 `.\install.ps1`（自启动 VBS 记录的是 `node.exe` 与 `server.mjs` 的绝对路径，重跑安装即可更新；`config.json` 里的令牌和端口会保留）。

**Q：需要 HTTPS（`https://域名/mcp`）怎么办？**
局域网 HTTPS 已内置：显式运行 `.\install.ps1 -EnableLan` 会生成自签名证书并在 `https://<IP>:8766/mcp` 提供服务（需让客户端信任 `certs\lan-server.cer`）。如需要受信任证书或自定义域名证书，可在本机前置反向代理（如 Caddy / Nginx + mkcert / 内部 CA）负责 TLS，再把 `/mcp` 转发到 `http://127.0.0.1:8765/mcp`。

**Q：从 v1.1.0 升级要注意什么？**
重新运行 `.\install.ps1`（需要局域网访问再加 `-EnableLan`）。v1.2.0 有三处 Breaking Change：HTTP 默认只监听 `127.0.0.1`（旧配置的 `0.0.0.0` 会自动迁移并告警）；局域网 HTTP 端口不再监听，改为显式启用的 HTTPS 端口 `8766`；`?token=` 查询参数鉴权被移除，只接受 `Authorization: Bearer` 请求头。如果客户端之前用 URL 查询参数传令牌，必须改成请求头。

**Q：`codex_cli_status` 报错找不到 Codex CLI？**
确认已安装 Codex Desktop / CLI；插件会按 `CODEX_EXE` → `CODEX_CLI_PATH` → `config.json` 的 `codexExe` → `PATH` → WindowsApps `OpenAI.Codex` 查找。仍找不到时在 `config.json` 写入 `"codexExe": "C:\\Program Files\\WindowsApps\\...\\app\\resources\\codex.exe"` 后重启服务。

**Q：Codex 任务返回 `timed_out` 或模型/网络错误？**
先用 `.\runtime\node.exe .\cli.mjs codex doctor` 检查 Codex CLI 与模型配置摘要，再在终端直接运行一次 `codex exec "只回复 OK"`。若直接运行也报 404 / `Connection failed`，说明是 `~/.codex/config.toml` 的模型提供方配置或网络问题，与 MCP 服务无关。

**Q：如何用 CLI 调用 MCP 工具？**
在插件目录运行 `.\runtime\node.exe .\cli.mjs tools` 查看全部工具，`.\runtime\node.exe .\cli.mjs call <tool> --args '{...}'` 调用；远程调用加 `--url` / `--token`。

**Q：如何增加自己的工具？**
在 `server.mjs` 的 `TOOL_DEFS` 数组加一条工具定义（含 `name`、`description`、`inputSchema`），在 `TOOL_HANDLERS` 对象加同名处理函数，然后 `.\service.ps1 restart`。

---

## 验证记录

已在 Windows 11 + Node.js v22.23.2 + `codex-cli 0.180.0-alpha.5.1` 上验证：

- `test-client.mjs` 自检 **46 / 46** 通过（插件目录内与 `--url/--token` 远程两种模式）
- 隔离测试环境（模拟 `codex` 可执行文件）完整验证：`codex_run_task` 同步成功、`codex_run_task + session_id` 续接、`codex_start_task` 后台任务、`codex_task_status`、`codex_start_task --wait`、`codex_task_cancel`、超时自动终止、`codex_cli_status` 与全部 CLI 子命令
- 真实 Codex 验证：`codex_start_task` 创建后台任务并捕获真实 `session_id`；重启 MCP 服务后 `codex_task_status` 仍能识别存活 PID；`codex_task_cancel` 成功终止进程树；`codex_session_list` / `codex_session_history` 读取本机 200+ 会话与消息记录正常
- `codex-cli` 可执行文件自动发现（WindowsApps `OpenAI.Codex`）、`--version` 与 daemon 状态检测正常
- 说明：验证时本机当前模型提供方出现 `Connection failed` 网络错误，真实 `codex_run_task` 按预期返回 `timed_out` 与原样错误；这属于 Codex 模型配置/网络问题，任务编排逻辑已在隔离环境验证
- 管理脚本在 PowerShell 7.6 与 Windows PowerShell 5.1 下解析 0 错误；`codex mcp get codex_http_tools` 显示 `enabled: true`、`transport: streamable_http`
- 模拟登录运行启动文件夹 VBS 后服务自动拉起，进程无窗口（`MainWindowHandle = 0`）
- v1.2.0 安全整改实测：默认监听 `127.0.0.1:8765`；显式 `-EnableLan` 仅新增 `0.0.0.0:8766` HTTPS 监听；旧 `host: 0.0.0.0` 自动迁移为 `127.0.0.1` 并写回；`?token=` 查询参数返回 401；自签证书下 HTTPS `/health`、`tools/list`、`tools/call` 及 46/46 自检通过
- 通过局域网 HTTPS IP 访问 `/health` 与 `/mcp`（`tools/list`、`tools/call`）正常（证书校验与测试阶段跳过校验均验证；本机执行环境非管理员时安装脚本正确输出受限防火墙管理员命令）
- 边界验证：11 MB 请求体返回 HTTP 413；`http_fetch` 12 MB 响应截断到 10 MB 并提示；`run_powershell` 4.5 MB 输出带截断标注；损坏的 `config.json` 自动备份后重建；非法端口回退 8765

更细的审查证据与实验记录见 [CODE_REVIEW.md](./CODE_REVIEW.md)。

---

## License

[MIT](./LICENSE)