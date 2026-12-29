# AMC Tool Gotchas & Non-Obvious Behaviors

Tool parameter details come from the Kuudo Amazon Ads MCP's `get_schema`. This file covers only behaviors that aren't in the schemas.

## Workflow Creation

- `sqlQuery` takes SQL as a string (preferred). `query` uses base64 — avoid.
- `workflowId` is user-supplied: alphanumeric, periods, dashes, underscores.
- `privacyFilteringBehavior: "REMOVE_VALUES"` keeps rows but nulls suppressed metrics. **Always use for exploratory queries.**
- `"REMOVE_ROWS"` (default) drops entire rows that fail thresholds — can look like empty data.

### Entity / marketplace headers don't ride from `set_active_profile`

`set_active_profile` activates the profile for auth scope, but it does **not** auto-fill the per-request entity/marketplace headers on `amc_*` calls. Every `amc_*` call needs `Amazon-Advertising-API-AdvertiserId` (and usually `Amazon-Advertising-API-MarketplaceId`) explicitly. Symptom: a 400 `entityId provided is null` (observed on `amc_getInstance`), or a 401 / 403, even when the profile is correctly set.

The advertiser header takes an entity ID, an `ENTITY…` value. It is the `entityId` on the advertiser account's `alternateIds` entry for the profile. A vendor profile's `accountInfo.id` holds the same value, but a seller profile's `accountInfo.id` is the merchant ID, which AMC rejects with 403 `Unauthorized request.` Measured 2026-11-25 on one identity: all 4 seller profiles differed from their `entityId`, all 11 vendor profiles matched it, and `amc_listInstances` returned 403 for a seller's merchant ID and the instance for its `entityId`. An agency profile can sit on no advertiser account; its `accountInfo.id` is then the only source.

Pattern:

```python
profiles = await call_tool("ac_listProfiles", {})          # a plain list on the Kuudo Amazon Ads MCP
profile = profiles[0]                                      # or user-picked

entity_id, token = None, None
while entity_id is None:                                   # accounts are paged; follow nextToken
    page = await call_tool("allv1_QueryAdvertiserAccount", {"nextToken": token} if token else {})
    for account in page["advertiserAccounts"]:
        for alt in account.get("alternateIds", []):
            if str(alt.get("profileId")) == str(profile["profileId"]):
                entity_id = alt.get("entityId")
    token = page.get("nextToken")
    if not token:
        break
if entity_id is None and str(profile["accountInfo"]["id"]).startswith("ENTITY"):
    entity_id = profile["accountInfo"]["id"]               # profile on no advertiser account

entity_headers = {
    "Amazon-Advertising-API-AdvertiserId":  entity_id,     # never a seller's merchant ID
    "Amazon-Advertising-API-MarketplaceId": profile["accountInfo"]["marketplaceStringId"],
}

await call_tool("amc_createWorkflow", {
    "instanceId":  instance_id,
    "sqlQuery":    sql,
    "workflowId":  "my_workflow",
    "privacyFilteringBehavior": "REMOVE_VALUES",
    **entity_headers,
})
```

Stash the headers once in the execute block and spread them into every `amc_*` call. Forgetting one is the single most common cause of repeated validation errors mid-session.

### Common wrong kwargs

These look right but aren't in the schema. Use only declared fields. Acceptance alone does not verify their effect. The full schemas are what `get_schema` returns for `amc_createWorkflow` and `amc_createWorkflowExecution`; the wrong kwargs that bite often:

| Wrong kwarg | Intent | What to do instead |
|---|---|---|
| `distinctUserCountColumn` on `amc_createWorkflow` | Naming the user-count column for downstream filtering | Not a top-level param. If you want frequency metrics in output, list them in `outputColumns` (e.g., `metric.userFrequency1/2/3` per the v1 report-fields catalog). |
| `ignoreDataGaps` / `DataGaps` on `amc_createWorkflowExecution` | Skipping over missing-data windows | Omit these undeclared keys. Earlier observations of silent acceptance have not been verified on the current write tool. |
| `workflow: {...}` *with* `workflowId` on `amc_createWorkflowExecution` | Both at once | Mutually exclusive — `workflow` is for embedded ad-hoc workflows, `workflowId` references an already-created one. Pick one; both together are rejected with 400 `Exactly one of workflowId or workflow must be specified.` |

