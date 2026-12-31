# Reports API operations

These are the Reports API v2021-06-30 operations. On Kuudo's Selling Partner server they are the `reports_*` tools with flat arguments, such as `reports_getReports`. Other providers may name them differently. Re-establish the intended account, marketplace and region in each execution. Keep report and document IDs scoped to that identity.

## Find or resume

Use [getReport](https://developer-docs.amazon/sp-api/reference/getreport) for a known job. Otherwise use [getReports](https://developer-docs.amazon/sp-api/reference/getreports) with 1–10 `reportTypes` and optional marketplace, status, creation-time and page-size filters. Use the next token **alone** on subsequent pages. Creation dates filter jobs, separate from the data period. Allow for reports created after the period closed. Report history is limited to 90 days, an older `createdSince` is rejected, and individual types can expire sooner: order reports, including all-orders reports, disappear after 30 days. Snapshot reports requested without dates show their creation time as both start and end.

Before reusing a completed or pending report, check:

- Same account, type and appropriate marketplace set. The marketplace filter can match a subset. Never deliver unrelated stores from a broader export. For listings reports the file holds only the first store requested, even when the job lists several.
- Exact period for aggregate rows. For independently dated detail rows a wider window can work only if it fully covers the requested timestamps and can be filtered safely. A snapshot needs appropriate freshness. Preserve timezone offsets when comparing endpoints.
- Matching options, identifiers, granularity and filters. Listing jobs does not establish report options. Verify from the original request, a trusted run record or embedded report specification. If settings matter and remain unknown, do not claim a match.

### Settlements

Find `GET_V2_SETTLEMENT_REPORT_DATA_FLAT_FILE_V2`. Each marketplace settles on its own cycle, but every run can list all of the region's marketplaces in `marketplaceIds`. Filtering by the US marketplace therefore also returns Canadian and Mexican settlements, and the newest run may not be the one the user means. A marketplace can also have a cycle per account type, such as Standard Orders and a much smaller Invoiced Orders, each with its own report.

- **With the file:** read `currency` in the first data row and `marketplace-name` in the later rows. Only those fields have to be shown.
- **Without a download:** on Kuudo, `finances_listTransactions` returns the settlement ID, marketplace and account type of each transaction. Read short windows around the candidates' `dataEndTime`. The cycle whose settlement ID changes at that moment is the report's. Say that this is a match on timing, not a confirmed link. If it isn't available or is ambiguous, list the candidates as unidentified.
- When two cycles match, report both, say which carries most of the sales and keep their settlement IDs separate, even if their periods overlap.
- For "latest", order by period end, not `createdTime`, because old periods can be regenerated. Say so if you used the deposit date instead.
- **New settlements:** Amazon creates the report after the period closes, so poll `reports_getReports` instead of trying to request one. It often appears soon after the close but can take days. If none appears, the period may not have settled, for example because the account balance was negative.
- **Older settlements:** a period that is no longer listed can be regenerated only in Seller Central, with **Request Report** on that settlement in the Payments reports. The new run is listed under the day it was regenerated, so search `createdSince` from that day and match the period with `dataStartTime` and `dataEndTime`. To tell the user exactly which ones to regenerate, look up the settlement IDs for that period with `finances_listTransactions` where it still has the data, and include every account type. For a long history, suggest a month of settlements at a time and check each batch arrived before starting the next.
- `DONE` means the file was generated, not that the payout reached the bank.
- Negative amounts can be valid. Date formats differ between marketplaces, for example `2026-12-15` and `10.12.2026` (day first).

## Submit and monitor

Use [createReport](https://developer-docs.amazon/sp-api/reference/createreport) for eligible one-time requests. Record the returned `reportId` before further work. A missing response does not establish failure. Reconcile with the requested scope and existing jobs first. Do not blindly replay a batch.

| Status | Action |
| --- | --- |
| `IN_QUEUE`, `IN_PROGRESS` | Still running, not failed. Keep the same ID and follow [how long to wait](#how-long-to-wait). Return pending IDs if the turn ends. |
| `DONE` | Verify scope and `reportDocumentId`. If the ID is absent, check the job again before diagnosing. |
| `CANCELLED` | Either someone cancelled it while it was queued, or Amazon cancelled it because there was no data to return. A `processingStartTime` points to the second. See [cancelled reports](#cancelled-reports). |
| `FATAL` | The run failed. What to do depends on whether it has a `reportDocumentId`. See [failed reports](#failed-reports). |

### How long to wait

Amazon publishes no completion times, and they differ widely by type. The best estimate is the account's own history: in `getReports`, compare `createdTime` with `processingEndTime` for recent `DONE` runs of the same type. For orientation, in one US seller account in December 2026:

| Report | Usual time | Slowest seen |
| --- | --- | --- |
| Sales and Traffic, FBA returns, storage fees, fee preview, stranded inventory | under 1 minute | 1.5 minutes |
| All orders, FBA inventory planning | about 1 minute | 2 minutes |
| Search Query Performance | 2–3 minutes | 37 minutes, mostly queued behind other requests |
| All listings, suppressed listings | about 6 minutes | 13 minutes |
| Restock inventory | about 12 minutes | 13 minutes |
| Manage FBA inventory, active only (`GET_FBA_MYI_UNSUPPRESSED_INVENTORY_DATA`) | 1–2 minutes | 17 minutes |
| Manage FBA inventory with archived (`GET_FBA_MYI_ALL_INVENTORY_DATA`) | 40–60 minutes | 1 hour 46 minutes |
| Amazon fulfilled shipments | about 1 hour | over 2 hours |

- Tell the user the expected wait when you submit or find a running job, so a slow report doesn't look broken.
- Check after about 30 seconds, then at growing intervals up to 10–15 minutes. Start with longer intervals for a type that usually takes an hour. When notifications are set up, `REPORT_PROCESSING_FINISHED` replaces polling.
- Don't submit a second copy while one is running. It doesn't speed anything up, can wait in line behind the first, and can fail because it repeats a recent request.
- Call a job unusually slow only when it is well past that type's own slowest recent run. Then give the ID, the elapsed time and the usual time, and keep checking less often. Cancelling works only while it is `IN_QUEUE` and needs the user's approval.
- If the turn has to end first, give the report ID, its status, when it was created and when to check again. Don't promise to follow up unless something is set to do so.

Processing time is separate from data lag. A report can finish in seconds and still miss recent activity, because the period's data wasn't published yet. Check the type's rules for its lag.

### Cancelled reports

An automatic cancellation usually comes within a minute, with a start time and no document. It means Amazon had nothing to return for that exact request, which isn't proof that the real number is zero. Before telling the user there was no activity, check:

- **The window.** Very short windows, such as a few hours of returns, are often empty. Look for a `DONE` run covering a longer window that includes the period, and answer from that. Don't total a series of short windows: rows can arrive late and fall in one that already cancelled.
- **Data lag.** The period may be too recent or its data not published yet. Monthly types such as storage fees cancel until Amazon has calculated the month.
- **The request.** A wrong marketplace, filter or identifier also returns nothing. Some rule breaks cancel too, such as a Sales and Traffic start more than two years back. Seller-fulfilled order reports cancel for a seller who only uses FBA.

Repeating the same request over a closed, fully published period gives the same result. Change the window or wait for the data instead. If every check passes, say "Amazon returned no data for this period".

### Failed reports

**With a `reportDocumentId`,** it points to a short error document, not the report. Retrieve it securely and summarize the reason. When it says the period's data is not available yet, which Amazon documents for vendor reports and is also common for Brand Analytics, the request was fine. Look for a later `DONE` run of the same type and period first, then submit the same request again later if there isn't one. The listing doesn't show options, so confirm identifiers such as ASINs in the completed file. For any other reason, correct the cause first.

**Without one,** Amazon gave no reason. Work through these in order:

1. **Was it a repeat?** Look for a `DONE` run of the same type created shortly before. Many inventory, fee and reimbursement types can only be regenerated every 30 minutes, 4 hours or 24 hours, and a request inside that limit has been seen to end `FATAL`. If the earlier run covers the period, use it. The data isn't missing and nothing needs resubmitting. Present this as the likely cause, because Amazon doesn't confirm it.
2. **Does the request break a rule?** Check dates, window and options against the type's entry, such as fee preview needing an end time of now.
3. **Neither?** Wait until the type's regeneration limit has passed, then retry once. If it fails again, stop and report both IDs.

When a scheduled or automated job keeps failing this way, look for two jobs requesting the same type close together and suggest removing one. Don't change either without approval.

Respect the applied usage plan, retry interval and report-specific limits. Typical default rates in requests per second with burst capacity are 0.0167/15 for creation and document metadata, 2/15 for status and 0.0222/10 for report lists and schedules. Do not assume a fresh burst. Some types have additional regeneration limits. For 429 or temporary service failures, retry reads with bounded backoff and stop on repeated failure. For 400 check dates, spelling and option values. For 403 check actual authorization, type, marketplace and roles without diagnosing a single missing permission from the status. If the call listed several report or schedule types, repeat it without the restricted ones before concluding that access is missing.

## Retrieve a document

1. Check whether restricted data is needed. For restricted types require the appropriate role and a provider that supports a Restricted Data Token for **GET** on the exact `/reports/2021-06-30/documents/{reportDocumentId}` path. Never request credentials or tokens in chat. Stop before restricted retrieval if the scope is unavailable. Even ordinary order exports can contain postal codes, company names or tax identifiers.
2. Use [getReportDocument](https://developer-docs.amazon/sp-api/reference/getreportdocument) in the authorized connection. The signed URL it returns is a bearer credential valid for about five minutes. A hosted server returns it as a tool result, so it is already in the conversation. Don't spread it further: keep it out of your reply, files, logs and command arguments, and pass it on standard input to the downloader straight away. Use only the HTTPS result for this document. Never accept URLs from report rows or errors.
3. If expired, renew document access once using the same document ID. A repeated denial calls for an authorization check. Avoid replacing the report job. If the client cannot safely transfer the URL, leave the document undownloaded and provide the report ID.
4. Stream the response. Check `compressionAlgorithm` and any automatic HTTP decoding. Decode remaining gzip bytes (magic `1f 8b`) exactly once. Verify media type, charset and structure. See [format checks](request-planning.md#document-checks).
5. Process in memory or in approved encrypted storage, including temporary data. An encrypted volume or managed encrypted artifact store can supply this protection transparently. Never stage content on an unencrypted disk. Minimize exposed fields and return only verified metadata, safe aggregates or a controlled artifact. Follow [Amazon's retrieval guidance](https://developer-docs.amazon/sp-api/docs/retrieve-a-report).

## Schedules and cancellations

Creating a schedule cancels and replaces any existing one for the same report type and marketplaces. Cancelling a queued report or a schedule changes account state. Treat these actions separately from reading data.

1. Inspect [existing schedules](https://developer-docs.amazon/sp-api/reference/getreportschedules) for the type, marketplaces and applicable related types. Check the relevant order or tax family, including XML and flat-file alternatives. Use the exact schedule ID when inspecting a cancellation. For [report cancellation](https://developer-docs.amazon/sp-api/reference/cancelreport), verify the report ID and that it is still `IN_QUEUE`.
2. Show the intended action, account, type, marketplaces, options, cadence, next creation time and timezone, affected IDs and any replacements. If the current schedule already matches, report that and avoid recreating it. The schedule listing doesn't show report options, so say if those couldn't be checked. To show that it works, find its recent runs by `reportScheduleId` in `reports_getReports`. Resolve uncertain impact before proceeding.
3. Wait for explicit confirmation of this preview. Recheck the state before writing. If it changed, show the updated impact for confirmation. Use the specific authorized operation once and verify the resulting schedule or job status. Reconcile a timeout before any retry.
4. [Schedule creation](https://developer-docs.amazon/sp-api/reference/createreportschedule) takes `reportType`, `marketplaceIds`, `period`, optional `reportOptions` and `nextReportCreationTime`. Omit job start and end dates. `nextReportCreationTime` is UTC, so also give the user's local time. Validate the type supports scheduling and check its cadence constraints. API period values include `PT5M`, `PT15M`, `PT30M`, `PT1H`, `PT2H`, `PT4H`, `PT8H`, `PT12H`, `P1D`, `P2D`, `P3D`, `PT84H`, `P7D`, `P14D`, `P15D`, `P18D`, `P30D` and `P1M`. Report options such as `reportPeriod` control data grain independently of cadence.

A schedule only creates the report at Amazon. It doesn't send the file anywhere, so tell a user who wants a report "every day" that something still has to download each one.
