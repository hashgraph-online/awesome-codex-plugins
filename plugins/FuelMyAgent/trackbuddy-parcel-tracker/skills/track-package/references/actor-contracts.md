# Actor contracts

Verified against the live Actors on 2026-12-11, prices again on 2026-12-24, the multi-carrier section and the USPS facts on 2026-12-28. Prices are Apify Store pay-per-event prices on the FREE tier; paid Apify plans pay less, down to the GOLD price shown with each Actor (15 to 27 percent lower), except 17TRACK, which costs the same on every plan. Only charged records are billed; every run also charges one start event per started GB of memory.

All Actors belong to Apify user `muhammadafzal`. An Actor's own tool is named after the Actor ID with `/` replaced by `--`, for example `muhammadafzal--dhl-package-tracking-scraper` (some apps add a server prefix, turn hyphens into underscores, or shorten a long name and add a suffix; match on the start of the Actor slug). Where no such tool exists, start the Actor with `call-actor`: `actor` is the full name `muhammadafzal/<slug>` and `input` is the input shown below. Either tool returns the run (`runId`, `status`, `storages.datasets.default.id`, `storages.keyValueStores.default.id`), not the rows. If a tool response already includes dataset items, use them; otherwise fetch them with `get-dataset-items`.

Run options (`memory`, `timeout`, `maxTotalChargeUsd`) go in the tool's `callOptions`, never inside `input`.

## Overview