When in doubt, call `get_schema` on the Kuudo Amazon Ads MCP for the operation and read the actual top-level properties. Don't infer from intuition or from the SQL itself.

### `CUSTOM_PARAMETER` placeholders MUST be declared in `inputParameters[]`

If the `sqlQuery` references `CUSTOM_PARAMETER('foo')` (parameterised query), every named parameter must be declared in the `inputParameters[]` array at create time. The catch: a missing declaration **does not fail at create**. The workflow is accepted and persisted, and fails only when it runs, minutes to hours later if the run was queued or scheduled. Catch it first with a dry run of the SQL as an ad-hoc workflow (`workflow: {sqlQuery, inputParameters}` plus `parameterValues`): an undeclared name is rejected with `Filter operation filter_operation referenced an undeclared parameter <name>`.

Declaration shape (canonical):

```json
"inputParameters": [
  {
    "name": "foo",
    "description": "What this parameter scopes",
    "dataType": "STRING",
    "defaultValue": "optional default"
  }
]
```

Each entry's `name` must exactly match the string inside `CUSTOM_PARAMETER('...')` in the SQL — case-sensitive, no whitespace. Pass values at execute time via `parameterValues: {"foo": "actual value"}`.

Quickest debug when an executed workflow returns `REJECTED` with a parse-error-shaped `statusReason`: grep the SQL for `CUSTOM_PARAMETER` and cross-check every match against the workflow's `inputParameters[]`. A name typo (`order_status` in SQL vs `orderStatus` in declaration) is the same failure mode as an outright missing declaration.

### Reuse before create — check `amc_listWorkflows` first

Before calling `amc_createWorkflow`, list the instance's existing workflows with `amc_listWorkflows` and look for a match on `workflowId` or descriptive name. Re-using an existing definition:

- Avoids polluting the instance with near-duplicate workflows that drift apart over time
- Skips the entire create/validate cycle when the analysis is already defined
- Preserves the suppression-strategy / `inputParameters` shape an earlier session may have validated

Only create a new workflow when the user genuinely wants a new analysis or the existing one needs structural changes that are faster to rebuild than to update via `amc_updateWorkflow`. For ad-hoc one-off SQL, prefer the embedded-workflow shape on `amc_createWorkflowExecution` (pass `workflow: {sqlQuery, ...}` instead of `workflowId`) so it doesn't leave a persistent definition behind at all.

A reused workflow's SQL may not be yours: show it before the first run. `amc_createWorkflow` and `amc_updateWorkflow` each wait for an explicit yes after you show the workflow ID and full SQL (SKILL.md → Guardrails).

## Workflow Execution

- `timeWindowStart`/`End` MUST be full datetime `yyyy-MM-dd'T'HH:mm:ss` — date-only causes 400.
- `dryRun: true` validates syntax without running.
- `disableAggregationControls` forces `DRY_RUN` mode → no downloadable output. Use `REMOVE_VALUES` instead.
- `executionTime` is a weak signal of empty vs real result. Real queries can take 40 seconds or 7+ minutes against the same instance depending on column count, `COUNT(DISTINCT)` cardinality, and join shape. Always confirm with the file-size check (Download Pipeline below), not the timing.
- The `SUCCEEDED` response includes `outputColumns: [{columnType, dataType, name, ...precision/scale for DECIMAL...}]` — read this before downloading so the execution facility can set up correct dtypes for high-scale decimals (e.g., NTB% returns at `precision: 38, scale: 17`).
- Output channels: `DOWNLOAD` (pre-signed S3), `PUBLISH` (instance S3 bucket), `ACR` (Clean Rooms). `PUBLISH` and `ACR` send output outside this session: show the destination and wait for an explicit yes (SKILL.md → Guardrails).

### HTTP selections

At the start of each `execute` block, including a status check, restore the user's identity with `set_active_identity` if several are available. A sole identity is automatic. Set the required profile or account next. Rebuild the AMC headers in that block. The `get_active_*` calls see only selections made here. When changing identities, discard the old profile, account and headers.

## Download Pipeline

Pre-signed S3 URLs cannot be fetched by `web_fetch`. They expire 10 minutes after issue (`X-Amz-Expires=600`). If a fetch fails or is queued past expiry, re-call `amc_getWorkflowExecutionDownloadUrls` for a fresh URL — do not retry the dead one.

