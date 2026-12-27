# AIAPIPK Online API Reference (Modes 2 & 3)

Exact endpoint specifications verified live against `https://www.aiapipk.com` and `api-monitor-server`. All runnable snippets below use **zero-dependency `node -e` (native `fetch`, Node >= 18)** — **do NOT require `jq`** and **NEVER put plaintext API keys in `curl -d` CLI arguments**.

---

## Security Reminder (Mode 2 vs. Mode 3)

- **Mode 3 endpoints** (`/data/benchmark-summary.json`, `/api/arena/site/:domain`, `/api/detect/site/:domain/timeline`) and **public report lookup** (`/api/detect/records/public/:jobId`) are **zero-key, read-only `GET`** endpoints.
- **Mode 2 suite submission** (`POST /api/detect/suite`) accepts a temporary `apiKey` in the JSON body. **NEVER** read local env vars (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `LLM_API_KEY`) or local config files (`~/.claude/settings.json`, `~/.codex/config.toml`) for this endpoint. Only invoke it after all three hard gates in `SKILL.md` are explicitly satisfied.
- **No `curl -d` key exposure**: Putting `{"apiKey":"sk-..."}` directly inside `curl -d` leaks the key into `ps` process arguments and shell history. Always construct the request body inside Node via a temporary subprocess environment variable (`TEMP_DETECT_KEY`) or `stdin`.
- **Server-side ephemeral key handling**: `startSuiteDetect` keeps the key solely in local execution memory during the run, clears it in `finally`, scrubs error excerpts, strips secret keys from persisted evidence (`<= 16 KB`), and never persists API keys to DB or public reports.

---

## 1. Mode 2: Start Online Full Suite & Poll Progress

### Start Request

```http
POST https://www.aiapipk.com/api/detect/suite
Content-Type: application/json
X-Detect-Client: <optional-client-id-8-to-128-chars>
```

JSON body (validate client-side BEFORE posting — even HTTP `400` responses count against the hourly IP rate limit):

| Field | Type | Required | Allowed Values / Constraints | Default |
| :--- | :--- | :---: | :--- | :--- |
| `baseUrl` | string | Yes | Public `http://` or `https://` API base URL. Private IPs, localhost, SSRF targets, and embedded credentials are rejected (`400`, e.g. `{"message":"禁止探测内网或保留 IP 段"}`). | — |
| `apiKey` | string | Yes | 6–512 chars. Must be a **user-pasted, low-limit, revocable temporary key** after passing all 3 hard gates. | — |
| `modelName` | string | Yes | 1–120 chars (e.g. `claude-sonnet-4-5`, `gpt-5`, `deepseek-chat`). | — |
| `protocol` | string | No | `"auto"` \| `"openai_chat"` \| `"openai_responses"` \| `"anthropic_messages"` | `"auto"` |
| `tier` | string | No | `"quick"` \| `"standard"` (any non-`"standard"` value resolves to `"quick"`) | `"quick"` |
| `effort` | string | No | `"low"` \| `"medium"` \| `"high"` (suite locks effective effort to `"high"` for cross-site fairness) | `"high"` |
| `publishDrawing` | boolean | No | `true` to include Pelican 2D SVG preview in public report; `false` to keep SVG private | `true` |

### Rate Limits & Concurrency Guards (Live-Verified)

- **Per-IP rate limit** (`detectStartLimiter`): **20 requests / hour** -> HTTP `429` (`{ "status": "error", "statusCode": 429, "message": "..." }`), returning standard lowercase headers `ratelimit-limit: 20`, `ratelimit-remaining`, `ratelimit-reset`.
  - **Graceful `429` fallback**: If `429` is returned, inform the user the hourly online quota is reached and immediately offer **Mode 1 local CLI** (`npx -y llm-api-purity-check`) which has zero server rate limits.
- **Per-client concurrency lock**: At most **1 active suite** per `X-Detect-Client` (`>= 8` chars) or client IP -> HTTP `400`.
- **Global concurrency cap**: At most **12 active jobs** server-wide -> HTTP `400` (retry after ~15s).
- **Validation / SSRF / DNS errors**: HTTP `400` with `{ "message": "..." }`.

### Start Response (`202 Accepted`)

Returns `{ jobId, accessToken, snapshot }` where `jobId` starts with `suite_` and `accessToken` is a 32-char hex token. **Keep `accessToken` inside the same Node process and never print it to stdout.**

### Poll Request