| Actor | Tracks | Numbers per run | Per record | Start fee | Summary record |
|---|---|---|---|---|---|
| `dhl-package-tracking-scraper` | DHL Express, Parcel, eCommerce | 10 | USD 0.020 | USD 0.00005 | `SUMMARY` |
| `fedex-package-tracking-scraper` | FedEx's own page; refused by FedEx at the moment, do not use by default | 30 | USD 0.020 | USD 0.005 | `SUMMARY` |
| `ups-package-tracking-scraper` | UPS | 25 | USD 0.030 | USD 0.005 | `OUTPUT` |
| `17track-package-tracking-scraper` | FedEx and 1,000+ postal and cross-border carriers; refuses most USPS numbers | 10 | USD 0.012 | USD 0.005 | `OUTPUT` |
| `multi-carrier-package-tracking` | FedEx International Connect; UPS status only | 25 | USD 0.040 | USD 0.005 | `OUTPUT` |
| `amazon-shipping-tracking-scraper` | Amazon Shipping and Multi-Channel Fulfillment (TBA, UK and more) | 200 | USD 0.015 | USD 0.005 | `OUTPUT` |
| `gofo-package-tracking-scraper` | GOFO and GOFO Express (GOFO bought Cirro's parcel business) | 1,000 | USD 0.010 | USD 0.005 | `OUTPUT` |
| `spx-express-package-tracking-scraper` | SPX Express (Shopee Express) in PH, MY, ID, VN, SG, BR | 500 | USD 0.005 | USD 0.005 | `OUTPUT` |
| `maersk-container-tracking-scraper` | Maersk containers, bills of lading, bookings | 100 (see section) | USD 0.008 | USD 0.005 | `OUTPUT` |
| `aramex-tracking-scraper` | Aramex shipments (AWB numbers) outside Australia and New Zealand | 1,000 | USD 0.010 | USD 0.005 | `OUTPUT` |
| `aramex-australia-nz-tracking-scraper` | Aramex Australia and Aramex New Zealand labels (formerly Fastway) | 1,000 | USD 0.010 | USD 0.005 | `OUTPUT` |
| `pakistan-courier-tracking` | TCS, Leopards, M&P, Trax, Blue-Ex, PostEx, Call Courier, Pakistan Post, DEX, Speedaf | 500 | USD 0.003 | USD 0.005 | `OUTPUT` |
| `shipping-location-finder` | not a tracker: USPS, UPS and FedEx counters and drop-off points near a US ZIP code | 1 ZIP code, up to 200 locations | USD 0.065442 per location | USD 0.006251 | `OUTPUT` |

## Shared rules

- Not-found, blocked, invalid and failed numbers never produce a dataset row, with one exception: the Amazon Actor writes free `NOT_FOUND` and `HISTORY_EXPIRED` rows. Everything else is counted and explained in the key-value record named above.
- Read the key-value record whatever the run status was. Some Actors end `FAILED` when every number was blocked or failed, and the record still explains each number.
- Send only the fields listed below in `input`. Every Actor handles its own network routing internally, so no other fields are needed.

---

## DHL: `dhl-package-tracking-scraper`

Price: USD 0.020 per record (GOLD 0.017), start USD 0.00005. Max 10 numbers per run. Typical duration: 10 to 30 s for the first number, a few seconds for each next one.

Input:
```json
{
  "trackingNumbers": ["1234567890"],
  "demoMode": false,
  "accessMode": "auto",
  "language": "en",
  "requesterCountryCode": "US",
  "includeRaw": false
}
```
- Always send `demoMode: false` for real numbers. DHL's sample number `7777777770` with `demoMode: true` returns a labelled demo record; mixing it with real numbers rejects the run.
- `accessMode`: leave at `auto`, which reads DHL's public tracking site.
- `recipientPostalCode` (string) only with exactly one number, when DHL asks for destination verification.
- `language` is a 2-letter ISO code, `requesterCountryCode` a 2-letter country code.

Dataset row (camelCase): `trackingNumber`, `shipmentId`, `service` (`express`, `ecommerce`, `parcel-de`, `dsc`…), `productName`, `statusCode` (`pre-transit` | `transit` | `delivered` | `failure` | `unknown`), `status` (DHL text such as `DELIVERED`, `OUT FOR DELIVERY`), `description`, `statusTimestamp`, `estimatedDelivery`, `originCountryCode`, `originPostalCode`, `originCity`, `destinationCountryCode`, `destinationPostalCode`, `destinationCity`, `currentLocation`, `totalPieces`, `events[]` of `{timestamp, statusCode, status, description, location}` (in DHL's order, normally newest first; sort by `timestamp` before display), `serviceUrl`, `sourceUrl`, `retrievedAt`, `isDemoData`, `raw`.

Key-value record `SUMMARY`: `outcome` (`data` | `demo` | `empty` | `blocked` | `failed` | `rejected`), `requested`, `delivered`, `demoRecords`, `empty`, `blocked`, `failed`, `notStarted`, `chargeLimitReached`, `accessRoute`, `warnings` (strings formatted `"<number>: <message>"`), `finishedAt`. Run status is SUCCEEDED even for empty or rejected runs.

---

## FedEx: `fedex-package-tracking-scraper`

**Not in use at the moment.** FedEx refuses almost every lookup of this Actor: it answered 1 of 13 on 24 December 2026 and 1 of 32 on 10 December. A refused number is not charged, but the run still costs the start fee. Send FedEx numbers to 17TRACK with `carrier: 100003` (see "FedEx: which Actor" in carrier-formats.md) and use this Actor only when the user asks for it and knows this.

Price: USD 0.020 per record (GOLD 0.017), start USD 0.005 per started GB (default memory 1 GB, so one event). Max 30 numbers per run. About 6 to 10 s per number; set `callOptions.timeout` to 900 for more than 15 numbers.

Input:
```json
{
  "trackingNumbers": ["794644790138", "449044304137"],
  "includeDetailedScans": true,
  "maxResults": 30
}
```
- `trackingNumbersText` (string) accepts a pasted list separated by newlines, commas, semicolons or spaces; it is merged with `trackingNumbers`.
- `includeDetailedScans: false` returns only the latest scan.

Dataset row (snake_case): `tracking_number`, `carrier` ("FedEx"), `status`, `status_code` (`DL` delivered, `IT` in transit, `OD` out for delivery, `DE` exception, `PU` picked up, `OC`/`IN` label created, `HL` held at location, `RS` return to shipper, `DY` delay, `CA` cancelled), `status_detail`, `estimated_delivery_date`, `actual_delivery_date`, `service`, `ship_date`, `origin` and `destination` (`{city, state_or_province, postal_code, country}` or null), `package_count`, `last_scan`, `scan_events[]` of `{timestamp, status, location, description, event_code}` (newest first), `special_handling[]`, `tracking_url`, `source`, `scraped_at`, `warnings[]`.

Key-value record `SUMMARY`: `outcome` (`DATA` | `DATA_WITH_WARNINGS` | `EMPTY` | `BLOCKED` | `REJECTED`), `requested`, `records`, `warnings` (strings `"<number>: <message>"`), `blocked_requests`, `charged_result_events`. Run status is SUCCEEDED even with zero records.

Data-quality rule: if `status` is the literal word `Status`, or `ship_date` is `Ship date`, or `actual_delivery_date` is `Delivered date`, FedEx returned its page shell without data (usually an expired or unknown number). Treat the row as `unknown` with the note "FedEx returned no details; the number may be older than FedEx's public history" and do not display those placeholder strings. `status_detail` can hold the name of the person who signed; leave the name out unless the user asks for it.

---

## UPS: `ups-package-tracking-scraper`

Price: USD 0.030 per record (GOLD 0.022), start USD 0.005 per started GB (default memory 1 GB, one event). Max 25 numbers per run. 10 to 60 s per number, plus retries; the default run timeout is 900 s, which covers a full run of 25.

Input:
```json
{
  "trackingNumbers": ["1Z999AA10123456784"],
  "locale": "en_US",
  "requestTimeoutSecs": 45
}
```
- `locale` is `language_COUNTRY`, for example `en_GB`; it selects the language and country version of the UPS tracking page.
- Accepts UPS package numbers and InfoNotice numbers, 7 to 34 letters or digits each.

Dataset row (camelCase): `trackingNumber`, `carrier` ("UPS"), `status` (`pre_advice` | `accepted` | `in_transit` | `out_for_delivery` | `delayed` | `delivery_attempted` | `ready_for_pickup` | `delivered` | `returned` | `exception` | `unknown`), `statusText`, `terminal`, `delivered`, `delayed`, `estimatedDelivery` (free text such as "Friday, October 23 by 7:00 P.M.", null when UPS shows none), `shippedDate` (`MM/DD/YYYY`), `service`, `destination` (ship-to place as text, for example "KILIS, TR"), `lastEvent` (`{text, location, date, time, dateTime, milestone}` or null), `events[]` (same shape, newest first), `deliveredAt` (text such as "11/25/2026 10:41 A.M.", null before delivery), `deliveredTo`, `receivedBy`, `sourceUrl`, `scrapedAt`.

Scan history: `events[]` holds every dated scan UPS lists. `date` (`MM/DD/YYYY`) and `time` are local as UPS shows them; `dateTime` is UTC (ISO 8601), or null when UPS gives no GMT time. `events[]` is empty only when the Actor had to read the rendered page as a fallback, and then `lastEvent` carries no dates. `status` is normalized for the default `en_US` locale; with another `locale`, classify from `statusText`.

Key-value record `OUTPUT`: `outcome` (`DATA` | `EMPTY` | `BLOCKED` | `REJECTED` | `FAILED`), `attempted`, `delivered`, `notFound`, `invalidInput`, `blocked`, `failed`, `duplicatesRemoved`, `warnings[]` of `{trackingNumber (masked), category (not_found | invalid_input | blocked | failed | charge_limit), message}`, `startedAt`, `finishedAt`.

Data-quality rule: when `statusText` is `No Information Available` but `delivered` is true and `deliveredTo` or `receivedBy` is filled, report "Delivered" with the delivered-to location and note that UPS no longer shows the scan detail. When `statusText` is `No Information Available` and `delivered` is false, report `unknown`.

---

## 17TRACK: `17track-package-tracking-scraper`

Price: USD 0.012 per record on every Apify plan, start USD 0.005. Max 10 numbers per run. Hard 120 s work budget per run; a batch of 10 may stop early with `stopReason: runtime_limit` and the rest `skipped` (rerun them).

Input:
```json
{
  "trackingNumbers": ["RB123456789CN"],
  "language": "en",
  "carrier": 0,
  "requestTimeoutSecs": 45,
  "includeRaw": false
}
```
- `carrier`: 0 for auto-detect; when 17TRACK reports several possible carriers the Actor tries up to two likely ones by itself. Otherwise one 17TRACK carrier code for the whole run (see carrier-formats.md). FedEx numbers always go with `carrier: 100003`, in runs of their own.
- `language`: `en`, `de`, `es`, `fr`, `it`, `nl`, `pl`, `pt`, `tr`.

Dataset row (camelCase): `trackingNumber`, `displayTrackingNumber`, `carrierIds[]`, `carriers[]`, `status` (text), `subStatus`, `statusDescription`, `statusCategory` (`not_found` | `info_received` | `in_transit` | `pickup` | `out_for_delivery` | `undelivered` | `delivered` | `alert` | `expired` | `unknown`), `daysInTransit`, `originCountry`, `destinationCountry`, `estimatedDelivery`, `latestEvent` (`{timestamp, description, location, carrier}`), `events[]` (same shape), `sourceUrl`, `retrievedAt`, `isDemoData`, `raw`.

Key-value record `OUTPUT`: `outcome` (`DATA` | `DEMO` | `EMPTY` | `PENDING` | `BLOCKED` | `FAILED` | `REJECTED` | `LIMIT_REACHED`), `requested`, `attempted`, `delivered`, `empty`, `pending`, `blocked`, `failed`, `skipped`, `invalidInput`, `stopReason` (`completed` | `invalid_input` | `item_limit` | `charge_limit` | `runtime_limit` | `source_failure` | `free_plan_limit` | `execution_error`), `warnings[]` of `{trackingNumber (masked), category, message}` with a category such as `not_found`, `invalid_input`, `carrier_unresolved`, `carrier_restricted` or `failed`. The run ends FAILED when the outcome is BLOCKED or FAILED; still read OUTPUT.

Behaviour: a block, or the second failed number, stops the batch and the remaining numbers are `skipped` (not charged). Rerun skipped numbers in a new run. A number of a carrier that 17TRACK does not show on its public page, which is most USPS numbers, is reported as `carrier_restricted`, counted in `empty` and not charged; it does not stop the batch, and asking again seldom helps. A number 17TRACK was still collecting carrier data for when the work budget ended is reported as pending and not charged; rerun it a few minutes later. Public demo number `7777777770` returns a labelled demo record.

Data-quality rule: `latestEvent` and `statusDescription` are reliable. The `events[]` list can arrive with the timestamp and description concatenated into one string (for example a `timestamp` of `2022-03-25 19:57CHINA,WUHAN, Processed…`). Only display `events[]` when every `timestamp` parses as a date on its own; otherwise show `latestEvent` and say the full history is available on the 17TRACK page at `sourceUrl`. Do not quote `daysInTransit` when `events[]` holds a single entry: it counts only the scans 17TRACK still has.

---

## Multi-carrier: `multi-carrier-package-tracking`

Price: USD 0.040 per record (GOLD 0.032), start USD 0.005. Max 25 numbers per run. Default run timeout 10 minutes; numbers not reached are counted in `notChecked`.

What each carrier returns (coverage as of 2026-12-28):
- **FedEx International Connect** (`KOT…`/`PRO…`): full shipment history; each event carries a timestamp and a status, seldom a location, and no description. This is the only Actor that tracks these numbers.
- **USPS**: not available. USPS turns the lookups away, so a USPS number ends `BLOCKED` and is not charged. Send no USPS numbers here.
- **UPS**: status only (status, ship date, service, destination). `events[]` is empty and `lastEvent` is usually null, and a UPS page can take up to about 3 minutes here. The UPS Actor returns the dated scan history for less, so use that for UPS.
- **Standard FedEx** (12 or 15 digits): reported `BLOCKED` without a lookup. Use 17TRACK with `carrier: 100003`.

Input:
```json
{
  "trackingNumbers": ["KOT1234AB12345678901"],
  "carrier": "FedEx",
  "includeDetailedEvents": true,
  "requestTimeoutSecs": 45
}
```
- `carrier`: `auto` | `UPS` | `FedEx`. Give the carrier explicitly; `auto` rejects unrecognized formats as `ambiguous_carrier`.
- `requestTimeoutSecs`: 20 to 90, per FedEx International Connect page.

Dataset row (camelCase): `trackingNumber`, `carrier`, `status` (same enum as the UPS Actor), `statusText`, `terminal`, `delivered`, `delayed`, `estimatedDelivery`, `actualDelivery` (carrier free text such as `Tuesday, 10/21 at 2:41 P.M.`), `shippedDate` (the carrier's shipped or billed date, or null), `service`, `origin` and `destination` (`{city, stateOrProvince, postalCode, country}` or null), `lastEvent` (`{timestamp, status, description, location}`), `events[]` (same shape, carrier order), `sourceUrl`, `scrapedAt`.

Key-value record `OUTPUT`: `outcome` (`DATA` | `EMPTY` | `BLOCKED` | `REJECTED` | `FAILED`), counts as UPS plus `requested` and `notChecked`, `warnings[]` of `{trackingNumber (masked), carrier, category (not_found | invalid_input | ambiguous_carrier | blocked | failed | charge_limit), message}`, `stopReason` (`completed` | `charge_limit` | `runtime_limit` | `runtime_guard` | `provider_unavailable` | `platform_shutdown` | `runtime_error` | `invalid_input`), `effectiveLimit`. The run ends FAILED when nothing was delivered because every number was rejected, blocked or failed; still read OUTPUT.

Event timestamps are carrier free text, not ISO; a `status` like "A late flight has caused a delay…" inside `events[]` marks a delay.

---

## Amazon Shipping: `amazon-shipping-tracking-scraper`

Price: USD 0.015 per package found with live status (GOLD 0.012), start USD 0.005. `NOT_FOUND` and `HISTORY_EXPIRED` rows are free. Max 200 numbers per run; 200 numbers finish in under 3 minutes (default run timeout 300 s).

Tracks parcels shipped **with** Amazon by other stores: Amazon Shipping labels and Amazon Multi-Channel Fulfillment orders (Shopify, WooCommerce, eBay, own site). Orders placed on Amazon's own retail sites are only visible in the buyer's Your Orders page after sign-in; the public tracker answers `NOT_FOUND` for them.

Input:
```json
{
  "trackingNumbers": ["TBA335250058574", "UK4889319345"],
  "trackerCountry": "auto",
  "includeScanHistory": true
}
```
- `trackerCountry`: `auto` | `US` | `GB` | `IN` | `FR` | `IT` | `ES`. Leave at `auto`: TBA, TBC, TBM and numeric IDs go to the US tracker, UK/GB numbers to the UK tracker, IT, ES and FR prefixes to theirs, and Amazon's own hint is followed when a parcel belongs to another country.
- `includeScanHistory: false` gives a status-only row at the same price.

Dataset row (camelCase), one per requested number: `trackingNumber`, `lookupStatus` (`FOUND` | `HISTORY_EXPIRED` | `NOT_FOUND`), `status` (`LABEL_CREATED` | `IN_TRANSIT` | `OUT_FOR_DELIVERY` | `AVAILABLE_FOR_PICKUP` | `DELIVERED` | `DELIVERY_FAILED` | `RETURNING` | `RETURNED` | `CANCELLED` | `EXCEPTION` | `UNKNOWN`), `statusLabel`, `rawStatus`, `trackingStatusCode`, `statusTags[]`, `isDelivered`, `deliveredAt`, `deliveryLocation` (for example "Delivered to doorstep"), `expectedDeliveryAt`, `promisedDeliveryAt`, `isDelayed`, `labelCreatedAt`, `pickedUpAt`, `shipperName`, `service` (Amazon Shipping or Amazon Multi-Channel Fulfillment), `trackerSource` (Amazon's service code: `SWA` for Amazon Shipping, or `MCF`), `lastMileCarrier`, `lastMileByAmazon`, `shipmentDirection` (`FORWARD` | `RETURN`), `proofOfDeliveryPhoto` (boolean only), `lastEvent`, `lastLocation`, `eventCount`, `events[]` of `{eventCode, description, occurredAt, city, stateProvince, countryCode, postalCode, location, detailCode}` (**oldest first**), `trackerCountry`, `trackingUrl`, `errorCode`, `message`, `checkedAt`. All times are ISO 8601 UTC.

Key-value record `OUTPUT`: `outcome` (`DATA` | `EMPTY` | `PARTIAL` | `BLOCKED` | `FAILED` | `REJECTED`), `message`, `requestedCount`, `validCount`, `invalidTrackingNumbers[]`, `duplicatesRemoved`, `delivered` (`{total, found, historyExpired, notFound}`), `chargedEvents`, `chargeLimitReached`, `blockedTrackingNumbers[]`, `failedTrackingNumbers[]`, `skippedTrackingNumbers[]`, `stopReason`, `warnings[]`. The run ends FAILED when the outcome is BLOCKED or FAILED; still read OUTPUT.

Data-quality rules: Amazon serves scan history for 45 days. A `HISTORY_EXPIRED` row carries only a final summary (often `deliveredAt`); report it as "Delivered on <date>, scan history no longer available" when `deliveredAt` is set, else `expired`. For a `NOT_FOUND` row, show the `message` and, if the user bought the item on Amazon itself, say that those orders can only be tracked in Your Orders. Reverse `events[]` before display so the newest scan comes first.

---

## GOFO: `gofo-package-tracking-scraper`

Price: USD 0.010 per shipment found (GOLD 0.008), start USD 0.005. Max 1,000 numbers per run; GOFO answers 100 numbers per request, so 100 numbers take a few seconds. Default run timeout 90 s; set `callOptions.timeout` to 300 for more than 500 numbers.

Tracks GOFO and GOFO Express parcels (GOFO bought Cirro's parcel business). Accepts waybill numbers (`GFUS…`) and the `CR…` reference number GOFO lists for the same parcel. Numbers that belong to GOFO's Canada, France, Netherlands, Italy or Spain sites are followed there automatically.

Input:
```json
{
  "trackingNumbers": ["GFUS01070717185345"],
  "includeEvents": true
}
```
- `includeEvents: false` returns the current status and last scan only.

Dataset row (camelCase): `trackingNumber`, `waybillNumber`, `referenceNumber`, `region` (`us` | `ca` | `fr` | `nl` | `it` | `es`), `status` (GOFO text: `Processing`, `Transit`, `Delivered`, `Alert`, `Returned`), `statusCategory` (`label_created` | `in_transit` | `out_for_delivery` | `delivered` | `exception` | `returned` | `unknown`), `isDelivered`, `deliveredAt`, `lastEventDescription`, `lastEventTimeUtc`, `lastEventLocalTime`, `lastEventLocation`, `estimatedDelivery`, `estimatedDeliveryEnd`, `labelCreatedAt`, `transitDays`, `transitBusinessDays`, `originCountry`, `destinationCountry`, `service`, `weight` (unit not stated by GOFO), `eventCount`, `events[]` of `{timeUtc, localTime, timeZone, description, code, location, city, state}` (newest first), `sourceUrl`, `retrievedAt`.

Key-value record `OUTPUT`: `outcome` (`data` | `partial` | `empty` | `blocked` | `failed` | `rejected`), `message`, `requestedNumbers`, `found`, `delivered`, `resultEventsCharged`, `notFound[]` (plain numbers), `failed[]`, `failureMessages`, `invalidNumbers[]`, `duplicateInputs`, `duplicateShipments`, `chargeLimitReached`, `stoppedBeforeTimeout`.

Behaviour: a waybill number and its `CR…` reference are the same parcel; sending both saves one row and charges once. Match a requested number against both `waybillNumber` and `referenceNumber` when reconciling. Show `lastEventLocalTime` with the location, since it is the clock time where the scan happened.

---

## SPX Express: `spx-express-package-tracking-scraper`

Price: USD 0.005 per parcel found (GOLD 0.004), start USD 0.005. Max 500 numbers per run; a batch of 37 finished in about 7 s in testing. Vietnam and Singapore lookups take 2 to 7 s each. Default run timeout 600 s.

Tracks SPX Express (Shopee Express) parcels in the Philippines, Malaysia, Indonesia, Vietnam, Singapore and Brazil. Numbers from several countries can share one run. Thailand and Taiwan numbers are not supported and are reported as `unsupported_country` without a charge.

Input:
```json
{
  "trackingNumbers": ["SPXID062930295622", "PH250040584072U"],
  "country": "auto"
}
```
- `country`: `auto` | `PH` | `MY` | `ID` | `BR` | `VN` | `SG`. Leave at `auto`, which reads the country from the prefix (`SPXPH`/`PH`, `SPXMY`/`MY`, `SPXID`, `SPXVN`, `SPXSG`, `BR`). Set it only when the numbers carry no country prefix.

Dataset row (camelCase): `trackingNumber`, `country`, `countryName`, `status` (`DELIVERED` | `OUT_FOR_DELIVERY` | `IN_TRANSIT` | `PREPARING_TO_SHIP` | `DELIVERY_UNSUCCESSFUL` | `RETURNED_TO_SENDER` | `LOST` | `OTHER`), `statusLabel`, `statusDescription`, `milestoneCode`, `milestoneName`, `latestEventCode`, `latestEventTime`, `lastKnownLocation` (`{name, address, latitude, longitude}` or null), `isDelivered`, `deliveredAt`, `shippedAt`, `transitDays`, `failedDeliveryAttempts`, `lastFailureReason`, `slsTrackingNumber`, `clientOrderId`, `isShopeeMarketplaceOrder`, `isInstantOrder`, `eventCount`, `events[]` of `{time, timestamp, code, name, description, milestoneCode, milestoneName, reasonCode, reason, location, nextLocation, shownOnTrackingPage}` (newest first), `trackingUrl`, `scrapedAt`. Times are ISO 8601 UTC.

Key-value record `OUTPUT`: `outcome` (`data` | `empty` | `blocked` | `failed` | `not_started` | `rejected`), `requested`, `delivered`, `noEvents`, `notFound`, `unsupportedCountry`, `invalidFormat`, `duplicates`, `blocked`, `failed`, `notStarted`, `stopReason`, `warnings[]`, and `numbers[]` with one entry per requested number: `{trackingNumber, country, outcome (data | not_found | no_events | unsupported_country | invalid_format | duplicate | blocked | failed | not_started), message}`. Numbers are not masked here, so reconcile directly from `numbers[]`.

Behaviour: `no_events` means SPX knows the number but has no scans yet, or removed the history. Show `clientOrderId` only when the user asks for the order ID. US SpeedX numbers also start with `SPX` but are a different company; they come back `invalid_format`.

---

## Maersk: `maersk-container-tracking-scraper`

Price: USD 0.008 per shipment found (GOLD 0.0064), start USD 0.005. Max 100 numbers per run on every Apify plan; free plans take the same 100 as paid plans. A number with results takes 15 to 30 s, about a minute longer when Maersk's page has to be read again; two are checked at a time, so 100 numbers take 15 to 30 minutes. A number without results takes about 3 minutes, because Maersk's page is checked three times before the number is reported not found. Default run timeout 1,800 s; set `callOptions.timeout` to 3600 for more than 50 numbers.

Tracks Maersk ocean shipments by container number (4 letters and 7 digits, for example `MSKU0078257`), by 9-character bill of lading or booking number, or by 7-digit reference. Other ocean carriers, air, LCL and parcel numbers are not supported.

Input:
```json
{
  "trackingNumbers": ["MSKU0078257", "258765432"]
}
```

Dataset row (camelCase), one per number with results; a bill of lading with several containers is one row: `trackingNumber`, `numberType` (`container` | `bill_of_lading` | `reference`), `shipmentStatus` (Maersk's name of the latest actual event: `Gate in`, `Load`, `Vessel departure`, `Vessel arrival`, `Discharge`, `Gate out for delivery`, `Empty container return`…), `latestEvent` and `nextEvent` (`{name, vessel, voyage, location, terminal, dateTime, isPlanned, containerNumber}`; `nextEvent` is null when nothing is planned), `origin` and `destination` (`{city, country, countryCode}`), `departureDate`, `departureTerminal`, `arrivalDate` (Maersk's ETA at the port of discharge until the vessel arrives, `YYYY-MM-DD`), `arrivalTerminal`, `containerCount`, `containers[]` of `{containerNumber, containerType, departure, arrival, lastUpdated, nextUpdateExpected, completedEventsCount, latestEvent, plannedEvents[]}`, `trackingUrl`, `checkedAt`.

Event times are local times at the event's location with no time zone (`YYYY-MM-DDTHH:mm`). Maersk's public page lists the latest event and the planned events still ahead; earlier completed events are only counted in `completedEventsCount`, so there is no full history to show.

Key-value record `OUTPUT`: `outcome` (`data` | `partial` | `empty` | `blocked` | `failed` | `rejected`), `message`, `requestedNumbers`, `delivered`, `resultEventsCharged`, `notFound[]`, `cancelled[]` (shipments Maersk lists as cancelled; no row, no charge), `failed[]`, `notLookedUp[]`, `noResultsUnconfirmed[]` (the run ended before the last recheck; rerun these), `invalidNumbers[]`, `containerNumbersWithBadCheckDigit[]` (usually a typo), `freePlanLimit`, `numbersSkippedByFreePlan`, `chargeLimitReached`, `stopReason`. Numbers are not masked.

---

## Aramex: `aramex-tracking-scraper`

Price: USD 0.010 per shipment found (GOLD 0.008), start USD 0.005. Max 1,000 numbers per run. Published test runs: 1 number in about 4 s, 5 numbers in 5 s. Default run timeout 120 s; the listing gives no timing for long lists, so set `callOptions.timeout` to 600 for more than 100 numbers as a precaution.

Tracks Aramex shipments by shipment (AWB) number, international express and domestic. Aramex Australia and Aramex New Zealand parcels are tracked on separate sites; send those to the Aramex Australia and New Zealand Actor below.

Input:
```json
{
  "trackingNumbers": ["49865284416"],
  "includeEvents": true
}
```
- Shipment numbers are usually 10 or 11 digits. The Actor removes spaces and dashes and drops duplicates.
- `includeEvents: false` returns the current status and last scan only.

Dataset row (camelCase): `trackingNumber`, `shipmentNumber`, `status` (Aramex's wording), `statusCategory` (`label_created` | `picked_up` | `in_transit` | `out_for_delivery` | `delivered` | `exception` | `returned` | `unknown`), `trackingStage` (Aramex's own stage, for example `InTransit`, `AtDestination`, `Delivered`), `progressPercent` (0 to 100), `isDelivered`, `isFinalStatus`, `deliveredAt`, `lastEventDescription`, `lastEventDetail`, `lastEventTime`, `lastEventTimeUtc`, `lastEventLocation`, `lastEventCode` (Aramex scan code, for example `SH005` for delivered), `expectedDeliveryDate`, `pickupTime`, `originCity`, `originState`, `originCountry`, `originCountryCode`, `destinationCity`, `destinationState`, `destinationCountry`, `destinationCountryCode`, `productGroup` (`EXP` international express, `DOM` domestic), `shipmentType`, `isDomestic`, `services[]`, `pieces`, `weight`, `chargeableWeight`, `weightUnit` (`KG` or `LB`), `codAmount`, `codCurrency`, `commodityDescription`, `shipperReference`, `partnerTrackingNumber`, `returnShipmentNumber`, `eventCount`, `events[]` of `{time, timeUtc, description, detail, code, problemCode, location}` (newest first; empty when `includeEvents` is false), `sourceUrl`, `retrievedAt` (UTC).

Key-value record `OUTPUT`: the outcome, shipments found and delivered, numbers not found, invalid and duplicate entries, failures and the request count. The listing does not publish this record's field names, so read the record and use the lists it carries. Numbers Aramex does not know, invalid entries and duplicates are not charged.

Behaviour: `deliveredAt`, `lastEventTime`, `pickupTime` and `events[].time` are clock times at the scan location; the `…Utc` fields are null when Aramex gives no time zone. `expectedDeliveryDate`, the UTC times and `codAmount` are null unless Aramex shows them. A new shipment appears only after Aramex registers it and old shipments drop out of Aramex tracking; both come back not found. The Actor never returns names, addresses, phone numbers or signatures. Show `shipperReference` and `commodityDescription` only when the user asks for them.

---

## Aramex Australia and New Zealand: `aramex-australia-nz-tracking-scraper`

Price: USD 0.010 per parcel found (GOLD 0.008), start USD 0.005. Max 1,000 label numbers per run. Published test runs: 1 label in 2 to 3 s, 4 labels in 6 s. Default run timeout 3,600 s.

Tracks Aramex Australia and Aramex New Zealand parcels by label number. Fastway Couriers in both countries now trades as Aramex, so Fastway labels are tracked here too. Aramex shipments in other countries go to the Aramex Actor above.

Input:
```json
{
  "trackingNumbers": ["MP0012345678"],
  "country": "auto",
  "includeEvents": true
}
```
- `country`: `auto` | `AU` | `NZ`. `auto` asks New Zealand first for labels starting with `MX` and Australia first for all others, and asks the other country only when the first has no scans. Set `AU` or `NZ` only when every label is from that country.
- Labels are usually two letters and ten digits: `MP` (Australia parcel), `MS` (Australia satchel), `MX` (New Zealand). Older Fastway shapes such as `3A0000253492` work too.
- `includeEvents: false` returns the current status and last scan only.

Dataset row (camelCase): `trackingNumber`, `labelNumber`, `country` (`AU` | `NZ`), `carrier` (Aramex Australia or Aramex New Zealand), `status` (newest scan in Aramex's words), `statusDetail`, `statusCode`, `statusCategory` (`label_created` | `picked_up` | `in_transit` | `out_for_delivery` | `delivery_attempted` | `available_for_collection` | `delivered` | `exception` | `returned` | `unknown`), `isDelivered`, `deliveredAt`, `lastEventDescription`, `lastEventDetail`, `lastEventTime`, `lastEventLocation`, `lastEventDepotCode`, `lastEventCode`, `firstScanTime`, `pickedUpAt`, `estimatedDeliveryDate` (`YYYY-MM-DD`), `transitDays` (planned), `originDepot`, `originDepotCode`, `destinationDepot`, `destinationDepotCode`, `deliveryService`, `deliveryServiceCode` (`ATL` authority to leave, `STN` standard), `isPriority`, `isInternational`, `hasSignature`, `hasDeliveryPhoto`, `serviceDelayMessage`, `isOnforwarded`, `onforwardLabelNumber`, `originalLabelNumber`, `callingCardNumbers[]`, `senderReference`, `transitHubs[]` of `{depot, depotCode, role, status}`, `eventCount`, `events[]` of `{time, type, description, detail, code, location, depotCode}` (newest first; empty when `includeEvents` is false), `sourceUrl`, `retrievedAt` (UTC).

Key-value record `OUTPUT`: the outcome, parcels found and delivered, label numbers with no scans, invalid and duplicate entries, failures and the request count. The listing does not publish this record's field names, so read the record and use the lists it carries. Labels with no scans, invalid entries and duplicates are not charged.

Behaviour: scan times are clock times at the scanning depot with no time zone; show them as given. `estimatedDeliveryDate`, the depots and `deliveryService` are null until Aramex shows them, as on a parcel just picked up. A new label appears only after its first scan, and Aramex removes old parcels after some months; both come back with no scans. `hasSignature` and `hasDeliveryPhoto` are flags only; the signature and photo are not exported. A non-empty `serviceDelayMessage` is Aramex's delay notice for the delivery area. When `isOnforwarded` is true a partner carrier delivers the last leg under `onforwardLabelNumber`.

---

## Pakistan couriers: `pakistan-courier-tracking`

Price: USD 0.003 per parcel found (GOLD 0.0024), start USD 0.005. Max 500 numbers per run. A published test run of 2 parcels took about 22 s. Default run timeout 900 s.

Tracks parcels of ten Pakistani couriers by consignment (CN) or tracking number: TCS, Leopards Courier, M&P (Muller & Phipps), Trax, Blue-Ex, PostEx, Call Courier (tracked through PostEx), Pakistan Post, DEX (Daraz Express) and Speedaf. Daewoo FastEx and other couriers are not supported.

Input:
```json
{
  "trackingNumbers": ["VPL13688853", "leopards:KI0646202929"],
  "courier": "auto",
  "summaryOnly": false
}
```
- `courier`: `auto` | `tcs` | `leopards` | `mnp` | `trax` | `bluex` | `postex` | `pakistan-post` | `dex` | `speedaf`. `auto` reads each number's shape and asks the most likely courier first, then the next. Set one courier only when every number in the run is from it.
- To name the courier of a single number, write it before the number: `tcs:779412326902`, `leopards:KI0646202929`. Do this when the user names the courier.
- `summaryOnly: true` leaves out the scan history at the same price.

Dataset row (camelCase): `trackingNumber`, `courier` (short ID of the courier that holds the parcel), `courierName`, `status` (the courier's wording), `statusCategory` (`booked` | `picked_up` | `in_transit` | `out_for_delivery` | `delivery_failed` | `delivered` | `returned` | `cancelled` | `unknown`), `isDelivered`, `deliveredAt`, `origin`, `destination`, `bookedAt`, `expectedDeliveryDate` (`YYYY-MM-DD`), `service`, `pieces`, `weightKg`, `codAmount` (Pakistani rupees), `lastEventTime`, `lastEventDescription`, `lastEventLocation`, `eventCount`, `events[]` of `{time, description, location}` (newest first; null when `summaryOnly` is true), `trackingUrl`, `retrievedAt` (UTC).

Key-value record `OUTPUT`: the outcome, numbers requested, delivered, found, not found and not checked, counts by courier and by status, charged events and warnings. The listing does not publish this record's field names, so read the record and use the lists it carries. Numbers no courier knows, entries that are not tracking numbers and failed lookups are not charged.

Behaviour: all times are Pakistan time (`+05:00`). `expectedDeliveryDate`, `service`, `pieces`, `weightKg` and `codAmount` are usually null, because most courier pages do not show them. TCS and PostEx remove parcels from public tracking some months after delivery, so an older number comes back not found. The Actor never returns names, phone numbers or addresses.

---

## Shipping locations: `shipping-location-finder`

Not a tracker: it lists USPS, UPS and FedEx locations near a US ZIP code. Used by the `find-shipping-location` skill.

Price: USD 0.065442 per location saved (GOLD 0.052353), start USD 0.006251 (GOLD 0.005) per started GB (default memory 1 GB, one event). One ZIP code per run, 1 to 200 locations. Default run timeout 300 s. A rejected input costs nothing, and a run with no matching locations costs only the start event.

Input:
```json
{
  "zipCode": "10001",
  "carriers": ["USPS", "UPS", "FedEx"],
  "radiusMiles": 10,
  "maxResults": 10
}
```
- `zipCode` (required): exactly five digits. ZIP+4 and non-US postal codes are rejected before any charge.
- `carriers` (required): one or more of `USPS`, `UPS`, `FedEx`.
- `radiusMiles`: 1 to 25, default 10.
- `maxResults`: 1 to 200 across all carriers, default 50. Always send it: every location is a charged record, and the cap is how the cost is controlled. Results from all carriers are merged, sorted by distance and deduplicated before the cap is applied, so the nearest come first.

Dataset row (camelCase): `carrier` (`USPS` | `UPS` | `FedEx`), `locationId`, `name`, `locationType` (the carrier's category, for example `PO` for a USPS post office), `streetAddress`, `city`, `state`, `postalCode`, `countryCode` (always `US`), `phone`, `latitude`, `longitude`, `distanceMiles`, `distanceIsApproximate`, `hours`, `services[]`, `sourceUrl` (the carrier's page for the location), `queriedZipCode`, `scrapedAt`.

Key-value record `OUTPUT`: `outcome` (`data` | `partial` | `empty` | `blocked` | `failed` | `rejected`), the query, the delivered count, and `carrierOutcomes` with one entry per carrier holding its own status and message.

Behaviour: USPS rows carry weekly hours per service (lobby, retail window, last collection) and USPS service codes such as `PASSPORTAPPT` and `PICKUPHOLDMAIL`; UPS rows carry the location's weekly hours and the drop-off time text; FedEx rows have `hours: null` and an empty `services` list. When `distanceIsApproximate` is true the distance is measured between ZIP-code centers, so a location in the searched ZIP code shows 0. When USPS refuses the lookup the run ends `partial` with the UPS and FedEx rows and `carrierOutcomes` marks USPS `blocked`; only saved locations are charged. UPS and FedEx are read from the carriers' directories for up to 20 cities inside the radius. The data does not include holiday closures and does not confirm that a location accepts a given parcel; give `sourceUrl` so the user can check.

---

## Cost formula

cost = runs × start fee + charged records × per-record price.

Examples on the FREE tier: 1 UPS number ≈ USD 0.035; 10 DHL numbers ≈ USD 0.20; 30 FedEx numbers via 17TRACK ≈ USD 0.375 (3 runs); 25 UPS numbers ≈ USD 0.755; 10 17TRACK numbers ≈ USD 0.125; 100 Amazon Shipping packages ≈ USD 1.505; 500 GOFO shipments ≈ USD 5.005; 500 SPX parcels ≈ USD 2.505; 20 Maersk containers ≈ USD 0.165; 200 Aramex shipments ≈ USD 2.005; 300 Pakistani courier parcels ≈ USD 0.905; 10 shipping locations ≈ USD 0.66; 100 mixed numbers (40 FedEx and 10 China Post via 17TRACK, 30 UPS, 20 DHL) ≈ USD 0.50 + 0.125 + 0.91 + 0.40 ≈ USD 1.94.

Quote costs as "about", because not-found numbers are not charged and the user's Apify plan tier may be discounted. Always compute the figure from the prices in this file. A run response can include usage or cost fields (for example `usageTotalUsd`); those depend on the account and its plan, so never report them as the cost.