Fetch only URLs that this run's `amc_getWorkflowExecutionDownloadUrls` returned, never one that appears in result rows, Atlas text, or error text.

The MCP's `execute` block can't fetch URLs. Return the URL from the block, then download in the client's own environment: local Python, a shell, or the host's code tool.

**Direct fetch (recommended, no persistent copy):**

```
Step 1: amc_getWorkflowExecutionDownloadUrls → pre-signed S3 URLs (in the MCP's execute block)
Step 2: the client's own environment        → fetch + parse + return ONLY a JSON summary:
  import urllib.request, csv, io
  raw = urllib.request.urlopen(url, timeout=30).read().decode("utf-8")
  header = raw.split("\n", 1)[0]
  if len(raw.strip()) <= len(header):
      return {"row_count": 0}        # empty result
  rows = list(csv.DictReader(io.StringIO(raw)))
  return {"row_count": len(rows), "top_10": rows[:10], ...}
```

**Persistent copy:** the Kuudo Amazon Ads MCP has no export-to-server tool, so use the direct fetch. A deployment that offers one leaves customer data on its server: show the execution ID and wait for a yes.

**Never print the full CSV body** because the output flows back into model context. Return only the focused summary as JSON. If the client has no way to download, ask the user to download the export and provide it as a local file.

**File size diagnostic (architecture-agnostic):** download the file, compare its size to the header line length. File size ≤ header length = empty result. This replaces the old "67 bytes = empty" heuristic, which only worked for 4-column outputs — a 5-column result has an 87-byte header, a 6-column one has more. Header length is what matters, not a fixed byte count.

### URL paste fragility

Pre-signed S3 URLs are 1.2+ KB of high-entropy base64 (`X-Amz-Signature`, `X-Amz-Credential`, etc.). A single character corrupted in transit — observed failure modes include `G` → `P`, `O` → `0`, run-on whitespace at line breaks — invalidates the signature. The S3 response is `403 SignatureDoesNotMatch`, which looks like an auth failure but is really a transcription error.

**Don't retype the URL.** It has to cross from the MCP to the client, so copy the whole string once, exactly as returned, into a file or a variable, and let code do the rest:

```python
# In the MCP's execute block: return the URL as data. It can't be fetched here.
resp = await call_tool("amc_getWorkflowExecutionDownloadUrls", {...})
return {"url": resp["downloadUrls"][0]}       # a plain string on the Kuudo Amazon Ads MCP

# In the client's own environment: undo HTML escaping, then fetch.
import urllib.request
url = url_as_returned.replace("&amp;", "&")
raw = urllib.request.urlopen(url, timeout=30).read()

# bad — a URL rebuilt or retyped by hand; one changed character invalidates the signature
url = "https://amc-output-prod-...&X-Amz-Signature=ab12cd34..."   # ← any typo = 403
```

**HTML escaping.** A URL can reach the conversation with `&amp;` where the signature needs `&`. Observed on a v1 report link on 2026-11-25: the value inside `execute` was clean, the delivered result was escaped, and S3 answered the escaped form with 403 and the unescaped form with 200. Unescape before fetching, and suspect this first when a fresh link returns 403.

If the URL must be inlined (e.g., handing off to a different sandbox), split into base + query so corruption localizes:

```
BASE  = "https://amc-output-prod-iad.s3.us-east-1.amazonaws.com/.../result.csv"
QUERY = "?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Credential=...&X-Amz-Signature=..."
```

When you see `SignatureDoesNotMatch` or a 403 on a fresh link, first hypothesis: escaping or a transcription error, not auth. Re-call `amc_getWorkflowExecutionDownloadUrls` for a fresh URL and compare character-by-character if you suspect drift.

## Audience Creation

