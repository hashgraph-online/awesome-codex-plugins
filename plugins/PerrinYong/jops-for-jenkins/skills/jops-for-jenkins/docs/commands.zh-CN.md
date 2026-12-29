# 命令选项索引

[English](commands.md) | 简体中文

由 `tools/command_reference.py` 生成。选项在位置参数前。✓ 表示支持下列全部连接选项。组合约束见[操作手册](operations.zh-CN.md)，默认值见子命令 `--help`。

`--auth-secret-file string` `--ca-file string` `--no-proxy` `--profile string` `--retries int` `--timeout duration` `--token-file string` `--url string` `--user string`

| 命令 | 连接 | 其他选项 |
|---|---|---|
| `api` | ✓ | `--apply` `--content-type string` `--data string` `--file string` `--header value` `--max-bytes int` `--method string` `--show-headers` |
| `artifact fetch` | ✓ | `--dir string` `--expected-sha string` `--match string` `--max-bytes int` `--out string` `--sha256` `--wait duration` |
| `auth check` | ✓ | `--out string` `--wait duration` |
| `connection inspect` | — | `--no-proxy` `--profile string` `--url string` |
| `connection test` | ✓ | `--out string` `--wait duration` |
| `discover` | ✓ | — |
| `doctor` | ✓ | `--expect-version string` `--offline` |
| `help` | — | — |
| `jcasc check` | ✓ | `--file string` `--out string` `--wait duration` |
| `jcasc schema` | ✓ | `--out string` `--wait duration` |
| `job apply` | ✓ | `--apply` `--file string` `--out string` `--snapshot string` `--wait duration` |
| `job diff` | — | — |
| `job export` | ✓ | `--out string` `--sensitive-output` `--wait duration` |
| `job inspect` | ✓ | `--out string` `--show-default value` `--wait duration` |
| `job plan` | ✓ | `--create` `--file string` `--out string` `--wait duration` |
| `job render` | — | `--file string` `--out string` |
| `job render-scm` | — | `--branch string` `--checkout-timeout int` `--credentials-id string` `--description string` `--out string` `--parent-credentials` `--recursive-submodules` `--scm-url string` `--script-path string` |
| `job review` | — | — |
| `job search` | ✓ | `--depth int` `--folder string` `--limit int` `--out string` `--wait duration` |
| `job verify` | ✓ | `--expected-sha string` `--out string` `--wait duration` |
| `node create` | — | `--apply` `--auth-secret-file string` `--file string` `--no-proxy` `--profile string` `--remote-fs string` `--token-file string` `--url string` `--user string` |
| `node doctor` | ✓ | `--all` `--out string` `--wait duration` |
| `node export` | — | `--auth-secret-file string` `--no-proxy` `--out string` `--profile string` `--sensitive-output` `--token-file string` `--url string` `--user string` |
| `node inspect` | ✓ | `--all` `--out string` `--wait duration` |
| `node list` | ✓ | `--out string` `--wait duration` |
| `node render` | — | `--out string` `--remote-fs string` |
| `node tools` | — | `--jar string` `--jar-sha256 string` `--java string` `--java-sha256 string` `--out string` `--profile string` `--transport string` `--url string` |
| `node verify` | — | `--auth-secret-file string` `--file string` `--no-proxy` `--profile string` `--remote-fs string` `--token-file string` `--url string` `--user string` |
| `plugin install` | ✓ | `--apply` `--out string` `--wait duration` |
| `plugin inventory` | ✓ | `--out string` `--wait duration` |
| `profile add` | — | `--ca-file string` `--no-proxy` `--token-file string` `--url string` `--user string` |
| `profile list` | — | — |
| `queue list` | ✓ | `--out string` `--wait duration` |
| `run diagnose` | ✓ | `--max-bytes int` `--out string` `--wait duration` |
| `run find` | ✓ | `--cursor string` `--limit int` `--out string` `--param value` `--param-list value` `--result string` `--since string` `--wait duration` |
| `run inspect` | ✓ | `--out string` `--wait duration` |
| `run log` | ✓ | `--max-bytes int` `--out string` `--start int` `--wait duration` |
| `run params` | ✓ | `--limit int` `--out string` `--source string` `--wait duration` |
| `run preflight` | ✓ | `--limit int` `--node value` `--out string` `--param value` `--param-list value` `--show-default value` `--wait duration` |
| `run report` | ✓ | `--dir string` `--expected-sha string` `--full` `--match string` `--max-bytes int` `--out string` `--sha256` `--wait duration` |
| `run trigger` | ✓ | `--apply` `--checkpoint string` `--follow` `--interval duration` `--out string` `--param value` `--param-list value` `--progress string` `--wait duration` |
| `run watch` | ✓ | `--changes-only` `--checkpoint string` `--file string` `--interval duration` `--progress string` `--resume string` `--wait duration` |
| `version` | — | — |
