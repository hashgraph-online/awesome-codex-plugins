---
name: silkline-export-table
description: "Export many Silkline Data records (hundreds to thousands of Xiaohongshu notes, Douyin videos or comments, products, followers) to a CSV or JSON file with a spending cap agreed first, paging or a background job, de-duplication and a final check. Use when the user wants a dataset, a spreadsheet, \"all\" results or more than about 50 records."
---

# Export a table with a spending cap

Tools: `search_endpoints`, `call_endpoint`, `start_job`, `get_job`, `list_requests`.

## Before any paid call

1. Agree on the endpoint (see `silkline-find-endpoint`), the record count, the fields and the file format.
2. Work out the most it can cost: `records x price_usd`, and never less than `min_per_page_usd` per page.
   Tell the user that figure as the cap and wait for a yes, unless they already gave a budget that covers it.
3. Run one call with `limit` 5 to check the fields are what they want.

## Fetch

- **Up to 100 records**: one `call_endpoint` with that `limit`.
- **More, a few hundred**: page with `call_endpoint`, `limit` 100, passing back the `cursor` of each answer
  with the same `params`, until `cursor` is null or the count is reached. Add up `meta.charged_usd` as you go
  and stop before the sum would pass the cap.
- **Over 300, or an endpoint marked `jobs_only`**: `start_job` with `limit` set to the count. The job holds
  money for the whole limit up front, so `limit` is the cap; it is charged only for what it delivers. Poll
  `get_job` (every 30 to 60 seconds) until the state is `succeeded`, `partial` or `failed`, then read the
  records with `get_job` `action: "results"` and `offset` 0, 1000, 2000... until `next_offset` is null.
  A `partial` job says why in `reason` (`depth_limit`: the platform has no more results).
- Retry only `rate_limited`, `busy`, `source_timeout` and `source_unavailable`, at most twice, after a pause.

## Write and check

- De-duplicate by the record's id field (`noteId` on Xiaohongshu, `awemeId` on Douyin, `postId` on Weibo, else `url`); say which one you used.
- CSV: one header row, the agreed columns, UTF-8 with a BOM so Excel opens Chinese text correctly. Keep
  nested fields (images, tags) as JSON text in one cell, or write JSON instead.
- Read the file back: it exists, parses, has the expected row count and no duplicate ids.
- Report: records asked for and delivered, duplicates removed, why it stopped, the file path, and the real
  charge (sum of `meta.charged_usd`, or the job's `charged_usd`). `list_requests` shows every call if a
  number is in doubt.
