# Normalized status vocabulary

Every result is reported with one of these normalized statuses, in addition to the carrier's own wording.

| Normalized | Meaning | Shown as |
|---|---|---|
| `pre_transit` | label created, carrier has not scanned the parcel yet | Label created |
| `in_transit` | moving through the network | In transit |
| `out_for_delivery` | on the vehicle for delivery today | Out for delivery |
| `delivered` | delivered or left at a location | Delivered |
| `delivery_attempted` | attempt failed, redelivery or pickup pending | Delivery attempted |
| `ready_for_pickup` | held at a pickup point, locker or facility | Ready for pickup |
| `delayed` | still moving but behind the promised date | Delayed |
| `exception` | problem that needs action: address issue, customs hold, damaged, refused | Exception |
| `returned` | returning or returned to sender | Returned |
| `not_found` | carrier has no record for this number | Not found |
| `blocked` | carrier refused the lookup; not charged | Lookup blocked, retry |
| `expired` | too old for the carrier's public history | Expired |
| `unknown` | carrier returned no usable status | Unknown |

## Mapping from each Actor

**DHL** `statusCode`: `pre-transit` → pre_transit; `transit` → in_transit, or out_for_delivery when `status` contains OUT FOR DELIVERY, or ready_for_pickup when it contains PICKUP, HELD or AVAILABLE FOR COLLECTION; `delivered` → delivered; `failure` → exception, or delivery_attempted when `status` contains ATTEMPT or NOT DELIVERED, or returned when it contains RETURN; `unknown` → pre_transit when `status` is LABEL CREATED, else unknown.

**FedEx** `status_code`: `DL` → delivered; `IT`, `DP`, `AR`, `AF`, `PU` → in_transit; `OD` → out_for_delivery; `OC`, `IN` → pre_transit; `HL` → ready_for_pickup; `DE`, `SE`, `CD` → exception; `DY` → delayed; `RS`, `RR` → returned; `CA` → exception (cancelled). When `status_code` is null, classify from the `status` text with the same words. Placeholder rows (see actor-contracts.md) → unknown.

**UPS Actor and multi-carrier** `status`: `pre_advice` → pre_transit; `accepted`, `in_transit` → in_transit; `out_for_delivery` → out_for_delivery; `delayed` → delayed; `delivery_attempted` → delivery_attempted; `ready_for_pickup` → ready_for_pickup; `delivered` → delivered; `returned` → returned; `exception` → exception; `unknown` → unknown. If `delayed` is true and the status is in_transit, show delayed.

**17TRACK** `statusCategory`: `info_received` → pre_transit; `in_transit` → in_transit; `pickup` → ready_for_pickup; `out_for_delivery` → out_for_delivery; `undelivered` → delivery_attempted; `delivered` → delivered; `alert` → exception; `expired` → expired; `not_found` → not_found; `unknown` → unknown. When `statusCategory` is unknown but `status` text is in another language, classify from the text if you can, else unknown.

**Amazon Shipping**: first look at `lookupStatus`. `NOT_FOUND` → not_found; `HISTORY_EXPIRED` → delivered when `deliveredAt` is set (note "scan history no longer available"), else expired. For `FOUND` rows map `status`: `LABEL_CREATED` → pre_transit; `IN_TRANSIT` → in_transit, or delayed when `isDelayed` is true; `OUT_FOR_DELIVERY` → out_for_delivery; `AVAILABLE_FOR_PICKUP` → ready_for_pickup; `DELIVERED` → delivered; `DELIVERY_FAILED` → delivery_attempted; `RETURNING`, `RETURNED` → returned; `CANCELLED`, `EXCEPTION` → exception; `UNKNOWN` → unknown.

**GOFO** `statusCategory`: `label_created` → pre_transit; `in_transit` → in_transit; `out_for_delivery` → out_for_delivery; `delivered` → delivered; `exception` → exception; `returned` → returned; `unknown` → unknown.

**SPX Express** `status`: `PREPARING_TO_SHIP` → pre_transit; `IN_TRANSIT` → in_transit; `OUT_FOR_DELIVERY` → out_for_delivery; `DELIVERED` → delivered; `DELIVERY_UNSUCCESSFUL` → delivery_attempted (add `lastFailureReason` to the note); `RETURNED_TO_SENDER` → returned; `LOST` → exception; `OTHER` → unknown, with `statusLabel` as the text.

**Aramex** `statusCategory`: `label_created` → pre_transit; `picked_up`, `in_transit` → in_transit; `out_for_delivery` → out_for_delivery; `delivered` → delivered; `exception` → exception (add `lastEventDetail` to the note); `returned` → returned; `unknown` → unknown.

**Aramex Australia and New Zealand** `statusCategory`: `label_created` → pre_transit; `picked_up`, `in_transit` → in_transit; `out_for_delivery` → out_for_delivery; `delivery_attempted` → delivery_attempted (a calling card was left; its number is in `callingCardNumbers`); `available_for_collection` → ready_for_pickup; `delivered` → delivered; `exception` → exception (a delay or a problem; add `statusDetail` to the note); `returned` → returned; `unknown` → unknown.

**Pakistan couriers** `statusCategory`: `booked` → pre_transit; `picked_up`, `in_transit` → in_transit; `out_for_delivery` → out_for_delivery; `delivery_failed` → delivery_attempted; `delivered` → delivered; `returned` → returned; `cancelled` → exception ("shipment cancelled"); `unknown` → unknown.

**Maersk** `shipmentStatus` (ocean freight, so the parcel words fit loosely; always show Maersk's own event name): `Empty container return` → delivered; `Gate out for delivery` → out_for_delivery; any other event → in_transit, or delayed when `arrivalDate` is in the past and the latest event is not `Discharge` or later. A number in `cancelled[]` → exception ("shipment cancelled by Maersk").

**Key-value warnings** (numbers without a row): category `not_found` or `empty` → not_found; `blocked` → blocked; `invalid_input` → report "invalid number" and do not count it as a lookup; `failed` → unknown with the message; `charge_limit`, `skipped`, `notStarted`, `not_started`, `notChecked`, `notLookedUp`, `noResultsUnconfirmed`, `numbersSkippedByFreePlan` → "not attempted", offer to rerun; `pending` (17TRACK is still collecting the carrier's data) → "not attempted", offer to rerun in a few minutes; `no_events` (SPX) → pre_transit with the note "known to SPX, no scans yet"; `unsupported_country` or `invalid_format` (SPX) → report the Actor's message and offer 17TRACK instead. GOFO, SPX and Maersk list plain numbers (`notFound[]`, `numbers[]`), not masked warnings. For Aramex, Aramex Australia and New Zealand and Pakistan couriers, a number the `OUTPUT` record lists as not found or as having no scans → not_found; invalid → "invalid number"; failed → unknown with the message; not checked → "not attempted", offer to rerun.

## Shared result schema

```
trackingNumber      string   as requested (normalized)
carrier             string   DHL | FedEx | UPS | USPS | Amazon Shipping | GOFO | SPX Express | Maersk | Aramex | Aramex Australia | Aramex New Zealand | <Pakistani courier name> | <17TRACK carrier name> | unknown
status              string   normalized value from the table above
statusText          string   carrier wording
lastEvent           object   { time, description, location } or null
estimatedDelivery   string   carrier text or null
actualDelivery      string   carrier text or null
origin              string   "City, Region, Country" or country only, or null
destination         string   same
service             string   or null
events              array    newest first, only when reliable
sourceUrl           string   carrier or 17TRACK page
actorUsed           string   Actor slug
note                string   data-quality or warning message, or null
```
