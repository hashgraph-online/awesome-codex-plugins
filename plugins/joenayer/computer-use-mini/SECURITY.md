# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :--- |
| `0.10.x` | Yes (active maintenance) |
| `0.9.x` | Security fixes only |
| `< 0.9.0` | No (EOL) |

## Reporting a Vulnerability

Please report security issues privately using GitHub's Private Vulnerability Reporting on `joenayer/computer-use-mini` rather than opening a public issue. Include reproduction steps, affected version (`mini-mcpd --version`), and impact.

## Security Model

`mini-mcpd` is designed to run on a loopback interface (`127.0.0.1`) behind an authenticated TLS reverse proxy or Cloudflare Tunnel:

- **Constant-Time Persisted Secret Path**: High-entropy capability URL path verified via `subtle::ConstantTimeEq` and never written to logs. When `MINI_MCP_SECRET_PATH` is not explicitly configured, `mini-mcpd` auto-generates and persists a high-entropy secret path with restrictive file permissions.
- **Zero `unsafe` Rust**: Enforced at compile time with `[lints.rust] unsafe_code = "forbid"` and verified in CI by `scripts/check_guardrails.sh`.
- **`/ui` & `/api/admin/*` Loopback Isolation**: Enforces TCP loopback peer addresses (`127.0.0.1` / `::1`), strict `Host` header validation, rejection of proxy/tunnel forwarding headers (`X-Forwarded-*`, `CF-Connecting-IP`, `Forwarded`), and strict `Content-Security-Policy` (CSP) + `X-Frame-Options: DENY` headers so the Control Center is never reachable over a public tunnel.
- **Exact-Match `/api/admin/test-link` SSRF Guard**: Restricts the Control Center's live MCP handshake tester to exact configured loopback/local endpoint paths, preventing arbitrary URL probing or SSRF through the admin API.
- **Quick Tunnel Isolation**: Launches ephemeral `cloudflared` Quick Tunnels with `--config ""` (and `CREATE_NO_WINDOW` on Windows) so they cannot inherit existing `~/.cloudflared/config.yml` ingress rules or expose unintended local services.
- **Per-Agent `agent_id` Enforcement**: Every provisioned agent receives an isolated high-entropy capability URL and `agent_id` binding its per-tool permission matrix (`off`, `read_only`, `scoped`, `full`), path allow/deny scopes, browser window/tab-group isolation, and audit log attribution.
- **Child Process Environment Scrubbing**: Strips sensitive daemon/MCP secrets from child process environments spawned via `shell_exec` and `pty_start`.
- **Protected Path Guard**: Lexically normalizes paths and iteratively resolves symlinks (including dangling symlinks, up to 40 hops) before destructive writes, moves, edits, or deletes.
- **Protected Infrastructure Guard**: Blocks destructive `rm`, `find -delete`, disk/firewall ops, `docker stop/rm/down`, `systemctl stop/disable/mask`, and wrapper/interpreter/pipe evasions unless `confirm_destructive=true` is explicitly supplied.
- **SSRF Defense**: `fs_read(url)` and `browser_inspect(fast_fetch)` restrict schemes to `http`/`https`, resolve DNS, and reject loopback, private, link-local, CGNAT, and multicast IPs on both the initial request and every redirect hop.
- **Audited Privileged Ops**: `sudo`, `confirm_destructive=true`, PTY input, and desktop `kill_app`/`run_script` actions are logged to a rotating JSONL audit log (`logs/audit.jsonl`).

## Binary Updates & Rollback

Self-updates verify SHA-256 checksums before replacing the binary and preserve a `.bak` backup of the previous executable. To pin/downgrade to a specific release (`mini-mcpd --update --version <tag>`) or perform a manual `.bak` restore on Linux or Windows, see **[Updating & Rollback in README.md](README.md#updating--rollback)**.
