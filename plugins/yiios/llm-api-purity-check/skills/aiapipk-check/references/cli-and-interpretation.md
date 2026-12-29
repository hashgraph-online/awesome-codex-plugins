# Mode 1 CLI Reference & JSON Interpretation Guide

Detailed flag reference, version/registry troubleshooting, and interpretation rules for `npx -y llm-api-purity-check` (Mode 1 · Local Zero-Upload CLI).

---

## CLI Options Summary

| Option | Description |
| :--- | :--- |
| `--base-url <url>` | Target API base URL (e.g. `https://api.example.com` or `https://api.example.com/v1`). |
| `--api-key <key>` | Temporary test API key. Prefer passing via `LLM_API_KEY` env var to avoid shell history exposure. |
| `--model <name>` | Claimed model name. Relay affixes (`us.anthropic.`, `-v1:0`, `:thinking`, `[官转]`) are normalized automatically. |
| `--protocol <type>` | `openai-chat` \| `openai-responses` \| `anthropic` (auto-inferred if omitted; specify `openai-responses` for `/v1/responses` or Codex relays). |
| `--checks <list>` | Comma-separated: `inject,stream,cache,logic,fingerprint,signature,multimodal` (default: `inject,stream,cache,logic,fingerprint`). |
| `--rounds <n>` | Number of 1–355 numerical fingerprint rounds (default: `3`, range `1–5`). |
| `--verify-signature` | Enable optional Anthropic Thinking cryptographic signature roundtrip check (`anthropic` protocol only). |
| `--multimodal` | Enable optional 4-color rotating 64x64 solid PNG vision pass-through check (all 3 protocols). |
| `--json` | Emit structured JSON report to stdout (mutually exclusive with `--markdown`). |
| `--markdown` | Emit secret-redacted forum-ready Markdown report card (**requires CLI `v1.4.0+`**; mutually exclusive with `--json`). |
| `--list-models` | Print the 38 bundled reference models in the offline fingerprint bank (zero network calls). |

---

## CLI Version & npm Registry Troubleshooting

1. **`--markdown` fails with `Fatal: Unknown option: --markdown`**:
   - Cause: The npm registry (or local `npx` cache) resolved `llm-api-purity-check@1.3.0`, whereas `--markdown` was added in **`v1.4.0`**.
   - **Recommended fallback A (fastest, works on `1.3.0` and `1.4.0+`)**: Re-run with `--json` and render the exact secret-redacted Markdown card yourself using the template at the bottom of this file.
   - **Recommended fallback B**: Run directly from GitHub (`v1.4.0+`, with `LLM_API_KEY` set in the child process environment):
     ```bash
     npx -y github:yiios/llm-api-purity-check \
       --base-url "$TARGET_BASE_URL" --model "$TARGET_MODEL" --checks inject,stream,cache --markdown
     ```
2. **Corporate or China npm mirror stalls / returns `E401` / `E404` / `ETIMEDOUT`**:
   - Retry against the public npm registry explicitly (with `LLM_API_KEY` in the child process environment):
     ```bash
     npx --registry=https://registry.npmjs.org/ -y llm-api-purity-check \
       --base-url "$TARGET_BASE_URL" --model "$TARGET_MODEL" --checks inject,stream --json
     ```
   - Or run directly via `npx -y github:yiios/llm-api-purity-check ...`.

---

## Local Client Protocol Mapping (Mode 1 Local-Only Reference)

> **Security Boundary**: Only inspect local protocol conventions when the user explicitly asks to test their own local client endpoint strictly via **Mode 1 local CLI**. NEVER read local env vars or config files to send keys to any remote server.

| Client / Ecosystem | Typical Local Env / Config | Recommended `--protocol` |
| :--- | :--- | :--- |
| **Claude Code / Anthropic** | `ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN` / `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL` | `anthropic` (auto-inferred for `claude`/`opus`/`sonnet`/`haiku`/`fable`) |
| **Codex CLI / OpenAI Responses** | `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL` | `openai-responses` |
| **Cursor / Generic OpenAI Chat** | `LLM_BASE_URL` / `OPENAI_BASE_URL`, `LLM_API_KEY` / `OPENAI_API_KEY`, `LLM_MODEL` | `openai-chat` (default) |

---

## Interpreting JSON Output Without False Positives

### 1. Preflight Errors (`status === "error"`) — Never Flag as Fraud

| `errorKind` | Meaning | Actionable Guidance |
| :--- | :--- | :--- |
| `auth_error` | HTTP 401/403 invalid, expired, or unauthorized key | Check key spelling, active status, and billing group permissions. |
| `model_not_found` | HTTP 404 or no available channel for model | Check model ID against provider's `/v1/models` or verify `--protocol`. |
| `quota_exhausted` | HTTP 402 / insufficient balance | Top up small test credit on the temporary key. |
| `rate_limited` | HTTP 429/529 upstream throttling or overload | Wait 15–60s and retry. |
| `waf_blocked` | Cloudflare / WAF challenge or redirect block | Confirm the API domain (not web dashboard domain) or retry from a clean IP. |
| `bad_request` | HTTP 400/422 invalid request parameter | Verify `--protocol` matches the endpoint (e.g. `openai-responses` vs `openai-chat`). |
| `server_error` | HTTP 5xx upstream gateway error | Upstream instability or maintenance; retry later. |
| `request_error` / `http_error` | Network timeout, DNS failure, TLS error, or refused connection | Check `--base-url` reachability, local proxy/VPN, or port. |

### 2. Core & Optional Audit Dimensions