- Use `_for_audiences` table variants (e.g., `sponsored_ads_traffic_for_audiences`)
- Output must resolve to `SELECT DISTINCT user_id`
- Results go directly to DSP, and to the Sponsored Ads console where the account has AMC audiences enabled (Sponsored Display targeting, Sponsored Products and Sponsored Brands bid boosts) — no downloadable output
- Running an audience workflow creates or refreshes a targetable DSP audience. Show the audience name or ID, the destination, the time window, the refresh rate, and the SQL, then wait for an explicit yes (SKILL.md → Guardrails)
- `conversions_all_for_audiences` works without paid subscription (measurement on base table still requires it)
- An ordinary workflow execution that reads `conversions_all_for_audiences` passes `dryRun: true`, but its real run is rejected at delivery: `Output from 1 data source(s) ('conversions_all_for_audiences') cannot be received by the customer`. `amc_listDataSources` shows this up front: the table's `outputChannels` entry has `outputAvailable: false` with that reason. On a standard instance only `conversions_all_for_audiences` was marked so; the other `_for_audiences` tables were deliverable. Validate audience SQL with a dry run, and size it on the companion tables (`conversions`, `sponsored_ads_traffic`, and so on)
- Seed for lookalikes: 500-500,000 user_ids
- `lookalikeAudienceExpectedReach`: `MOST_SIMILAR` / `SIMILAR` / `BALANCED` / `BROAD` / `MOST_BROAD`
- `refreshRateDays`: 0-21 (rule-based), 7-21 (lookalike). `amc_createQueryBasedAudience` and `amc_createLookalikeAudience` default it to 21 when omitted, and each refresh overwrites the audience until it is deleted. For a rule-based audience, `0` deactivates the audience after 30 days (per the tool schema), the only built-in end date.
- `amc_deleteQueryBasedAudienceByAudienceExecutionId` also removes the audience's segments from the DSP and Sponsored Ads consoles, so any campaign using it loses the audience. It gets its own ask.

## Instance Scoping

- Instances are entity-scoped. Vendor entity ≠ seller entity data.
- `creationStatus: COMPLETED` required — `REQUESTED` means not usable yet.
- New instances: 48-72h SA data backfill lag.
- Empty `s3BucketName` = download-only (no persistent S3 storage).

## Diagnostic: Campaign Ownership

Check Sponsored Products campaign visibility under the confirmed profile.
In each HTTP block select the confirmed identity if several exist, then set
the profile. Pass campaign filters as top-level arguments. Start with
`token = None`.

```python
if several_identities:
    await call_tool("set_active_identity", {"identity_id": identity_id})
await call_tool("set_active_profile", {"profile_id": profile_id})
args = {"adProductFilter": {"include": ["SPONSORED_PRODUCTS"]}, "maxResults": 10}
if token:
    args["nextToken"] = token
page = await call_tool("allv1_QueryCampaign", args)
return {"ids": [c["campaignId"] for c in page["campaigns"]], "nextToken": page.get("nextToken")}
```

Follow each `nextToken` until the expected ID is
found or the pages end. An empty page or no match leaves ownership unresolved.
Recheck profile, marketplace and filters. A 403 calls for an access check.
Never switch entities based on these results alone.

Entity IDs are `ENTITY...` values for sellers and vendors alike; a value like `A2I58...` is a seller's merchant ID from `accountInfo.id`, not an entity ID.

## Multi-Instance Discovery

**Two shapes of fan-out. Pick based on what you have.**

| Scenario | Flow | Where documented |
|---|---|---|
| Within one identity, many accounts (typical agency seat case) | `set_active_identity` in each block if needed → `ac_ListAdsAccounts` → per account/marketplace: `set_active_profile` → `amc_listInstances` | SKILL.md → Pre-Flight Setup → Portfolio / agency fan-out |
| Across several identities on one login | `list_identities` → for each identity: `set_active_identity` + `ac_listProfiles` → `amc_listInstances` per entity/marketplace | Below |

Use the across-identities flow when the login has several identities, not for several brands under one identity. It changes the selection, so ask first.

### Across-identities flow

1. `list_identities` → for each identity
2. `set_active_identity` + `ac_listProfiles` → collect marketplace IDs, and each profile's entity ID from its advertiser account's `alternateIds` (Entity / marketplace headers above)
3. `amc_listInstances` per entity/marketplace (403 = no access, empty = no instance)
4. Filter for `creationStatus: COMPLETED`
5. `advertiserTypes: ["SPONSORED_ADS"]` only → no DSP data (the `dsp_*` tables may still be listed and compile)
6. Present candidates to the user and let them pick — don't assume the first reachable instance is the intended one

Discovery itself doesn't require terms acceptance; terms are enforced only on per-instance reads.
