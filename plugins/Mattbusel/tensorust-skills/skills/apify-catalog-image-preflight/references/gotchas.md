# Costs and recovery

25 variant rows at $0.25 per 1,000 plus 25 files up to 10 MB at $2 per 1,000 total $0.05625 before starts. Larger files, change checks and retries can add fees. Use `maxFileSizeMb: 10`, `maxFiles` and a run spending cap. Skip the second Actor if there are no URLs.

Allow for per-run start charges and plan discounts. Read current prices in Console. A successful run can still contain only errors. Check the Output and Log tabs before reporting success.

A filtered row can mean the dimensions were unknown. Keep it separate from a confirmed thumbnail. Retry temporary errors only, replace 404 and 410 links, and ask the supplier to resolve access errors. A named store can reuse a previous result. For a fresh threshold audit use a fresh store.

On timeout, locate the existing run and check its status before retrying. If authentication fails, reconnect through Apify. If the spend cap stopped a run, mark the sample partial and give the count already collected.

## Existing exports and n8n

Open the [product images checker](https://mattbusel.github.io/shopify-image-checker/) for a local CSV export. Paste only data you are authorized to handle. The checker runs in the browser without uploading the rows.

For n8n, download the JSON and import it in your workspace. The manual sample uses fictional records. Leave the HTTP node disabled until you have checked the inputs and cost, then select an n8n Header Auth credential for collection.

- [Get Shopify variant images](https://raw.githubusercontent.com/Mattbusel/n8n-nodes-tensorust/main/workflows/shopify-products-scraper.json)
- [Measure images and build a ZIP](https://raw.githubusercontent.com/Mattbusel/n8n-nodes-tensorust/main/workflows/bulk-file-downloader.json)