```http
GET https://www.aiapipk.com/api/detect/jobs/:jobId
X-Detect-Token: <accessToken-from-startSuite>
```

- Missing `X-Detect-Token`: HTTP `401` (`{"message":"缺少任务凭证"}`).
- Unknown/mismatched token or expired job: HTTP `404` (`{"message":"检测任务不存在或已过期清理（内存保留 30 分钟）"}`, jobs remain in memory for **30 minutes**, max 200 stored jobs).
- **Recommended polling**: Every **5 seconds**, timeout **180 seconds** (36 polls). Typical suites finish in **30–90s**; objective checks (`fingerprint` + `candy` + `dynamic`) finish early (`suite.objectiveReady === true`) while the Pelican 2D SVG finishes asynchronously.

### Safe Zero-Dependency Submit + Poll Script (Node >= 18)

ONLY run after passing all 3 hard gates. Pass the user-pasted temporary key via subprocess env `TEMP_DETECT_KEY` (never inline in CLI args):

```bash
TEMP_DETECT_KEY="$USER_PASTED_TEMP_KEY" \
TARGET_BASE_URL="$BASE_URL" \
TARGET_MODEL="$MODEL" \
TARGET_PROTOCOL="${PROTOCOL:-auto}" \
node -e '
(async () => {
  const apiKey = (process.env.TEMP_DETECT_KEY || "").trim();
  const baseUrl = (process.env.TARGET_BASE_URL || "").trim();
  const modelName = (process.env.TARGET_MODEL || "").trim();
  const protocol = (process.env.TARGET_PROTOCOL || "auto").trim();
  if (!/^https?:\/\/[^/\s]+/i.test(baseUrl) || /(localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])/i.test(baseUrl)) {
    console.error("Invalid public baseUrl; use Mode 1 local CLI for localhost/private endpoints.");
    process.exit(2);
  }
  if (apiKey.length < 6 || !modelName) { console.error("Missing temporary key or modelName."); process.exit(2); }

  const startRes = await fetch("https://www.aiapipk.com/api/detect/suite", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Detect-Client": "aiapipk-skill-agent" },
    body: JSON.stringify({ baseUrl, apiKey, modelName, protocol, tier: "quick", publishDrawing: true }),
  });
  const startData = await startRes.json().catch(() => ({}));
  if (startRes.status === 429) {
    console.error("RATE_LIMITED_429:", startData.message || "20/hour IP limit reached — fall back to Mode 1 local CLI.");
    process.exit(4);
  }
  if (!startRes.ok) {
    console.error(`HTTP ${startRes.status}:`, startData.message || JSON.stringify(startData));
    process.exit(1);
  }

  const { jobId, accessToken } = startData;
  console.error(`Started ${jobId} (polling every 5s, max 180s)...`);
  const deadline = Date.now() + 180_000;
  let lastSnap = startData.snapshot || null;

  while (Date.now() < deadline) {
    await new Promise((r) => setTimeout(r, 5000));
    const pollRes = await fetch(`https://www.aiapipk.com/api/detect/jobs/${encodeURIComponent(jobId)}`, {
      headers: { "X-Detect-Token": accessToken },
    });
    if (!pollRes.ok) { console.error(`Poll HTTP ${pollRes.status}:`, await pollRes.text()); process.exit(1); }
    lastSnap = await pollRes.json();
    const elapsed = Math.round((Date.now() - (deadline - 180_000)) / 1000);
    console.error(`[${elapsed}s] status=${lastSnap.status} progress=${lastSnap.progressPercent ?? 0}% objectiveReady=${Boolean(lastSnap.suite?.objectiveReady)} step=${lastSnap.currentStep || "-"}`);
    if (lastSnap.status === "completed" || lastSnap.status === "failed") break;
  }

  const s = lastSnap?.suite || {};
  console.log(JSON.stringify({
    jobId,
    reportUrl: `https://www.aiapipk.com/detect/report/${jobId}`,
    status: lastSnap?.status,
    errorMessage: lastSnap?.errorMessage || null,
    resolvedProtocol: lastSnap?.resolvedProtocol,
    objectiveReady: Boolean(s.objectiveReady),
    verdict: s.verdict,
    verdictLabel: s.verdictLabel,
    verdictSummary: s.verdictSummary,
    preflightErrorKind: s.preflightErrorKind ?? null,
    preflightTroubleshooting: s.preflightTroubleshooting ?? null,
    suspectedBacktestCheat: Boolean(s.suspectedBacktestCheat),
    redFlags: s.redFlags || [],
    warnings: s.warnings || [],
    channelSignature: s.channelSignature || null,
    signatureRoundtrip: s.signatureRoundtrip || null,
    speedPercentiles: s.speedPercentiles || null,
    metrics: s.metrics || null,
  }, null, 2));
})().catch((e) => { console.error(e.message); process.exit(1); });
'
```

### Key Snapshot Fields (`DetectJobSnapshot`)

- Top-level: `jobId`, `mode`, `status` (`"queued" | "running" | "completed" | "failed"`), `endpointHost`, `modelName`, `requestedProtocol`, `resolvedProtocol`, `protocolFallbackNote`, `progressPercent` (0–100), `currentStep`, `createdAt`, `startedAt`, `finishedAt`, `errorMessage`, `keyBilling`.
- `suite` (`SuiteJobResult`):
  - `verdict`: `"pass" | "suspect" | "fail" | "incomplete"`, `verdictLabel`, `verdictSummary`, `verdictPath[]`
  - `objectiveReady`: `true` once `fingerprint` + `candy` + `dynamic` finish (Pelican 2D SVG may still be generating)
  - `suspectedBacktestCheat`: `true` if classic Candy passed (`ok`) while randomized Dynamic failed (`wrong`)
  - `checksCompleted`, `checksTotal` (`4`), `preflightErrorKind`, `preflightTroubleshooting`
  - `redFlags[]`, `warnings[]`, `notices[]`
  - `channelSignature`: `{ channel, label, confidence, signals[] }`
  - `signatureRoundtrip`: `{ status: "verified" | "tampered_accepted" | "intact_rejected" | "skipped" | "error", reason, checkedAt }`
  - `speedPercentiles`: `{ modelName, windowDays, sampleCount, ttftBeatPct, tpsBeatPct, medianTtftMs, medianTps } | null`
  - `modules`: `fingerprint`, `candy`, `dynamic`, `drawing` (`outcome`, `svgBytes`, `elementCount`, `totalMs`, `billingFraud`)
  - `metrics`: `{ avgTtftMs, avgTps, maxOutputTokenRatio, injectionTier, injectionSummary, totalDurationMs }`

---

## 2. Mode 2 (Zero-Key Read-Only): Fetch Public Report by `jobId`

### Request

```http
GET https://www.aiapipk.com/api/detect/records/public/:jobId
```

- `jobId` must match `/^(suite|iq|fp)_[a-zA-Z0-9_-]{6,64}$/` (invalid -> `400`; missing -> `404`).
- Optional `?download=1` returns an attachment JSON evidence bundle (`{ exportedAt, schemaVersion, kind, record, evidence, speedPercentiles }`).
- **No API key required.** Always strip `record.svgPreview` before printing to avoid dumping huge SVG markup into context.

### Live-Verified Response Schemas by `kind`

1. **`kind: "suite"`** (`suite_*`) — top-level `{ kind, speedPercentiles, record }`:
   - `record`: `jobId`, `endpointHost`, `directoryDomain`, `directoryName`, `modelName`, `protocol`, `effort`, `tier`, `verdict`, `verdictLabel`, `verdictSummary`, `fpScore`, `fpVerdict`, `attributionModel`, `attributionProb`, `matchStatus`, `siblingClusterMatched`, `bankModelCount`, `checksCompleted`, `checksTotal`, `preflightErrorKind`, `verdictPath[]`, `channelSignature`, `signatureRoundtrip`, `injectionTier`, `injectionSummary`, `candyOutcome`, `candyExtracted`, `candyExpected`, `dynamicOutcome`, `dynamicExtracted`, `dynamicExpected`, `suspectedBacktestCheat`, `drawingOutcome`, `publishDrawing`, `hasSvgPreview`, `svgBytes`, `elementCount`, `drawingMs`, `avgTtftMs`, `avgTps`, `maxOutputRatio`, `redFlags[]`, `warnings[]`, `evidence`, `durationMs`, `createdAt`.
2. **`kind: "fingerprint"`** (`fp_*`) — top-level `{ kind, speedPercentiles, record }`:
   - `record`: `jobId`, `endpointHost`, `directoryDomain`, `directoryName`, `modelName`, `protocol`, `tier`, `score`, `verdict`, `verdictLabel`, `attributionModel`, `attributionProb`, `matchStatus`, `siblingClusterMatched`, `checksCompleted`, `checksTotal`, `preflightErrorKind`, `verdictPath`, `channelSignature`, `signatureRoundtrip`, `injectionTier`, `injectionSummary`, `redFlags[]`, `warnings[]`, `warningsCount`, `noticesCount`, `avgTtftMs`, `avgTps`, `maxOutputRatio`, `durationMs`, `createdAt` (note: no `verdictSummary`).
3. **`kind: "iq"`** (`iq_*`) — top-level `{ kind, record }` (**no top-level `speedPercentiles`**):
   - `record`: `jobId`, `endpointHost`, `directoryDomain`, `directoryName`, `modelName`, `effort`, `kind` (`"drawing" | "reasoning"`), `questionId` (e.g. `"dynamic_anti_cheat"`), `plannedRuns`, `okCount`, `wrongCount`, `errorCount`, `runDots[]` (e.g. `["error","wrong","ok","ok","ok"]`), `verdict` (e.g. `"normal" | "warning" | "degraded"`), `officialCompareLabel` (e.g. `"略低于官方"`), `officialCompareTone`, `officialRatioPct`, `publishDrawing`, `svgBytes`, `elementCount`, `normalVotes`, `degradedVotes`, `durationMs`, `createdAt` (note: no `verdictLabel`, `injectionTier`, `matchStatus`, `redFlags`, or `warnings`).

---

## 3. Mode 3 (Zero-Key): Global Benchmark Summary

### Request

```http
GET https://www.aiapipk.com/data/benchmark-summary.json
```

Static JSON (~88 KB, `Cache-Control: public, max-age=300`). **No API key required.** Filter with `node -e` instead of raw `curl` or `jq`.

### Verified Top-Level Schema

- `schemaVersion` (`"1.0"`), `updatedAt` (ISO timestamp), `license`
- `source`: `{ name, nameEn, url, directoryUrl, detectUrl, changesUrl, feedUrl, methodologyUrl }`
- `stats`: `totalProviders` (`415+`), `onlineProviders`, `degradedProviders`, `offlineProviders`, `withAutoPricing`, `withKnownRate`, `activeProbeTargets`, `activeProbeSites`, `fingerprintBankModels` (`38`), `pricingChanges7d`: `{ trackedSites, trackedGroups, hikes7d, drops7d, additions7d, removals7d }`
- `topSites` (**Top 50** ranked providers only — use `/api/arena/site/:domain` below for sites #51–415+):
  - `rank`, `domain`, `name`, `siteUrl` (`https://www.aiapipk.com/site/<domain>/`), `badgeUrl`
  - `status` (`"online" | "degraded" | "offline"`), `latencyMs`, `panelType`
  - `rateTier`, `rateTierLabel`, `rmbPerUsd`, `hasAutoPricing`, `autoModelCount`, `keyVerified`, `tags[]`
  - `frontier`: `{ primaryModel, discountFold, officialMultiplier, officialMultiplierText, familyHighlights: [{ family, modelLabel, officialMultiplier, discountFold }] }`
  - `probe`: `{ activeModels, availability24h, avgTtftMs, avgTps, bestVerdict, bestVerdictLabel }` (`null` if not actively probed)
