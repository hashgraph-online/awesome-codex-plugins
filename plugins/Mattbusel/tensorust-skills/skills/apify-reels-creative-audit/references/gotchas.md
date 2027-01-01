# Costs and recovery

Six detailed posts cost $0.009 in base post fees. Disable `creatorReport` for post rows alone, especially on recurring runs. Three MP4s cost $0.015 in base video fees. Covers, audio, carousel slides and creator reports can be separate billable events. Cap both runs independently.

Allow for per-run start charges and plan discounts. Read current prices in Console. A successful run can still contain only errors. Check the Output and Log tabs before reporting success.

When no eligible videos have play counts, report insufficient data instead of substituting photo likes. If the file fails, keep its ranking row and record the failure. Re-resolve an expired CDN link from its public post only when access is permitted.

On timeout, locate the existing run and check its status before retrying. If authentication fails, reconnect through Apify. If the spend cap stopped a run, mark the sample partial and give the count already collected.

## Existing exports and n8n

Open the [reels checker](https://mattbusel.github.io/reels-engagement-calculator/) for a local CSV export. Paste only data you are authorized to handle. The checker runs in the browser without uploading the rows.

For n8n, download the JSON and import it in your workspace. The manual sample uses fictional records. Leave the HTTP node disabled until you have checked the inputs and cost, then select an n8n Header Auth credential for collection.

- [Compare public Reels](https://raw.githubusercontent.com/Mattbusel/n8n-nodes-tensorust/main/workflows/instagram-posts-scraper.json)
- [Check approved clips](https://raw.githubusercontent.com/Mattbusel/n8n-nodes-tensorust/main/workflows/instagram-media-downloader.json)
