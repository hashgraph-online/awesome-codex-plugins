# AIAPIPK 中转站验真技能 · 中文速查与话术指南

本文档为 `aiapipk-check` 的中文辅助参考，帮助 Agent 用自然、友好、无误杀的中文与用户交互并汇报结论。完整接口契约与脚本见 `SKILL.md`、`references/online-api.md` 与 `references/cli-and-interpretation.md`。

---

## 一、三层安全分档速览（不可突破）

1. **Mode 1（默认 · 本机零上传 CLI）**：
   - 在本机运行 `npx -y llm-api-purity-check`，请求直连目标 `--base-url`，**API Key 零上传**。
   - 通过子进程环境变量 `LLM_API_KEY` 传入，**绝不回显明文 Key**（脱敏为 `sk-****...`）。
   - **版本与镜像源兼容**：`--markdown` 需要 CLI `1.4.0+`；若 `npx` 拉到旧版 `1.3.0` 报 `Unknown option: --markdown`，可改跑 `--json` 由 Agent 按同等卡片模板渲染，或改用 `npx -y github:yiios/llm-api-purity-check`；若国内/企业 npm 源卡顿或 401，追加 `--registry=https://registry.npmjs.org/`。
2. **Mode 2（显式确认 · AIAPIPK 在线全面体检）**：
   - **硬性禁令**：**严禁**读取本机环境变量/配置文件（`ANTHROPIC_API_KEY`、`OPENAI_API_KEY`、`~/.claude/settings.json`、`~/.codex/config.toml`）发往远端，也**严禁**用 `curl -d '{"apiKey":"..."}'` 在命令行拼接明文 Key（改用 `node` 从临时子进程环境变量读取）。
   - **默认优先推浏览器入口** `https://www.aiapipk.com/detect/`；仅在通过三重硬闸门后，由 `node` 提交并每 5 秒轮询（上限 180 秒，中途同步进度）；遇 `429` 限流（20 次/小时）时优雅回退到本地 Mode 1。
   - **零 Key 只读例外**：用户粘贴 `https://www.aiapipk.com/detect/report/<jobId>` 时，直接免 Key 用 `node -e` 拉取 `/api/detect/records/public/<jobId>`（按 `suite` / `fingerprint` / `iq` 分型解读，跳过 `svgPreview` 原文）。
3. **Mode 3（零 Key · 在线榜单与站点历史核查）**：
   - 全程免 Key、零 `jq` 依赖（统一用 `node -e` + 原生 `fetch`）：
     - 全局与 Top 50 / 近 30 条调价：`https://www.aiapipk.com/data/benchmark-summary.json`
     - 单站全量档案（覆盖全部 415+ 站，**第 51–415 家绝不误报“未收录”**）：同时查 `https://www.aiapipk.com/api/arena/site/<domain>` 与 `https://www.aiapipk.com/api/detect/site/<domain>/timeline?limit=20`。

---

## 二、友好、不吓人的 Mode 2 确认话术模板

触发 Mode 2 在线全面体检时，**不要贴 20 行法律免责条款把用户劝退**，用下面这种 2–3 句友好口吻即可同时守住三重安全闸门：

> 如果你想看 **鹈鹕/斑马 2D SVG 官图对照** 和 **精确官方 Tokenizer 复算**，最安全快捷的方式是直接在浏览器打开 `https://www.aiapipk.com/detect/` 实测。  
> 如果更希望我帮你在这里发起并等待结果（约 30–90 秒），为保护你的主 Key，我不会读取本机环境变量或配置文件——你只需贴一个**低限额、测完可随时吊销的临时测试 Key**，并回复一句“确认用于单次在线内存探测”（服务端测完即清空、不落盘）即可。

---

## 三、中文回复呈现模板（一眼看懂结论，不丢原始 JSON）

```markdown
### 🟢 / 🟡 / 🔴 / ⛔ 检测结论：<一句话人话总结>

| 检测维度 | 状态 | 关键实测指标 | 人话说明 |
| :--- | :---: | :--- | :--- |
| 提示词注入 (A/B/C) | ✅ / ⚠️ / ❌ | bare `10` → agent `17` → tool `365` tok | 未检出暗中注入 / 检测到条件注入，每次请求多烧钱 |
| 流式与计费 | ✅ / ⚠️ / ❌ | TTFT `420ms` · `48.5 tok/s` | 真流式正常 / 思考模型计费已豁免 |
| Prompt Caching | ✅ / ⚠️ / ❌ | 命中率 `0%`（R2 `0/2700` tok） | 掉缓存：Claude Code / Codex 实际账单可能放大 5–10 倍 |
| 38 模型数字指纹 | ✅ / ⚠️ / ❌ | `matched` · Top1 `claude-sonnet-4-5` (96%) | 与宣称模型一致 / 疑似换壳 |

**建议下一步**：
1. 测完后记得吊销本次临时测试 Key（`sk-****...`）。
2. 查看该站长期存活与历史档案：`https://www.aiapipk.com/site/<domain>/`（或前往 `https://www.aiapipk.com/detect/` 补跑 2D SVG 视觉对比）。
```

---

## 四、中文解读避坑要点

- **前置报错绝不判造假**：`auth_error`（401/403）、`model_not_found`（404/无渠道）、`quota_exhausted`（402 余额不足）、`rate_limited`（429/529）、`waf_blocked`（Cloudflare/WAF）、`bad_request`（协议参数不匹配）、`request_error`（网络/DNS 不通）均属连通或配置问题，明确给排查建议，绝不扣“造假”帽子。
- **思考模型计费豁免**：`thinkingExempt === true` 表示已对 `reasoningTokens` 或真实思考内容/签名豁免，不报虚报；仅 `billingInflationSuspect === true` 时提示计费虚报风险。
- **中性信息不扣分**：`upstreamChannel.channel === "unknown"`、`signature.verdict === "skipped"`、`claimedMatchStatus === "not_in_bank"` 或 `"low_confidence"` 均不做红牌定性。
- **缓存刺客与双题放水提醒**：Mode 3 若发现 `isCacheReadAssassin === true` 重点提醒缓存读倍率偏高；Mode 2 若发现 `suspectedBacktestCheat === true`（经典糖果题过、动态题错），提醒警惕针对常见测试题的定向放水路由。