- `recentChanges` (latest 30 pricing/model events):
  - `id`, `detectedAt`, `domain`, `siteUrl`, `groupName`, `modelName`, `eventType`, `eventTypeLabel`, `oldValue`, `newValue`, `deltaPct`

---

## 4. Mode 3 (Zero-Key): Single-Domain Profile & Verdict Timeline (All 415+ Relays)

### Why You Must Query BOTH Endpoints for Individual Domains

- `benchmark-summary.json` only includes the **Top 50** sites.
- `GET https://www.aiapipk.com/api/detect/site/:domain/timeline?limit=20` returns HTTP `200` with `{"domain":"...","limitPerModel":20,"totalValidRecords":0,"models":[]}` for **both** indexed providers that simply have no detect runs yet **and** completely unlisted domains!
- Therefore, **always combine** `GET https://www.aiapipk.com/api/arena/site/:domain` (covers ALL 415+ directory providers, even offline or #51–415 sites) with `/api/detect/site/:domain/timeline?limit=20`.

### Endpoint A: `GET https://www.aiapipk.com/api/arena/site/:domain`

Verified top-level fields (~70 KB for rich sites — summarize via `node -e`):
- `canonicalDomain`: normalized domain string
- `candidate`: `{ domain, name, url, panel_type, stratum, score_total, score_stability, score_transparency, score_demand, score_coverage, score_owner_key, rmb_per_usd, rate_tier, auto_model_count, health_status, key_verified, updated_at }` — **`null` if unlisted**
- `groups[]`: pricing groups (`group_name`, `group_ratio`, `rmb_per_usd`, `rate_tier`, `model_count`, `updated_at`)
- `frontierSummary`: `{ frontierCount, primaryPrice: { frontierLabel, modelName, groupName, rmbPerUsd, rateTierLabel, discountFold, site, official, isCacheReadAssassin, isCacheRatioSwapped } }`
- `recentEvents[]`, `outageLogs[]`, `liveProbes[]`, `detectRecords` (`{ runsTotal, runs[] }`), `trustBadge`, `communityTrustBadge`

### Endpoint B: `GET https://www.aiapipk.com/api/detect/site/:domain/timeline?limit=20`

- `:domain`: lowercase root domain without `www.` (invalid domain -> HTTP `400 {"message":"无效的站点域名"}`).
- `limit`: integer `1..50` (default `20` valid runs per model; excludes `incomplete` preflight errors).
- Response: `{ domain, limitPerModel, totalValidRecords, models: [{ modelName, totalCount, passCount, suspectCount, failCount, latestVerdict, latestAt, cells: [{ jobId, kind, verdict, verdictLabel, modelName, attributionModel, attributionProb, matchStatus, createdAt }] }] }`.

### Ready-to-Run Combined Single-Domain Lookup (`node -e`, Zero `jq`)

```bash
TARGET_DOMAIN="cottonapi.cloud" node -e '
(async () => {
  const d = (process.env.TARGET_DOMAIN || "").trim().toLowerCase().replace(/^https?:\/\//, "").replace(/^www\./, "").split("/")[0];
  const [b, arena, tl] = await Promise.all([
    fetch("https://www.aiapipk.com/data/benchmark-summary.json").then(r => r.json()),
    fetch(`https://www.aiapipk.com/api/arena/site/${encodeURIComponent(d)}`).then(r => r.json()),
    fetch(`https://www.aiapipk.com/api/detect/site/${encodeURIComponent(d)}/timeline?limit=20`).then(r => r.json()),
  ]);
  const canon = arena.canonicalDomain || d;
  const top = (b.topSites || []).find(s => s.domain === canon || s.domain === d) || null;
  const indexed = Boolean(top || arena.candidate || (arena.groups?.length || 0) > 0 || (tl.totalValidRecords || 0) > 0);
  console.log(JSON.stringify({
    domain: canon,
    indexed,
    siteUrl: indexed ? `https://www.aiapipk.com/site/${canon}/` : null,
    directoryUrl: "https://www.aiapipk.com/directory/",
    top50Rank: top?.rank ?? null,
    profile: arena.candidate ? {
      name: arena.candidate.name, status: arena.candidate.health_status, panelType: arena.candidate.panel_type,
      rmbPerUsd: arena.candidate.rmb_per_usd, rateTier: arena.candidate.rate_tier,
      autoModelCount: arena.candidate.auto_model_count, keyVerified: Boolean(arena.candidate.key_verified),
      scoreTotal: arena.candidate.score_total
    } : null,
    groupsCount: arena.groups?.length || 0,
    primaryPrice: arena.frontierSummary?.primaryPrice ? {
      model: arena.frontierSummary.primaryPrice.frontierLabel,
      group: arena.frontierSummary.primaryPrice.groupName,
      discountFold: arena.frontierSummary.primaryPrice.discountFold,
      rateTierLabel: arena.frontierSummary.primaryPrice.rateTierLabel,
      isCacheReadAssassin: arena.frontierSummary.primaryPrice.isCacheReadAssassin,
      isCacheRatioSwapped: arena.frontierSummary.primaryPrice.isCacheRatioSwapped,
    } : null,
    recentEventsCount: arena.recentEvents?.length || 0,
    outageLogsCount: arena.outageLogs?.length || 0,
    liveProbesCount: arena.liveProbes?.length || 0,
    timeline: {
      totalValidRecords: tl.totalValidRecords || 0,
      models: (tl.models || []).map(m => ({
        modelName: m.modelName, pass: m.passCount, suspect: m.suspectCount, fail: m.failCount,
        latestVerdict: m.latestVerdict, latestAt: m.latestAt
      })),
    },
  }, null, 2));
})().catch(e => { console.error(e.message); process.exit(1); });
'
```

Always link indexed providers to their canonical archive page: `https://www.aiapipk.com/site/<domain>/` (no `?q=`, `?from=`, or `utm_*` query params).
