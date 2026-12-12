# Security & Coordinated Vulnerability Disclosure Policy / 安全与协同漏洞披露政策

## Supported Versions / 支持版本

Security fixes are released promptly on the latest minor release line:

| Version | Supported |
| :--- | :---: |
| `2.x` (latest minor) | :white_check_mark: |
| `< 2.0` | :x: |

---

## Responsible Engineering Scope / 合法使用边界

`ap` (`xgbtxy/ap`) is built strictly for **general software engineering, debugging, automated QA verification, and authorized defensive security/configuration hygiene** on systems you own or have explicit permission to inspect.

Do **not** submit or use `ap` for exploit payloads, unauthorized access, credential harvesting, or bypassing access controls.

`ap` 仅面向**通用软件工程、排障调试、QA 自动化测试以及对自有或已获明确授权系统的防御性安全配置核查**。严禁用于未授权访问、攻击载荷生成、凭据窃取或绕过安全边界。

---

## Security & Privacy Hardening Guarantees / 安全与离线隐私保障

- **100% Local Offline Execution**: `ap scan`, `ap usage`, `ap stats`, and `ap audit --maintainer` execute completely offline with zero cloud telemetry or source-code upload.
- **Bounded Resource & Anti-ReDoS Shields**: Rulepack regexes enforce a `1 MiB` compiled DFA limit (linear-time Rust `regex` engine, zero catastrophic backtracking), file inputs enforce strict size bounds, and archive/report loaders reject symlink traversal and path escapes.
- **Release Integrity**: Every release publishes `SHA256SUMS`, verified by `action.yml`, Homebrew, Scoop, and Winget manifests. Continuous `cargo-audit` runs on every push/PR in CI against the RustSec Advisory Database.

---

## Coordinated Vulnerability Disclosure (CVD) / 漏洞报告与响应流程

If you discover a security vulnerability in `ap` (e.g., command-injection edge cases, path-traversal issues, parser panics, or unintended secret disclosure):

1. **Private Report**: **Do not** open a public GitHub Issue or Pull Request before a coordinated fix is released. Report privately via **[GitHub Security Advisories](https://github.com/xgbtxy/ap/security/advisories/new)** (preferred) or email `yan8925298@gmail.com`.
2. **Minimum Details**: Include `ap --version`, OS/architecture, minimal synthetic reproducer (using dummy data/paths only), and impact assessment.
3. **Response & Disclosure SLA**:
   - **Acknowledgement**: Within **48 hours** of private receipt.
   - **Triage & Remediation Plan**: Within **7 calendar days**, with a target patch release within **30 days** for High/Critical issues.
   - **Coordinated Public Disclosure**: Up to **90 days** (or immediately after patch release, whichever comes first), with credit to the reporter unless anonymity is requested.
