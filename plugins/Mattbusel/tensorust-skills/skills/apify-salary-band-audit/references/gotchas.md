# Costs and recovery

Ten detail jobs cost $0.011 in base job fees at $1.10 per 1,000. A card-only run is cheaper and may miss description pay. Keep `maxResultsPerQuery` and `maxResults` small. A market report can be an extra row. Check its current event price.

Allow for per-run start charges and plan discounts. Read current prices in Console. A successful run can still contain only errors. Check the Output and Log tabs before reporting success.

If results are empty, check location and date range, then report what was filtered. Only broaden scope with user approval. If a range appears inconsistent, inspect the linked posting and preserve the source text. Never silently convert currencies or assume a pay period.

On timeout, locate the existing run and check its status before retrying. If authentication fails, reconnect through Apify. If the spend cap stopped a run, mark the sample partial and give the count already collected.

## Existing exports and n8n

Open the [salary ranges checker](https://mattbusel.github.io/salary-range-checker/) for a local CSV export. Paste only data you are authorized to handle. The checker runs in the browser without uploading the rows.

For n8n, download the JSON and import it in your workspace. The manual sample uses fictional records. Leave the HTTP node disabled until you have checked the inputs and cost, then select an n8n Header Auth credential for collection.

- [Find jobs with disclosed pay](https://raw.githubusercontent.com/Mattbusel/n8n-nodes-tensorust/main/workflows/linkedin-jobs-scraper.json)
