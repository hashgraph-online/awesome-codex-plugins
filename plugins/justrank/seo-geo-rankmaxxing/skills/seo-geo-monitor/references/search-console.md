# Search Console access

Free. The user needs to be an owner or user of the property.

## 1. Property

No property yet: open https://search.google.com/search-console, add a **Domain** property and put
the TXT record it shows into the DNS of the domain. Data starts collecting from verification.

## 2. Google Cloud project and OAuth client (once)

1. https://console.cloud.google.com: create a project, or pick an existing one.
2. APIs and Services, Library: enable **Google Search Console API** (and **Google Analytics Data
   API** if you also connect GA4).
3. APIs and Services, OAuth consent screen: fill in the app name and your email, add yourself as a
   test user.
4. Credentials, Create credentials, OAuth client ID, type **Desktop app**. Download the JSON file
   and keep it outside the repository.

## 3. Token

Install the Google Cloud CLI (https://cloud.google.com/sdk/docs/install), then:

```bash
gcloud auth application-default login \
  --client-id-file="$HOME/client_secret.json" \
  --scopes=https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/webmasters.readonly,https://www.googleapis.com/auth/analytics.readonly
export GSC_ACCESS_TOKEN=$(gcloud auth application-default print-access-token)
python3 <skill>/scripts/gsc.py sites
```

A plain `gcloud auth print-access-token` does not carry the Search Console scope.

The token lasts about an hour: run the `export` line again when you get HTTP 401. While the consent
screen is in testing mode, Google asks you to log in again after 7 days.

## Errors

| Response | Meaning |
|---|---|
| 401 | token expired or wrong: export a new one |
| 403, "quota project" | `export GSC_QUOTA_PROJECT=<your project id>` |
| 403, "API has not been used" | enable the API (step 2) |
| 403, "insufficient permission" | this Google account has no access to the property, or the property name differs: use the exact string from `gsc.py sites` |

## What the commands give

- `performance`: clicks, impressions, CTR, position. Data is usually 2 to 3 days late, dates are in
  Pacific Time, and the API returns top rows rather than every row.
- `performance --generative-ai`: only generative AI features of Google Search (AI Overviews, AI
  Mode). Available from 2026-05-18, without position.
- `inspect`: whether the address is indexed, the canonical Google chose, the last crawl. About 2000
  requests per property per day.
- `sitemaps`: submitted sitemaps, last read, errors and warnings.
