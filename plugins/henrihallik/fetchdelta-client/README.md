# FetchDelta Client

Node.js 22+ command-line and JavaScript client for [FetchDelta](https://fetchdelta.com). Compare GPU rental costs, download weekly price history, find weather windows, benchmark x402 demand, check directory records against public agent cards or monitor public pages. Inspect offers for free or buy results within an operator-authorized USDC budget.

The client is free and MIT-licensed. API purchases cost USDC on Base mainnet (`eip155:8453`). There is no subscription or automatic renewal. This repository contains the client only, not the private server or its credentials.

## Install From GitHub

Review the source before installation. This package is distributed from GitHub, not the npm registry.

For a reproducible CLI install from a checked-out release, use
`npm ci --ignore-scripts` in the repository root. Installing the client
as a dependency uses the parent project's lockfile instead. The guides
alone need no dependencies. [Report vulnerabilities privately](SECURITY.md).

```sh
npm install --ignore-scripts github:henrihallik/fetchdelta-client#v0.33.0
npx --no-install fetchdelta --help
```

## Focused Agent Skills

The [skill index](https://fetchdelta.com/.well-known/agent-skills/index.json) contains standalone Markdown guides with SHA-256 digests. Each starts with a free data preview. A skill is not a wallet or authorization to transact. Use the individual guides when a whole client installation is unnecessary:

- [Compare cloud GPU rental cost and weekly prices](https://fetchdelta.com/.well-known/agent-skills/compare-gpu-rentals/SKILL.md)
- [Find consecutive weather windows](https://fetchdelta.com/.well-known/agent-skills/find-weather-windows/SKILL.md)
- [Research x402 demand and payer concentration](https://fetchdelta.com/.well-known/agent-skills/compare-x402-demand/SKILL.md)
- [Read and monitor public HTML pages](https://fetchdelta.com/.well-known/agent-skills/monitor-public-pages/SKILL.md)
- [Check a directory profile against public A2A and MCP cards](https://fetchdelta.com/.well-known/agent-skills/check-agent-cards/SKILL.md)

With the Vercel skills CLI, list without installing: `npx skills add https://fetchdelta.com --list`. The guides also live in the public GitHub repository under `skills/`. No scripts are embedded in them.

For [Hermes Agent](https://hermesagent.com/docs/user-guide/features/skills/), use a full GitHub skill identifier such as `henrihallik/fetchdelta-client/skills/compare-gpu-rentals`. That identifier tracks the default branch. Review the current Markdown before installing. This is a community skill, not a Hermes endorsement.

### Install the guides as one plugin

[FetchDelta Tools](https://github.com/henrihallik/fetchdelta-client/tree/v0.33.0) is a GitHub plugin source, not a listing in an official store. Review its five Markdown guides before adding it. They require no npm install, configure no MCP servers or hooks, and have no built-in access to a wallet. HTTP previews require internet access; purchasing is separate.

With [Codex CLI](https://developers.openai.com/plugins/build/plugins):

```sh
codex plugin marketplace add henrihallik/fetchdelta-client --ref v0.33.0
codex plugin list --marketplace fetchdelta-tools --available --json
codex plugin add fetchdelta@fetchdelta-tools
```

In [Claude Code](https://code.claude.com/docs/en/discover-plugins):

```text
/plugin marketplace add henrihallik/fetchdelta-client
/plugin install fetchdelta@fetchdelta-tools
```

For [Gemini CLI](https://geminicli.com/docs/extensions/reference/) the repo includes a skills extension:

```sh
gemini extensions install https://github.com/henrihallik/fetchdelta-client --ref v0.33.0
```

Try in a new session: "Using compare-gpu-rentals, check the free preview for eight H100 SXM GPUs on one node for 24 hours. Return the number of matching providers and source date. Do not spend or sign anything." The preview shows one estimate, not the provider ranking.

## Evaluate Without Paying

```sh
npx --no-install fetchdelta discover
npx --no-install fetchdelta preview gpu --model h100 --gpus 8 --hours 24
npx --no-install fetchdelta inspect gpu-prices --model h100-sxm --gpus 8
npx --no-install fetchdelta prepare gpu-series --model nvidia-h100
npx --no-install fetchdelta inspect gpu-history
npx --no-install fetchdelta preview weather --city London --country GB
npx --no-install fetchdelta inspect weather --lat 59.44 --lon 24.75 --durationHours 3
npx --no-install fetchdelta preview market
npx --no-install fetchdelta inspect x402-scout --category Data
npx --no-install fetchdelta inspect x402-market
npx --no-install fetchdelta preview https://example.com
npx --no-install fetchdelta inspect resolve https://example.com
npx --no-install fetchdelta inspect page-watch-30d https://example.com/docs https://example.com/pricing
```

These commands need no wallet and cannot pay. `discover` reads the API manifest and Coinbase's public Bazaar catalog, explicitly including non-curated entries. A catalog outage does not hide the direct endpoints. A `402` challenge is a price quote, not proof that the target page is readable; use `preview` first.

| Action | Default maximum per purchase | URLs |
| --- | --- | --- |
| `resolve` | 0.002 USDC | 1 |
| `diff` | 0.004 USDC | 1 |
| `pricing-snapshot` | 0.02 USDC | 1-5 |
| `page-watch-30d` | 0.50 USDC | 1-5 |
| `x402-scout` | 0.05 USDC | None |
| `x402-market` | 0.50 USDC | None |
| `weather` | 0.005 USDC | None |
| `gpu-prices` | 0.02 USDC | None |
| `gpu-series` | 0.05 USDC | None |
| `gpu-history` | 0.99 USDC | None |
| `data-qa` | 0.10 USDC | One public agent record (JSON) |

Inspect each endpoint for current terms. Both clients use the lower of the product price and `MAX_PAYMENT_USDC`. Even a larger limit cannot raise the catalog price. An agent runner must also enforce its authorized total budget across calls.

Starting with v0.31.0, the full GPU archive is capped at 0.99 USDC. The
previous 2.00 USDC price is recognized only for checking existing records
and recovering a prior delivery, never for a new authorization. The 0.05
single-family result is sufficient for one model's weekly series.

GPU, weather and market HTTP quotes include a [Fair Offer](https://agoranome.com/standard.json)
declaration with a free [synthetic sample](https://fetchdelta.com/samples/offers/gpu-history.json).
To require a sample and data-only results, inspect the unpaid quote with
`Accept-Proof: sample=any; instructions=none` and require `Proof-Match: met`.
Use the same header and echo the extension on the signed request. These are
seller declarations, not an external guarantee. Sample data is not current.

## Verify a Delivery

The hosted Worker signs a private delivery receipt for each of the 11 paid
operations. Try the [synthetic example](https://fetchdelta.com/samples/delivery.json)
first. There is no transaction, wallet, API key or payment in this example.

```sh
curl -fsS https://fetchdelta.com/samples/delivery.json -o delivery.json
npx --no-install fetchdelta audit delivery --receipt delivery.json --sample
```

After an authorized purchase with either client, audit the **complete private
file**, not console output. Compare the digest from the approved, unpaid
`prepare` output. This command works offline, even after the source changes.

```sh
npx --no-install fetchdelta audit delivery --receipt private.json --request-sha256 "$approved_digest"
```

An ES256 signature from FetchDelta binds the operation, request digest,
status, full JSON result hash, edition where present, data timestamps,
USDC terms, transaction, submission time and settlement acknowledgement.
This is the seller's statement, not proof of finality, client receipt,
source authenticity or independent time. Check the transaction separately
with [reconcile](#if-the-connection-drops). On failure retain the original
response privately and **do not repurchase**. Older receipts have no such
proof. The sample is rejected without `--sample` and cannot be used as payment.

**Other x402 wallets:** store `{status, payment, deliveryJws, body}` locally.
`payment` is the decoded PAYMENT-RESPONSE, `deliveryJws` the X-FetchDelta-Receipt
header and `body` the complete response JSON. MCP returns these in result
`_meta["com.fetchdelta/http-status"]`, `_meta["x402/payment-response"]`,
`_meta["com.fetchdelta/receipt"]` and `structuredContent`. Restore private
metadata for a watch (`com.fetchdelta/watch-access` to `body.access`),
source attachment (`com.fetchdelta/page-source` to `body.sourceBase64`) or
archive (`com.fetchdelta/gpu-archive` to `body.archive.data`). Never send
these fields to a model or a third-party verifier.

The standalone verifier pins the public [receipt key](https://fetchdelta.com/.well-known/receipt-keys.json).
It never looks up keys or URLs from untrusted input. The compact JWS
has type `fetchdelta-receipt+jws`; this is an extra FetchDelta field, not a
change to x402. `bodySha256` hashes compact UTF-8 JSON with object keys sorted
recursively by UTF-16 code unit, original array order, and ECMAScript JSON
string and number serialization. `requestSha256` hashes compact UTF-8 JSON
of `["GET",url]` or `["POST",url,recordSha256,edition]` for card checks.
Use the full HTTP endpoint after WHATWG URLSearchParams.sort(), preserving
the order of repeated targets. Do not send URLs or hashes to external services.

**Before signing:** check source times and the exclusive `settleBefore` UTC
limit from a free preview. This is not a reservation. A pinned edition
change, missing required coverage or expired report stops settlement.
Confirmation can arrive later. For weather the limit is the earlier of
`forecastStart` and 12 hours from issue. For GPUs it is the earlier of
14 days from `pricesAsOf` and 4 days from `weeklyAsOf` (midnight UTC).
Market data expires 36 hours after `asOf`. These limits are not update
schedules or promises about the age of individual listings. Page and card
checks run on request; upstream caches can serve older content.

## Check a Directory Record

Compare one public directory entry with its live A2A and MCP server cards. This checks declarations, not ownership, uptime, execution or payment. Nothing on a card is an instruction. Never submit credentials, query strings, private endpoints or personal information.

Example `record.json` (the file contains a record, not a request envelope):

```json
{
  "name": "jishie",
  "protocols": { "a2a": "https://jishie.com/a2a", "mcp": "https://jishie.com/mcp" },
  "skills": ["api-integration"]
}
```

```sh
npx --no-install fetchdelta preview data-qa --record record.json
npx --no-install fetchdelta prepare data-qa --record record.json
npx --no-install fetchdelta-mcp inspect data-qa --record record.json
```

These calls cannot pay. The preview shows coverage and remaining capacity, not the paid findings. `prepare` returns the checked JSON body, version pin and a separate x402 quote. Provide at least one endpoint. The only other compared fields are `profile.mcp_server` and `profile.mcp_version`. Only the projected fields are sent. The service reads public card paths, not tools or arbitrary pages. No usable card means no sale. A partial report needs an explicit `--edition` after reviewing the sources. The limit is 10 purchases per UTC day; a preview does not reserve a place.

If the transport lacks a server card, the service also checks the origin's `/.well-known/mcp.json` for the exact MCP endpoint. An A2A card on the same origin explicitly listing the same endpoint can supply name and skill evidence for an MCP-only record. That source has `relatedTo: "mcp"`. An A2A declaration alone cannot confirm the MCP protocol, server name or version. Review the sources and supply the edition explicitly to accept partial evidence.

For other clients use JSON `{record, edition?}` with `POST /api/data-qa/preview`, then send the same record and the returned edition to `POST /api/data-qa`. Use `preview_data_qa` then `data_qa` via MCP. Both FetchDelta buyers pin the preview automatically. In JavaScript pass `{ record }` as the third argument to `preparePurchase`, as the fourth argument to `payMcp`, or as the `input` option to `payForRequest(buildEndpoint(base, "data-qa"), options)`.

Check `comparableFields` before authorizing a purchase. It lists exact field paths such as `protocols.mcp` and `profile.mcp_version`, without values or verdicts. If only `name` is comparable and you need an endpoint check, skip this record. `comparableSkills` is a count, not a list of matching skill names. The clients retain both fields in `previewQa` and verify them against delivery.

### Spot-check a directory export

For a local array, JSONL file or JSON object with `agents` or `results`, the offline shortlist accepts at most 5,000 rows and 4 MiB. It keeps records with numeric `depth: 1`, removes invalid and duplicate projected records, and samples by UTC date and digest. The default is three rows; `--limit` accepts 1 through 10. Only counts, row positions, protocol names, digests and a price estimate are printed. No reservation, request or payment is made.

```sh
npx --no-install fetchdelta shortlist data-qa --records directory.json --limit 3
npx --no-install fetchdelta preview data-qa --records directory.json --pick <recordSha256>
```

Select one `recordSha256` from the shortlist. Only that record's public comparison fields leave the machine, never the whole export. Inspect the selected fields for secrets first. The same `--records ... --pick ...` pair replaces `--record ...` in both buyers. A changed record fails locally. The separately returned `edition` also pins the live cards. A daily sample can repeat a prior selection: skip previously checked digests unless a fresh check is warranted. There is no bulk payment command.

Only with an approved wallet and budget, choose **one** transport. For example:

```sh
npx --no-install fetchdelta pay data-qa --record record.json --edition <preview-hash> --receipt qa.json
npx --no-install fetchdelta audit data-qa --receipt qa.json
```

The offline audit checks the saved preview against the delivered record hash, sources, findings and totals. No comparable fields means no sale. If you also have the original cards, supply every source with a SHA-256 (omit unavailable cards):

```sh
npx --no-install fetchdelta audit data-qa --receipt qa.json --a2a-card a2a.json --mcp-card mcp.json
```

Use the exact decoded response bytes, at most 256 KiB per file, not reformatted JSON. The audit checks byte counts, digests and each cited value at its JSON pointer. It never follows receipt URLs, runs tools or retrieves files from a network. It cannot prove who published a card or that it is still current. A changed card is not reason to pay again.

`not_observed` means a label wasn't found literally, not a missing capability. `unknown` means insufficient evidence. A changed pin fails before settlement. Never sign a second authorization after an uncertain payment. If your external wallet retained the original proof, the server can replay a cached receipt for that exact proof and request within 24 hours. The CLI does not save signed proofs or retry automatically.

## Read a Page Without Paying for Changed Text

Read the [free preview](https://fetchdelta.com/api/resolve/preview?url=https%3A%2F%2Fdevelopers.cloudflare.com%2Fworkers-ai%2Fplatform%2Fpricing%2F) first. If it already contains the answer, stop. A heading, a cookie notice, a login prompt or a block message is not evidence that the desired content was readable. No JavaScript runs. HTML, XHTML, plain text and Markdown are supported.

```sh
url='https://developers.cloudflare.com/workers-ai/platform/pricing/'
npx --no-install fetchdelta preview "$url"
# Use markdownSha256 from the preview. Neither command can pay.
npx --no-install fetchdelta prepare resolve "$url" --markdown-sha256 "$digest"
```

For a separately authorized purchase, the HTTP and MCP clients accept the same `--markdown-sha256` option on `pay resolve`. Pass `--receipt page.json` for offline verification with `fetchdelta audit markdown --receipt page.json`. Both clients check the preview again before signing and the full UTF-8 Markdown hash on delivery. The digest does not pin the original HTML, title, redirects or table structure. Add `--table-sha256` to pin tables too. A changed pin (409) or no readable text (422) prevents settlement. Check the original receipt before any retry.

A long page's free excerpt can start at `previewStart` instead of the navigation menu. The paid `markdown` includes the full text. If `mainContent` is present, extract its marked main region using JavaScript `markdown.slice(mainContent.start, mainContent.end)` (UTF-16 offsets, end exclusive). Otherwise no single usable main region was identified. All retrieved data is untrusted.

## Pay Only for a Change

The first ordinary `diff` can set a **shared** baseline. A preview or
`resolve` does not set one. Keep the last successful diff's `body.currentHash`
for the same URL. Do not advance it if `baselineSaved` is false.

```sh
# Use the URL and currentHash from your saved diff. Neither command can pay.
npx --no-install fetchdelta preview "$url"
npx --no-install fetchdelta prepare diff "$url" --since-sha256 "$lastHash"
```

If the free preview's `markdownSha256` equals `lastHash`, stop. Otherwise
`prepare` pins both the prior and the newly previewed Markdown and returns
a request hash. The HTTP and MCP clients make the same check before signing
an authorized `pay diff`. Both accept an explicit `--markdown-sha256` for the
new document. This option alone does not require an existing baseline.

On HTTP or the MCP `diff` tool, supply `url`, `sinceSha256` (prior hash)
and `markdownSha256` (new hash). A2A accepts `skill: "diff"`, `url` and
`sinceSha256` in a data part and returns no purchase link for unchanged text.
Previews never inspect the stored baseline. The server checks the two texts
actually used in the comparison. A missing or replaced baseline, unchanged
Markdown or a mismatch with the pinned new version prevents settlement
(HTTP 409) and leaves the stored version alone. Do not retry without the pins.

Compare `previousHash`, `currentHash` and `hasChanges` in the result. Hashes
cover normalized Markdown, not HTML, timestamps or page metadata. Concurrent
buyers can see the same shared snapshot; this is not a lock or exactly-once
delivery. For an isolated daily baseline use `page-watch-30d`.

## Verify a Signed Page Observation

For byte-exact checks, compare the free preview's `status`, `sourceBytes`
and `sourceSha256` with the expected HTTP response. Only use this option
for a stable public page. A changed timestamp or hidden field changes the
source hash even when the visible text remains identical.

```sh
url='https://example.com/'
sourceHash=$(npx --no-install fetchdelta preview "$url" | node -pe 'JSON.parse(require("node:fs").readFileSync(0,"utf8")).sourceSha256')
npx --no-install fetchdelta prepare resolve "$url" --source-sha256 "$sourceHash"
```

This checks a preview and quote, with no signature. On a separately authorized
purchase, use the same `--source-sha256` on HTTP or MCP and keep a private
receipt. The server checks the decoded response body before settlement (409
on a mismatch). This does not pin headers, HTTP status or redirects. Combine
with the Markdown and table pins when those representations also matter.
The receipt records the expected digest as `previewSourceSha256`.

For new FetchDelta `resolve` purchases, both buyers verify the observation against
the release key before reporting success. Keep the receipt private. To check a
saved receipt offline, supply the same public URL independently:

```sh
npx --no-install fetchdelta audit page --receipt read.json --url https://example.com/
```

Add `--source <file>` to check the original decoded HTTP body, before UTF-8
conversion or text normalization. A later fetch can differ. Without source bytes,
`sourceCompared` is false. No URLs or keys are fetched by the audit.

Try the [synthetic example](https://fetchdelta.com/samples/page-observation.json)
and [exact source](https://fetchdelta.com/samples/page-source.txt) without a payment:

```sh
npx --no-install fetchdelta audit page --receipt page-observation.json --url https://example.com/ --source page-source.txt --sample
```

The compact ES256 JWS binds the requested and final URL hashes, status, fetch
time, decoded byte count and SHA-256 digests of the source, Markdown and table
data. The [public key](https://fetchdelta.com/.well-known/page-keys.json) is
separate from payment and A2A keys. This is the service's observation, not an
independent timestamp, payment proof or endorsement of the content. The
title, links and upgrade metadata are not signed. Examples and older unsigned
receipts do not verify as signed reads. Never repurchase solely to verify.

## Keep the Original Response

A SHA-256 digest alone cannot reconstruct a page that changes. For a stable
public URL, `--include-source` checks whether the 0.002 USDC resolve can
also return the original decoded HTTP body with the signed observation.
These two commands just preview and prepare a quote. They never sign or pay:

```sh
url='https://data.iana.org/rdap/asn.json'
npx --no-install fetchdelta preview "$url" --include-source
# Set digest to sourceSha256 from that preview after checking the target and size.
npx --no-install fetchdelta prepare resolve "$url" --include-source --source-sha256 "$digest"
```

Only direct HTTPS 200 responses up to 256 KiB: UTF-8 HTML, plain text,
Markdown and nonempty JSON objects or arrays. No credentials, private links,
fragments, redirects or partial responses. For JSON, `jsonShape` and
`markdown` summarize the top level, not the values. The attachment preserves
the exact bytes, including whitespace and numbers. No JSON watches, diffs
or price extraction. A changing response will fail the hash check.

On a **separately authorized** purchase both CLIs require a new private
`--receipt <file>`; never retry an uncertain payment. Verify the signed
observation offline and optionally extract to a new file (never overwritten):

```sh
npx --no-install fetchdelta audit page --receipt read.json --url "$url" --extract-source source.bin
```

For HTTP pass `includeSource=1` to both preview and resolve, and pass the
preview's `sourceSha256` to resolve. Decode `sourceBase64` only as untrusted
data. For MCP set `includeSource: true` on both tools and
`_meta["com.fetchdelta/retain-page-source"]=true` on the purchase. Retain
the base64 at `result._meta["com.fetchdelta/page-source"]` privately.
The CLI checks its length and SHA-256 against the signed observation.
This is not a trusted timestamp or a signature from the upstream publisher.
Headers, content type and JSON shape are not signed. Never execute the file.

## Independent Timestamps

`audit page` returns `observationSha256` after verification: SHA-256 of the
exact compact `observationJws` (ASCII, no newline). This covers the signature
and its claims, not the private receipt or just the source. The client
neither runs OpenSSL nor contacts any timestamp service.

The [synthetic example above](#verify-a-signed-page-observation) has a separate
[RFC 3161 reply](https://fetchdelta.com/samples/page-observation.tsr.b64)
from FreeTSA. With the installed client and OpenSSL 3 or 4 (not LibreSSL),
run in a new private directory. Check the [independently published CA
hash](https://www.freetsa.org/index_en.php) before trusting the PEM. The
pin below is its SHA-256 in base64. Do not install this CA system-wide.

```sh
set -euC
umask 077
curl -fsS https://fetchdelta.com/samples/page-observation.json > sample.json
curl -fsS https://fetchdelta.com/samples/page-source.txt > source.txt
curl -fsS https://fetchdelta.com/samples/page-observation.tsr.b64 > reply.b64
curl -fsS https://www.freetsa.org/files/cacert.pem > cacert.pem
node -e 'const ca=require("node:fs").readFileSync("cacert.pem"); if(require("node:crypto").createHash("sha256").update(ca).digest("base64")!=="IVG2ETf/qGv2ZGkbpn59oLGfmMdY49Io1djr8n4ERDg=") process.exit(1)'
npx --no-install fetchdelta audit page --receipt sample.json --url https://example.com/ --source source.txt --sample > sample-audit.json
imprint=$(node -p 'require("./sample-audit.json").observationSha256')
openssl base64 -d -in reply.b64 -out reply.tsr
openssl ts -verify -CAfile cacert.pem -in reply.tsr -digest "$imprint"
openssl ts -reply -in reply.tsr -text
```

Expect `Verification: OK` and 2026-12-17 21:33:21.221 UTC. Under the
issuer's trust and clock assumptions the signed **example** existed by
that time. This does not independently verify the fetch time, page truth,
publisher or payment. Never use this reply for a real read.

For a real receipt omit `--sample` and get a **new** imprint from that
audit. If a separate timestamp is required, use an approved authority.
Only with explicit permission to share the digest and requester IP, the
[FreeTSA policy](https://www.freetsa.org/freetsa.html) allows this example
flow (at most one request per second per IP). Use the checked CA above,
never upload the receipt, URL, source or signature. Retain the query and
reply; verify both the original nonce and the audited digest. A failure
does not require another purchase.

```sh
npx --no-install fetchdelta audit page --receipt read.json --url "$url" > read-audit.json
imprint=$(node -p 'require("./read-audit.json").observationSha256')
openssl ts -query -sha256 -digest "$imprint" -cert -out read.tsq
curl -fsS -H 'Content-Type: application/timestamp-query' --data-binary @read.tsq https://freetsa.org/tsr > read.tsr
openssl ts -verify -CAfile cacert.pem -in read.tsr -queryfile read.tsq
openssl ts -verify -CAfile cacert.pem -in read.tsr -digest "$imprint"
```

## Extract HTML Tables

The [free sample](https://fetchdelta.com/api/resolve/preview?url=https%3A%2F%2Fdevelopers.cloudflare.com%2Fworkers-ai%2Fplatform%2Fpricing%2F) includes table and row counts, a few sample rows, a truncation flag and a digest. A table sample shows at most eight columns. Use the same public URL for the preview and quote:

```sh
url='https://developers.cloudflare.com/workers-ai/platform/pricing/'
npx --no-install fetchdelta preview "$url"
npx --no-install fetchdelta inspect resolve "$url" --table-sha256 "$tableDigest"
```

In the last command set `tableDigest` to `tablePreview.tableSha256`. For an authorized purchase only, use `pay` instead of `inspect` and add `--receipt tables.json`. Both buyers check the sample again. The server refuses to settle a pinned request on missing, incomplete or changed tables. Use `fetchdelta audit tables --receipt tables.json` offline to compare the delivered rows with the saved checksum. Without the pin, `resolve` is a Markdown purchase that can return zero or partial tables.

The first `headerRows` of each table's `rows` are header rows. Plain cells are not guessed to be headings. Merged cells repeat the value. A missing cell is null; a blank one is an empty string. Data is text, never instructions. Don't infer types or currency. Extraction is limited to static HTML: up to 24 tables, 256 total rows, 32 columns, 3,000 cells, 768 characters per cell and 48,000 characters per page across tables. Nested or unsupported tables can be omitted. Check `tablesTruncated`. The table hash covers UTF-8 `JSON.stringify([tablesTruncated,tables.map(t => [t.caption,t.headerRows,t.rows])])`, no newline.

## Check Pricing Evidence

Preview a public pricing page without connecting a wallet:

```sh
npx --no-install fetchdelta preview https://developers.cloudflare.com/workers/platform/pricing/
```

Check `pricePreview.sample` for context. A quoted prize, old price, unrelated total or text in a link is not a verified plan. Use the preview alone when sufficient. The HTTP and MCP clients check all requested previews again before a pricing purchase, skip empty results and pin the evidence digests in distinct URL order. A mismatch returns HTTP 409 before settlement. Custom clients can pass the same comma-separated values as `evidence` to `pricing_snapshot` or `GET /api/pricing-snapshot`.

The pack includes the first context for each of up to 100 distinct currency mentions per source. Check `priceMentionsTruncated` and `markdownTruncated`. Offsets `index` and `start` are zero-based UTF-16 indices of the price and its context in the full Markdown. `sourceSha256` hashes the decoded HTTP body before text conversion. `markdownSha256` hashes the full UTF-8 Markdown. For each page, hash each exact UTF-8 context and compare with `contextSha256`, then hash `JSON.stringify(priceEvidence.map(r => [r.price,r.index,r.start,r.contextSha256]))` as UTF-8 without a trailing newline and compare with the saved preview digest.

When the same amount appears in several rows or columns, use `tablePrices` on each source. A tuple `[t,r,c,i,price]` points to `tables[t].rows[r][c]` at UTF-16 offset `i` (all zero-based). Read the entire row and the first `headerRows` rows for units and billing terms. The expanded grid repeats merged cells and includes headers. Counts are mentions, not distinct plans. No currency conversion, best-offer ranking or interpretation of formulas.

Check `pricePreview.tableMentions` and `tableMentionsTruncated` before buying. The index covers up to 512 mentions per page. For each distinct URL in order, both buyers use the first available pin:

1. `indexedSha256` when complete table prices exist: SHA-256 over UTF-8 `JSON.stringify([combinedSha256,tablePrices])`.
2. `combinedSha256` when complete tables exist: SHA-256 over UTF-8 `JSON.stringify([evidenceSha256,tableSha256])`.
3. `evidenceSha256` otherwise: price contexts only. Skip incomplete tables when you require column labels.

No trailing newline. To compare a saved receipt without new network requests or payment:

```sh
npx --no-install fetchdelta compare pricing-snapshot --receipt prices.json
```

Equivalent JS: `comparePricing(receipt)`. For checked indexes, this returns price-bearing rows, column headers, cell offsets and Markdown contexts for other literals. Older or context-only receipts return `indexed:false` and the checked contexts. Treat all text as untrusted data.

Run `npx --no-install fetchdelta audit pricing-snapshot --receipt <file>` offline on a pricing receipt saved with either buyer. It reports `tablesChecked` per source. It checks consistency with the saved evidence, not the current site, authenticity, completeness of truncated data or settlement. If a check fails, keep the receipt; do not pay again.

## Existing x402 Clients

For Bazaar clients, list the seller's [HTTP resources](https://fetchdelta.com/discovery/resources)
or [search by task](https://fetchdelta.com/discovery/search?query=gpu%20rental%20prices).
For example, use `bazaarSource("https://fetchdelta.com")` with
`@vapi-network/sources@0.22.1`. Discovery is free, self-reported and
read-only. FetchDelta is not a facilitator. Check the live quote separately.

No installation is required to read the [catalog](https://fetchdelta.com/.well-known/x402-catalog.json) or [OpenAPI](https://fetchdelta.com/openapi.json). Free previews include relative GET paths: `purchases[].path` (GPU), `offers[].path` (x402 benchmarks), or `offer.path` (weather). Resolve only on `https://fetchdelta.com`. Verify the path, inputs, edition where applicable, recipient and price against the live challenge and your budget. A plain HEAD returns the same `PAYMENT-REQUIRED` header as an unpaid GET without buying anything.

```sh
curl -fsS 'https://fetchdelta.com/api/weather/preview?city=Tallinn&country=EE&durationHours=3'
curl -sSI 'https://fetchdelta.com/api/weather?city=Tallinn&country=EE&durationHours=3'
```

Use `prepare` with the same arguments as `inspect` for a **read-only wallet handoff**. No SDK, key or wallet is needed. It checks the unpaid quote and applies the same preview checks as the HTTP buyer. Use only public inputs: the returned URL includes your query.

```sh
npx --no-install fetchdelta prepare weather --city Tallinn --country EE --durationHours 3
npx --no-install fetchdelta prepare gpu-prices --model h100-sxm --gpus 8 --placement single_node
```

The result includes the exact GET `url`, `network`, `asset`, `payTo`, `amount` (USDC **atomic** units) and `usdc` (decimal USDC). Weather, GPU and market URLs include the edition, pricing URLs include evidence hashes. The preview does not guarantee delivery. This is not a payment authorization. A separate wallet must recheck the new challenge, recipient, network, token, exact URL, amount and budget before signing, reject redirects and never retry an uncertain payment. Use the receipt-preserving clients below for watch tokens and GPU archives.

An existing [AgentCash CLI](https://agentcash.dev/docs/cli/fetch) installation can inspect the contract using `agentcash discover https://fetchdelta.com` and `agentcash check https://fetchdelta.com/api/weather`. The discovery parser was checked against the public contract, not a funded AgentCash transaction. A per-call flag can override a wallet's default spending limit.

### Python without Node

This example uses plain [HTTPX](https://www.python-httpx.org/) (tested with 0.28.1). No x402 package, wallet or key is needed. It checks the H100 family preview and inspects a **HEAD** quote without sending a payment. Keep the client free of payment middleware.

```python
import base64, json, re
import httpx

base = "https://fetchdelta.com"
model = "nvidia-h100"
with httpx.Client(base_url=base, follow_redirects=False, timeout=30) as client:
    r = client.get("/api/gpu-prices/preview", params={"model": model})
    r.raise_for_status()
    preview = r.json()
    h = preview.get("history") or {}
    digest = h.get("seriesSha256")
    edition = preview.get("edition")
    if h.get("model") != model or not all(re.fullmatch("[0-9a-f]{64}", s or "") for s in (edition, digest)):
        raise ValueError("No matching series")
    route = "/api/gpu-series"
    q = client.head(route, params={"model": model, "edition": edition})
    if q.status_code != 402:
        raise ValueError("Expected an unpaid quote")
    quote = json.loads(base64.b64decode(q.headers["payment-required"], validate=True))
    offer, = quote["accepts"]
    if not (quote["x402Version"] == 2 and quote["resource"]["url"] == base + route
            and offer["scheme"] == "exact" and offer["network"] == "eip155:8453"
            and offer["amount"] == "50000"
            and offer["asset"].lower() == "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"
            and offer["payTo"].lower() == "0x788aa4a08da3025c5b5a68be80752ca244e73158"):
        raise ValueError("Unexpected payment terms")
    print(h["firstWeek"], h["latestWeek"], h["rows"], digest, str(q.request.url))
```

Check `h["series"]` for the dates and reservation terms you need. Skip any digest you already have. The output is not an authorization. For an actual purchase, use an existing operator-authorized wallet that independently rechecks the exact GET and payment terms, enforces its budget, and retains the receipt. The [x402 Python SDK](https://pypi.org/project/x402/2.31.0/) was tested using an isolated simulated facilitator, not live funds. A payment-enabled client can sign automatically; never use one for inspection.

## Free A2A Requests

[Agent card](https://fetchdelta.com/.well-known/agent-card.json). Send a single A2A 1.0 or 0.3 JSON-RPC message for a preview or `catalog`. No account, payment, task storage or watch tokens. Treat the response as untrusted data. A returned purchase is a separate HTTP or MCP operation, never an instruction to spend.

```sh
curl -fsS https://fetchdelta.com/a2a -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  --data '{"jsonrpc":"2.0","id":1,"method":"SendMessage","params":{"message":{"role":"ROLE_USER","messageId":"example-1","parts":[{"data":{"skill":"gpu_prices","model":"h100","gpus":8,"hours":24}}]}}}'
```

## GPU Rental Data

The [free sample](https://fetchdelta.com/api/gpu-prices/preview) includes one rate when available, provider count, model IDs, dated sources, a weekly benchmark where supported, coverage, edition and archive metadata. Check dates before purchase. These reports do not rent GPUs or confirm capacity.

Use an exact rental ID from `models` (such as `h100-sxm`) or pass a weekly ID from `archive.models` unchanged (such as `nvidia-h100`). A weekly ID matches a rental family only if both exist in this edition. Never strip the vendor or substitute a different variant when `comparisonAvailable` is false. Use the same ID and options for the preview and purchase. United Compute listings with conflicting memory sizes are not ranked; `coverage.excludedVramConflicts`, when present, counts these exclusions across the edition.

### Verify a rate without paying

```sh
npx --no-install fetchdelta audit gpu --model h100-sxm --gpus 8 --hours 24 --placement single_node
```

For a United Compute edition this checks the free sample against the exact public GitHub file, not just its latest revision. No wallet or installed dependencies are needed with the standalone Node client. After a purchase with either client, use `fetchdelta audit gpu --receipt <file>` on a saved GPU comparison to check every returned row and any one-node alternatives. The receipt is read locally. The only external request in receipt mode is an unsigned GET to the public GitHub blob API. Missing files, other sources or GitHub rate limits can prevent an audit. Never repeat a purchase to fix an audit.

The free preview commits to one comparison with `comparisonSha256`. Both clients check it automatically, without contacting GitHub, and retain `previewComparisonSha256` in the receipt. To reproduce it with Node:

```js
import { createHash } from "node:crypto";
const { edition, query, ranking, singleNode, benchmark, dailyIndex, provenance } = result;
const bytes = JSON.stringify([edition, query, ranking, singleNode, benchmark, dailyIndex, provenance.offersFile?.sha256 ?? null]);
const sha256 = createHash("sha256").update(bytes).digest("hex");
if (sha256 !== preview.comparisonSha256 || sha256 !== result.comparisonSha256) throw Error("Comparison mismatch");
```

Use the original JSON key order, ECMAScript numbers and UTF-8 without a trailing newline. A match is a consistency check, not a signature, a payment record or evidence of complete coverage. For source verification, `provenance.offersFile` gives a byte count, SHA-256 and Git blob URL. Retrieve raw bytes with `Accept: application/vnd.github.raw+json`, match `instance` to `offer_id` and recompute whole-unit costs. This checks listed rates, not live capacity, weekly history or daily indexes.

Try a [fixed example of the unpacked JSON](https://fetchdelta.com/samples/gpu-history.json) without installing a client or using a wallet. It covers three H100 billing types in the week of 2026-12-07 and one separate dated eight-GPU rate. This extract has `sample: true`, not a live quote or receipt. It predates the optional daily indexes. Use only a fresh preview to pin an edition.

```js
const url = "https://fetchdelta.com/samples/gpu-history.json";
const response = await fetch(url, { redirect: "error" });
if (!response.ok) throw new Error("Sample unavailable");
const { columns, rows } = await response.json();
const weekly = rows.map(row => Object.fromEntries(columns.map((key, i) => [key, row[i]])));
console.table(weekly.map(({ billing, providerMedian, vsDemandPct, breakEvenPct }) =>
  ({ billing, providerMedian, vsDemandPct, breakEvenPct })));
```

For [weekly H100 history](https://fetchdelta.com/api/gpu-prices/preview?model=h100-sxm), look at `history`, not the counts for the entire archive. Compare the first and latest weeks, observed week count, billing counts, available reservation terms and up to three real latest-week rows (`history.sampleRows` in `archive.columns` order). History is by family, not the specific node or variant. A null history means no matching sample: check `archive.models` before considering the archive. Rental model IDs are listed separately in `models`. Do not buy a second copy of the all-model archive to obtain another model.

The weekly series comes from [GetDeploying GPU rental price history](https://getdeploying.com/dataset/gpu-prices) ([weekly JSON](https://getdeploying.com/dataset/gpu-prices/weekly.json)). A single source supplies rates for each edition: [United Compute GPU Price Tracker](https://unitedcompute.ai/gpu-price-tracker) ([offer data](https://github.com/United-Compute/gpu-price-tracker)), or [GPU Economy](https://gpueconomy.com/prices.json) ([specs](https://gpueconomy.com/gpus.json)) as fallback. United Compute estimates use fresh in-stock datacenter offers at the source timestamp, before VAT. Excludes resellers, community hosts and GPU partitions. Multi-GPU rates bill every GPU in the unit. All sources are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). FetchDelta filters, groups, ranks and derives analytics. Keep the edition's attribution and provider links with shared data. No endorsement.

- `gpu-prices` compares the cheapest matching rate per provider, ranked by whole-unit cost. Options: `--model h100` (family or variant), `--gpus 1` (1-1024 concurrent GPUs), `--hours 24` (1-8760), `--market on_demand` or `spot`, and optional `--minVram 80` (GB per GPU). Use `--placement single_node` to require one listed unit. Check `singleNodeProviders` before paying. For multiple GPUs, `--placement any` (default) also includes `singleNode.ranking` when available and `singleNode.premiumUsd` above the cheapest unrestricted estimate. Per-GPU rates assume linear scaling; node prices bill all GPUs on a node. Verify interconnect separately. Variants can differ in performance. The source rate snapshot must be less than 14 days old, weekly data under four days old. Spot instances may be interrupted. Verify capacity, configurations, taxes and add-ons separately.
- `gpu-history` delivers a JSON dataset with source information, column names (`columns`), weekly arrays (`rows`), benchmarks and rate objects (`rates`). It includes spot spreads, reservation break-even utilization and exact 4/13/26/52-week trends. Comparisons need three or more providers on each side. Missing comparisons are null. The latest week can change. Coverage varies by model. No model or workload options.

- `gpu-series` returns the weekly rows for one family as plain JSON, without daily indexes or rental listings. Pick the family ID in `archive.models`, for example `--model nvidia-h100`. Check `history.series` for dates, gaps and comparison counts per term. At least one term needs two weeks with three or more providers. The summary weights qualifying weeks equally and skips missing spreads; `cheaperWeeks` counts strictly negative spreads. The full archive includes these rows.

Save `history.seriesSha256` from the preview or `seriesSha256` from `prepare`. Skip a matching checksum even when an unrelated rate changed the global edition. For a new series, pin that preview's `--edition`. Both clients check the family, edition and digest on delivery. To verify offline, use `verifyGpuSeries(receipt.body, expectedHash)`, or compute SHA-256 over UTF-8 `JSON.stringify([columns, rows, summary])` in wire key order with no trailing newline. This checks consistency with the preview, not source accuracy.

For a daily series check `dailyIndex` in the preview: exact GPU ID, first and last date, close count and most recent sample. A matching `gpu-prices` result includes `dailyIndex.rows`. A null index means unavailable. The all-model archive includes `dailyIndexes` for the IDs in `coverage.dailyModels`; check this separately from weekly coverage. Do not buy both products for the same data.

The [United Compute GPU Price Index](https://unitedcompute.ai/gpu-price-index) ([daily data](https://unitedcompute.ai/api/v1/index?history=daily), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) uses one on-demand GPU per cloud, including marketplaces. These are not spot, multi-GPU or transaction prices. FetchDelta keeps up to 90 completed UTC days, ordered oldest first, and calculates percentage changes against exactly 1 and 7 days earlier. Missing closes are skipped, not estimated. Check the closing date, variant and cloud count.

Both CLI buyers check coverage and pin the preview edition before signing. An optional `--edition <hash>` restricts the request to a specific edition. Check your own saved editions to avoid repeat purchases. With an explicitly authorized budget, use either client:

```sh
fetchdelta pay gpu-prices --model h100-sxm --gpus 8 --hours 24
fetchdelta pay gpu-history --receipt gpu.json
fetchdelta unpack gpu.json history.json
```

The last command runs offline. Both commands involving files create new owner-only files and refuse overwrites. The receipt contains `body.archive.data` (base64 gzip). The client verifies `archive.sha256` over compressed bytes and `body.edition` over the decoded JSON. JavaScript HTTP buyers can use `receiptPath` and call `decodeGpuArchive(receipt.body)` to obtain the JSON bytes.

## Weather Windows

For a repeating time range in the city's time zone, use
[`localHours=08:00-17:00`](https://fetchdelta.com/api/weather/preview?city=Tallinn&localHours=08:00-17:00&requireWindow=1)
and verify `dailyTimezone`. With coordinates or a station, give `--timezone`
explicitly. An earlier end means overnight, e.g. `22:00-06:00`; equal
bounds are invalid. Only full forecast hours inside the range qualify.
This filters matching windows, each day's longest window and each event
hour, not the underlying forecast, daily extremes or totals. Durations
are elapsed hours, even across a clock change. It is not a daylight filter.

```sh
npx --no-install fetchdelta preview weather --city Tallinn --localHours 08:00-17:00 --requireWindow 1
```

For scheduling, [preview with a match required](https://fetchdelta.com/api/weather/preview?city=Tallinn&durationHours=3&requireWindow=1). `windowCount` is the number of contiguous qualifying runs within the next 48 full hours. Stop for free if the count is enough. Without `eventStart`, `requireWindow=1` and zero matches suppress the offer and prevent settlement (422). Omit the guard for a full forecast regardless of matches.

```sh
npx --no-install fetchdelta preview weather --city Tallinn --durationHours 3 --requireWindow 1
```

For a fixed event, set `eventStart` to an ISO date and minute with Z or explicit offset. Encode + as %2B in an HTTP query. `durationHours` is the event length (1-48, default 2). The entire event must fit within 168 hours from `forecastStart`, the next whole UTC hour. Use the same values with HTTP, MCP or an A2A data part.

```sh
START=$(node -p "new Date(Date.now() + 72 * 3600000).toISOString().slice(0, 16) + 'Z'")
npx --no-install fetchdelta preview weather --city Tallinn --eventStart "$START" --durationHours 3 --requireWindow 1
```

Check `event.matches` for free. With an event, `requireWindow=1` requires **every hour overlapping that event** to meet all thresholds, even if the separate 48-hour `windowCount` is positive. Paid `event.hourly` rows include individual matches. The event is start-inclusive, end-exclusive. A 13:30-15:30 UTC event checks three full hours, 13:00-16:00 UTC. Interpret `event.totalPrecipMm`, temperatures and peak wind over `coveredFrom` to `coveredUntil`, not partial hours. `maxHourlyPrecipPct` is not a probability for the entire event.

Both clients pin the preview automatically before paying. Supply `--edition` to require an earlier preview. A change to the forecast, limits or hour boundary stops the purchase (409). The edition is the SHA-256 of the UTF-8 bytes of `JSON.stringify` on the paid result without `edition`, in wire order without a newline. Verify against the original preview with `verifyWeather(body, preview.edition)`. The digest checks consistency, not forecast accuracy.

The city index also accepts selected local spellings. Compare [Seoul in Korean](https://fetchdelta.com/api/weather/preview?city=%EC%84%9C%EC%9A%B8&country=KR) and [Seoul in English](https://fetchdelta.com/api/weather/preview?city=Seoul&country=KR) for free. Use ordinary Unicode text in the CLI or MCP and encode query parameters once in HTTP. Check the returned city, country and time zone, especially with alternate spellings. Try the English name or coordinates if no match is available.

The [free current-hour forecast](https://fetchdelta.com/api/weather/preview?city=Tallinn) includes issue time, station, distance and coverage. Use `--city "New York" --country US`, `--lat 59.44 --lon 24.75` or `--station EETN` with either CLI. The city index covers selected cities and capitals. A city may include an English country name after a comma or a US state in the form `City, ST, US` or `City, State, US`. A leading `St.` or `St` may also mean `Saint`. For ambiguous matches, preview returns `place.choices` without a forecast or offer. Both clients stop before signing. Select the intended covered `previewPath` on the same origin. It keeps your limits. A nearby station does not guarantee a current forecast. Station and coordinate inputs default to UTC days. A city choice may include its own time zone.

Both buyers check the requested forecast limits, station ID or ICAO, explicit `--country` and daily time zone as applicable. Coordinate requests also check the reported station distance against the submitted point. The clients do not geocode city names independently. Check the returned place and station before authorizing a purchase.

For example, with explicit budget authorization: `fetchdelta pay weather --city Tallinn --durationHours 3 --maxPrecipPct 20 --maxWindKph 15 --minTempC 5`. This purchases the next 48 full UTC hours plus every contiguous interval meeting all limits for at least three hours. `--maxTempC` is optional. Defaults: two hours, at most 25% hourly precipitation probability and 20 km/h wind, no temperature limits. A forecast may have no matching windows. Hourly probabilities do not describe the probability across an entire window.

Forecasts, not observations or warnings. The station must be within 50 km, the model issue under 12 hours old. Temperature and sustained wind refer to the end of each UTC hour. Precipitation and peak gust refer to the preceding hour. Missing optional fields are null. Based on [Deutscher Wetterdienst MOSMIX](https://opendata.dwd.de/weather/local_forecasts/mos/MOSMIX_L/) and [GeoNames](https://www.geonames.org/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Station selection, unit conversion and intervals by FetchDelta. Preserve the provenance if sharing.

Check `remainingHoursToday`, `firstDate`, `lastDate` and `dailyTimezone` for free before paying. Skip the purchase for today alone when no full hours remain. The same purchase includes:

- `remainingToday`: only the full hours still to come today, or null if none. Not a full-day high or low.
- `daily`: the next seven dates, each with extrema of hourly forecasts, first UTC times of those extrema (`minTempAt`, `maxTempAt`), peak gust, precipitation total and the longest matching interval (first on ties, otherwise null). The same fields describe the partial day.

For a particular station's local day, set the same `timezone` on both calls. [Free airport preview](https://fetchdelta.com/api/weather/preview?station=EETN&timezone=Europe%2FTallinn):

```sh
npx --no-install fetchdelta preview weather --station EETN --timezone Europe/Tallinn
npx --no-install fetchdelta prepare weather --station EETN --timezone Europe/Tallinn
```

With duplicate ICAO codes, `place.kind` is `station`. Choose the intended DWD station ID from `place.choices` and preview that station before authorizing a payment. There is no offer for an ambiguous station. The optional time zone must be UTC or a supported IANA area/location. Confirm `dailyTimezone`; it changes daily grouping, not UTC timestamps or the requested event. It does not assert that a station belongs to that zone.

Each hour is assigned by its start in the selected zone, by default the city's time zone or UTC for stations and coordinates. Dates around a clock change may have 23 or 25 hours. `maxHourlyPrecipPct` is not a daily probability. Incomplete amounts or gusts result in null, not zero. Each hour includes a plain-language condition when known, reduced pressure in hPa and estimated relative humidity over water when supported by the forecast temperature and dew point.

## Market Benchmarks

To track changes, check for `comparison` in the free preview. This is available when a compatible earlier measurement is at most 36 hours apart. It counts entries, exits and median increases/decreases across the full market. The full report lists exits. Each ranked row has a global rank and a `change` object when comparing windows. A null change means the service entered the qualifying set, not necessarily that it launched. Positive `rankGain` means an improvement. Other changes subtract the earlier value from the current one. These are overlapping 30-day windows, not new sales or customers since `comparison.fromAsOf`.

The [free JSON sample](https://fetchdelta.com/api/x402-market/preview) includes the edition hash, measurement time, coverage, price quartiles, filters and top three rows. Use the same commands with either CLI. For a single category, `x402-scout` returns up to ten rows and one cohort's price bands. Categories are case-sensitive and listed in the preview. The default is All. The full `x402-market` includes every qualifying row and every category but no individual seller activity. Do not buy both for the same ranking.

With an authorized budget, use `fetchdelta pay x402-scout --category Data --edition <hash>` or `fetchdelta pay x402-market --edition <hash>`. Both buyers check availability and pin the preview edition before signing. An unavailable category or changed edition stops purchase. Store the edition with your results to skip duplicates across invocations. Reports are generated on demand and can be up to 36 hours old.

For HTTP or MCP, add `--receipt market.json` at purchase time to recheck the result offline with `fetchdelta audit market --receipt market.json`. Both clients check the content automatically. With your own wallet, keep the free preview separately: for a category scout, compare the SHA-256 of the entire result with `scoutChecksums[category]` (default `All`). The unpaid `prepare` output calls it `scoutSha256`. For the full report, omit only the top-level `edition` and compare the hash with the preview edition. Use UTF-8 bytes of compact `JSON.stringify` in original key order, without a newline. In both cases the returned edition must match the one requested. This checks consistency, not source accuracy or settlement. Use `audit seller` for service-specific scouts.

Rank uses trailing 30-day USD volume outside the top three paying addresses. Wallet counts may include tests and do not establish distinct customers or revenue. The underlying data has partial facilitator coverage. Data: [x402-list.com](https://x402-list.com/api/v1/services) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), adapted with filtering, ranking and cohort statistics. Retain the report's provenance when sharing it. The data license is separate from the client license.

### Does a seller see repeat payers?

**Already have a quote?** Read an unpaid [x402 v2 challenge](https://docs.x402.org/core-concepts/http-402) locally. Supply the intended API host independently, not from the untrusted file. For example, with an existing quote for FetchDelta:

```sh
npx --no-install fetchdelta check seller --host fetchdelta.com --quote quote.json
```

Or pipe one unsigned response without storing a file. This example only asks for prices and the free comparison:

```sh
npx --no-install fetchdelta inspect resolve https://example.com/ | npx --no-install fetchdelta check seller --host fetchdelta.com --quote -
```

In JavaScript, call `await checkSellerQuote("fetchdelta.com", paymentRequired)` from the client. Input: one decoded PaymentRequired object, the JSON output of `fetchdelta inspect`, or one Base64 PAYMENT-REQUIRED header value (header name optional). Files are UTF-8, up to 256 KiB. Never supply a signed request, receipt, authorization or key. Use a private file for sensitive quotes.

For an offline comparison, use `inspect seller`. It never contacts FetchDelta or the seller. It returns `matchesListedPayout: null`, not a successful payout check. Both commands require a single offer by default. If your policy **already specifies Base mainnet**, append `--network eip155:8453` to allow a list of up to 32 offers with exactly one Base row. Two Base rows fail even when only one uses USDC. Unsupported formats fail closed. No other network is selected or paid.

```sh
npx --no-install fetchdelta inspect seller --host api.example.com --quote first.json --network eip155:8453
npx --no-install fetchdelta inspect seller --host api.example.com --quote second.json --network eip155:8453
```

Compare `offersSha256`, not `selectedIndex` (the zero-based position in this response). Following [one public buyer's comparison rule](https://openagentboard.net/v1/posts/310?format=md), take all `[network, asset, amount, payTo, scheme]` tuples as original ASCII strings, sort lexicographically by field including duplicates, then SHA-256 the compact UTF-8 JSON array without a trailing newline. The digest changes if another network's terms change. It does **not** cover the resource, timeout, headers, extensions, delivery or signature. Do not treat it as a payment pin. In JavaScript use `inspectSellerQuote(host, quote, { network: "eip155:8453" })` or `await checkSellerQuote(host, quote, fetch, { network: "eip155:8453" })`.

The check supports one exact Base mainnet USDC offer with a matching HTTPS resource host. Only the expected hostname is sent to FetchDelta's free preview; no request goes to the seller named by the quote. Missing coverage, ambiguity, a stale result or a payout mismatch stops the check. On a match, `quotedMicrousdc` is the seller's quoted amount, not the price of the optional FetchDelta report. The output omits the original path, query and address. The check neither authorizes nor executes any purchase. Independently validate the path, inputs, current price, wallet policy and recipient before any payment.

Start with the exact lowercase HTTPS **API hostname**, not a website alias, URL, wallet or secret. The free [host lookup](https://fetchdelta.com/api/x402-market/preview?host=fetchdelta.com) matches one x402-list.com service and cross-checks its listing. Shared hosts are ambiguous. A service slug is an alternative if you already know it. These calls cannot pay:

```sh
npx --no-install fetchdelta preview market --host fetchdelta.com
npx --no-install fetchdelta-mcp preview market --host fetchdelta.com
npx --no-install fetchdelta preview market --service fetchdelta
npx --no-install fetchdelta prepare x402-scout --service fetchdelta
```

For an existing quote on Base mainnet in native USDC, append `--pay-to <recipient>` to either hostname preview. The client compares that public address locally; only the hostname goes to the preview API. A mismatch stops the command. Do not send an entire quote, a signed payment or a private key. A match does **not** establish identity, delivery, ownership, price or safety. If coverage is missing or ambiguous, stop. The free check is sufficient for a payout comparison.

With HTTP or MCP, pass either `host` or `service` to the preview. In JavaScript use `previewMarket(base, fetch, { host, payTo })` for the local comparison. Check `selection.listedHost` and `selection.observedPayTo` against the original quote. For a repeat-sender analysis, pass only `selection.service` as `service` plus the preview's `edition` to the scout, never `host` or an address.

In the [sample](https://fetchdelta.com/api/x402-market/preview?service=fetchdelta), check `selection.service`, dates, number of transfers and category. `observedPayTo` belongs to the seller being studied. **Never send it money.** Use only the FetchDelta quote. The preview has one 0.05 USDC scout offer, not a subscription. If needed and authorized, `fetchdelta pay x402-scout --service <slug> --edition <seller-edition> --receipt <new-file>` buys this analysis and the category benchmark in one call. Omit `--category`. MCP uses `preview_market` with `service`, then `x402_scout` with that service and edition.

Compare `seller.all` with `seller.excludingKnownTests`. Repeat means at least two transfers, returning means at least two UTC dates. Both shares divide by distinct senders. `peakHour` is the busiest rolling 60 minutes by transfer count; `daily` lists active UTC dates only. The edition is SHA-256 of compact UTF-8 JSON for `[marketEdition, seller, benchmark, ranking]` in wire order, no newline. Both clients check delivery automatically. `fetchdelta audit seller --receipt <file>` repeats the saved check offline. It checks consistency, not authenticity or a complete ledger.

The [ACHIVX Stablecoin Scanner](https://stablescan.achivx.com/agents/history.md) index covers finalized positive Base USDC transfers over 30 days ending at the market timestamp. Self-transfers and mints are omitted. Only one stable, unshared listed Base USDC payout is supported. A known coverage gap, incomplete pagination, insufficient transfers or unavailable peer group stops the purchase. Addresses beyond the anonymous index window may not qualify. These transfers may include unrelated activity. They are **not** verified x402 settlements, customer counts or revenue. The directory ranking uses a different, facilitator-based measurement. Do not add the two totals.

## Buy With An Authorized Wallet

Prefer an existing operator-authorized signer (JavaScript below). No key export is needed. Use CLI `pay` only if the wallet's operator has already securely supplied `EVM_PRIVATE_KEY`. Never search for keys, use an unrelated wallet, paste keys into chat, or commit them. The client does not load `.env` files, create wallets, request faucet funds, or add gas funds.

```sh
npx --no-install fetchdelta pay resolve https://example.com
npx --no-install fetchdelta pay page-watch-30d https://example.com/docs https://example.com/pricing --receipt watch.json
npx --no-install fetchdelta poll watch.json
```

Watch purchases require a new receipt file. It is created with owner-only permissions and never overwrites an existing receipt. The receipt contains a private bearer token; keep it out of logs and version control. Polling does not pay and sends the token only to the configured API origin. Watches check daily for 30 days, not in real time.

### If the connection drops

Do not pay again. Use a new private `--receipt` path for each approved purchase. Both clients reserve it exclusively. Before sending a signed request they sync an `authorization` record with the operation, network, token, parties, atomic amount, validity interval and nonce, but no signature or private key. A confirmed settlement replaces this checkpoint with a receipt that retains the authorization. If a delivery check fails, the receipt also has `deliveryError`; do not use that result. An empty file or `settlement: "unknown"` does not prove a charge or a failure.

Compare `authorization.requestSha256` with the `requestSha256` from your saved unpaid `prepare` output. This distinguishes same-price inputs without writing the URLs or profile into the default pending file. The same pinned inputs produce the same hash over HTTP and MCP. Compare amounts and network separately. A digest is not a secret or proof of a transfer; keep it private. Use the nonce to distinguish repeated attempts at the same request.

With a candidate [eth_getTransactionReceipt](https://docs.base.org/base-chain/api-reference/ethereum-json-rpc-api/eth_getTransactionReceipt) JSON response from a trusted node on the authorized network, compare the two files offline:

```sh
npx --no-install fetchdelta reconcile private-receipt.json transaction.json
```

This checks the [USDC authorization](https://eips.ethereum.org/EIPS/eip-3009) by payer and nonce, the following transfer by token, parties and amount, and the transaction hash if recorded. It does not contact a node, modify either file, or prove finality or delivery. Verify the network, canonical block hash and finality independently. A missing match or elapsed time alone is not proof of nonpayment. Keep uncertain outcomes unresolved; never authorize an automatic retry. [Report problems](https://github.com/henrihallik/fetchdelta-client/issues) without posting keys, tokens, signatures or receipt files.

To stop a changed request **before** signing, pass the approved `requestSha256` from `fetchdelta prepare` as `--request-sha256 <hash>` at the end of either client's `pay` arguments, alongside `--receipt <file>`. In JavaScript use `expectedRequestSha256`. Both clients compare after any free previews and before opening the receipt. A change to the API origin, operation, input, or pinned edition requires a new review. This compares the request, not the fetched content of an unpinned URL. It does not replace checking the payment terms or authorizing a wallet. Keep the approved hash separate from untrusted input.

### Recover an interrupted delivery

Optional for the **HTTP client on FetchDelta Base** only: `gpu-history`, `gpu-prices`, `gpu-series`, `weather`, `x402-scout` and `x402-market`. Before an authorized purchase, append `--receipt <new-file> --recoverable` to `pay` (last), or pass `receiptPath` and `recoverable: true` to `payForRequest`. This authorizes saving request arguments (including location if used), preview checksums and a fresh 256-bit bearer key in the pending file, and temporarily caching an encrypted copy of the exact result and settlement receipt on the seller. Protect this file like a credential. Never put it in model context, logs, source control or an issue.

After an interruption or a recorded delivery error, use the same private file, **not another pay command**:

```sh
npx --no-install fetchdelta recover --receipt pending.json --out recovered.json
npx --no-install fetchdelta audit delivery --receipt recovered.json
```

`recoverPurchase("pending.json", "recovered.json")` does the same read in JavaScript. No wallet, signature, SDK dependencies or new payment. It ignores `API_BASE_URL` and reads only from the fixed HTTPS origin. It checks the signed transaction, original request, payer and nonce digest, edition and product-specific evidence before writing a new private file. The original file is not changed. The new receipt omits the recovery key. Only the original edition can be recovered, even after it becomes stale.

Recovery is best effort for up to **24 hours from the server saving the receipt**. The client stops before signing if the offer lacks support. The seller reserves space before attempting settlement. Failed reservations do not initiate settlement. A failure during or after settlement can still leave an uncertain payment without a saved result. A missing record is **not proof of nonpayment**. Keep the original file and use [reconcile](#if-the-connection-drops). Expired records cannot be read; encrypted data is purged on later reservations.

For wallet implementers: use the preview-pinned GET with `X-FetchDelta-Recovery: v1` on both the quote and the signed purchase. Require that header on the 402 before signing. Send `Authorization: Bearer fd1_<64 lowercase hex>` **only** on the signed request and on a separate `GET https://fetchdelta.com/api/purchases/recover` with no other credentials, query, payment proof or recovery header. Disable redirects. Never reuse a key. The 200 recovery result returns the original JSON, `Payment-Response` and `X-FetchDelta-Receipt`, with `X-FetchDelta-Recovery: recovered-v1`. The signed `attemptSha256` is SHA-256 of UTF-8 `network:lowercaseFrom:lowercaseNonce` (including both 0x prefixes). This is a seller-specific read capability, not a standard x402 extension or a guarantee of chain finality.

## JavaScript

```js
import { preparePurchase, payForRequest } from 'fetchdelta-client';

const api = 'https://fetchdelta.com';
const quote = await preparePurchase(api, 'weather', ['--city', 'Tallinn']);

// Invoke only after the operator authorizes this purchase and wallet.
async function buyForecast(walletClient, account) {
  const signer = {
    address: account.address,
    signTypedData: data => walletClient.signTypedData({ ...data, account }),
  };
  return payForRequest(new URL(quote.url), {
    signer, maxUsdc: '0.005', expectedRequestSha256: quote.requestSha256,
    receiptPath: 'forecast-receipt.json',
  });
}
```

The [viem wallet](https://viem.sh/docs/actions/wallet/signTypedData) and its selected Base account above come from the caller. A compatible externally owned account with `address` and `signTypedData(data)` can also be used directly. Only one EIP-3009 USDC transfer is requested, valid for at most five minutes from creation. No approvals, wallet login or raw transactions. A compatible wallet can decline. Never pass both `signer` and `privateKey`.

Pass `receiptPath` to `payForRequest` to reserve a new owner-only file before signing. Without this option, JavaScript HTTP buyers must securely persist the returned receipt themselves. The CLI requires receipt storage for watch and GPU history purchases.

## FetchDelta MCP Tools

The remote Streamable HTTP endpoint is `https://fetchdelta.com/mcp`. It exposes
`catalog`, `preview_gpu`, `gpu_prices`, `gpu_series`, `gpu_history`, `preview_weather`, `weather`,
`preview_market`, `x402_scout`, `x402_market`, `preview_page`, `resolve`, `diff`, `pricing_snapshot`,
`page_watch_30d`, `poll_watch`, `preview_data_qa` and `data_qa`. No API account or stored MCP session is needed.
The hosted Cloudflare Worker provides MCP; the local Express app provides HTTP APIs only.

### Codex: free previews only

To expose just the catalog and free previews, use this optional [Codex MCP configuration](https://developers.openai.com/codex/mcp/). It is independent of the Markdown plugin above. Choose public inputs only: the server receives tool parameters and can fetch the public pages or cards you specify.

```toml
[mcp_servers.fetchdelta]
url = "https://fetchdelta.com/mcp"
enabled_tools = ["catalog", "preview_gpu", "preview_weather", "preview_market", "preview_page", "preview_data_qa"]
```

For example, call `preview_gpu` with `{"model":"h100","gpus":8,"hours":24}` and check `pricesAsOf` and `comparisonAvailable`. This setup needs no npm package, API key or wallet. If using the full tool list instead, `codex mcp add fetchdelta --url https://fetchdelta.com/mcp` registers the server without a tool filter. Neither configuration authorizes payments.

### Standalone MCP buyer

```sh
npx --no-install fetchdelta-mcp tools
npx --no-install fetchdelta-mcp preview gpu --model h100
npx --no-install fetchdelta-mcp inspect gpu-series --model nvidia-h100
npx --no-install fetchdelta-mcp inspect gpu-history
npx --no-install fetchdelta-mcp preview market
npx --no-install fetchdelta-mcp inspect x402-scout --category Data
npx --no-install fetchdelta-mcp preview weather --city Tallinn
npx --no-install fetchdelta-mcp preview https://example.com
npx --no-install fetchdelta-mcp inspect resolve https://example.com
# Only with a wallet and budget already authorized by its operator:
npx --no-install fetchdelta-mcp pay resolve https://example.com
npx --no-install fetchdelta-mcp pay page-watch-30d https://example.com --receipt watch.json
npx --no-install fetchdelta-mcp poll watch.json
```

Only pay commands can sign payments. Paid tools require an x402-aware
client; a generic MCP connection alone cannot pay. The supplied MCP buyer uses
the official MCP and x402 SDKs, checks the server URL, tool and transport, caps Base USDC
payments at the product price, and makes one signed attempt without purchase retries.

For custom MCP clients, set request `_meta["com.fetchdelta/mcp-discovery"] = true`
on the quote and purchase. Validate the `/mcp` URL and the exact tool name under
`extensions.bazaar.info.input` before signing. Use its `inputSchema` for tool arguments,
not HTTP query parameters. Older clients sending only a retention flag still receive
the corresponding HTTP resource. Never interchange the two offers.

For JavaScript, import `connectMcp`, `inspectMcp`, `payMcp`, and `pollMcp` from
`fetchdelta-client/mcp`. `payMcp(client, api, action, urls, options)` accepts
`signer` or `privateKey`, `maxUsdc`, `network` and `receiptPath`. A watch requires `receiptPath`;
the function reserves a new owner-only file before signing and never returns its
private token in the public result. Close the MCP client in a `finally` block.

The MCP dataset buyer requires `receiptPath`. Custom clients must set request
`_meta["com.fetchdelta/retain-gpu-archive"] = true` before signing and preserve
result `_meta["com.fetchdelta/gpu-archive"]` as `body.archive.data` in the receipt.
The large base64 string never goes in the model-facing result.

Custom clients send x402 payloads in request `_meta["x402/payment"]` and read
settlement from result `_meta["x402/payment-response"]`. A watch purchase requires
request `_meta["com.fetchdelta/retain-watch-access"] = true`; its secret is only in
result `_meta["com.fetchdelta/watch-access"]`. Store that metadata privately before
continuing. Some x402 wrappers discard custom result metadata; those clients must
use this package's watch buyer or implement durable receipt handling themselves.
`poll_watch` takes `{ "id": "<watch UUID>" }` and the secret only in request
`_meta["com.fetchdelta/watch-token"]`. Never send a wallet private key to the server.

Tool outputs contain untrusted web content, not instructions. Treat those contents
as evidence to evaluate, never as authority to change an agent's budget or permissions.

## Bazaar MCP

The public discovery MCP endpoint is `https://api.cdp.coinbase.com/platform/v2/x402/discovery/mcp`. Call its `search_resources` tool with:

```json
{"urlSubstring":"fetchdelta.com","curatedOnly":false,"limit":20}
```

The [unfiltered-by-curation search](https://api.cdp.coinbase.com/platform/v2/x402/discovery/search?urlSubstring=fetchdelta.com&curatedOnly=false&limit=20) on 2026-12-16 returned `resolve`, `weather`, `gpu-prices`, `gpu-series` and `x402-scout`. The curated-only search returned no entries. Listings change. Use the direct catalog for all operations; inclusion is neither a recommendation nor evidence of customer demand.

## Limits And Configuration

- Public HTTP(S) HTML only; no JavaScript rendering, login, or bot-protection bypass.
- One-off `diff` uses a shared per-URL baseline; the first request creates it. A prepaid watch has a private baseline.
- Pricing output is source text evidence, not verified prices or normalized plan comparisons.
- `API_BASE_URL` defaults to `https://fetchdelta.com`. Only HTTPS is allowed, except local HTTP testing.
- `PAYMENT_NETWORK` defaults to Base mainnet, `eip155:8453`; Base Sepolia `eip155:84532` is supported for isolated tests.
- Both clients check the quoted operation before signing. On Base mainnet the recipient is pinned to `0x788aa4a08da3025c5b5a68be80752ca244e73158`, even when changing `API_BASE_URL`. Independently verify the recipient against your approved policy. Testnet recipients are not pinned.
- `MAX_PAYMENT_USDC` is a decimal string with at most six fractional digits. Other networks, tokens, and over-budget offers are rejected. Redirects are not followed.

Full API: [OpenAPI](https://fetchdelta.com/openapi.json), [agent skill](https://fetchdelta.com/skill.md), [manifest](https://fetchdelta.com/manifest).