- **Upstream Channel Hint (`upstreamChannel`)**:
  - Passive, zero-extra-call identification across **16 upstream channels** from 35+ whitelisted safe response headers (Cloudflare AI Gateway, OpenRouter, LiteLLM, New-API, One-API, AWS Bedrock, Google Vertex AI, Azure OpenAI, Anthropic Official, OpenAI Official, DeepSeek Official, Alibaba DashScope, Volcengine Ark, Groq, Together AI, SiliconFlow).
  - **Informational only**: `unknown` never deducts points.
- **Prompt Injection (`results.inject`)**:
  - `zero` (`pass`): Clean across bare, Coding Agent UA + tiny system, and +1 neutral business tool probes (compensates for Anthropic's native ~300-token tool preamble).
  - `micro_injection` (`warn`): Mild unexpected token overhead.
  - `conditional_injection` / `conditional_tool_injection` (`fail`): Clean on bare calls, silently injects tokens when Agent UA or tools are present.
  - `heavy_injection` / `tamper_detected` (`fail`): Heavy global injection or `/v1/responses` echoed `instructions` / `tools` tampering.
- **Streaming, Tamper & Output Billing (`results.stream`)**:
  - Report `ttftMs`, `tps`, `responseModel`, `fakeStreamSuspect`, and any `/v1/responses` `warnings`.
  - **Thinking-model exemption**: If `thinkingExempt === true` (reported `reasoningTokens` subtracted, or genuine `thinkingChars` / signature present with ratio `< 8.0x`), state clearly that reasoning consumption was exempted rather than flagged. Only report inflation if `billingInflationSuspect === true`.
- **Two-Round Real Prompt Caching (`results.cache`)**:
  - `cacheHitRate >= 0.6` (`pass`): Genuine caching active; note Round-1 vs Round-2 TTFT drop.
  - `0%` (`fail`): Missing or fake Prompt Caching — warns that Coding Agent sessions may cost **5x–10x more** than headline rates suggest.
- **Dynamic Anti-Downgrade Logic (`results.logic`)**:
  - Compare `parsed` against `expected`. If `hitTrap === true`, note the model fell into the classic skip-step trap typical of downgraded/weaker models.
- **38-Model 1–355 Numerical Fingerprinting (`results.fingerprint`)**:
  - `matched` (`pass`): Matches claimed model (if `siblingClusterMatched === true`, explain it matched a statistically overlapping same-family sibling cluster).
  - `not_in_bank` (`warn`): Model not in the 38-model bank or failed absolute fit gates (`topRawH`, `topRawOB`, `topJsSimilarity`) — conservatively rejected.
  - `low_confidence` (`warn`): Sample variance or relay/older baseline (`baselineProvenanceWarning`) — never issue a red-card accusation.
  - `mismatch` / `family_mismatch` (`fail`): High-confidence match to another model or vendor family; show top 3 `topCandidates`.
- **Anthropic Thinking Signature Roundtrip (`results.signature`, via `--verify-signature`)**:
  - `verified` (`pass`): Intact signature accepted (`200`) and 1-char mutated signature rejected (`400`/`422`).
  - `tampered_accepted` (`fail`): Mutated signature still returned `200` — strong evidence of forged or stripped Claude thinking signatures.
  - `intact_rejected` (`warn`): Intact signature rejected — possible cross-turn upstream route drift or block corruption.
  - `skipped` (`info`): Non-Anthropic protocol or no signature returned — **zero penalty**.
- **4-Color 64x64 Solid PNG Multimodal (`results.multimodal`, via `--multimodal`)**:
  - `pass`: `detectedColor === expectedColor` confirms genuine vision pass-through.
  - `fail`: Wrong color or dropped image attachment.
  - `warn` (`vision_unsupported`): Model explicitly reports no vision support.

---

## Secret-Redacted Markdown Fallback Card Template (For CLI `1.3.0` `--json`)

When the user wants a forum-ready card and `--markdown` is unavailable (CLI `1.3.0`), render `--json` into this exact secret-redacted card (strip any URL query params/credentials and never include API keys):

```markdown
### 🔍 LLM API 纯净度实测报告 — `<target-host>`

- **综合判定**：✅ 通过 / ⚠️ 存在提醒 / ❌ 检出异常 / ⛔ 前置异常
- **测试模型**：`<model>`（`<protocol>`） · **上游线索**：`<upstreamChannel.label>`
- **测试时间**：`<YYYY-MM-DD HH:mm UTC>` · **工具**：[`llm-api-purity-check`](https://github.com/yiios/llm-api-purity-check)（本机零传 Key）

| 检测维度 | 状态 | 脱敏实测指标 |
| :--- | :---: | :--- |
| 提示词注入 (A/B/C) | ✅ / ⚠️ / ❌ | `<tier>` · bare `<bare>` → agent `<agent>` (`<deltaAgent>`) → tool `<tool>` (`<deltaTool>`) tok |
| 流式与计费 | ✅ / ⚠️ / ❌ | TTFT `<ttftMs>ms` · `<tps> tok/s` · 响应模型 `<responseModel>` |
| Prompt Caching | ✅ / ⚠️ / ❌ | 命中率 `<pct>%` · R2 `<cached>/<input>` tok · TTFT `<r1>ms → <r2>ms` |

> 🔗 [<root-domain> 历史状态与价目档案](https://www.aiapipk.com/site/<root-domain>/) · [AIAPIPK 在线零安装复测](https://www.aiapipk.com/detect/) · [400+ 中转站实时目录](https://www.aiapipk.com/directory/)
```

*(Omit the `/site/<root-domain>/` link for localhost, IP addresses, or official provider hosts.)*
