# Choose the type and build the request

Use the [category index](catalog.md) to shortlist types and the matching entry in [report rules](report_types.json) for details. The catalog records roles and availability as of its snapshot. Verify access and delivery separately. Avoid deprecated types. Where a rule is unknown, consult [Amazon's current report index](https://developer-docs.amazon/sp-api/docs/report-type-values).

## Common choices

| Request | Report type and decision |
| --- | --- |
| Listing status, active listings or suppression | `GET_MERCHANT_LISTINGS_ALL_DATA`, `GET_MERCHANT_LISTINGS_DATA` or `GET_MERCHANTS_LISTINGS_FYP_REPORT` |
| Orders placed vs orders changed | `GET_FLAT_FILE_ALL_ORDERS_DATA_BY_ORDER_DATE_GENERAL` or `GET_FLAT_FILE_ALL_ORDERS_DATA_BY_LAST_UPDATE_GENERAL`. Minimize customer fields even on general reports. |
| FBA inventory, planning or movement | `GET_FBA_MYI_UNSUPPRESSED_INVENTORY_DATA`, `GET_FBA_INVENTORY_PLANNING_DATA` or `GET_LEDGER_DETAIL_VIEW_DATA` |
| FBA returns vs merchant returns | `GET_FBA_FULFILLMENT_CUSTOMER_RETURNS_DATA` or `GET_FLAT_FILE_RETURNS_DATA_BY_RETURN_DATE` |
| Reimbursements vs settlement | Request `GET_FBA_REIMBURSEMENTS_DATA` or find an existing `GET_V2_SETTLEMENT_REPORT_DATA_FLAT_FILE_V2`. |
| Session trends and child rankings | `GET_SALES_AND_TRAFFIC_REPORT` with explicit `dateGranularity` and `asinGranularity`. Portfolio-by-day and ASIN totals have different grains. |
| Brand catalog vs search queries | `GET_BRAND_ANALYTICS_SEARCH_CATALOG_PERFORMANCE_REPORT` uses optional `asins`. `GET_BRAND_ANALYTICS_SEARCH_QUERY_PERFORMANCE_REPORT` requires `asin`. |
| Vendor data | Look up the vendor-specific type and period, distributor view and selling program. Confirm vendor authorization. |

## Plan windows and batches

Use [createReport](https://developer-docs.amazon/sp-api/reference/createreport) with one verified marketplace unless the type requires otherwise. Send a separate request per store, even for types that accept several. All nine listings reports silently use only the first ID, so a multi-store request returns one store's data and looks successful. Vendor Forecasting returns an error instead. `reportOptions` values are strings, including switches and numbers. Watch for type-specific overrides such as `reportOptions.MarketplaceId` for Browse Tree and multi-store VAT results. Use coupon dates for seller coupons, campaign dates for vendor coupons.

```json
{
  "reportType": "GET_SALES_AND_TRAFFIC_REPORT",
  "marketplaceIds": ["ATVPDKIKX0DER"],
  "dataStartTime": "2026-12-06T00:00:00Z",
  "dataEndTime": "2026-12-12T23:59:59Z",
  "reportOptions": {"dateGranularity": "DAY", "asinGranularity": "CHILD"}
}
```

This example uses UTC calendar days. For a local-time request preserve the reporting timezone and daylight-saving transitions when converting to ISO timestamps. Neither bound may exceed the current time. For a period ending now, omit the end when the operation's default applies. A partial day is unsuitable for a complete-period comparison.

- Follow [Amazon's analytics definitions](https://developer-docs.amazon/sp-api/docs/report-type-values-analytics). For aligned weeks use Sunday through Saturday. Align months and quarters to calendar boundaries. Do not silently expand user dates. Ledger summary needs dates aligned to `aggregatedByTimePeriod`, including its default. Check data availability separately from period completion.
- For SQP use one complete period per request. A week isn't ready the moment it closes. US requests can end `FATAL` as not available yet well into Monday UTC, and the release time varies: two weeks in December 2026 were ready between about 05:45 and 08:00, while one in November was still failing at 08:26. Later on Monday or on Tuesday is a safer time to ask. Deduplicate ASINs in order and join with single spaces. Count separators against the 200-character limit. Eighteen ten-character codes occupy 197 characters. For 37 ASINs use 18 + 18 + 1. For broad catalog coverage omit the plural option entirely. Preserve percentages as returned and recompute from counts where appropriate.
- Split long ranges at the specific maximum span or period count. For 90 full days and a 30-day maximum, issue three consecutive 30-day requests if allowed. Cross each window with its applicable identifier batches. Keep a mapping from job ID to window, filters and batch. Confirm all parts before claiming full coverage. Deduplicate only proven repeated records using the type's grain and stable key.
- Respect lookback, lag, store and regeneration rules. Some limits are described in notes and require manual checks. A daily limit on the number of requests is independent of the API's burst limit.

## Limits on how often you can ask

Check these before requesting, retrying or scheduling. They're separate from the API's own rate limits and are shared by everyone using the account.

| Report | Limit |
| --- | --- |
| Amazon Fulfilled Shipments (`..._GENERAL`) | 12 requests every 8 hours per selling partner account. Every `createReport` call and every Seller Central request counts. More are refused until older ones leave the 8-hour window. |
| FBA Fee Preview | Once a day per seller |
| Referral Fee Preview, Referral Fee Discounts | Once every 24 hours |
| Sales and Traffic | 3 requests every 5 minutes. After a 429 wait one minute, then double the wait. |
| Near real-time FBA reports | New content at most every 30 minutes |
| Daily FBA reports | New content at most every 4 hours |

The last two limit how often Amazon refreshes the content, not how many requests you may send. A repeat inside the window still gains nothing and has been seen to end `FATAL`. The catalog says which group a type is in.

For a capped report, count the runs already in the window with `getReports` before planning a batch. That listing may not show every Seller Central request, so treat the count as a minimum. If the plan needs more requests than remain, spread it out: 24 monthly Fulfilled Shipments files need two batches of 12, more than 8 hours apart. Use one longer allowed window instead of several short ones.

## Optional offline request example

Use [report_request.py](../scripts/report_request.py) with Python 3.10+ only if useful. These commands run from the skill root and make no network calls.

```sh
python3 scripts/report_request.py search ledger
python3 scripts/report_request.py show GET_SALES_AND_TRAFFIC_REPORT
python3 scripts/report_request.py period WEEK --last-complete --today 2026-12-19
python3 scripts/report_request.py build GET_BRAND_ANALYTICS_SEARCH_QUERY_PERFORMANCE_REPORT \
  --account seller --marketplace ATVPDKIKX0DER --start 2026-12-06 --end 2026-12-12 \
  --option reportPeriod=WEEK --asins B012345678,B012345679
```

Use `--split` for bounded day ranges or limited full periods. Use `--schedule P1D` without data dates to draft a daily schedule preview for a schedulable type. Always follow [change controls](api-operations.md#schedules-and-cancellations). Drafts do not prove authorization, marketplace eligibility or availability. Check warnings and never submit a failed or incomplete plan. The example accepts UTC calendar dates only. Prepare precise hourly or local boundaries separately.

## Document checks

Download to the user's chosen encrypted volume or the client's normal encrypted artifact storage. Encryption can be supplied by the filesystem or storage service. No separate file-encryption step is needed when the destination and any temporary storage already provide encryption at rest. Without a protected destination process in memory and offer the available safe summary.

Use the client's secure downloader or the optional [download example](../scripts/fetch_report_document.py) with Python 3.10+. The example reads a fresh signed Amazon storage URL on standard input, for example from a here-document, and writes to the new file named by `--out` on the protected volume. It does not detect or enable disk encryption. Keep the URL out of command arguments, which other local processes can read, and out of staging files. For another trusted provider domain use the authorized client's native transfer. The helper streams the document, decodes gzip if present and prints metadata only.

- Check the expected format, charset and header before using a file. A UTF-8 BOM or Shift_JIS may occur. Keep the raw decoded document bytes intact. Parse quoted fields and local number formats with the correct locale.
- For delimited data, distinguish headers from rows. JSON arrays can have multiple grains, so count separately. Treat content sniffing as a hint. A ZIP signature alone cannot identify an Excel workbook. For PDFs and archives verify the type and report file metadata without automatically extracting members.
- Check the actual reporting period, marketplace, options and identifiers where present. Distinguish a valid empty result from a truncated response or an error document. Never paste buyer data, signed links or raw rows into chat.
